"""Sheet metadata extraction from construction drawing pages.

Construction PDFs carry no structured metadata — everything lives in the
title block, conventionally the bottom-right corner of each sheet. Strategy:

1. Sheet number: regex for the universal pattern  <discipline letters>-<number>
   (A-101, S-201, M-301, A101, FP-1.02 …). Candidates found in the
   bottom-right quadrant of the page outrank ones found elsewhere, because
   sheet *references* ("SEE A-501") appear all over the drawing body.
2. Discipline: decoded from the sheet number's letter prefix (CSI convention).
3. Revision: 'REV' / 'REVISION' markers, highest number wins (latest rev).
4. Title: the longest mostly-uppercase line near the sheet number in the
   title block region.
"""
import re
from dataclasses import dataclass

DISCIPLINES = {
    "A": "Architectural",
    "S": "Structural",
    "M": "Mechanical",
    "E": "Electrical",
    "P": "Plumbing",
    "FP": "Fire Protection",
    "C": "Civil",
    "L": "Landscape",
    "G": "General",
    "T": "Telecom",
    "I": "Interiors",
}

# A-101, A101, FP-1.02, S-201A …
SHEET_NUM_RE = re.compile(r"\b([A-Z]{1,2})-?(\d{1,3}(?:\.\d{1,2})?[A-Z]?)\b")
REV_RE = re.compile(r"\bREV(?:ISION)?\.?\s*:?\s*(\d{1,2}|[A-Z])\b", re.IGNORECASE)


@dataclass
class SheetMeta:
    sheet_number: str | None = None
    title: str | None = None
    discipline: str | None = None
    revision: str | None = None


def _discipline_for(prefix: str) -> str | None:
    return DISCIPLINES.get(prefix)


def _find_sheet_number(full_text: str, corner_text: str) -> str | None:
    """Prefer candidates from the title-block corner; fall back to full page."""
    for source in (corner_text, full_text):
        for m in SHEET_NUM_RE.finditer(source):
            prefix = m.group(1)
            if prefix in DISCIPLINES:
                return f"{prefix}-{m.group(2)}"
    return None


def _find_revision(text: str) -> str | None:
    revs = REV_RE.findall(text)
    if not revs:
        return None
    numeric = [r for r in revs if r.isdigit()]
    if numeric:
        return str(max(int(r) for r in numeric))
    return sorted(revs)[-1]


def _find_title(corner_text: str, sheet_number: str | None) -> str | None:
    """Longest plausible uppercase line in the title block, excluding noise."""
    best: str | None = None
    for line in corner_text.splitlines():
        line = line.strip()
        if not (4 <= len(line) <= 80):
            continue
        if sheet_number and sheet_number.replace("-", "") in line.replace("-", ""):
            continue
        if REV_RE.search(line) or re.search(r"\b(SCALE|DATE|DRAWN|CHECKED|PROJECT NO)\b", line, re.I):
            continue
        letters = [c for c in line if c.isalpha()]
        if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8:
            if best is None or len(line) > len(best):
                best = line
    return best


def parse_sheet(full_text: str, corner_text: str) -> SheetMeta:
    sheet_number = _find_sheet_number(full_text, corner_text)
    prefix = sheet_number.split("-")[0] if sheet_number else ""
    return SheetMeta(
        sheet_number=sheet_number,
        title=_find_title(corner_text, sheet_number),
        discipline=_discipline_for(prefix),
        revision=_find_revision(corner_text or full_text),
    )
