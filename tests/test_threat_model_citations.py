"""docs/THREAT-MODEL.md cites code by `path:line`; every citation must still hold (#269).

A threat model that points at a mitigation which has moved or vanished claims
protection the code no longer gives. Each `path:line` (or `path:start-end`) in
the document must name an existing file and an existing line range, and must
carry an entry in the document's Evidence section quoting text that appears in
that range. Editing a cited file so the quoted text leaves the range fails here.
A backticked token that looks like a citation but does not parse fails too, so
no citation escapes the check by being written in another form.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "THREAT-MODEL.md"

# scripts/alpaca.sh:39 or scripts/alpaca.sh:116-127
_PATH_LINES = r"((?:[\w.-]+/)*[\w.-]+\.\w+):(\d+)(?:-(\d+))?"
CITATION = re.compile(rf"`{_PATH_LINES}`")
# Anything backticked that ends in :<digit>... is meant as a citation.
CITATION_LIKE = re.compile(r"`([^`\s]+:[L\d][^`\s]*)`")
# - `path:line[-end]` quotes: «text»
EVIDENCE = re.compile(rf"^- `{_PATH_LINES}` quotes: «(.+)»$")
EVIDENCE_HEADING = "## Evidence"
MIN_QUOTE = 5


class Span(NamedTuple):
    path: str
    start: int
    end: int

    @classmethod
    def parse(cls, path: str, start: str, end: str | None) -> "Span":
        return cls(path, int(start), int(end or start))

    def lines(self) -> list[str]:
        return (ROOT / self.path).read_text(encoding="utf-8").splitlines()

    def text(self) -> str:
        return "\n".join(self.lines()[self.start - 1 : self.end])


def _sections() -> tuple[str, str]:
    text = DOC.read_text(encoding="utf-8")
    assert text.count(EVIDENCE_HEADING) == 1, f"expected exactly one '{EVIDENCE_HEADING}' section"
    body, evidence = text.split(EVIDENCE_HEADING)
    return body, evidence


def _cited(text: str) -> set[Span]:
    return {Span.parse(*m.groups()) for m in CITATION.finditer(text)}


def _evidence() -> dict[Span, str]:
    """Every list entry in the Evidence section, parsed; a malformed entry fails."""
    _, evidence = _sections()
    entries: dict[Span, str] = {}
    for line in evidence.splitlines():
        if not line.startswith("- "):
            continue
        m = EVIDENCE.match(line)
        assert m, f"malformed Evidence entry: {line!r}"
        span = Span.parse(*m.groups()[:3])
        assert span not in entries, f"duplicate Evidence entry for {span}"
        entries[span] = m.group(4)
    assert entries, "Evidence section has no entries"
    return entries


def test_every_citation_like_token_parses():
    text = DOC.read_text(encoding="utf-8")
    unparsed = [t for t in CITATION_LIKE.findall(text) if not CITATION.fullmatch(f"`{t}`")]
    assert not unparsed, f"backticked tokens that look like citations but do not parse: {unparsed}"


def test_every_citation_names_an_existing_file_and_line_range():
    citations = _cited(DOC.read_text(encoding="utf-8"))
    assert citations, "no citations parsed"
    for span in sorted(citations):
        assert (ROOT / span.path).is_file(), f"cited file does not exist: {span.path}"
        n = len(span.lines())
        assert 1 <= span.start <= span.end <= n, f"{span} is outside the file's {n} lines"


def test_every_body_citation_has_a_quoted_evidence_entry():
    body, _ = _sections()
    quoted, cited = set(_evidence()), _cited(body)
    assert not cited - quoted, f"citations with no Evidence entry: {sorted(cited - quoted)}"
    assert not quoted - cited, f"Evidence entries no body text cites: {sorted(quoted - cited)}"


def test_every_evidence_quote_appears_in_its_cited_range():
    for span, quote in _evidence().items():
        assert len(quote.strip()) >= MIN_QUOTE, (
            f"{span}: quote «{quote}» is too short to prove anything"
        )
        assert quote.strip() in span.text(), f"{span} no longer contains «{quote}»"
