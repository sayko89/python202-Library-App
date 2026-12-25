import os

import pytest

from conftest import FOX, MISSING, ORWELL
from services.openlibrary_client import OpenLibraryClient, OpenLibraryError


def test_follows_redirect(openlibrary):
    info = OpenLibraryClient.fetch_book_info(FOX)
    assert info == {"title": "Fantastic Mr. Fox", "authors": "Roald Dahl"}
    assert "/books/OL7353617M.json" in openlibrary.requests


def test_author_comes_from_work_when_edition_has_none(openlibrary):
    assert OpenLibraryClient.fetch_book_info(ORWELL)["authors"] == "George Orwell"


def test_missing_book_returns_none(openlibrary):
    assert OpenLibraryClient.fetch_book_info(MISSING) is None


def test_service_error_is_not_reported_as_missing(openlibrary):
    openlibrary.failing = ("/isbn/",)
    with pytest.raises(OpenLibraryError):
        OpenLibraryClient.fetch_book_info(FOX)


def test_author_error_does_not_lose_the_book(openlibrary):
    openlibrary.failing = ("/authors/",)
    assert OpenLibraryClient.fetch_book_info(FOX) == {"title": "Fantastic Mr. Fox", "authors": ""}


@pytest.mark.skipif(not os.getenv("OPENLIBRARY_LIVE"), reason="live test: set OPENLIBRARY_LIVE=1")
def test_live_service():
    assert OpenLibraryClient.fetch_book_info(FOX)["title"] == "Fantastic Mr. Fox"
