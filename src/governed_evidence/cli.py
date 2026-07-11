import uvicorn

from governed_evidence.config import get_settings


def api() -> None:
    settings = get_settings()
    uvicorn.run("governed_evidence.api:app", host="0.0.0.0", port=settings.api_port)
