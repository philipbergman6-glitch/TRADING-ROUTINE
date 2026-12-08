"""make_clone.sh gives a grader a clone with no earlier grades anywhere in it,
history included (rubric section 4, step 2), while the pinned SHA, older SHAs,
every other file and every commit message stay as they are."""

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from scripts.grading.grade import DIMENSIONS, GRADES_REDACTED, criteria, redact_grades

ROOT = Path(__file__).resolve().parent.parent
MAKE_CLONE = ROOT / "scripts" / "grading" / "make_clone.sh"
HIDDEN = ("docs/SCORECARD.md", "docs/scorecard/")
HIDDEN_PATH = re.compile(r"^(docs/SCORECARD\.md|docs/scorecard)(/|$)")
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
        if names:
            self.git("add", "-A", "--", *names)
        self.git("commit", "-q", "--allow-empty", "-m", msg)
        return self.git("rev-parse", "HEAD")


@dataclass
class History:
    env: dict
    source: Repo
    commits: dict  # step name -> SHA in the source repo
    hidden_blobs: list  # objects that hold a hidden path's content

    def clone(self, step, name):
        dest = self.source.path.parent / name
        subprocess.run(
            ["bash", str(MAKE_CLONE), self.commits[step], str(dest)],
            env=self.env,
            check=True,
            capture_output=True,
        )
        return Repo(dest, self.env)


def grades(repo, run, letter):
    repo.write("docs/SCORECARD.md", f"| RE | {letter} | {MARKER}-{run} |\n")
    repo.write(f"docs/scorecard/{run}/RE.json", f'{{"grade": "{letter}", "m": "{MARKER}"}}\n')


@pytest.fixture(scope="module")
def history(tmp_path_factory):
    """Shaped like this repo's: a side branch (one message stating grades)
    merged after the baseline grades, a format commit in
    .git-blame-ignore-revs, a second grading run with grades in its message,
    then the grades deleted and added back before the pinned commit."""
    tmp = tmp_path_factory.mktemp("clone")
    env = git_env(tmp)
    (tmp / "src").mkdir()
    src = Repo(tmp / "src", env)
    src.git("init", "-q", "-b", "main")
    src.write("a.py", "x=1\n")
    src.write("README.md", "readme\n")
    sha = {"root": src.commit("Root", "a.py", "README.md")}
    src.git("checkout", "-q", "-b", "side")
    src.write("b.py", "y = 2\n")
    sha["side"] = src.commit("Side work", "b.py")
    sha["side_graded"] = src.commit("Side review: DS B-, HO F, no files touched")
    src.git("checkout", "-q", "main")
    sha["before"] = src.commit("Before the baseline")
    grades(src, "2026-12-06-baseline", "B")
    sha["baseline"] = src.commit("Baseline grades", "docs")
    src.git("merge", "-q", "--no-ff", "-m", "Merge side", "side")
    sha["merge"] = src.git("rev-parse", "HEAD")
    src.write("a.py", "x = 1\n")
    sha["format"] = src.commit("Format", "a.py")
    src.write(".git-blame-ignore-revs", f"# format\n{sha['format']}\n")
    sha["ignore"] = src.commit("Ignore the format commit in blame", ".git-blame-ignore-revs")
    grades(src, "2026-12-07-final", "A-")
    sha["final"] = src.commit("Final grades\n\nRE A-, AR B-,\nPL A. Calibration graded F.", "docs")
    src.git("rm", "-r", "-q", "docs")
    sha["dropped"] = src.commit("Grades dropped")
    grades(src, "2026-12-08-regrade", "A")
    sha["readded"] = src.commit("Grades added back", "docs")
    src.write("c.py", "z = 3\n")
    sha["pinned"] = src.commit("Pinned commit", "c.py")
    hidden_blobs = [
        line.split(" ", 1)[0]
        for line in src.git("rev-list", "--objects", "--all").splitlines()
        if HIDDEN_PATH.match(line.split(" ", 1)[-1])
    ]
    env["GRADING_REPO"] = str(src.path)
    return History(env, src, sha, hidden_blobs)


@pytest.fixture(scope="module")
def clone(history):
    return history.clone("pinned", "graded")


def test_no_hidden_path_in_git_log_or_git_status(clone):
    log = clone.git("log", "--all", "-p", "--stat")
    status = clone.git("status")
    for text in (log, status):
        for path in HIDDEN:
            assert path not in text
        assert MARKER not in text
    assert clone.git("status", "--porcelain") == ""


