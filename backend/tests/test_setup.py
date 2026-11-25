from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from test_auth import sqlite_database as sqlite_database

from app.core.config import get_settings
from app.main import create_app
from app.modules.users.repositories import UserRepository

CODE = "isolated-setup-code-at-least-32-characters"


def account(email="owner@example.com", code=CODE):
    return {
        "name": "Responsável",
        "email": email,
        "password": "test-password-at-least-12",
        "setup_code": code,
    }


def test_setup_requires_code_and_closes_after_first_admin(sqlite_database, monkeypatch):
    monkeypatch.setenv("BOOTSTRAP_TOKEN", CODE)
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        assert client.get("/auth/setup").json() == {"available": True}
        assert client.post("/auth/setup", json=account(code="x" * 40)).status_code == 403
        first = client.post("/auth/setup", json=account())
        assert first.status_code == 201 and first.json()["role"] == "admin"
        assert "password" not in first.text and CODE not in first.text
        assert client.get("/auth/setup").json() == {"available": False}
        assert client.post("/auth/setup", json=account("second@example.com")).status_code == 409


def test_setup_disabled_without_configuration(sqlite_database, monkeypatch):
    monkeypatch.delenv("BOOTSTRAP_TOKEN", raising=False)
    get_settings.cache_clear()
    with TestClient(create_app()) as client:
        assert client.get("/auth/setup").json() == {"available": False}
        assert client.post("/auth/setup", json=account()).status_code == 403


def test_simultaneous_initial_accounts_create_only_one_admin(sqlite_database, monkeypatch):
    monkeypatch.setenv("BOOTSTRAP_TOKEN", CODE)
    get_settings.cache_clear()

    def create(index):
        with TestClient(create_app()) as client:
            return client.post("/auth/setup", json=account(f"owner{index}@example.com")).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(create, range(2)))
    assert sorted(outcomes) == [201, 409]
    with Session(sqlite_database) as session:
        assert UserRepository(session).has_admin()
