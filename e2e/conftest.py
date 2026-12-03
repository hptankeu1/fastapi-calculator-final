"""Playwright E2E fixtures.

If BASE_URL is set (as in CI), tests run against that server.
Otherwise a uvicorn server is started automatically against DATABASE_URL.
"""
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_for(url: str, timeout: float = 30) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.5)
    raise RuntimeError(f"Server did not become ready at {url}")


@pytest.fixture(scope="session")
def base_url():
    env_url = os.getenv("BASE_URL")
    if env_url:
        _wait_for(f"{env_url.rstrip('/')}/health")
        yield env_url.rstrip("/")
        return

    port = _free_port()
    env = {
        **os.environ,
        "DATABASE_URL": os.getenv(
            "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/fastapi_db"
        ),
    }
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
         "--port", str(port)],
        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_for(f"{url}/health")
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)
