
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine import make_url

import app.models
from app.config import settings
from app.database import Base, get_db
from app.main import app


@pytest.fixture(scope="session")
def test_engine():
    # Always use the separate test database.
    test_url = make_url(settings.database_url).set(
        database="notes_test"
    )

    engine = create_engine(
        test_url,
        pool_pre_ping=True,
    )

    # Prepare a clean test database.
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    yield engine

    engine.dispose()


@pytest.fixture
def client(test_engine):
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def create_user(client):
    def _create_user():
        email = f"test_{uuid.uuid4().hex}@example.com"
        password = "TestPassword123!"

        # Register a new user.
        register_response = client.post(
            "/auth/register",
            json={
                "email": email,
                "name": "Test User",
                "password": password,
            },
        )

        assert register_response.status_code == 201

        # Log in to obtain a JWT token.
        login_response = client.post(
            "/auth/login",
            data={
                "username": email,
                "password": password,
            },
        )

        assert login_response.status_code == 200

        token = login_response.json()["access_token"]

        return {
            "email": email,
            "headers": {
                "Authorization": f"Bearer {token}"
            },
        }

    return _create_user
