from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_gate_page():
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "Ready to scan" in r.text


def test_qr_reader_library_is_served():
    r = client.get("/static/jsQR.js")
    assert r.status_code == 200
    assert "jsQR" in r.text
