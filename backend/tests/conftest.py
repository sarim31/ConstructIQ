"""Test fixtures.

Env vars are set BEFORE importing the app, because app.database builds the
engine at import time from Settings. Each test session gets a throwaway
SQLite file and storage dir.
"""
import os
import sys
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="constructiq_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["STORAGE_DIR"] = f"{_tmp}/storage"
os.environ.pop("ANTHROPIC_API_KEY", None)  # force mock provider in tests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:  # context manager triggers lifespan/init_db
        yield c


@pytest.fixture(scope="session")
def sample_pdf(tmp_path_factory) -> Path:
    """Build the demo drawing set once per test session."""
    scripts_dir = Path(__file__).resolve().parents[2] / "scripts"
    sys.path.insert(0, str(scripts_dir))
    import generate_sample_pdf

    out = tmp_path_factory.mktemp("pdf") / "riverside.pdf"
    generate_sample_pdf.build(out)
    return out
