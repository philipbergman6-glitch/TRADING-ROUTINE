#!/usr/bin/env python3
"""Build the Fund Brain as an Obsidian vault: docs/brain/vault/.

    python3 scripts/build_brain_vault.py           # regenerate the vault, delete stale notes
    python3 scripts/build_brain_vault.py --check   # regenerate in memory, compare, write nothing

Open it in Obsidian with "Open folder as vault" -> docs/brain/vault.

One note per symbol, trade (closed round trip or open lot), UTC day, week,
run, intent and refusal, plus the rulebook, each ADR and each routine; a hub
note per kind and Home.md as the entry point. Notes link both ways with
[[wikilinks]], so the Graph view shows the chain idea -> research -> order ->
fill -> exit -> lesson; YAML frontmatter carries `type` and `tags` for the
graph's colour groups (.obsidian/graph.json, generated too).

Input is the committed docs/brain/index.json (scripts/build_brain_index.py),
already redacted for publication, plus the source files it points at, for
excerpts: memory/RESEARCH-LOG.md and memory/TRADE-LOG.md (each entry's header
is re-parsed at its recorded line and must match the index),
memory/WEEKLY-REVIEW.md (key lessons and corrections), memory/TRADING-STRATEGY.md,
docs/adr/*.md, routines/*.md and scripts/protection_monitor.py.

Every figure in a quoted excerpt is replaced by check_figures.OMITTED, as
build_brain_index.py does; the round-trip tables keep P&L beside SPY over the
same fills. Every generated file is scanned with scripts/check_figures.py
before anything is written, and every [[link]] must resolve to a generated
note: a finding or a dangling link is a hard failure, not a partial vault.

Deterministic, no LLM, no network, no timestamps of its own.
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from scripts import check_figures  # noqa: E402
from scripts.build_brain_index import parse_entry_header  # noqa: E402
from scripts.build_dashboard_data import WEEK_HDR, ParseError, fail  # noqa: E402

INDEX = REPO / "docs" / "brain" / "index.json"
VAULT = Path("docs") / "brain" / "vault"
RULEBOOK = "memory/TRADING-STRATEGY.md"
WEEKLY_REVIEW = "memory/WEEKLY-REVIEW.md"
ADR_DIR = "docs/adr"
ROUTINES_DIR = "routines"
# Routines that run without a prompt file in routines/: the script that is the routine.
# close_position.py run by hand records its own refusals outside any run record, so
# the index names the routine from the writer prefix (build_brain_index.py).
SCRIPT_ROUTINES = {
    "protection-monitor": "scripts/protection_monitor.py",
    "close_position": "scripts/close_position.py",
}

EXCERPT_CAP = 320
# Research entries that name a symbol under Trade Ideas or Decision within this
# many days up to a trade's entry day are its idea and research.
IDEA_WINDOW_DAYS = 14

# Note types in the order their link sections appear, with hub, folder, colour.
TYPES = {
    "symbol": ("Symbols", "symbols", 0x4E79A7),
    "trade": ("Trades", "trades", 0xE15759),
    "day": ("Days", "days", 0x76B7B2),
    "week": ("Weeks", "weeks", 0x59A14F),
    "run": ("Runs", "runs", 0xBAB0AC),
    "intent": ("Intents", "intents", 0xF28E2B),
    "refusal": ("Refusals", "refusals", 0xB07AA1),
    "routine": ("Routines", "routines", 0xEDC948),
    "adr": ("Decisions", "adr", 0x9C755F),
    "rulebook": (None, None, 0xFF9DA7),
}
HUB_COLOUR = 0x333333


# --------------------------------------------------------------------------
# Notes and links
# --------------------------------------------------------------------------


class Note:
    def __init__(self, path, type_, title, label, props=None):
        self.path = path  # vault-relative, no ".md"
        self.type = type_
        self.title = title
        self.label = label
        self.props = props or {}
        self.body = []
        self.links = set()  # paths linked from the body
        self.related = set()  # paths joined by an edge, either direction

    def ln(self, *lines):
        self.body.extend(lines)


class Vault:
    def __init__(self):
        self.notes = {}

    def add(self, path, type_, title, label=None, props=None):
        if path in self.notes:
            fail(f"two notes at {path!r}")
        if re.search(r"[\[\]#^|\\:*\"<>?]", path):
            fail(f"note path {path!r} has a character Obsidian links cannot carry")
        note = Note(path, type_, title, label or title, props)
        self.notes[path] = note
        return note

    def edge(self, a, b):
        """Join two notes both ways: each lists the other under its type."""
        if a == b:
            return
        self.notes[a].related.add(b)
        self.notes[b].related.add(a)

    def link(self, src, dst, alias=None, table=False, edge=True):
        """Wikilink text from note `src` to note `dst`; records the edge."""
        if dst not in self.notes:
            fail(f"{src}: link to missing note {dst!r}")
        if edge:
            self.edge(src, dst)
        self.notes[src].links.add(dst)
        alias = alias or self.notes[dst].label
        sep = "\\|" if table else "|"
        return f"[[{dst}]]" if alias == dst else f"[[{dst}{sep}{alias}]]"


def frontmatter(note):
    out = ["---", f"type: {note.type}", "tags:", f"  - {note.type}"]
    for k, v in sorted(note.props.items()):
        out.append(f"{k}: {json.dumps(v, ensure_ascii=False)}")
    out.append("---")
    return out


def render(vault, note):
    out = frontmatter(note) + ["", f"# {note.title}", ""] + note.body
    rest = sorted(note.related - note.links)
    if note.type not in ("hub", "home") and rest:
        out += ["", "## Linked notes"]
        by_type = defaultdict(list)
        for p in rest:
            by_type[vault.notes[p].type].append(p)
        for t in [*TYPES, "hub", "home"]:
            if not by_type.get(t):
                continue
            out += ["", f"### {TYPES[t][0] or 'Rulebook' if t in TYPES else 'Hubs'}", ""]
            out += [f"- [[{p}|{vault.notes[p].label}]]" for p in by_type[t]]
    text = "\n".join(out).strip("\n")
    return re.sub(r"\n{3,}", "\n\n", text) + "\n"


# --------------------------------------------------------------------------
# Source excerpts
# --------------------------------------------------------------------------


class Sources:
    def __init__(self, root):
        self.root = root
        self._cache = {}

    def lines(self, rel):
        if rel not in self._cache:
            p = self.root / rel
            if not p.is_file():
                fail(f"source {rel} not found")
            self._cache[rel] = p.read_text(encoding="utf-8").split("\n")
        return self._cache[rel]


def excerpt(text, cap=EXCERPT_CAP):
    """One line of quoted source: whitespace squashed, capped at a word, every
    figure replaced by check_figures.OMITTED, no accidental wikilink."""
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^(?:[-*>]|\d+\.)\s+", "", text)
    if len(text) > cap:
        text = text[:cap].rsplit(" ", 1)[0] + " …"
    text = text.replace("[[", "[ [").replace("]]", "] ]")
    return check_figures.redact(text)


def first_paragraph(lines, start):
    """The first prose paragraph after line index `start` (0-based), stopping
    at a heading: tables, headings and blank lines before it are skipped."""
    para = []
    for line in lines[start:]:
        if line.startswith("#"):
            break
        if not line.strip() or line.lstrip().startswith("|"):
            if para:
                break
            continue
        para.append(line)
    return " ".join(para)


def list_items(lines):
    """Top-level list items of a block, each squashed onto one line."""
    items = []
    for line in lines:
        if re.match(r"^(?:[-*]|\d+\.)\s", line):
            items.append(line)
        elif items and line.startswith((" ", "\t")) and line.strip():
            items[-1] += " " + line.strip()
    return items


def entry_excerpt(src, e):
    """Re-parse the entry's header at its recorded line (it must match the
    index: a mismatch is a hard failure), then quote its decision (research)
    or its first paragraph."""
    lines = src.lines(e["file"])
    if not 1 <= e["line"] <= len(lines):
        fail(f"{e['id']}: line {e['line']} is outside {e['file']}")
    hdr = parse_entry_header(lines[e["line"] - 1], e["log"].split("-")[0])
    # The index publishes titles redacted, like every excerpt.
    if hdr is None or (hdr[0], hdr[1], check_figures.redact(hdr[2])) != (
        e["date"],
        e["kind"],
        e["title"],
    ):
        fail(
            f"{e['id']}: {e['file']} line {e['line']} is not its header "
            f"({lines[e['line'] - 1].strip()!r}); regenerate docs/brain/index.json"
        )
    text = e.get("decision_text") or first_paragraph(lines, e["line"])
    return excerpt(text) if text else ""


def week_block(src, w):
    lines = src.lines(WEEKLY_REVIEW)
    if not 1 <= w["line"] <= len(lines):
        fail(f"week ending {w['ending']}: line {w['line']} is outside {WEEKLY_REVIEW}")
    m = WEEK_HDR.match(lines[w["line"] - 1])
    if not m or "-".join(m.groups()) != w["ending"]:
        fail(
            f"week ending {w['ending']}: {WEEKLY_REVIEW} line {w['line']} is "
            f"{lines[w['line'] - 1]!r}; regenerate docs/brain/index.json"
        )
    block = []
    for line in lines[w["line"] :]:
        if line.startswith("## "):
            break
        block.append(line)
    return block


def sections(block):
    """{heading: lines} for the ### sections of a block."""
    out, cur = {}, None
    for line in block:
        m = re.match(r"^###\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return out


def corrections(block):
    """Dated corrections appended under a week (the review is append-only)."""
    paras, cur = [], []
    for line in [*block, ""]:
        if line.strip():
            cur.append(line.lstrip("> ").strip())
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    return [p for p in paras if p.startswith("**Correction")]


ADR_REF = re.compile(r"\bADR[ -]?(\d{4})\b")


def adr_refs(text):
    return sorted(set(ADR_REF.findall(text)))


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Trade:
    path: str
    symbol: str
    lot: dict
    closed: bool

    @property
    def entered(self):
        return self.lot["entered"][:10]

    @property
    def exited(self):
        return self.lot["exited"][:10] if self.closed else None

    def window(self, asof):
        """(first, last) UTC day the position was held; an open lot runs to `asof`."""
        return date.fromisoformat(self.entered), date.fromisoformat(self.exited or asof)

    def held_on(self, day, asof):
        first, last = self.window(asof)
        return first <= date.fromisoformat(day) <= last


def day_of(ts):
    return ts[:10]


def result_row(t, lead=""):
    """A round trip's table row: window, qty, prices, P&L beside SPY over the
    same fills, or pending when it exited past the broker records."""
    lot = t.lot
    if lot.get("spy_same_fills") is None:
        win = f"{t.entered} → {t.exited}"
        figs = "pending | pending | pending"
    else:
        win = lot["fill_window"].replace(" UTC", "")
        pct = lot["pnl_pct"] if lot["pnl_pct"].startswith("-") else "+" + lot["pnl_pct"]
        figs = f"{lot['pnl']} | {pct}% | {lot['spy_same_fills']}%"
    return f"| {lead}{win} | {lot['qty']} | {lot['avg_in']} | {lot['avg_out']} | {figs} |"


RESULT_CAPTION = (
    "From `memory/BLOTTER.json` (broker fills, FIFO): the window runs from the first entry "
    "fill to the last exit fill, beside SPY over the same fills, SPY's 1-minute VWAP at those "
    "fills, dividend-adjusted, from {records} (`scripts/performance.py --trips`). A trip "
    "exited after the records shows its P&L as pending until the next fetch."
)
RESULT_HEADER = "Window (fills, UTC) | Qty | Avg in | Avg out | P&L | P&L % | SPY, same fills |"


class Brain:
    """The index, its sources and the vault being built from them."""

    def __init__(self, index, root):
        self.ix = index
        self.root = root
        self.src = Sources(root)
        self.v = Vault()
        self.asof = index["generated_from"]["trade_log_asof"]
        self.entries = index["entries"]
        self.dates = index["dates"]
        self.weeks = index["weeks"]
        self.runs = index["runs"]
        self.intents = index["intents"]
        self.run_day = {rid: day_of(run["started_at"]) for rid, run in self.runs.items()}
        self.trades = []
        self.refusals = []  # (path, record), in index order
        self.routine_src = {}
        self.adr_path = {}

    # ---- helpers

    def link(self, src, dst, alias=None, **kw):
        return self.v.link(src, dst, alias, **kw)

    def up(self, path, type_):
        hub = TYPES[type_][0]
        if hub:
            self.v.notes[path].ln(
                f"Up: {self.link(path, hub)} · {self.link(path, 'Home', edge=False)}", ""
            )
        else:
            self.v.notes[path].ln(f"Up: {self.link(path, 'Home')}", "")

    def day(self, d, why):
        if d not in self.dates:
            fail(f"{why}: day {d} is not in the index's dates")
        return f"days/{d}"

    def adr_links(self, path, text):
        out = []
        for num in adr_refs(text):
            if num not in self.adr_path:
                fail(f"{path}: names ADR {num}, which is not in {ADR_DIR}/")
            out.append(self.link(path, self.adr_path[num]))
        return out

    def refusal_date(self, r):
        """The day of the run that refused (a monitor run may finish after midnight)."""
        d = self.run_day.get(r["run"], day_of(r["at"]))
        self.day(d, f"refusal at {r['at']}")
        return d

    # ---- every note exists before any link, so each link can be checked

    def create_notes(self):
        v, ix = self.v, self.ix
        v.add("Home", "home", "Fund Brain", "Home")
        for hub, _folder, _colour in TYPES.values():
            if hub:
                v.add(hub, "hub", hub)
        for s, rec in ix["symbols"].items():
            v.add(f"symbols/{s}", "symbol", s, s, {"sector": rec["sector"]})
            for key, closed in (("round_trips", True), ("open_lots", False)):
                for lot in rec[key]:
                    end = lot["exited"][:10] if closed else "open"
                    base = f"trades/{s}-{lot['entered'][:10]}-" + (f"to-{end}" if closed else end)
                    path, k = base, 1
                    while path in v.notes:  # two lots of one symbol on the same days
                        k += 1
                        path = f"{base}-{k}"
                    label = f"{s} {lot['entered'][:10]} → {end}"
                    props = {"symbol": s, "status": "closed" if closed else "open"}
                    v.add(path, "trade", f"Trade {label}", label, props)
                    self.trades.append(Trade(path, s, lot, closed))
        for d in self.dates:
            v.add(f"days/{d}", "day", d, d)
        for end in self.weeks:
            v.add(f"weeks/week-ending-{end}", "week", f"Week ending {end}", f"week ending {end}")
        for rid, run in self.runs.items():
            props = {"routine": run["routine"], "outcome": run["outcome"]}
            v.add(f"runs/{rid}", "run", rid, rid, props)
        for iid, it in self.intents.items():
            props = {"action": it["action"], "state": it["last_state"]}
            if it["symbol"]:
                props["symbol"] = it["symbol"]
            v.add(f"intents/{iid}", "intent", f"Intent {iid}", iid, props)
        seen = defaultdict(int)
        for r in ix["refusals"]:
            base = re.sub(r"[^0-9T]", "", r["at"][:19]) + f"-{r['symbol'] or 'book'}"
            seen[base] += 1
            name = base if seen[base] == 1 else f"{base}-{seen[base]}"
            label = f"refusal {r['at'][:16].replace('T', ' ')} {r['symbol'] or ''}".strip()
            props = {"routine": r["routine"], "source": r["source"]}
            if r["symbol"]:
                props["symbol"] = r["symbol"]
            v.add(f"refusals/{name}", "refusal", "R" + label[1:], label, props)
            self.refusals.append((f"refusals/{name}", r))
        self.routine_src = {
            p.stem: f"{ROUTINES_DIR}/{p.name}"
            for p in sorted((self.root / ROUTINES_DIR).glob("*.md"))
            if p.stem != "README"
        }
        named = {run["routine"] for run in self.runs.values()} | {
            r["routine"] for r in ix["refusals"]
        }
        for r in sorted(named - set(self.routine_src)):
            if r not in SCRIPT_ROUTINES:
                fail(
                    f"records name routine {r!r}, which has no routines/{r}.md and no script mapping"
                )
            self.routine_src[r] = SCRIPT_ROUTINES[r]
        for r in sorted(self.routine_src):
            v.add(f"routines/{r}", "routine", f"Routine {r}", r)
        for p in sorted((self.root / ADR_DIR).glob("[0-9][0-9][0-9][0-9]-*.md")):
            num = p.name[:4]
            title = self.src.lines(f"{ADR_DIR}/{p.name}")[0].lstrip("# ").strip()
            self.adr_path[num] = f"adr/{p.stem}"
            v.add(self.adr_path[num], "adr", f"ADR {title}", f"ADR {num}")
        v.add("Rulebook", "rulebook", "Rulebook", "Rulebook")

    # ---- the chain notes

    def symbol_notes(self):
        for s, rec in self.ix["symbols"].items():
            p = f"symbols/{s}"
            n = self.v.notes[p]
            self.up(p, "symbol")
            n.ln(f"Sector: {rec['sector']}.", "", "## Trades", "")
            mine = [t for t in self.trades if t.symbol == s]
            for t in mine:
                n.ln(f"- {self.link(p, t.path)}" + ("" if t.closed else " (open)"))
            n.ln(*([] if mine else ["No fills: researched or named, never traded."]), "")
            ld = rec["last_decision"]
            if ld:
                e = self.entries[ld["entry"]]
                n.ln(
                    "## Last decision naming it",
                    "",
                    f"{self.link(p, self.day(ld['date'], p))}, `{e['file']}` line {e['line']}:",
                    "",
                    f"> {excerpt(ld['text'])}",
                    "",
                )
            n.ln(
                "## Counts",
                "",
                f"Research entries naming it: {len(rec['research'])} (as a trade idea: "
                f"{len(rec['ideas'])}, in a decision: {len(rec['decisions'])}). Trade-log "
                f"entries: {len(rec['trade_log'])}. Runs: {len(rec['runs'])}. Intents: "
                f"{len(rec['intents'])}. Weekly reviews: {len(rec['weeks'])}.",
            )
            for eid in rec["research"] + rec["trade_log"]:
                self.v.edge(p, self.day(self.entries[eid]["date"], p))
            for rid in rec["runs"]:
                self.v.edge(p, f"runs/{rid}")
            for iid in rec["intents"]:
                self.v.edge(p, f"intents/{iid}")
            for end in rec["weeks"]:
                self.v.edge(p, f"weeks/week-ending-{end}")

    def trade_notes(self):
        for t in self.trades:
            p, s, lot = t.path, t.symbol, t.lot
            n = self.v.notes[p]
            self.up(p, "trade")
            n.ln(
                f"Symbol: {self.link(p, 'symbols/' + s)}. Quantity {lot['qty']}, "
                f"average in {lot['avg_in']}.",
                "",
                "## Chain",
                "",
            )
            since = (date.fromisoformat(t.entered) - timedelta(days=IDEA_WINDOW_DAYS)).isoformat()
            ideas = sorted(
                {
                    e["date"]
                    for e in self.entries.values()
                    if e["log"] == "research"
                    and since <= e["date"] <= t.entered
                    and (s in e.get("ideas", []) or s in e.get("decision", []))
                }
            )
            intents = [
                iid
                for iid, it in self.intents.items()
                if it["symbol"] == s and t.held_on(day_of(it["first_at"]), self.asof)
            ]
            runs = [
                rid
                for rid, run in self.runs.items()
                if s in run["symbols"] and t.held_on(self.run_day[rid], self.asof)
            ]
            refusals = [
                rp
                for rp, r in self.refusals
                if r["symbol"] == s and t.held_on(self.refusal_date(r), self.asof)
            ]

            def links(paths, none, p=p):
                return ", ".join(self.link(p, x) for x in paths) or none

            def orders(ids):
                return ", ".join(f"`{o}`" for o in ids)

            n.ln(
                f"1. **Idea and research** (research entries naming {s} under Trade Ideas or "
                f"Decision in the {IDEA_WINDOW_DAYS} days to entry): "
                + links([f"days/{d}" for d in ideas], "none in the research log"),
                "2. **Orders** (intents in the window): "
                + links(
                    [f"intents/{i}" for i in intents],
                    "none recorded (state/events.jsonl starts 2026-10-12)",
                ),
                f"3. **Entry fill**: {self.link(p, self.day(t.entered, p))}, order ids "
                + orders(lot["entry_order_ids"]),
                "4. **Runs and refusals while held**: "
                + links([f"runs/{r}" for r in runs], "no run named it")
                + "; refusals: "
                + links(refusals, "none"),
            )
            if not t.closed:
                n.ln(
                    "5. **Exit**: still open at the latest EOD snapshot, "
                    + self.link(p, self.day(self.asof, p))
                )
                continue
            week = self.dates[t.exited]["week"]
            n.ln(
                f"5. **Exit fill**: {self.link(p, self.day(t.exited, p))}, order ids "
                + orders(lot["exit_order_ids"]),
                "6. **Lesson**: "
                + (
                    self.link(p, f"weeks/week-ending-{week}")
                    if week
                    else "no weekly review covers the exit yet"
                ),
                "",
                "## Result",
                "",
                RESULT_CAPTION.format(records="data/broker/"),
                "",
                f"| {RESULT_HEADER}",
                "|---|---|---|---|---|---|---|",
                result_row(t),
            )

    def day_notes(self):
        days = list(self.dates)
        for i, d in enumerate(days):
            p = f"days/{d}"
            n = self.v.notes[p]
            rec = self.dates[d]
            self.up(p, "day")
            nav = []
            if i:
                nav.append("← " + self.link(p, f"days/{days[i - 1]}"))
            if rec["week"]:
                nav.append(self.link(p, f"weeks/week-ending-{rec['week']}"))
            if i + 1 < len(days):
                nav.append(self.link(p, f"days/{days[i + 1]}") + " →")
            n.ln(" · ".join(nav), "")
            for key, head in (("research", "Research log"), ("trade_log", "Trade log")):
                if rec[key]:
                    n.ln(f"## {head}", "", *[self.entry_line(p, eid) for eid in rec[key]], "")
            if rec["fills"]:
                n.ln("## Fills", "")
                for f in rec["fills"]:
                    match = [
                        t
                        for t in self.trades
                        if t.symbol == f["symbol"]
                        and t.lot["qty"] == f["qty"]
                        and (t.entered if f["side"] == "entry" else t.exited) == d
                    ]
                    if not match:
                        fail(f"{p}: fill {f} matches no trade")
                    n.ln(
                        f"- {f['side']} {f['symbol']} {f['qty']} @ {f['avg']}: "
                        + ", ".join(self.link(p, t.path) for t in match)
                    )
            for rid in rec["runs"]:
                self.v.edge(p, f"runs/{rid}")
            for iid in rec["intents"]:
                self.v.edge(p, f"intents/{iid}")

    def entry_line(self, p, eid):
        e = self.entries[eid]
        names = ", ".join(self.link(p, f"symbols/{x}") for x in e["symbols"])
        quote = entry_excerpt(self.src, e)
        what = "Decision" if e.get("decision_text") else "Opens"
        return (
            f"- **{excerpt(e['title'], 120)}** (`{e['file']}` line {e['line']})"
            + (f". Names: {names}" if names else "")
            + (f". {what}: {quote}" if quote else "")
        )

    def week_notes(self):
        weeks = list(self.weeks)
        for i, end in enumerate(weeks):
            p = f"weeks/week-ending-{end}"
            n = self.v.notes[p]
            w = self.weeks[end]
            self.up(p, "week")
            nav = []
            if i:
                nav.append("← " + self.link(p, f"weeks/week-ending-{weeks[i - 1]}"))
            if i + 1 < len(weeks):
                nav.append(self.link(p, f"weeks/week-ending-{weeks[i + 1]}") + " →")
            n.ln(" · ".join(nav), "")
            n.ln(f"Overall grade **{w['grade']}**, `{WEEKLY_REVIEW}` line {w['line']}.", "")
            closed = [t for t in self.trades if t.closed and self.dates[t.exited]["week"] == end]
            n.ln(
                "## Closed trades",
                "",
                ", ".join(self.link(p, t.path) for t in closed) or "None exited this week.",
                "",
            )
            # From fills, not from the symbols the review names under "Open
            # Positions at Week End": its prose after the table names exits too.
            held = [t for t in self.trades if t.entered <= end and (t.exited or "9999") > end]
            if held:
                n.ln(
                    "## Held at week end (from fills)",
                    "",
                    ", ".join(self.link(p, t.path) for t in held),
                    "",
                )
            block = week_block(self.src, w)
            lessons = list_items(sections(block).get("Key Lessons", []))
            n.ln("## Key lessons (quoted)", "")
            n.ln(*([f"- {excerpt(x, 600)}" for x in lessons] or ["None recorded."]))
            fixes = corrections(block)
            if fixes:
                n.ln("", "## Corrections (quoted)", "", *[f"- {excerpt(x, 600)}" for x in fixes])
            for d, rec in self.dates.items():
                if rec["week"] == end:
                    self.v.edge(p, f"days/{d}")

    def run_notes(self):
        for rid, run in self.runs.items():
            p = f"runs/{rid}"
            n = self.v.notes[p]
            self.up(p, "run")
            n.ln(
                f"Routine {self.link(p, 'routines/' + run['routine'])}, started "
                f"{run['started_at']}, ended {run['ended_at'] or 'never (no finish record)'}, "
                f"outcome **{run['outcome']}**, trigger {run['trigger']}. Day: "
                f"{self.link(p, self.day(self.run_day[rid], p))}.",
                "",
                f"Code `{run['code_sha'][:12]}`{' (dirty)' if run['code_dirty'] else ''}; "
                f"{self.link(p, 'Rulebook', 'rulebook', edge=False)} {run['rulebook_version']}"
                f"{' (pinned)' if run['rulebook_pinned'] else ' (NOT pinned)'}; model "
                f"`{run['model_id']}` ({run['model_source']}). Source: `state/events.jsonl`.",
                "",
            )
            for field in ("actions", "refusals", "incidents"):
                if run[field]:
                    n.ln(
                        f"## {field.capitalize()} (quoted)",
                        "",
                        *[f"- {excerpt(x, 600)}" for x in run[field]],
                        "",
                    )
            if run["intents"]:
                n.ln("## Intents", "")
                for iid in run["intents"]:
                    n.ln(
                        f"- {self.link(p, 'intents/' + iid)}"
                        if iid in self.intents
                        else f"- `{iid}` (no intent line before the index cutoff)"
                    )
            for s in run["symbols"]:
                self.v.edge(p, f"symbols/{s}")

    def intent_notes(self):
        for iid, it in self.intents.items():
            p = f"intents/{iid}"
            n = self.v.notes[p]
            self.up(p, "intent")
            first = day_of(it["first_at"])
            sym = self.link(p, "symbols/" + it["symbol"]) if it["symbol"] else "no symbol"
            n.ln(
                f"Action {it['action']} on {sym}; last state **{it['last_state']}**; first "
                f"recorded {it['first_at']} ({self.link(p, self.day(first, p))}). "
                "Source: `state/events.jsonl`.",
                "",
                "## History",
                "",
            )
            for h in it["history"]:
                w = h["writer"]
                who = self.link(p, "runs/" + w) if w in self.runs else f"`{w}`"
                why = excerpt("; ".join(h.get("reasons") or []))
                n.ln(f"- {h['at']} **{h['state']}** by {who}" + (f": {why}" if why else ""))
            for t in self.trades:
                if t.symbol == it["symbol"] and t.held_on(first, self.asof):
                    self.v.edge(p, t.path)

    def refusal_notes(self):
        for p, r in self.refusals:
            n = self.v.notes[p]
            self.up(p, "refusal")
            run = self.link(p, "runs/" + r["run"]) if r["run"] in self.runs else f"`{r['run']}`"
            sym = self.link(p, "symbols/" + r["symbol"]) if r["symbol"] else "none in the index"
            day = self.refusal_date(r)
            of = ""
            if r["source"] == "intent":
                of = " of " + self.link(p, "intents/" + self.refused_intent(r))
            n.ln(
                f"At {r['at']}, routine {self.link(p, 'routines/' + r['routine'], edge=False)}, "
                f"run {run}, symbol {sym}, from the {r['source']} record{of}. "
                f"Day: {self.link(p, f'days/{day}')}.",
                "",
                "## Reason (quoted)",
                "",
                f"> {excerpt(r['text'], 600)}",
            )
            for t in self.trades:
                if t.symbol == r["symbol"] and t.held_on(day, self.asof):
                    self.v.edge(p, t.path)

    def refused_intent(self, r):
        match = [
            iid
            for iid, it in self.intents.items()
            if it["symbol"] == r["symbol"]
            and any(h["at"] == r["at"] and h["state"] == "refused" for h in it["history"])
        ]
        if len(match) != 1:
            fail(f"refusal at {r['at']} matches {len(match)} intents, not one")
        return match[0]

    # ---- reference notes

    def routine_notes(self):
        for r, rel in sorted(self.routine_src.items()):
            p = f"routines/{r}"
            n = self.v.notes[p]
            self.up(p, "routine")
            lines = self.src.lines(rel)
            text = "\n".join(lines)
            n.ln(f"Source: `{rel}`.", "")
            if rel.endswith(".py"):
                doc = re.search(r'"""(.*?)"""', text, re.DOTALL)
                if not doc:
                    fail(f"{rel} has no docstring to quote")
                lead = doc.group(1).split("\n\n")[0]
                n.ln("## What it does (quoted)", "", f"> {excerpt(lead, 600)}", "")
            else:
                steps = [ln for ln in lines if re.match(r"^STEP \S+ — ", ln)]
                if not steps:
                    fail(f"{rel} has no 'STEP n — ' lines")
                n.ln("## Steps (quoted, first clause)", "")
                for line in steps:
                    step, rest = line.split(" — ", 1)
                    n.ln(f"- {step} — {excerpt(re.split(r'[:.(]', rest, maxsplit=1)[0], 160)}")
                n.ln("")
            refs = self.adr_links(p, text)
            if refs:
                n.ln("Decisions it cites: " + ", ".join(refs) + ".")
            for rid, run in self.runs.items():
                if run["routine"] == r:
                    self.v.edge(p, f"runs/{rid}")

    def adr_notes(self):
        for num, p in sorted(self.adr_path.items()):
            n = self.v.notes[p]
            self.up(p, "adr")
            rel = f"{ADR_DIR}/{p.split('/', 1)[1]}.md"
            lines = self.src.lines(rel)
            n.ln(f"Source: `{rel}`.", "", f"> {excerpt(first_paragraph(lines, 1), 600)}", "")
            dec = next((i for i, ln in enumerate(lines) if re.match(r"^## Decision\b", ln)), None)
            if dec is not None:
                n.ln(
                    "## Decision (quoted, first paragraph)",
                    "",
                    f"> {excerpt(first_paragraph(lines, dec + 1), 600)}",
                    "",
                )
            own = re.sub(rf"\bADR[ -]?{num}\b", "", "\n".join(lines))  # not itself
            refs = self.adr_links(p, own)
            if refs:
                n.ln("Cites: " + ", ".join(refs) + ".")

    def rulebook_note(self):
        p = "Rulebook"
        n = self.v.notes[p]
        self.up(p, "rulebook")
        lines = self.src.lines(RULEBOOK)
        versions = defaultdict(int)
        for run in self.runs.values():
            versions[run["rulebook_version"]] += 1
        n.ln(
            f"Quoted from `{RULEBOOK}` (sha256-pinned; versions in `risk_engine/versions.py`). "
            "Rulebook versions the indexed runs recorded: "
            + ", ".join(f"{k} in {c} runs" for k, c in sorted(versions.items()))
            + f" (see {self.link(p, 'Runs')}).",
            "",
        )
        blocks, order = defaultdict(list), []
        for line in lines:
            m = re.match(r"^##\s+(.+?)\s*$", line)
            if m:
                order.append(m.group(1))
            elif order:
                blocks[order[-1]].append(line)
        for head in order:
            n.ln(f"## {head}", "")
            items = list_items(blocks[head])
            for x in items:
                num = re.match(r"^(\d+)\.\s", x)
                n.ln(f"{num.group(1)}. {excerpt(x, 900)}" if num else f"- {excerpt(x, 900)}")
            para = "" if items else first_paragraph(blocks[head], 0)
            n.ln(*([excerpt(para, 900)] if para else []), "")
        refs = self.adr_links(p, "\n".join(lines))
        if refs:
            n.ln("Decisions it cites: " + ", ".join(refs) + ".")

    # ---- hubs and home

    def hub(self, name):
        n = self.v.notes[name]
        n.ln(f"Up: {self.link(name, 'Home')}", "")
        return n

    def by_month(self, name, items):
        n = self.hub(name)
        month = None
        for key, line in items:
            if key[:7] != month:
                month = key[:7]
                n.ln("", f"## {month}", "")
            n.ln(line)

    def hub_notes(self):
        ix = self.ix
        n = self.hub("Symbols")
        n.ln("| Symbol | Sector | Trades | Last decision |", "|---|---|---|---|")
        for s, rec in ix["symbols"].items():
            k = sum(1 for t in self.trades if t.symbol == s)
            ld = rec["last_decision"]
            last = self.link("Symbols", f"days/{ld['date']}", table=True) if ld else "—"
            n.ln(
                f"| {self.link('Symbols', 'symbols/' + s, table=True)} | {rec['sector']} | "
                f"{k} | {last} |"
            )

        n = self.hub("Trades")
        n.ln(
            RESULT_CAPTION.format(records=ix["generated_from"]["broker_records"]),
            "",
            f"| Trade | {RESULT_HEADER}",
            "|---|---|---|---|---|---|---|---|",
        )
        closed = sorted(
            (t for t in self.trades if t.closed),
            key=lambda t: (t.lot["exited"], t.lot["entered"]),
            reverse=True,
        )
        for t in closed:
            n.ln(result_row(t, lead=self.link("Trades", t.path, table=True) + " | "))
        n.ln("", "## Open lots", "")
        for t in self.trades:
            if not t.closed:
                n.ln(f"- {self.link('Trades', t.path)}: {t.lot['qty']} @ {t.lot['avg_in']}")

        self.by_month("Days", [(d, f"- {self.link('Days', 'days/' + d)}") for d in self.dates])
        n = self.hub("Weeks")
        n.ln("| Week | Grade |", "|---|---|")
        for end, w in self.weeks.items():
            n.ln(f"| {self.link('Weeks', f'weeks/week-ending-{end}', table=True)} | {w['grade']} |")
        self.by_month(
            "Runs",
            [
                (run["started_at"], f"- {self.link('Runs', 'runs/' + rid)}: {run['outcome']}")
                for rid, run in sorted(
                    self.runs.items(), key=lambda kv: (kv[1]["started_at"], kv[0])
                )
            ],
        )
        self.by_month(
            "Intents",
            [
                (
                    it["first_at"],
                    f"- {self.link('Intents', 'intents/' + iid)}: {it['action']} "
                    f"{it['symbol'] or ''} → {it['last_state']}",
                )
                for iid, it in sorted(
                    self.intents.items(), key=lambda kv: (kv[1]["first_at"], kv[0])
                )
            ],
        )
        self.by_month(
            "Refusals",
            [
                (r["at"], f"- {self.link('Refusals', p)}: {r['routine']}, {r['source']}")
                for p, r in self.refusals
            ],
        )
        n = self.hub("Routines")
        for r in sorted(self.routine_src):
            n.ln(f"- {self.link('Routines', 'routines/' + r)}")
        n.ln(
            "",
            "How the routines are scheduled: `routines/README.md`. The rules they enforce: "
            + self.link("Routines", "Rulebook")
            + ".",
        )
        n = self.hub("Decisions")
        n.ln(f"Architecture decision records, `{ADR_DIR}/`.", "")
        for _num, q in sorted(self.adr_path.items()):
            n.ln(f"- {self.link('Decisions', q, self.v.notes[q].title)}")

    def home_note(self):
        n = self.v.notes["Home"]
        g = self.ix["generated_from"]
        n.ln(
            "The fund's committed record as linked notes: every idea, the order it became, the "
            "fill, the exit and the lesson. Generated by `scripts/build_brain_vault.py` from "
            "`docs/brain/index.json`; do not edit, regenerate. Excerpts quote the logs with "
            f"each figure replaced by `{check_figures.OMITTED}`; read it at the cited source "
            "line.",
            "",
            "## Book state",
            "",
            f"Latest EOD snapshot: {self.link('Home', self.day(self.asof, 'Home'), edge=False)}. "
            f"Run and intent records: {g['run_cutoff']}.",
            "",
            "| Open lot | Entered | Qty | Avg in |",
            "|---|---|---|---|",
        )
        for t in self.trades:
            if not t.closed:
                lot = self.link("Home", t.path, table=True, edge=False)
                n.ln(f"| {lot} | {t.entered} | {t.lot['qty']} | {t.lot['avg_in']} |")
        latest = list(self.weeks)[-1]
        n.ln(
            "",
            "Latest weekly review: "
            + self.link("Home", f"weeks/week-ending-{latest}", edge=False)
            + f", grade {self.weeks[latest]['grade']}.",
            "",
            "## Hubs",
            "",
            "| Hub | Notes |",
            "|---|---|",
        )
        for t, (hub, _folder, _colour) in TYPES.items():
            if hub:
                count = sum(1 for x in self.v.notes.values() if x.type == t)
                n.ln(f"| {self.link('Home', hub, table=True)} | {count} |")
        n.ln(
            "",
            f"The rules every order must pass: {self.link('Home', 'Rulebook')}.",
            "",
            "## Follow one trade",
            "",
            "Open a trade note: its chain links the research days that named the symbol, the "
            "intents (orders), the entry day, the runs and refusals while it was held, the "
            "exit day and the weekly review that covers the exit. Graph view colours notes by "
            "type.",
        )


def build(index, root=REPO):
    """-> {vault-relative path: text} for every generated file, sorted."""
    b = Brain(index, root)
    b.create_notes()
    b.symbol_notes()
    b.trade_notes()
    b.day_notes()
    b.week_notes()
    b.run_notes()
    b.intent_notes()
    b.refusal_notes()
    b.routine_notes()
    b.adr_notes()
    b.rulebook_note()
    b.hub_notes()
    b.home_note()
    files = {f"{p}.md": render(b.v, note) for p, note in sorted(b.v.notes.items())}
    files[".obsidian/graph.json"] = graph_config()
    files[".gitignore"] = GITIGNORE
    return dict(sorted(files.items()))


GITIGNORE = """\
# Obsidian writes workspace and personal settings here; only the generated
# graph colour config is committed (scripts/build_brain_vault.py).
.obsidian/*
!.obsidian/graph.json
.trash/
"""


def graph_config():
    groups = [
        {"query": f"tag:#{t}", "color": {"a": 1, "rgb": c}} for t, (_h, _f, c) in TYPES.items()
    ]
    groups.append({"query": "tag:#hub OR tag:#home", "color": {"a": 1, "rgb": HUB_COLOUR}})
    return (
        json.dumps({"colorGroups": groups, "showTags": False, "showOrphans": True}, indent=2) + "\n"
    )


# --------------------------------------------------------------------------
# Verify, write, check
# --------------------------------------------------------------------------

WIKILINK = re.compile(r"\[\[([^\]]+)\]\]")


def link_targets(text):
    return [re.split(r"\\?\||#", m)[0] for m in WIKILINK.findall(text)]


def verify(files):
    """Hard-fail on a dangling link or a figure the repo scanner would flag."""
    notes = {p[:-3] for p in files if p.endswith(".md")}
    for p, text in files.items():
        if p.endswith(".md"):
            bad = sorted(set(link_targets(text)) - notes)
            if bad:
                fail(f"{p}: dangling links {bad[:5]}")
        rel = (VAULT / p).as_posix()
        found = check_figures.findings(check_figures.scan_text(rel, text))
        if found:
            f = found[0]
            fail(f"{rel} line {f.line}: figure {f.text!r} lacks {', '.join(f.missing)}")


def on_disk(out):
    """Generated paths present under `out`: every note, and the two config files."""
    if not out.exists():
        return set()
    have = {p.relative_to(out).as_posix() for p in out.rglob("*.md") if ".obsidian" not in p.parts}
    for extra in (".obsidian/graph.json", ".gitignore"):
        if (out / extra).exists():
            have.add(extra)
    return have


def check(files, out):
    """-> list of differences between `files` and the vault at `out`."""
    have = on_disk(out)
    problems = [f"stale: {p}" for p in sorted(have - set(files))]
    problems += [f"missing: {p}" for p in sorted(set(files) - have)]
    problems += [
        f"differs: {p}"
        for p in sorted(have & set(files))
        if (out / p).read_text(encoding="utf-8") != files[p]
    ]
    return problems


def write(files, out):
    for p in sorted(on_disk(out) - set(files)):
        (out / p).unlink()
    for p, text in files.items():
        f = out / p
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists() or f.read_text(encoding="utf-8") != text:
            f.write_text(text, encoding="utf-8")
    for d in sorted((x for x in out.rglob("*") if x.is_dir()), reverse=True):
        if d.name != ".obsidian" and not any(d.iterdir()):
            d.rmdir()


def counts(files):
    by = defaultdict(int)
    for p, text in files.items():
        m = re.search(r"^type: (\S+)$", text, re.MULTILINE) if p.endswith(".md") else None
        if m:
            by[m.group(1)] += 1
    return dict(sorted(by.items()))


def main(argv=None, root=REPO):
    argv = sys.argv[1:] if argv is None else argv
    unknown = [a for a in argv if a != "--check"]
    if unknown:
        print(f"usage: build_brain_vault.py [--check]; unknown {unknown}", file=sys.stderr)
        return 2
    index_path = root / "docs" / "brain" / "index.json"
    if not index_path.is_file():
        fail(f"{index_path} not found: run scripts/build_brain_index.py first")
    files = build(json.loads(index_path.read_text(encoding="utf-8")), root)
    verify(files)
    out = root / VAULT
    summary = " · ".join(f"{k} {c}" for k, c in counts(files).items())
    if "--check" in argv:
        problems = check(files, out)
        if problems:
            print(
                f"MISMATCH: {VAULT} differs from a fresh build ({len(problems)}); "
                "run `make brain-vault` and commit:",
                file=sys.stderr,
            )
            for x in problems[:20]:
                print(f"  {x}", file=sys.stderr)
            return 1
        print(f"OK: {VAULT} reproduces ({summary})")
        return 0
    write(files, out)
    print(f"wrote {VAULT}: {summary}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ParseError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
