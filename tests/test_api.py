import httpx
import pytest
from fastapi.testclient import TestClient

from app import main


@pytest.fixture
def client():
    main.index.__init__()
    main.app.dependency_overrides = {main.get_llm: lambda: None}
    with TestClient(main.app) as c:
        yield c
    main.app.dependency_overrides.clear()


def test_upload_and_ask_extractive(client):
    r = client.put("/documents/tls.md", content=b"Certificates expire after the notAfter date.")
    assert r.json() == {"name": "tls.md", "passages": 1}
    r = client.post("/ask", json={"question": "when do certificates expire"})
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "extractive"
    assert body["sources"] == [{"id": 1, "source": "tls.md", "text": "Certificates expire after the notAfter date."}]
    assert client.get("/health").json()["passages"] == 1


def test_ask_uses_llm(client):
    main.app.dependency_overrides[main.get_llm] = lambda: lambda messages: "Answer [1]"
    client.put("/documents/a.md", content=b"Kafka replicates partitions.")
    body = client.post("/ask", json={"question": "kafka"}).json()
    assert body["answer"] == "Answer [1]" and body["mode"] == "generative"


def test_llm_failure_returns_502(client):
    def broken(messages):
        raise httpx.ConnectError("down")

    main.app.dependency_overrides[main.get_llm] = lambda: broken
    client.put("/documents/a.md", content=b"Kafka replicates partitions.")
    assert client.post("/ask", json={"question": "kafka"}).status_code == 502


@pytest.mark.parametrize("name", ["..%2Fetc", "a b", "x" * 101])
def test_rejects_bad_document_names(client, name):
    assert client.put(f"/documents/{name}", content=b"x").status_code in (404, 422)


def test_rejects_large_and_non_utf8_documents(client):
    assert client.put("/documents/big", content=b"a" * (main.MAX_DOCUMENT_BYTES + 1)).status_code == 413
    assert client.put("/documents/bin", content=b"\xff\xfe").status_code == 400


def test_validates_question(client):
    assert client.post("/ask", json={"question": ""}).status_code == 422
    assert client.post("/ask", json={"question": "x", "k": 50}).status_code == 422
