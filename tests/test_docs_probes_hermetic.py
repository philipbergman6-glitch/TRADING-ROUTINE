"""No file under docs/ can write the real state store or reach the broker when
pytest runs it (PR #168 incident, 2026-12-11).

The archived audit probes in docs/audits/ were run by explicit path; outside
tests/ no conftest isolated them, so close_position pushed two refused intents
to origin/main (8c28052, f567576). docs/conftest.py now isolates every test
under docs/ (tests/store_support.py isolate_from_real_store). This file checks
that: plain `pytest` never collects docs/; the guard refuses the real store and
the broker; every test module under docs/ is marked hermetic; and running the
probes, with or without the conftest, leaves a canary store untouched.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from scripts.state_store import StateStore
from tests.store_support import (
    REAL_CHECKOUT,
    RealStoreRefused,
    git,
    isolate_from_real_store,
    make_origin,
    remote_url,
    writer_store,
)

ROOT = Path(__file__).resolve().parent.parent
DOCS_TESTS = sorted(
    p
    for p in (ROOT / "docs").rglob("*.py")
    if re.search(r"^def test_", p.read_text(encoding="utf-8"), re.M)
)
MARK = 'pytestmark = pytest.mark.usefixtures("hermetic_store")'


def test_plain_pytest_collects_only_tests():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert config["tool"]["pytest"]["ini_options"]["testpaths"] == ["tests"]


def test_docs_test_modules_exist_and_are_marked_hermetic():
    assert DOCS_TESTS, "no test modules under docs/: this file checks nothing"
    unmarked = [p.relative_to(ROOT).as_posix() for p in DOCS_TESTS if MARK not in p.read_text()]
    assert not unmarked, f"declare {MARK} in {unmarked}"


def test_guard_refuses_this_checkout(monkeypatch, tmp_path):
    refused = isolate_from_real_store(monkeypatch, tmp_path)
    with pytest.raises(RealStoreRefused):
        StateStore(REAL_CHECKOUT)
    assert refused == [str(REAL_CHECKOUT)]


def test_guard_refuses_any_clone_of_the_real_origin(monkeypatch, tmp_path):
    origin = remote_url(REAL_CHECKOUT)
    if origin is None:
        pytest.skip("this checkout has no origin remote to protect")
    clone = tmp_path / "clone"
    git("init", "-q", str(clone), cwd=tmp_path)
    git("remote", "add", "origin", origin, cwd=clone)
    isolate_from_real_store(monkeypatch, tmp_path)
    with pytest.raises(RealStoreRefused):
        StateStore(clone)


def test_guard_points_every_open_store_at_a_temporary_store(monkeypatch, tmp_path):
    from scripts.coordinator import open_store

    isolate_from_real_store(monkeypatch, tmp_path)
    store = open_store()
    assert store.repo.resolve().is_relative_to(Path(os.environ["TRADING_STATE_REPO"]).resolve())
    assert remote_url(store.repo) != remote_url(REAL_CHECKOUT)


def test_guard_makes_the_broker_adapter_refuse(monkeypatch, tmp_path):
    isolate_from_real_store(monkeypatch, tmp_path)
    done = subprocess.run(
        ["bash", str(ROOT / "scripts" / "alpaca.sh"), "account"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    # Refused before any request: the dead endpoint is not a paper host (exit 4),
    # and holding both key pairs is refused too (exit 6).
    assert done.returncode in (4, 6), done.stderr
    assert "REFUSING" in done.stderr


def _refs(origin: Path) -> str:
    return git("for-each-ref", "--format=%(refname) %(objectname)", cwd=origin)


@pytest.mark.parametrize("conftest", ["with conftest", "--noconftest"])
def test_running_the_docs_probes_leaves_a_canary_store_untouched(tmp_path, conftest):
    """The incident, replayed against a canary: the store the probes would
    reach without isolation is a local bare origin, not the real one. With the
    conftest the probes run against a temporary store; without it the missing
    fixture errors every test before its body runs. Either way the canary
    origin keeps every ref it had."""
    canary_origin = make_origin(tmp_path)
    canary = writer_store(tmp_path, canary_origin, "canary")
    before = _refs(canary_origin)
    env = {
        **os.environ,
        "TRADING_STATE_REPO": str(canary.repo),
        # The deployed version lets close_position go past the binding check,
        # further than it got in the incident.
        "STRATEGY_VERSION": os.environ["STRATEGY_VERSION"],
    }
    env.pop("DATABASE_URL", None)
    args = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=line"]
    if conftest == "--noconftest":
        args.append("--noconftest")
    done = subprocess.run(
        [*args, *map(str, DOCS_TESTS)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    out = done.stdout + done.stderr
    assert _refs(canary_origin) == before, out
    assert "RealStoreRefused" not in out, out
    if conftest == "--noconftest":
        assert "fixture 'hermetic_store' not found" in out, out
        assert re.search(r"\b\d+ errors?\b", out) and " passed" not in out, out
    else:
        assert re.search(r"\b\d+ (passed|failed)\b", out), out
