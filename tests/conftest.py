"""Testler ağa çıkmaz: Open Library'nin gerçek kayıtlarından kısaltılmış
yanıtlar, gerçek servisteki gibi /isbn/ -> /books/ yönlendirmesiyle verilir."""
import functools

import httpx
import pytest

from library import Library

FOX = "9780140328721"        # Fantastic Mr. Fox
ORWELL = "9780451524935"     # 1984: baskı kaydında yazar yok, eser kaydında var
MISSING = "9789750000003"    # geçerli ISBN, sahte serviste kaydı yok

REDIRECTS = {
    f"/isbn/{FOX}.json": "/books/OL7353617M.json",
    f"/isbn/{ORWELL}.json": "/books/OL62592264M.json",
}
RECORDS = {
    "/books/OL7353617M.json": {
        "title": "Fantastic Mr. Fox",
        "authors": [{"key": "/authors/OL34184A"}],
        "works": [{"key": "/works/OL45804W"}],
    },
    "/books/OL62592264M.json": {"title": "1984", "works": [{"key": "/works/OL1168083W"}]},
    "/works/OL1168083W.json": {
        "title": "1984",
        "authors": [{"author": {"key": "/authors/OL118077A"}}],
    },
    "/authors/OL34184A.json": {"name": "Roald Dahl"},
    "/authors/OL118077A.json": {"name": "George Orwell"},
}


class FakeOpenLibrary:
    def __init__(self):
        self.requests = []
        self.failing = ()  # bu öneklerle başlayan adresler 503 döndürür

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        self.requests.append(path)
        if any(path.startswith(prefix) for prefix in self.failing):
            return httpx.Response(503)
        if path in REDIRECTS:
            return httpx.Response(302, headers={"Location": REDIRECTS[path]})
        if path in RECORDS:
            return httpx.Response(200, json=RECORDS[path])
        return httpx.Response(404)


@pytest.fixture
def openlibrary(monkeypatch):
    fake = FakeOpenLibrary()
    client = functools.partial(httpx.Client, transport=httpx.MockTransport(fake))
    monkeypatch.setattr("services.openlibrary_client.httpx.Client", client)
    return fake


@pytest.fixture
def library(tmp_path, openlibrary):
    return Library(tmp_path / "library.json")
