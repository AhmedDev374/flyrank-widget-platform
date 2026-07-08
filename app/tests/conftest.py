import os

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_widget_platform.db")
os.environ.setdefault("RATE_LIMIT_MAX_REQUESTS", "3")
os.environ.setdefault("RATE_LIMIT_WINDOW_SECONDS", "60")

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

import app.models  # noqa: F401 -- register models on Base.metadata
from app.database import Base, get_db
from app.main import app
from app.services.rate_limiter import get_rate_limiter

TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="function", autouse=True)
def fresh_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    get_rate_limiter().reset()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def registered_user(client):
    payload = {"email": "owner@example.com", "password": "supersecret123"}
    resp = client.post("/auth/register", json=payload)
    assert resp.status_code == 201
    return payload


@pytest.fixture()
def auth_headers(client, registered_user):
    resp = client.post(
        "/auth/login",
        json={"email": registered_user["email"], "password": registered_user["password"]},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def created_widget(client, auth_headers):
    resp = client.post(
        "/widgets",
        json={
            "name": "Newsletter Popup",
            "active": True,
            "config": {
                "title": "Join our newsletter",
                "description": "Get updates weekly",
                "fields": ["email"],
                "honeypot_field": "hp_website",
            },
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    return resp.json()
