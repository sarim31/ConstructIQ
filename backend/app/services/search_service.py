"""Full-text search over sheet content.

SQLite: FTS5 MATCH with bm25 ranking + built-in snippet().
Other dialects (Postgres): ILIKE fallback — functional, upgradeable to tsvector.
"""
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import Sheet


def _fts_query(raw: str) -> str:
    """Sanitize user input into an FTS5 query: bare terms, implicit AND."""
    terms = [t for t in "".join(c if c.isalnum() else " " for c in raw).split() if t]
    return " ".join(terms)


def search_sheets(db: Session, query: str, project_id: int | None = None, limit: int = 20):
    """Returns list of (Sheet, snippet) tuples, best match first."""
    if db.get_bind().dialect.name == "sqlite":
        fts = _fts_query(query)
        if not fts:
            return []
        sql = """
            SELECT s.id, snippet(sheets_fts, 0, '<b>', '</b>', '…', 12) AS snip
            FROM sheets_fts
            JOIN sheets s ON s.id = sheets_fts.rowid
            JOIN drawings d ON d.id = s.drawing_id
            WHERE sheets_fts MATCH :q
              AND (:pid IS NULL OR d.project_id = :pid)
            ORDER BY bm25(sheets_fts)
            LIMIT :lim
        """
        rows = db.execute(text(sql), {"q": fts, "pid": project_id, "lim": limit}).all()
        if not rows and " " in fts:
            # Natural-language queries (e.g. "what is the fire rating of door
            # 101A") rarely match every term; retry as OR and let bm25 rank.
            loose = " OR ".join(fts.split())
            rows = db.execute(text(sql), {"q": loose, "pid": project_id, "lim": limit}).all()
        sheets = {s.id: s for s in db.query(Sheet).filter(Sheet.id.in_([r.id for r in rows]))}
        return [(sheets[r.id], r.snip) for r in rows if r.id in sheets]

    # Fallback: ILIKE substring match
    q = db.query(Sheet).filter(Sheet.text_content.ilike(f"%{query}%"))
    if project_id is not None:
        from app.models import Drawing

        q = q.join(Drawing).filter(Drawing.project_id == project_id)
    results = []
    for sheet in q.limit(limit):
        idx = sheet.text_content.lower().find(query.lower())
        start = max(0, idx - 60)
        results.append((sheet, "…" + sheet.text_content[start : idx + 100] + "…"))
    return results
