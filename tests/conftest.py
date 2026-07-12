import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


TEST_DB = Path(__file__).parent / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["APP_PROFILE"] = "local"
os.environ["LOCAL_AUTH_ENABLED"] = "true"
os.environ["EAGER_JOBS"] = "true"
os.environ["S3_BUCKET"] = ""
os.environ["ARCHIVE_BUCKET"] = ""
os.environ["SQS_QUEUE_URL"] = ""
os.environ["AWS_ENDPOINT_URL"] = ""
# Do not mask provider credentials here. Settings loads the developer's .env and
# resolves LLM_PROVIDER=auto to OpenAI when OPENAI_API_KEY is available, with the
# deterministic fake provider as the no-credential fallback.
os.environ["LLM_PROVIDER"] = "auto"
os.environ["LLM_PROFILE"] = "auto"
os.environ["ADMIN_CONTEXT_SIGNING_SECRET"] = "local-admin-context-secret-not-for-production"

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
