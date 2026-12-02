from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


class FakeAnswer:
    def __init__(self, status_code):
        self.status_code = status_code


def fake_ticket_service(status_code):
    return lambda url, timeout: FakeAnswer(status_code)


def test_valid(monkeypatch):
    monkeypatch.setattr(main.httpx, "post", fake_ticket_service(200))
    assert client.post("/validate", json={"code": "abc"}).json() == {"result": "VALID"}


def test_already_used(monkeypatch):
    monkeypatch.setattr(main.httpx, "post", fake_ticket_service(409))
    assert client.post("/validate", json={"code": "abc"}).json() == {"result": "ALREADY_USED"}


def test_not_found(monkeypatch):
    monkeypatch.setattr(main.httpx, "post", fake_ticket_service(404))
    assert client.post("/validate", json={"code": "abc"}).json() == {"result": "NOT_FOUND"}
