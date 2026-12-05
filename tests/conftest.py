import os
from typing import Any

# Set a test-only secret before importing application/security.
os.environ["JWT_SECRET"] = "test-only-secret-not-for-deployment-123456789"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from application import create_app
from database import get_db
from datetime import datetime, timedelta, timezone


@pytest.fixture
def app_factory(tmp_path):
    # Each test receives a different temporary directory and database.
    engine = create_engine(
        f"sqlite:///{tmp_path / 'piazza_test.db'}",
        connect_args={"check_same_thread": False},
    )
    sessions = sessionmaker(bind=engine)
    apps = []

    def make_app():
        app = create_app(engine)

        def override_db():
            with sessions() as session:
                yield session

        app.dependency_overrides[get_db] = override_db
        app.dependency_overrides[clock] = clock
        apps.append(app)
        return app

    yield make_app
    for app in apps:
        app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def client(app_factory):
    with TestClient(app_factory()) as test_client:
        yield test_client


@pytest.fixture
def test_users():
    return {
        "Olga": {"name": "Olga", "email": "olga@example.com", "password": "password1"},
        "Nick": {"name": "Nick", "email": "nick@example.com", "password": "password2"},
        "Mary": {"name": "Mary", "email": "mary@example.com", "password": "password3"},
        "Nestor": {
            "name": "Nestor",
            "email": "nestor@example.com",
            "password": "password4",
        },
    }

class TestClock:
    def __init__(self, start: datetime) -> None:
        self.current = start
    def __call__(self) -> datetime:
        return self.current
    def advance(self, **kwargs):
        self.current += timedelta(**kwargs)

@pytest.fixture
def clock():
    return TestClock(datetime(2026, 12, 4, 9, 0, 0, tzinfo=timezone.utc))
