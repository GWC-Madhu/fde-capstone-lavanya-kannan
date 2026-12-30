"""Test setup. These values are set before the app is imported, so tests never use real keys or data."""

import os
import tempfile
from pathlib import Path

os.environ["AGENT_API_KEY"] = "agent-key-only-for-tests"
os.environ["ADMIN_API_KEY"] = "admin-key-only-for-tests"
os.environ["CORS_ORIGINS"] = '["http://localhost:3000"]'
os.environ["DATABASE_URL"] = f"sqlite:///{(Path(tempfile.mkdtemp()) / 'test.db').as_posix()}"

import pytest
from fastapi.testclient import TestClient
from sqlmodel import SQLModel

from app.database import engine
from app.main import app


@pytest.fixture
def client():
    """A client with an empty database for each test."""
    SQLModel.metadata.drop_all(engine)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def agent():
    return {"X-API-Key": "agent-key-only-for-tests"}


@pytest.fixture
def admin():
    return {"X-API-Key": "admin-key-only-for-tests"}


@pytest.fixture
def ticket(client, agent):
    """One saved ticket."""
    body = {"title": "Cannot log in", "description": "Blank page", "customer_email": "a@example.com"}
    return client.post("/tickets", json=body, headers=agent).json()
