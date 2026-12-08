"""Merge blind-grader output into letter grades under docs/RUBRIC.md.

Subcommands:
  unwrap RAW OUT            claude -p JSON envelope -> the grader object
  merge RUN_DIR RUBRIC DIM  merged report, or DIM.split.json when a split awaits a tie-break
  split-prompt SPLIT_JSON   the tie-break prompt's criteria block (no verdicts)
  prompt TEMPLATE KEY=VALUE...  a prompts/ template with every {{KEY}} filled
  render RUN_DIR RUBRIC DEST DIM...  publish raw JSON + DIM.md under DEST
  escape FILE...            wrap literal values after key=/token: so the secret scan passes
  redact-grades             stdin commit message -> stdout, letter grades replaced
  graded-commits            stdin `git log --format=%H%x1f%B%x1e` -> SHAs whose message states a grade

A criterion is met only if both graders mark it met with evidence, or the
tie-break does. A verdict of "met" with no evidence counts as unmet (section 1).
The letter follows mechanically from section 1's table.
"""

import json
import math
import os
import re
import sys

BARS = "CBA"


def criteria(rubric_path):
    """{DIM: {"name", "crit": [{"id", "bar", "text"}]}} from section 3's tables."""
    out, dim = {}, None
    for line in open(rubric_path, encoding="utf-8"):
        m = re.match(r"### (\w\w): (.+)", line)
        if m:
            dim = m.group(1)
            out[dim] = {"name": m.group(2).strip(), "crit": []}
            continue
        m = re.match(r"\| (\w\w\d) \| ([ABC]) \| (.+) \|\s*$", line)
        if m and dim:
            out[dim]["crit"].append({"id": m.group(1), "bar": m.group(2), "text": m.group(3)})
    if not out:
        raise SystemExit(f"{rubric_path}: no dimensions found")
    return out


def letter(crit, met):
    """Section 1: the highest grade whose condition holds."""
    by = {b: [c["id"] for c in crit if c["bar"] == b] for b in BARS}
    n = {b: sum(bool(met[i]) for i in by[b]) for b in BARS}
    half = {b: math.ceil(len(by[b]) / 2) for b in BARS}
    all_c = n["C"] == len(by["C"])
    all_cb = all_c and n["B"] == len(by["B"])
    if all_cb and n["A"] == len(by["A"]):
        return "A"
    if all_cb and n["A"] >= len(by["A"]) - 1:
        return "A-"
    if all_cb and n["A"] >= half["A"]:
        return "B+"
    if all_cb:
        return "B"
    if all_c and n["B"] >= half["B"]:
        return "B-"
    if all_c:
        return "C"
    if n["C"] >= half["C"]:
        return "D"
    return "F"


def load(path, ids):
    """Grader object, {id: criterion}, {id: effective met}. Hard-fails on a missing criterion."""
    raw = json.load(open(path, encoding="utf-8"))
    got = {c["id"]: c for c in raw["criteria"]}
    missing = set(ids) - set(got)
    if missing:
        raise SystemExit(f"{path}: missing criteria {sorted(missing)}")
    return raw, got, {i: bool(got[i]["met"]) and bool(got[i]["evidence"]) for i in ids}


