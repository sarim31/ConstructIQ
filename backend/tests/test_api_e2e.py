"""End-to-end API flow: create project -> upload PDF -> sheets -> search -> ask."""


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["ai_provider"] == "mock"


def test_full_flow(client, sample_pdf):
    # Create project
    r = client.post("/api/projects", json={"name": "Riverside Medical"})
    assert r.status_code == 201
    project_id = r.json()["id"]

    # Duplicate name rejected
    assert client.post("/api/projects", json={"name": "Riverside Medical"}).status_code == 409

    # Upload drawing set
    with sample_pdf.open("rb") as f:
        r = client.post(
            f"/api/projects/{project_id}/drawings",
            files={"file": ("riverside.pdf", f, "application/pdf")},
        )
    assert r.status_code == 201, r.text
    drawing = r.json()
    assert drawing["page_count"] == 6

    # Sheets extracted with correct metadata
    r = client.get(f"/api/drawings/{drawing['id']}/sheets")
    sheets = r.json()
    assert len(sheets) == 6
    by_number = {s["sheet_number"]: s for s in sheets}
    assert "A-101" in by_number
    assert by_number["A-101"]["discipline"] == "Architectural"
    assert by_number["A-101"]["revision"] == "5"
    assert by_number["S-201"]["discipline"] == "Structural"
    assert by_number["M-301"]["discipline"] == "Mechanical"

    # Full-text search finds the door schedule
    r = client.get("/api/search", params={"q": "door schedule", "project_id": project_id})
    assert r.status_code == 200
    hits = r.json()
    assert hits, "expected search hits for 'door schedule'"
    hit_numbers = {h["sheet"]["sheet_number"] for h in hits}
    assert "A-601" in hit_numbers

    # Plain-English ask (mock provider returns extractive answer with sources)
    r = client.post(
        f"/api/projects/{project_id}/ask",
        json={"question": "What is the fire rating of door 101A?"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["provider"] == "mock"
    assert body["sources"], "ask should return source sheets"
    assert "101A" in body["answer"] or "90 MIN" in body["answer"]


def test_non_pdf_rejected(client):
    r = client.post("/api/projects", json={"name": "Other Job"})
    pid = r.json()["id"]
    r = client.post(
        f"/api/projects/{pid}/drawings",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert r.status_code == 422
