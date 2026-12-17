from fastapi.testclient import TestClient

from app.main import app


def test_gate_page():
    r = TestClient(app).get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "PRESENT TICKET" in r.text
