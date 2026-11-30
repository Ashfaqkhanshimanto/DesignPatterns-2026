"""Shared fixtures for the Phase 14 integration suite.

Each test runs inside one outer transaction that is rolled back at the end,
so the suite leaves no rows behind. Point ``DATABASE_URL`` at a dedicated
test database when you have one (see the README's Phase 14 section).
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from infrastructure.persistence.session import engine, get_db
from main import app


@pytest.fixture
def db():
    with engine.connect() as connection:
        transaction = connection.begin()

        session = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
        )

        try:
            yield session
        finally:
            session.close()
            transaction.rollback()


@pytest.fixture
def client(db):
    previous_override = app.dependency_overrides.get(get_db)

    def test_get_db():
        yield db

    app.dependency_overrides[get_db] = test_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override
