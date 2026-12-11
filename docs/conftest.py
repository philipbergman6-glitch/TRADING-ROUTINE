"""Anything pytest runs under docs/ runs hermetically.

`pytest` alone collects only tests/ (pyproject testpaths), but the archived
audit probes are run by explicit path, and tests/conftest.py does not cover
them. On 2026-12-11 such a run pushed two refused close intents to the real
state store (PR #168). Every test here is now cut off from the real store, the
broker, the ledger and refusal recording (tests/store_support.py
isolate_from_real_store), and fails if it tried to open the real store anyway.

Each test module under docs/ also names this fixture in `pytestmark`, so a run
that skips this file (`--noconftest`) errors before any test body executes;
tests/test_docs_probes_hermetic.py checks both.
"""

import pytest

from tests.store_support import isolate_from_real_store


@pytest.fixture(autouse=True)
def hermetic_store(monkeypatch, tmp_path):
    refused = isolate_from_real_store(monkeypatch, tmp_path)
    yield
    assert not refused, f"a docs/ test tried to open the real state store: {refused}"
