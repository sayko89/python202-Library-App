import os

import pytest

from conftest import FOX, MISSING, ORWELL
from services.openlibrary_client import OpenLibraryClient, OpenLibraryError


def test_follows_redirect(openlibrary):
    info = OpenLibraryClient.fetch_book_info(FOX)
    assert info == {
        "title": "Fantastic Mr. Fox", "authors": "Roald Dahl", "year": 1988, "pages": 96,
    }
    assert "/books/OL7353617M.json" in openlibrary.requests


def test_author_comes_from_work_when_edition_has_none(openlibrary):
    assert OpenLibraryClient.fetch_book_info(ORWELL)["authors"] == "George Orwell"


@pytest.mark.parametrize("text, year", [
    ("October 1, 1988", 1988), ("2003", 2003), ("1999-05-01", 1999),
    ("19880101", None), ("unknown", None), ("", None), (None, None),
])
def test_year_from_free_text(text, year):
    assert OpenLibraryClient._year(text) == year


def test_missing_book_returns_none(openlibrary):
    assert OpenLibraryClient.fetch_book_info(MISSING) is None


def test_service_error_is_not_reported_as_missing(openlibrary):
    openlibrary.failing = ("/isbn/",)
    with pytest.raises(OpenLibraryError):
        OpenLibraryClient.fetch_book_info(FOX)


def test_author_error_does_not_lose_the_book(openlibrary):
    openlibrary.failing = ("/authors/",)
    info = OpenLibraryClient.fetch_book_info(FOX)
    assert (info["title"], info["authors"]) == ("Fantastic Mr. Fox", "")


@pytest.mark.skipif(not os.getenv("OPENLIBRARY_LIVE"), reason="live test: set OPENLIBRARY_LIVE=1")
def test_live_service():
    assert OpenLibraryClient.fetch_book_info(FOX)["title"] == "Fantastic Mr. Fox"
