"""Runs the real backend on a new PostgreSQL database. Only the BERT model is left out.

The new database is created next to the one in DATABASE_URL (or backend/.env) and deleted again
afterwards, so the real tickets are never touched.

Run from SystemCode:  python -m pytest tests/backend_tests
"""

import os
import sys
import uuid
from types import ModuleType

import pytest

BACKEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "backend")
sys.path.insert(0, BACKEND_DIR)

try:
    # Imported here and not in a fixture, because the ticket routing tests set another DATABASE_URL
    from app import database
    from fastapi.testclient import TestClient
except (ImportError, RuntimeError):  # RuntimeError is what it raises without httpx
    database = None

@pytest.fixture(scope="session")
def app():
    """The backend, started on its own empty database."""
    if database is None:
        pytest.skip("install the backend requirements and httpx to run the backend tests")
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import OperationalError

    name = f"itms_test_{uuid.uuid4().hex[:8]}"
    server = create_engine(database.engine.url, isolation_level="AUTOCOMMIT")
    try:
        with server.connect() as connection:
            connection.execute(text(f"CREATE DATABASE {name}"))
    except OperationalError as error:
        pytest.skip(f"the backend tests need PostgreSQL: {error.orig}")

    try:
        database.engine = create_engine(database.engine.url.set(database=name))
        database.SessionLocal.configure(bind=database.engine)
        model = ModuleType("classifier.prediction_utils")
        model.get_category_subcategory_resolutions = lambda description: {}
        with pytest.MonkeyPatch.context() as patch:
            patch.setitem(sys.modules, "classifier.prediction_utils", model)
            from main import app
        yield app
    finally:
        database.engine.dispose()
        with server.connect() as connection:
            connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
        server.dispose()

@pytest.fixture
def empty_tables(app):
    """Clears up after a test, so that every test starts with an empty database."""
    yield
    from sqlalchemy import text
    tables = ", ".join(table.name for table in database.Base.metadata.sorted_tables)
    with database.engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))

@pytest.fixture
def db_session(empty_tables):
    session = database.SessionLocal()
    yield session
    session.close()

@pytest.fixture
def client(app, empty_tables):
    with TestClient(app) as test_client:
        yield test_client
