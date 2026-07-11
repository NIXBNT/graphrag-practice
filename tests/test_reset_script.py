from __future__ import annotations

import json
import os
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/reset-environment.sh"


def test_reset_script_sends_single_completed_contract_request() -> None:
    received: list[dict[str, Any]] = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers["Content-Length"]))
            received.append({"path": self.path, "headers": dict(self.headers), "body": json.loads(body)})
            response = json.dumps(
                {
                    "id": "job-reset-1",
                    "tenant_id": "tenant-demo",
                    "kind": "environment_reset",
                    "status": "completed",
                    "progress": 100,
                    "result": {
                        "archived_generation_id": "generation-old",
                        "archive_uri": "s3://restricted/archive.json",
                        "archive_hash": "a" * 64,
                        "environment_generation_id": "generation-new",
                    },
                    "error": None,
                    "correlation_id": "correlation-1",
                }
            ).encode()
            self.send_response(202)
            self.send_header("Content-Type", "application/json")
            self.send_header("X-Correlation-ID", "correlation-1")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        env = os.environ | {
            "APPLICATION_URL": f"http://127.0.0.1:{server.server_port}",
            "ALLOW_INSECURE_LOCAL_RESET": "true",
            "ADMIN_BEARER_TOKEN": "test-token-never-logged",
            "TENANT_ID": "tenant-demo",
            "RESET_IDEMPOTENCY_KEY": "reset-CHG-1042-2026.07.1",
            "ADMIN_REASON": "CHG-1042 approved demonstration refresh",
            "CORPUS_RELEASE": "2026.07.1",
            "CONFIRM_RESET": "RESET MOCK ENVIRONMENT",
        }
        result = subprocess.run([SCRIPT], cwd=ROOT, env=env, text=True, capture_output=True, check=False)
    finally:
        server.shutdown()
        thread.join()
        server.server_close()

    assert result.returncode == 0, result.stderr
    assert "status=completed" not in result.stdout  # Script emits concise verified identifiers, not the response body.
    assert "job_id=job-reset-1" in result.stdout
    assert "correlation_id=correlation-1" in result.stdout
    assert "test-token-never-logged" not in result.stdout + result.stderr
    assert len(received) == 1
    request = received[0]
    assert request["path"] == "/api/v1/admin/environment-reset"
    assert request["body"] == {"confirmation": "RESET MOCK ENVIRONMENT"}
    headers = {key.lower(): value for key, value in request["headers"].items()}
    assert headers["authorization"] == "Bearer test-token-never-logged"
    assert headers["x-tenant-id"] == "tenant-demo"
    assert headers["idempotency-key"] == "reset-CHG-1042-2026.07.1"
    assert headers["x-admin-reason"] == "CHG-1042 approved demonstration refresh"
    assert headers["x-corpus-release"] == "2026.07.1"


def test_reset_script_rejects_inexact_confirmation_before_network() -> None:
    env = os.environ | {
        "APPLICATION_URL": "https://127.0.0.1:1",
        "ADMIN_BEARER_TOKEN": "test-token-never-logged",
        "TENANT_ID": "tenant-demo",
        "RESET_IDEMPOTENCY_KEY": "reset-CHG-1042-2026.07.1",
        "ADMIN_REASON": "CHG-1042 approved demonstration refresh",
        "CORPUS_RELEASE": "2026.07.1",
        "CONFIRM_RESET": "RESET-MOCK-ENVIRONMENT",
    }
    result = subprocess.run([SCRIPT], cwd=ROOT, env=env, text=True, capture_output=True, check=False)
    assert result.returncode == 2
    assert "exact required phrase" in result.stderr
    assert "test-token-never-logged" not in result.stdout + result.stderr
