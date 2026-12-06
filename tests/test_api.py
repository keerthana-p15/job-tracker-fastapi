import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(bind=engine, autoflush=False)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def auth_headers(client, username="alice", password="secret123"):
    client.post("/auth/register", json={"username": username, "password": password})
    token = client.post("/auth/login", data={"username": username, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_register_duplicate_username(client):
    client.post("/auth/register", json={"username": "bob", "password": "secret123"})
    r = client.post("/auth/register", json={"username": "bob", "password": "secret123"})
    assert r.status_code == 409


def test_login_wrong_password(client):
    client.post("/auth/register", json={"username": "bob", "password": "secret123"})
    r = client.post("/auth/login", data={"username": "bob", "password": "wrong"})
    assert r.status_code == 401


def test_requires_auth(client):
    assert client.get("/applications").status_code == 401


def test_crud_flow(client):
    h = auth_headers(client)
    r = client.post("/applications", json={"company": "Wipro PARI", "role": "Python Intern"}, headers=h)
    assert r.status_code == 201
    app_id = r.json()["id"]
    assert r.json()["status"] == "APPLIED"

    r = client.put(f"/applications/{app_id}", json={"status": "INTERVIEW"}, headers=h)
    assert r.json()["status"] == "INTERVIEW"

    assert len(client.get("/applications?q=wipro", headers=h).json()) == 1
    assert client.get("/applications?status_filter=OFFER", headers=h).json() == []
    assert client.get("/applications/stats", headers=h).json()["INTERVIEW"] == 1

    assert client.delete(f"/applications/{app_id}", headers=h).status_code == 204
    assert client.get(f"/applications/{app_id}", headers=h).status_code == 404


def test_user_data_isolation(client):
    h1 = auth_headers(client, "alice")
    h2 = auth_headers(client, "bob")
    app_id = client.post("/applications", json={"company": "X", "role": "Y"}, headers=h1).json()["id"]
    assert client.get(f"/applications/{app_id}", headers=h2).status_code == 404
    assert client.get("/applications", headers=h2).json() == []


def test_validation_error(client):
    h = auth_headers(client)
    r = client.post("/applications", json={"company": "", "role": "Dev"}, headers=h)
    assert r.status_code == 422
