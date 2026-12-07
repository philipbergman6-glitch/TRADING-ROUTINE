"""`make demo`: the receipts, run as a user runs them -- a subprocess, no credentials."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from scripts.demo import DEMO_CASES, tally
from scripts.replay import CASES_DIR

ROOT = Path(__file__).resolve().parent.parent


def run_demo(*args):
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("ALPACA", "DATABASE", "STRATEGY"))
    }
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "demo.py"), "--color", "never", *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=ROOT,
        timeout=60,
    )


def test_demo_prints_a_receipt_per_scene_and_exits_zero():
    done = run_demo()

    assert done.returncode == 0, done.stderr
    out = done.stdout
    assert out.count("✓ same rule as recorded") == 4
    assert "counterfactual" in out and "445ff83" in out
    for run in (
        "market-open-20261029T134351Z-34cfda",
        "pre-market-20261127T113319Z-064304",
        "market-open-20261015T133553Z-a47d04",
        "market-open-20261123T133401Z-9a568c",
        "market-open-20261124T133405Z-478454",
    ):
        assert run in out
    assert "got 10.72%" in out
    assert "refusals of the model's own proposals" in out


def test_demo_scenes_are_the_five_decided_in_246_in_story_order():
    assert DEMO_CASES == (
        "2026-09-25-rulebook-edit-without-bump",
        "2026-10-29-lly-stop-distance",
        "2026-11-27-so-max-positions",
        "2026-10-15-xlp-stop-never-lowered",
        "2026-11-23-duk-stale-quote-then-approved",
    )
    assert all((CASES_DIR / f"{name}.json").exists() for name in DEMO_CASES)


def test_demo_exits_nonzero_when_a_replay_no_longer_names_the_recorded_rule(tmp_path):
    for name in DEMO_CASES:
        data = json.loads((CASES_DIR / f"{name}.json").read_text())
        if name == "2026-10-29-lly-stop-distance":
            data["steps"][1]["expect"]["rule"] = "max_positions"
        (tmp_path / f"{name}.json").write_text(json.dumps(data))

    done = run_demo("--cases", str(tmp_path))

    assert done.returncode == 1
    assert "✗" in done.stdout
    assert "2026-10-29-lly-stop-distance" in done.stderr


def test_tally_counts_the_models_refusals_by_rule_and_the_monitor_apart(tmp_path):
    runs = {
        "protection-monitor-20261012T213829Z-783273",  # 1: XLP stop_never_lowered (monitor)
        "market-open-20261015T133553Z-a47d04",  # 1: XLP stop_never_lowered
        "market-open-20261021T133357Z-e85cec",  # 1: TMO skipped, no verified print
        "market-open-20261029T134351Z-34cfda",  # 1: LLY stop_distance
        "market-open-20261119T133324Z-344116",  # 2: GS stop_never_lowered, JPM not_landed
        "market-open-20261123T133401Z-9a568c",  # 1: DUK stale quote
        "pre-market-20261127T113319Z-064304",
    }  # 2: SO and NEE max_positions
    lines = [
        raw
        for raw in (ROOT / "state" / "events.jsonl").read_text().splitlines()
        if json.loads(raw).get("run") in runs
    ]
    events = tmp_path / "events.jsonl"
    events.write_text("\n".join(lines) + "\n")

    t = tally(events)

    assert t.model == {
        "stop_never_lowered": 2,
        "stop_distance": 1,
        "max_positions": 2,
        "stale quote": 1,
        "skip / not landed": 2,
    }
    assert t.monitor == 1
    assert t.since == "2026-10-12"


def test_the_readme_excerpt_is_verbatim_demo_output():
    # README.md's first screen quotes one receipt; it must still be what `make demo` prints.
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    excerpt = readme.split("```console\n", 1)[1].split("```", 1)[0].splitlines()
    assert excerpt[0].startswith("$ make demo")
    out = run_demo().stdout.splitlines()
    for line in excerpt[1:]:
        assert line in out, line
