"""make_clone.sh gives a grader a clone with no earlier grades anywhere in it,
history included (rubric section 4, step 2), while the pinned SHA, older SHAs,
every other file and every commit message stay as they are."""

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MAKE_CLONE = ROOT / "scripts" / "grading" / "make_clone.sh"
HIDDEN = ("docs/SCORECARD.md", "docs/scorecard/")
MARKER = "EARLIER-GRADE-MARKER"


def git_env(tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="t",
        GIT_AUTHOR_EMAIL="t@example.invalid",
        GIT_COMMITTER_NAME="t",
        GIT_COMMITTER_EMAIL="t@example.invalid",
        # lib.sh needs a gh and a repo slug; the clone step calls neither.
        GRADING_REAL_GH="/bin/false",
        GRADING_GH_REPO="example/repo",
        GRADING_WORK=str(tmp_path / "work"),
    )
    return env


class Repo:
    def __init__(self, path, env):
        self.path, self.env, self.tick = path, env, 0

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.path, env=self.env, check=True, capture_output=True, text=True
        ).stdout.strip()

    def write(self, name, text):
        f = self.path / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")

    def commit(self, msg, *names):
        self.tick += 1
        date = f"2026-12-01T10:{self.tick:02d}:00+00:00"
        self.env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
        self.git("add", "--", *names) if names else None
        self.git("commit", "-q", "--allow-empty", "-m", msg)
        return self.git("rev-parse", "HEAD")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """A history shaped like this repo's: a side branch merged after the
    baseline scorecard, a format commit in .git-blame-ignore-revs, then a
    second scorecard run, then the pinned commit."""
    tmp = tmp_path_factory.mktemp("clone")
    env = git_env(tmp)
    src = tmp / "src"
    src.mkdir()
    r = Repo(src, env)
    r.git("init", "-q", "-b", "main")
    r.write("a.py", "x=1\n")
    r.write("README.md", "readme\n")
    c = {"root": r.commit("Root", "a.py", "README.md")}
    r.git("checkout", "-q", "-b", "side")
    r.write("b.py", "y = 2\n")
    c["side"] = r.commit("Side work", "b.py")
    r.git("checkout", "-q", "main")
    c["before"] = r.commit("Before the baseline")
    r.write("docs/SCORECARD.md", f"| RE | B | {MARKER}-baseline |\n")
    r.write("docs/scorecard/2026-12-06-baseline/RE.json", f'{{"grade": "B", "m": "{MARKER}"}}\n')
    c["baseline"] = r.commit("Baseline grades", "docs")
    r.git("merge", "-q", "--no-ff", "-m", "Merge side", "side")
    c["merge"] = r.git("rev-parse", "HEAD")
    r.write("a.py", "x = 1\n")
    c["format"] = r.commit("Format", "a.py")
    r.write(".git-blame-ignore-revs", f"# format\n{c['format']}\n")
    c["ignore"] = r.commit("Ignore the format commit in blame", ".git-blame-ignore-revs")
    r.write("docs/SCORECARD.md", f"| RE | A- | {MARKER}-final |\n")
    r.write("docs/scorecard/2026-12-07-final/RE.json", f'{{"grade": "A-", "m": "{MARKER}"}}\n')
    c["final"] = r.commit("Final grades", "docs")
    r.write("c.py", "z = 3\n")
    c["pinned"] = r.commit("Pinned commit", "c.py")
    hidden_blobs = [
        line.split()[0]
        for line in r.git("rev-list", "--objects", "--all").splitlines()
        if line.split(" ", 1)[-1].startswith(("docs/SCORECARD.md", "docs/scorecard"))
    ]
    env["GRADING_REPO"] = str(src)
    return env, r, c, hidden_blobs


def make_clone(built, sha, name):
    env, r, _, _ = built
    dest = r.path.parent / name
    subprocess.run(
        ["bash", str(MAKE_CLONE), sha, str(dest)], env=env, check=True, capture_output=True
    )
    return Repo(dest, env)


@pytest.fixture(scope="module")
def clone(built):
    return make_clone(built, built[2]["pinned"], "graded")


def test_no_hidden_path_in_git_log_or_git_status(clone):
    log = clone.git("log", "--all", "-p", "--stat")
    status = clone.git("status")
    for text in (log, status):
        for path in HIDDEN:
            assert path not in text
        assert MARKER not in text
    assert clone.git("status", "--porcelain") == ""


def test_no_hidden_object_left_in_the_clone(built, clone):
    blobs = built[3]
    assert blobs
    stored = clone.git("cat-file", "--batch-all-objects", "--batch-check=%(objectname)").split()
    assert not set(blobs) & set(stored)
    raw = clone.git("--no-replace-objects", "log", "--all", "-p")
    assert MARKER not in raw
    assert not any(p in raw for p in HIDDEN)
    assert clone.git("log", "--all", "-G", MARKER, "--format=%H") == ""


def test_the_real_pinned_sha_resolves_to_head(built, clone):
    """The prompt names the real SHA, the one CI ran on. HEAD is its rewrite."""
    pinned = built[2]["pinned"]
    assert clone.git("rev-parse", "HEAD") != pinned
    assert clone.git("rev-parse", "--verify", pinned + "^{commit}") == pinned
    assert clone.git("rev-parse", pinned + "^{tree}") == clone.git("rev-parse", "HEAD^{tree}")
    assert clone.git("log", "-1", "--format=%s", pinned) == "Pinned commit"


def test_older_shas_resolve_and_untouched_commits_keep_their_ids(built, clone):
    c = built[2]
    for name in ("format", "baseline", "merge", "final"):
        assert clone.git("rev-parse", "--verify", c[name] + "^{commit}") == c[name]
    shown = set(clone.git("log", "--format=%H").split())
    assert {c["root"], c["side"], c["before"]} <= shown


def test_every_other_file_and_every_commit_message_kept(built, clone):
    src = built[1]
    files = [
        f
        for f in src.git("ls-tree", "-r", "HEAD").splitlines()
        if not any(p.rstrip("/") in f for p in HIDDEN)
    ]
    assert clone.git("ls-tree", "-r", "HEAD").splitlines() == files
    assert clone.git("log", "--format=%B%x00") == src.git("log", "--format=%B%x00")


def test_blame_still_skips_the_ignored_format_commit(built, clone):
    blame = clone.git("blame", "--porcelain", "a.py").split()[0]
    assert blame == built[2]["root"]
    blame = clone.git(
        "blame", "--porcelain", "--ignore-revs-file", ".git-blame-ignore-revs", "a.py"
    )
    assert blame.split()[0] == built[2]["root"]


def test_commit_before_any_grades_is_cloned_unchanged(built):
    before = make_clone(built, built[2]["before"], "calibration")
    assert before.git("rev-parse", "HEAD") == built[2]["before"]
    assert before.git("replace", "-l") == ""
    assert before.git("status", "--porcelain") == ""