def unwrap(raw_path, out_path):
    env = json.load(open(raw_path, encoding="utf-8"))
    obj = env.get("structured_output")
    if obj is None:
        raise SystemExit(f"{raw_path}: no structured_output (is_error={env.get('is_error')})")
    json.dump(obj, open(out_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def merge(run, rubric, dim):
    crit = criteria(rubric)[dim]["crit"]
    ids = [c["id"] for c in crit]
    _, a, ae = load(f"{run}/{dim}-claude.json", ids)
    _, b, be = load(f"{run}/{dim}-codex.json", ids)
    splits = [i for i in ids if ae[i] != be[i]]
    tb = {}
    if splits:
        tpath = f"{run}/{dim}-tiebreak.json"
        if not os.path.exists(tpath):
            json.dump(
                {
                    "dimension": dim,
                    "splits": [
                        {
                            "id": i,
                            "text": next(c["text"] for c in crit if c["id"] == i),
                            "evidence_1": a[i]["evidence"],
                            "evidence_2": b[i]["evidence"],
                        }
                        for i in splits
                    ],
                },
                open(f"{run}/{dim}.split.json", "w", encoding="utf-8"),
                indent=1,
                ensure_ascii=False,
            )
            print(f"{dim} splits {splits}: run run_tiebreak.sh")
            return None
        _, _, te = load(tpath, splits)
        tb = {i: te[i] for i in splits}
    merged = {i: tb.get(i, ae[i]) for i in ids}
    out = {
        "dimension": dim,
        "name": criteria(rubric)[dim]["name"],
        "grade": letter(crit, merged),
        "grader_grades": {"claude": letter(crit, ae), "codex": letter(crit, be)},
        "criteria": [
            {
                "id": c["id"],
                "bar": c["bar"],
                "claude": ae[c["id"]],
                "codex": be[c["id"]],
                "tiebreak": tb.get(c["id"]),
                "met": merged[c["id"]],
            }
            for c in crit
        ],
        "splits": splits,
    }
    json.dump(out, open(f"{run}/{dim}.merged.json", "w", encoding="utf-8"), indent=1)
    print(
        f"{dim} {out['grade']} (claude {out['grader_grades']['claude']}, codex {out['grader_grades']['codex']}, splits {splits})"
    )
    return out


def split_prompt(path):
    d = json.load(open(path, encoding="utf-8"))
    for s in d["splits"]:
        print(f"### {s['id']}: {s['text']}\n\nEvidence list 1:")
        print("\n".join(f"- {e}" for e in s["evidence_1"]))
        print("\nEvidence list 2:")
        print("\n".join(f"- {e}" for e in s["evidence_2"]) + "\n")


PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")


def fill_prompt(template_path, pairs):
    """The template at `template_path` with each {{KEY}} replaced by its value.
    Hard-fails on a missing file, a placeholder with no value, or a value with
    no placeholder, so a renamed variable cannot ship a half-filled prompt.
    Values are inserted in one pass and never rescanned."""
    try:
        text = open(template_path, encoding="utf-8").read()
    except OSError as e:
        raise SystemExit(f"grading: prompt template unreadable: {e}") from e
    if any("=" not in p for p in pairs):
        raise SystemExit(f"grading: prompt values must be KEY=VALUE: {pairs}")
    values = dict(p.split("=", 1) for p in pairs)
    wanted = set(PLACEHOLDER.findall(text))
    if wanted != set(values):
        raise SystemExit(f"grading: {template_path} needs {sorted(wanted)}, got {sorted(values)}")
    return PLACEHOLDER.sub(lambda m: values[m.group(1)], text)


def _yn(v):
    return "—" if v is None else ("met" if v else "unmet")


def _esc(s):
    return s.replace("|", "\\|").replace("\n", " ")


def render(run, rubric, dest, dims):
    R = criteria(rubric)
    os.makedirs(dest, exist_ok=True)
    for dim in dims:
        m = json.load(open(f"{run}/{dim}.merged.json", encoding="utf-8"))
        ids = [c["id"] for c in R[dim]["crit"]]
        names = ["claude", "codex"] + (["tiebreak"] if m["splits"] else [])
        graders = {}
        for n in names:
            raw, got, _ = load(f"{run}/{dim}-{n}.json", m["splits"] if n == "tiebreak" else ids)
            json.dump(
                raw,
                open(f"{dest}/{dim}-{n}.json", "w", encoding="utf-8"),
                indent=1,
                ensure_ascii=False,
            )
            graders[n] = (raw, got)
        L = [
            f"# {dim}: {m['name']}",
            "",
            f"Run `{os.path.basename(dest.rstrip('/'))}` · SHA `{graders['claude'][0]['sha']}` · rubric {graders['claude'][0]['rubric_version']}",
            "",
            f"**Merged grade: {m['grade']}**  (grade computed from criteria: Claude {m['grader_grades']['claude']}, Codex {m['grader_grades']['codex']})",
            "",
            "| ID | Bar | Claude | Codex | Tie-break | Merged |",
            "|---|---|---|---|---|---|",
        ]
        for c in m["criteria"]:
            L.append(
                f"| {c['id']} | {c['bar']} | {_yn(c['claude'])} | {_yn(c['codex'])} | {_yn(c['tiebreak'])} | **{_yn(c['met'])}** |"
            )
        L += [
            "",
            "Raw grader output: " + ", ".join(f"[{n}]({dim}-{n}.json)" for n in graders) + ".",
            "",
        ]
        for c in R[dim]["crit"]:
            i = c["id"]
            met = next(x["met"] for x in m["criteria"] if x["id"] == i)
            L += [f"## {i} ({c['bar']}): {_yn(met)}", "", f"> {c['text']}", ""]
            for n, (_raw, got) in graders.items():
                if i not in got:
                    continue
                g = got[i]
                L += [f"**{n}: {_yn(g['met'] and bool(g['evidence']))}.** {_esc(g['note'])}", ""]
                L += [
                    f"- `{_esc(e)}`" if len(e) < 160 and "`" not in e else f"- {_esc(e)}"
                    for e in g["evidence"]
                ]
                L.append("")
        L += ["## Top gaps (as reported by each grader)", ""]
        for n in ("claude", "codex"):
            L.append(f"**{n}:**")
            L += [f"- {_esc(t)}" for t in graders[n][0].get("top_gaps", [])]
            L.append("")
        open(f"{dest}/{dim}.md", "w", encoding="utf-8").write("\n".join(L))
        print("wrote", f"{dest}/{dim}.md")


ESCAPE = re.compile(
    r"((?:secret|password|passwd|api[_-]?key|token)[\"']?\s*[:=]\s*[\"']?)(?![<$]|\{\{)([A-Za-z0-9_+/=@.-]{8,})",
    re.IGNORECASE,
)


# Letter grades as commit messages state them: a dimension ID and its letter
# ("CI A-"), runs of those ("RE A-, AR B-, ..."), or "graded F". Criterion IDs
# ("RE6"), tickers and prose don't match. make_clone.sh redacts these from the
# grader's clone (rubric section 4: no grader sees earlier grades).
DIMENSIONS = ("RE", "AR", "TE", "CI", "OP", "PL", "SE", "DS", "HO")
_LETTER = r"[ABCDF][+-]?(?![\w+-])"
_DIM_GRADE = rf"\b(?:{'|'.join(DIMENSIONS)})[ \t]+{_LETTER}"
GRADE_TEXT = re.compile(rf"{_DIM_GRADE}(?:\s*,\s*(?:and\s+)?{_DIM_GRADE})*|\bgraded\s+{_LETTER}")
GRADES_REDACTED = "[grades redacted]"


def redact_grades(message):
    return GRADE_TEXT.sub(GRADES_REDACTED, message)


def graded_commits(log):
    """SHAs of the records in `git log --format=%H%x1f%B%x1e` output whose message states a grade."""
    out = []
    for record in log.split("\x1e"):
        record = record.lstrip("\n")
        if not record:
            continue
        sha, sep, message = record.partition("\x1f")
        if not sep or not re.fullmatch(r"[0-9a-f]{40,64}", sha):
            raise SystemExit(f"graded-commits: malformed log record {record[:60]!r}")
        if GRADE_TEXT.search(message):
            out.append(sha)
    return out


def _stdin_text():
    return sys.stdin.buffer.read().decode("utf-8", "surrogateescape")


def escape(paths):
    """Quoted placeholders (KEY=your_key_here) trip the pre-commit secret scan; wrap them as KEY=<...>."""
    for p in paths:
        s = open(p, encoding="utf-8").read()
        t = ESCAPE.sub(r"\1<\2>", s)
        if t != s:
            open(p, "w", encoding="utf-8").write(t)
            print("escaped", p)
        if p.endswith(".json"):
            json.loads(t)


def main(argv):
    cmd, args = argv[1], argv[2:]
    if cmd == "unwrap":
        unwrap(*args)
    elif cmd == "merge":
        merge(*args)
    elif cmd == "split-prompt":
        split_prompt(*args)
    elif cmd == "prompt":
        sys.stdout.buffer.write(fill_prompt(args[0], args[1:]).encode("utf-8"))
    elif cmd == "render":
        render(args[0], args[1], args[2], args[3:])
    elif cmd == "escape":
        escape(args)
    elif cmd == "redact-grades":
        sys.stdout.buffer.write(redact_grades(_stdin_text()).encode("utf-8", "surrogateescape"))
    elif cmd == "graded-commits":
        for sha in graded_commits(_stdin_text()):
            print(sha)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
