"""HTTP routes. Thin by design — validation in schemas, logic in services."""
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Drawing, Project, Sheet
from app.schemas import (
    AskRequest,
    AskResponse,
    DrawingOut,
    ProjectCreate,
    ProjectOut,
    SearchHit,
    SheetOut,
)
from app.services.ai import get_ai_provider
from app.services.pdf_ingest import ingest_pdf, save_upload
from app.services.search_service import search_sheets

router = APIRouter(prefix="/api")


# --- Projects -----------------------------------------------------------

@router.post("/projects", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    if db.query(Project).filter(Project.name == payload.name).first():
        raise HTTPException(409, "A project with that name already exists")
    project = Project(name=payload.name)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(Project).order_by(Project.created_at.desc()).all()


# --- Drawings (upload + ingest) -----------------------------------------

@router.post("/projects/{project_id}/drawings", response_model=DrawingOut, status_code=201)
def upload_drawing(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(422, "Only PDF files are accepted")
    path = save_upload(file.file, file.filename)
    try:
        return ingest_pdf(db, project_id, path, file.filename)
    except Exception as exc:  # corrupt/unreadable PDF
        path.unlink(missing_ok=True)
        raise HTTPException(422, f"Could not parse PDF: {exc}") from exc


@router.get("/projects/{project_id}/drawings", response_model=list[DrawingOut])
def list_drawings(project_id: int, db: Session = Depends(get_db)):
    return db.query(Drawing).filter(Drawing.project_id == project_id).all()


@router.get("/drawings/{drawing_id}/sheets", response_model=list[SheetOut])
def list_sheets(drawing_id: int, db: Session = Depends(get_db)):
    if not db.get(Drawing, drawing_id):
        raise HTTPException(404, "Drawing not found")
    return (
        db.query(Sheet)
        .filter(Sheet.drawing_id == drawing_id)
        .order_by(Sheet.page_number)
        .all()
    )


# --- Search & Ask --------------------------------------------------------

@router.get("/search", response_model=list[SearchHit])
def search(
    q: str = Query(min_length=2),
    project_id: int | None = None,
    db: Session = Depends(get_db),
):
    hits = search_sheets(db, q, project_id=project_id)
    return [SearchHit(sheet=SheetOut.model_validate(s), snippet=snip) for s, snip in hits]


@router.post("/projects/{project_id}/ask", response_model=AskResponse)
def ask(project_id: int, payload: AskRequest, db: Session = Depends(get_db)):
    """RAG in miniature: retrieve top sheets via FTS, answer over them."""
    if not db.get(Project, project_id):
        raise HTTPException(404, "Project not found")
    hits = search_sheets(db, payload.question, project_id=project_id, limit=8)
    chunks = [
        f"[Sheet {s.sheet_number or f'page {s.page_number}'} — {s.title or 'untitled'}]\n"
        f"{s.text_content[:1500]}"
        for s, _ in hits
    ]
    provider = get_ai_provider()
    return AskResponse(
        answer=provider.answer(payload.question, chunks),
        provider=provider.name,
        sources=[SheetOut.model_validate(s) for s, _ in hits],
    )
