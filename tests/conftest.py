import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


TEST_DB = Path(__file__).parent / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["APP_PROFILE"] = "local"
os.environ["LOCAL_AUTH_ENABLED"] = "true"
os.environ["EAGER_JOBS"] = "true"

from governed_evidence.api import app  # noqa: E402
from governed_evidence.database import Base, engine  # noqa: E402


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(engine)
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def assessor_headers():
    return {"X-Tenant-ID": "tenant-demo", "X-User-ID": "assessor-demo"}


@pytest.fixture
def steward_headers():
    return {"X-Tenant-ID": "tenant-demo", "X-User-ID": "steward-demo"}
