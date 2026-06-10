"""PDF ingestion pipeline.

Flow per uploaded drawing set:
    save file → open with PyMuPDF → for each page:
        extract full text + bottom-right 'title block' region text
        → parse sheet metadata → persist Sheet row (FTS index updates via trigger)

The title-block region is the bottom-right 35% x 35% of the page — drafting
convention places the sheet number/title there, which lets us distinguish a
sheet's own number from cross-references in the drawing body.
"""
import shutil
import uuid
from pathlib import Path

import fitz  # PyMuPDF
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Drawing, Sheet
from app.services.sheet_parser import parse_sheet


def _corner_text(page: "fitz.Page") -> str:
    r = page.rect
    corner = fitz.Rect(
        r.x0 + r.width * 0.65, r.y0 + r.height * 0.65, r.x1, r.y1
    )
    return page.get_text(clip=corner)


def save_upload(file_obj, original_filename: str) -> Path:
    """Persist the uploaded PDF under STORAGE_DIR with a collision-proof name."""
    storage = get_settings().storage_dir
    storage.mkdir(parents=True, exist_ok=True)
    dest = storage / f"{uuid.uuid4().hex}_{Path(original_filename).name}"
    with dest.open("wb") as out:
        shutil.copyfileobj(file_obj, out)
    return dest


def ingest_pdf(db: Session, project_id: int, pdf_path: Path, filename: str) -> Drawing:
    """Parse every page of the PDF into Sheet rows. Returns the Drawing."""
    doc = fitz.open(pdf_path)
    drawing = Drawing(
        project_id=project_id,
        filename=filename,
        file_path=str(pdf_path),
        page_count=doc.page_count,
    )
    db.add(drawing)
    db.flush()  # assigns drawing.id without committing yet

    for page_index in range(doc.page_count):
        page = doc[page_index]
        full_text = page.get_text()
        meta = parse_sheet(full_text, _corner_text(page))
        db.add(
            Sheet(
                drawing_id=drawing.id,
                page_number=page_index + 1,
                sheet_number=meta.sheet_number,
                title=meta.title,
                discipline=meta.discipline,
                revision=meta.revision,
                text_content=full_text,
            )
        )
    doc.close()
    db.commit()
    db.refresh(drawing)
    return drawing
