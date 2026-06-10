"""Generate a realistic multi-sheet construction drawing set as a PDF.

Each landscape page mimics a real drawing sheet: body content (schedules,
notes, cross-references) plus a title block in the bottom-right corner with
sheet number, title, revision, scale, and date — exactly what the ingestion
parser must extract.

Usage:  python scripts/generate_sample_pdf.py [output.pdf]
"""
import sys
from pathlib import Path

import fitz  # PyMuPDF

SHEETS = [
    {
        "number": "G-001", "title": "COVER SHEET AND DRAWING INDEX", "rev": "2",
        "body": (
            "RIVERSIDE MEDICAL OFFICE BUILDING\n"
            "1200 RIVERSIDE DRIVE\n\n"
            "DRAWING INDEX\n"
            "G-001  COVER SHEET AND DRAWING INDEX\n"
            "A-101  FIRST FLOOR PLAN\n"
            "A-102  SECOND FLOOR PLAN\n"
            "A-601  DOOR SCHEDULE\n"
            "S-201  FOUNDATION PLAN\n"
            "M-301  FIRST FLOOR HVAC PLAN\n"
        ),
    },
    {
        "number": "A-101", "title": "FIRST FLOOR PLAN", "rev": "5",
        "body": (
            "FIRST FLOOR PLAN  SCALE: 1/8\" = 1'-0\"\n\n"
            "ROOM SCHEDULE\n"
            "101  LOBBY            850 SF\n"
            "102  RECEPTION        320 SF\n"
            "103  EXAM ROOM 1      140 SF\n"
            "104  EXAM ROOM 2      140 SF\n"
            "105  CORRIDOR         410 SF\n\n"
            "GENERAL NOTES\n"
            "1. ALL DIMENSIONS TO FACE OF STUD UNLESS NOTED OTHERWISE.\n"
            "2. SEE A-601 FOR DOOR SCHEDULE.\n"
            "3. SEE S-201 FOR FOUNDATION DETAILS.\n"
            "4. DOOR 101A RELOCATED PER RFI-042. SEE REVISION CLOUD.\n"
        ),
    },
    {
        "number": "A-102", "title": "SECOND FLOOR PLAN", "rev": "3",
        "body": (
            "SECOND FLOOR PLAN  SCALE: 1/8\" = 1'-0\"\n\n"
            "ROOM SCHEDULE\n"
            "201  OPEN OFFICE      1200 SF\n"
            "202  CONFERENCE       380 SF\n"
            "203  BREAK ROOM       240 SF\n\n"
            "GENERAL NOTES\n"
            "1. COORDINATE CEILING HEIGHTS WITH M-301 DUCT ROUTING.\n"
            "2. STAIR 2 DIMENSIONS PER S-201.\n"
        ),
    },
    {
        "number": "A-601", "title": "DOOR SCHEDULE", "rev": "4",
        "body": (
            "DOOR SCHEDULE\n"
            "MARK   SIZE          TYPE   RATING   HARDWARE\n"
            "101A   3'-0\" x 7'-0\"  HM     90 MIN   SET 1\n"
            "102A   3'-0\" x 7'-0\"  WD     --       SET 2\n"
            "103A   3'-0\" x 7'-0\"  WD     20 MIN   SET 3\n"
            "104A   3'-0\" x 7'-0\"  WD     20 MIN   SET 3\n"
            "201A   PR 3'-0\" x 7'-0\"  ALUM  --    SET 4\n\n"
            "NOTE: DOOR 101A UPGRADED TO 90 MIN RATING IN REV 4 PER RFI-042.\n"
        ),
    },
    {
        "number": "S-201", "title": "FOUNDATION PLAN", "rev": "2",
        "body": (
            "FOUNDATION PLAN  SCALE: 1/8\" = 1'-0\"\n\n"
            "FOOTING SCHEDULE\n"
            "F1   4'-0\" x 4'-0\" x 1'-0\"   (4) #5 EW\n"
            "F2   5'-0\" x 5'-0\" x 1'-2\"   (5) #5 EW\n"
            "F3   6'-0\" x 6'-0\" x 1'-4\"   (6) #6 EW\n\n"
            "GENERAL NOTES\n"
            "1. CONCRETE: f'c = 4000 PSI AT 28 DAYS.\n"
            "2. REINFORCING: ASTM A615 GRADE 60.\n"
            "3. COORDINATE SLAB PENETRATIONS WITH M-301.\n"
        ),
    },
    {
        "number": "M-301", "title": "FIRST FLOOR HVAC PLAN", "rev": "1",
        "body": (
            "FIRST FLOOR HVAC PLAN  SCALE: 1/8\" = 1'-0\"\n\n"
            "EQUIPMENT SCHEDULE\n"
            "RTU-1   ROOFTOP UNIT   12.5 TON   480V/3PH\n"
            "EF-1    EXHAUST FAN    800 CFM    120V/1PH\n\n"
            "GENERAL NOTES\n"
            "1. MAIN SUPPLY DUCT 24x12 ABOVE CORRIDOR 105 CEILING.\n"
            "2. VERIFY CLEARANCE AT STRUCTURAL BEAMS, SEE S-201.\n"
            "3. DIFFUSER LAYOUT IN EXAM ROOMS PER A-101.\n"
        ),
    },
]

PAGE_W, PAGE_H = 1224, 792  # ANSI D-ish landscape, points


def build(out_path: Path) -> None:
    doc = fitz.open()
    for s in SHEETS:
        page = doc.new_page(width=PAGE_W, height=PAGE_H)
        # Sheet border
        page.draw_rect(fitz.Rect(20, 20, PAGE_W - 20, PAGE_H - 20), width=1.5)
        # Body content
        page.insert_textbox(
            fitz.Rect(50, 50, PAGE_W * 0.6, PAGE_H - 60),
            s["body"], fontsize=11, fontname="cour",
        )
        # Title block — bottom right corner, like real drawings
        tb = fitz.Rect(PAGE_W * 0.72, PAGE_H * 0.70, PAGE_W - 25, PAGE_H - 25)
        page.draw_rect(tb, width=1.2)
        page.insert_textbox(
            fitz.Rect(tb.x0 + 12, tb.y0 + 10, tb.x1 - 10, tb.y1 - 10),
            (
                "RIVERSIDE MEDICAL OFFICE BUILDING\n"
                "MERIDIAN CONSTRUCTION GROUP\n\n"
                f"{s['title']}\n\n"
                f"SCALE: AS NOTED    DATE: 06/01/2026\n"
                f"DRAWN: JT   CHECKED: RK\n"
                f"REV: {s['rev']}\n\n"
                f"{s['number']}"
            ),
            fontsize=10, fontname="helv",
        )
        # Big sheet number, bottom-right of title block (drafting convention)
        page.insert_text(
            fitz.Point(tb.x1 - 110, tb.y1 - 18), s["number"],
            fontsize=22, fontname="hebo",
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    doc.close()
    print(f"Wrote {len(SHEETS)}-sheet drawing set -> {out_path}")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sample_data/riverside_drawings.pdf")
    build(target)