def test_no_hidden_object_left_in_the_clone(history, clone):
    assert history.hidden_blobs
    stored = clone.git("cat-file", "--batch-all-objects", "--batch-check=%(objectname)").split()
    assert not set(history.hidden_blobs) & set(stored)
    raw = clone.git("--no-replace-objects", "log", "--all", "-p")
    assert MARKER not in raw
    assert not any(p in raw for p in HIDDEN)
    assert clone.git("log", "--all", "-G", MARKER, "--format=%H") == ""


def test_the_real_pinned_sha_resolves_to_head(history, clone):
    """The prompt names the real SHA, the one CI ran on. HEAD is its rewrite."""
    pinned = history.commits["pinned"]
    assert clone.git("rev-parse", "HEAD") != pinned
    assert clone.git("rev-parse", "--verify", pinned + "^{commit}") == pinned
    assert clone.git("rev-parse", pinned + "^{tree}") == clone.git("rev-parse", "HEAD^{tree}")
    assert clone.git("log", "-1", "--format=%s", pinned) == "Pinned commit"


def test_older_shas_resolve_and_untouched_commits_keep_their_ids(history, clone):
    sha = history.commits
    for step in ("side_graded", "baseline", "merge", "format", "final", "dropped", "readded"):
        assert clone.git("rev-parse", "--verify", sha[step] + "^{commit}") == sha[step]
    shown = set(clone.git("log", "--format=%H").split())
    assert {sha["root"], sha["side"], sha["before"]} <= shown


def test_commit_messages_keep_everything_but_the_grades(history, clone):
    src_log = history.source.git("log", "--format=%B%x00")
    assert clone.git("log", "--format=%B%x00") == redact_grades(src_log)
    assert "DS B-" in src_log and "graded F" in src_log
    clone_messages = clone.git("log", "--all", "--format=%B")
    assert "Side review: [grades redacted], no files touched" in clone_messages
    assert "Final grades\n\n[grades redacted]. Calibration [grades redacted]." in clone_messages
    raw = clone.git("--no-replace-objects", "log", "--all", "--format=%B")
    assert "B-" not in raw and "graded F" not in raw


@pytest.mark.parametrize(
    "text, redacted",
    [
        ("CI A-", GRADES_REDACTED),
        ("HO F.", GRADES_REDACTED + "."),
        (
            "added. RE A-, AR B-, TE A-,\nPL A, SE A, DS B-, HO F. Run",
            f"added. {GRADES_REDACTED}. Run",
        ),
        (
            "Calibration (RE at f45a763) graded F, so",
            f"Calibration (RE at f45a763) {GRADES_REDACTED}, so",
        ),
        ("the TE B+ target", f"the {GRADES_REDACTED} target"),
        ("SE A and OP B", f"{GRADES_REDACTED} and {GRADES_REDACTED}"),
    ],
)
def test_grade_text_is_redacted(text, redacted):
    assert redact_grades(text) == redacted


@pytest.mark.parametrize(
    "text",
    [
        "RE6",
        "flips CI3, CI4, CI6",
        "SPY +2.32%",
        "SE Asia",
        "CI is green",
        "A- or better on every dimension",
        "graded the RE dimension",
        "Merge pull request #291 from 236-final-regrade",
        "re A",
        "CI AB",
    ],
)
def test_prose_criterion_ids_and_tickers_are_not_grades(text):
    assert redact_grades(text) == text


def test_dimensions_are_the_rubric_dimensions():
    assert set(DIMENSIONS) == set(criteria(ROOT / "docs" / "RUBRIC.md"))


def test_every_other_file_and_every_subject_kept(history, clone):
    src = history.source
    files = [
        line
        for line in src.git("ls-tree", "-r", "HEAD").splitlines()
        if not HIDDEN_PATH.match(line.split("\t", 1)[1])
    ]
    assert clone.git("ls-tree", "-r", "HEAD").splitlines() == files
    assert clone.git("log", "--format=%s") == src.git("log", "--format=%s").replace(
        "DS B-, HO F", GRADES_REDACTED
    )


def test_blame_still_skips_the_ignored_format_commit(history, clone):
    root = history.commits["root"]
    assert clone.git("blame", "--porcelain", "a.py").split()[0] == root
    blame = clone.git(
        "blame", "--porcelain", "--ignore-revs-file", ".git-blame-ignore-revs", "a.py"
    )
    assert blame.split()[0] == root


def test_commit_before_any_grades_is_cloned_unchanged(history):
    before = history.clone("before", "calibration")
    assert before.git("rev-parse", "HEAD") == history.commits["before"]
    assert before.git("replace", "-l") == ""
    assert before.git("status", "--porcelain") == ""
