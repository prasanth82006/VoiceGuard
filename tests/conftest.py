"""Shared Pytest fixtures using mongomock for isolated, reproducible testing."""

import mongomock
import pytest
from fastapi.testclient import TestClient

from src.database.connection import get_db, mongo_manager
from src.database.indexes import ensure_indexes
from src.main import app
from src.policies.policy_manager import PolicyManager


@pytest.fixture()
def mock_db():
    """Provide a fresh isolated mongomock database with indexes and default policies."""
    client = mongomock.MongoClient()
    db = client["voiceguard_test"]
    ensure_indexes(db)
    PolicyManager(db).seed_default_policies()
    mongo_manager.set_database(db)
    yield db
    client.close()


@pytest.fixture()
def api_client(mock_db):
    """Provide a FastAPI TestClient wired to the isolated mock_db."""
    app.dependency_overrides[get_db] = lambda: mock_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
