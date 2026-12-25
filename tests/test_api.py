import pytest
from fastapi.testclient import TestClient

from api import app, get_library
from conftest import FOX, MISSING, ORWELL


@pytest.fixture
def client(library):
    app.dependency_overrides[get_library] = lambda: library
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_starts_empty(client):
    response = client.get("/books")
    assert response.status_code == 200
    assert response.json() == []


def test_add_get_and_delete(client):
    created = client.post("/books", json={"isbn": FOX})
    assert created.status_code == 201
    assert created.json() == {"title": "Fantastic Mr. Fox", "author": "Roald Dahl", "isbn": FOX}
    assert client.get("/books").json() == [created.json()]
    assert client.get(f"/books/{FOX}").json() == created.json()
    assert client.delete(f"/books/{FOX}").status_code == 200
    assert client.delete(f"/books/{FOX}").status_code == 404
    assert client.get(f"/books/{FOX}").status_code == 404


def test_search(client):
    client.post("/books", json={"isbn": FOX})
    client.post("/books", json={"isbn": ORWELL})
    assert [b["title"] for b in client.get("/books", params={"q": "orwell"}).json()] == ["1984"]


def test_error_codes(client, openlibrary):
    assert client.post("/books", json={"isbn": "123"}).status_code == 422
    assert client.post("/books", json={"isbn": MISSING}).status_code == 404
    client.post("/books", json={"isbn": FOX})
    assert client.post("/books", json={"isbn": FOX}).status_code == 409
    openlibrary.failing = ("/isbn/",)
    assert client.post("/books", json={"isbn": ORWELL}).status_code == 502
