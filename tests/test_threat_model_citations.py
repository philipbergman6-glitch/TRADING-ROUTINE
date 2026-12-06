"""docs/THREAT-MODEL.md cites code by `path:line`; every citation must still hold.

A threat model that points at a mitigation which has moved or vanished claims
protection the code no longer gives. Each `path:line` (or `path:start-end`) in
the document must name an existing file and an existing line range, and must
carry an entry in the document's Evidence section quoting text that appears in
that range. Editing a cited file so the quoted text leaves the range fails here.
"""
from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "THREAT-MODEL.md"

# `scripts/alpaca.sh:39` or `scripts/alpaca.sh:116-127`, inside backticks.
CITATION = re.compile(r"`((?:[\w.-]+/)*[\w.-]+\.[\w]+):(\d+)(?:-(\d+))?`")
# Evidence entry: - `path:line[-end]` quotes: «text»
EVIDENCE = re.compile(r"^- `((?:[\w.-]+/)*[\w.-]+\.[\w]+):(\d+)(?:-(\d+))?` quotes: «(.+)»$", re.MULTILINE)
EVIDENCE_HEADING = "## Evidence"


def _text() -> str:
    return DOC.read_text(encoding="utf-8")


def _span(path: str, start: str, end: str | None) -> tuple[str, int, int]:
    return path, int(start), int(end or start)


def _lines(path: str) -> list[str]:
    return (ROOT / path).read_text(encoding="utf-8").splitlines()


def _body_and_evidence() -> tuple[str, str]:
    text = _text()
    assert text.count(EVIDENCE_HEADING) == 1, f"expected exactly one '{EVIDENCE_HEADING}' section"
    body, evidence = text.split(EVIDENCE_HEADING)
    return body, evidence


def test_every_citation_names_an_existing_file_and_line_range():
    citations = {_span(*m.groups()) for m in CITATION.finditer(_text())}
    assert len(citations) >= 20, f"only {len(citations)} citations parsed; the regex or the document changed"
    for path, start, end in sorted(citations):
        assert (ROOT / path).is_file(), f"cited file does not exist: {path}"
        n = len(_lines(path))
        assert 1 <= start <= end <= n, f"{path}:{start}-{end} is outside the file's {n} lines"


def test_every_body_citation_has_a_quoted_evidence_entry():
    body, evidence = _body_and_evidence()
    quoted = {_span(p, s, e) for p, s, e, _ in EVIDENCE.findall(evidence)}
    cited = {_span(*m.groups()) for m in CITATION.finditer(body)}
    missing = sorted(cited - quoted)
    assert not missing, f"citations with no Evidence entry: {missing}"
    unused = sorted(quoted - cited)
    assert not unused, f"Evidence entries no body text cites: {unused}"


def test_every_evidence_quote_appears_in_its_cited_range():
    _, evidence = _body_and_evidence()
    entries = EVIDENCE.findall(evidence)
    assert entries, "Evidence section has no parseable entries"
    for path, start, end, quote in entries:
        path, a, b = _span(path, start, end)
        cited = "\n".join(_lines(path)[a - 1:b])
        assert quote.strip() in cited, f"{path}:{a}-{b} no longer contains «{quote}»"
