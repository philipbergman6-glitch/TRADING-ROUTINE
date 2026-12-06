"""`make demo`: the receipts, run as a user runs them -- a subprocess, no credentials."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

from scripts.demo import DEMO, tally
from scripts.replay import CASES_DIR

ROOT = Path(__file__).resolve().parent.parent


def run_demo(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ALPACA", "DATABASE", "STRATEGY"))}
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "demo.py"), "--color", "never", *args],
                          capture_output=True, text=True, env=env, cwd=ROOT, timeout=60)


def test_demo_prints_a_receipt_per_scene_and_exits_zero():
    done = run_demo()

    assert done.returncode == 0, done.stderr
    out = done.stdout
    assert out.count("✓ same rule as recorded") == 4
    assert "counterfactual" in out and "445ff83" in out
    for run in ("market-open-20261029T134351Z-34cfda", "pre-market-20261127T113319Z-064304",
                "market-open-20261015T133553Z-a47d04", "market-open-20261123T133401Z-9a568c",
                "market-open-20261124T133405Z-478454"):
        assert run in out
    assert "got 10.72%" in out
    assert "refusals of the model's own proposals" in out


def test_demo_scenes_are_the_five_decided_in_246_in_story_order():
    assert DEMO == ("2026-09-25-rulebook-edit-without-bump", "2026-10-29-lly-stop-distance",
                    "2026-11-27-so-max-positions", "2026-10-15-xlp-stop-never-lowered",
                    "2026-11-23-duk-stale-quote-then-approved")
    assert all((CASES_DIR / f"{name}.json").exists() for name in DEMO)


def test_demo_exits_nonzero_when_a_replay_no_longer_names_the_recorded_rule(tmp_path):
    for name in DEMO:
        data = json.loads((CASES_DIR / f"{name}.json").read_text())
        if name == "2026-10-29-lly-stop-distance":
            data["steps"][1]["expect"]["rule"] = "max_positions"
        (tmp_path / f"{name}.json").write_text(json.dumps(data))

    done = run_demo("--cases", str(tmp_path))

    assert done.returncode == 1
    assert "✗" in done.stdout
    assert "2026-10-29-lly-stop-distance" in done.stderr


def test_tally_counts_the_models_refusals_by_rule_and_the_monitor_apart(tmp_path):
    def finish(run, *refusals):
        return json.dumps({"kind": "run", "op": "finish", "run": run, "at": "2026-10-12T20:19:15+00:00",
                           "refusals": list(refusals), "actions": []})

    events = tmp_path / "events.jsonl"
    events.write_text("\n".join([
        json.dumps({"kind": "run", "op": "start", "run": "market-open-1", "at": "2026-10-12T13:35:00+00:00"}),
        finish("market-open-1", "XLP refused: stop_never_lowered 79.91 -> 79.24",
               "LLY refused: stop_distance 10.72% outside band"),
        finish("pre-market-2", "validate_order REFUSED buy 94 SO (max_positions 7>6; deployment 92.83%)"),
        finish("market-open-3", "BUY DUK 70: quote must be no more than 60 seconds old",
               "skip: order not landed"),
        finish("protection-monitor-4", "TMO tighten refused: stop_never_lowered"),
        json.dumps({"kind": "intent", "op": "put", "id": "x"}),
    ]) + "\n")

    t = tally(events)

    assert t.model == {"stop_never_lowered": 1, "stop_distance": 1, "max_positions": 1,
                       "stale quote": 1, "other": 1}
    assert t.monitor == 1
    assert t.since == "2026-10-12"
