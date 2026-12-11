"""scripts/scan_staged.sh (#280): gitleaks over the staged diff before a routine
commits and pushes. Exit 0 clean · 1 secret found · 3 scanner unavailable.

Offline: a fake gitleaks (GITLEAKS_BIN) or a fake curl/uname on PATH."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "scan_staged.sh"


@pytest.fixture
def work(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return repo


def run(work: Path, tmp_path: Path, **env) -> subprocess.CompletedProcess[str]:
    base = {k: v for k, v in os.environ.items() if k != "GITLEAKS_BIN"}
    base["GITLEAKS_CACHE"] = str(tmp_path / "cache")
    return subprocess.run(
        ["bash", str(SCRIPT)], cwd=work, capture_output=True, text=True, env={**base, **env}
    )


def fake(tmp_path: Path, name: str, body: str) -> Path:
    path = tmp_path / "bin" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(0o700)
    return path


def test_clean_staged_diff_exits_0_and_scans_staged_with_redaction(work, tmp_path):
    log = tmp_path / "args"
    bin_ = fake(tmp_path, "gitleaks", f'echo "$@" > {log}\nexit 0\n')
    done = run(work, tmp_path, GITLEAKS_BIN=str(bin_))
    assert done.returncode == 0, done.stderr
    args = log.read_text()
    assert args.startswith("git ") and "--staged" in args and "--redact" in args


def test_a_finding_exits_1_and_says_not_to_push(work, tmp_path):
    bin_ = fake(tmp_path, "gitleaks", "exit 7\n")  # the script's --exit-code for a finding
    done = run(work, tmp_path, GITLEAKS_BIN=str(bin_))
    assert done.returncode == 1
    assert "SECRET" in done.stderr and "do not commit or push" in done.stderr


def test_a_scanner_error_is_not_read_as_clean(work, tmp_path):
    bin_ = fake(tmp_path, "gitleaks", "exit 2\n")
    assert run(work, tmp_path, GITLEAKS_BIN=str(bin_)).returncode == 3


def test_a_named_scanner_that_is_not_executable_is_unavailable(work, tmp_path):
    assert run(work, tmp_path, GITLEAKS_BIN=str(tmp_path / "missing")).returncode == 3


def test_a_download_that_fails_its_checksum_is_unavailable(work, tmp_path):
    curl = fake(tmp_path, "curl", 'while [ "$1" != "-o" ]; do shift; done; echo junk > "$2"\n')
    done = run(work, tmp_path, PATH=f"{curl.parent}{os.pathsep}{os.environ['PATH']}")
    assert done.returncode == 3 and "checksum" in done.stderr
    assert not list((tmp_path / "cache").rglob("gitleaks"))


def test_an_unsupported_platform_is_unavailable(work, tmp_path):
    uname = fake(tmp_path, "uname", 'case "$1" in -s) echo Plan9;; *) echo mips;; esac\n')
    done = run(work, tmp_path, PATH=f"{uname.parent}{os.pathsep}{os.environ['PATH']}")
    assert done.returncode == 3 and "platform" in done.stderr


def test_pinned_version_and_linux_checksum_match_the_ci_secret_scan():
    script = SCRIPT.read_text()
    workflow = (REPO / ".github/workflows/secret-scan.yml").read_text()
    version = re.search(r"GITLEAKS_VERSION: (\S+)", workflow).group(1)
    sha = re.search(r"GITLEAKS_SHA256: ([0-9a-f]{64})", workflow).group(1)
    assert f'GITLEAKS_VERSION="{version}"' in script
    assert f"linux_x64) sha={sha}" in script
