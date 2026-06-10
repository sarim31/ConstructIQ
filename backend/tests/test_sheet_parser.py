"""Unit tests for title-block metadata extraction."""
from app.services.sheet_parser import parse_sheet


def test_sheet_number_from_corner_preferred_over_body_references():
    body = "GENERAL NOTES\n1. SEE A-601 FOR DOOR SCHEDULE.\n2. SEE S-201."
    corner = "FIRST FLOOR PLAN\nREV: 5\nA-101"
    meta = parse_sheet(body + corner, corner)
    assert meta.sheet_number == "A-101"
    assert meta.discipline == "Architectural"
    assert meta.revision == "5"


def test_unhyphenated_sheet_number_normalized():
    meta = parse_sheet("", "HVAC PLAN\nM301\nREV 2")
    assert meta.sheet_number == "M-301"
    assert meta.discipline == "Mechanical"


def test_title_is_longest_uppercase_line_excluding_noise():
    corner = (
        "RIVERSIDE MEDICAL OFFICE BUILDING\n"
        "FOUNDATION PLAN\n"
        "SCALE: AS NOTED\n"
        "REV: 2\n"
        "S-201"
    )
    meta = parse_sheet(corner, corner)
    assert meta.title == "RIVERSIDE MEDICAL OFFICE BUILDING"
    assert meta.sheet_number == "S-201"


def test_no_metadata_returns_none_fields():
    meta = parse_sheet("just some lowercase narrative text", "")
    assert meta.sheet_number is None
    assert meta.discipline is None


def test_highest_numeric_revision_wins():
    corner = "REV: 1\nREV: 4\nREV: 2\nA-101"
    meta = parse_sheet(corner, corner)
    assert meta.revision == "4"
