import json

import pytest

from book import Book
from conftest import FOX, MISSING, ORWELL
from library import BookExistsError, BookNotFoundError, Library


def test_added_book_is_still_there_after_reopening(library):
    library.add_book(FOX)
    assert Library(library.filename).list_books() == [Book("Fantastic Mr. Fox", "Roald Dahl", FOX, 1988, 96)]


def test_same_book_with_isbn10_is_a_duplicate(library):
    library.add_book(FOX)
    with pytest.raises(BookExistsError):
        library.add_book("0-14-032872-6")
    assert len(library.list_books()) == 1


def test_missing_book_is_not_saved(library):
    with pytest.raises(BookNotFoundError):
        library.add_book(MISSING)
    assert library.list_books() == []


def test_unknown_author(library, openlibrary):
    openlibrary.failing = ("/authors/",)
    assert library.add_book(FOX).author == "Unknown author"


def test_remove_book(library):
    library.add_book(FOX)
    library.remove_book("978-0-14-032872-1")
    assert Library(library.filename).list_books() == []
    with pytest.raises(BookNotFoundError):
        library.remove_book(FOX)


def test_search_by_title_and_author(library):
    library.add_book(FOX)
    library.add_book(ORWELL)
    library.books.append(Book("İSTANBUL HATIRASI", "Ahmet Ümit", "old-record"))
    assert [b.isbn for b in library.search_books("orwell")] == [ORWELL]
    assert [b.isbn for b in library.search_books("FOX")] == [FOX]
    assert [b.isbn for b in library.search_books("istanbul hatırası")] == ["old-record"]
    assert library.search_books("tolstoy") == []


def test_book_with_old_invalid_isbn_can_be_removed(tmp_path):
    path = tmp_path / "library.json"
    path.write_text(json.dumps([{"title": "Old", "author": "A", "isbn": "123"}]), encoding="utf-8")
    library = Library(path)
    library.remove_book("123")
    assert library.list_books() == []


@pytest.mark.parametrize("content", ["{broken", '[{"title": "incomplete"}]', "5"])
def test_broken_file_is_kept_as_backup(tmp_path, content):
    path = tmp_path / "library.json"
    path.write_text(content, encoding="utf-8")
    assert Library(path).list_books() == []
    [backup] = tmp_path.glob("library.json.broken-*")
    assert backup.read_text(encoding="utf-8") == content


def test_file_from_older_version_still_opens(tmp_path):
    path = tmp_path / "library.json"
    path.write_text(json.dumps([{"title": "1984", "author": "George Orwell", "isbn": ORWELL}]))
    assert Library(path).list_books() == [Book("1984", "George Orwell", ORWELL, None, None, "to-read")]


def test_status_is_saved(library):
    library.add_book(FOX)
    library.set_status("0140328726", "finished")
    assert Library(library.filename).find_book(FOX).status == "finished"
    with pytest.raises(ValueError):
        library.set_status(FOX, "burned")
    with pytest.raises(BookNotFoundError):
        library.set_status(ORWELL, "reading")


def test_add_manually(library, openlibrary):
    book = library.add_manually(MISSING, "  My Book ", " ")
    assert book == Book("My Book", "Unknown author", MISSING)
    assert openlibrary.requests == []
    with pytest.raises(BookExistsError):
        library.add_manually(MISSING, "Again")
    with pytest.raises(ValueError):
        library.add_manually(FOX, "  ")


def test_stats(library):
    assert library.stats()["total"] == 0
    library.add_book(FOX)
    library.add_book(ORWELL)
    library.add_manually(MISSING, "My Book")
    library.set_status(FOX, "finished")
    library.set_status(ORWELL, "finished")
    assert library.stats() == {
        "total": 3,
        "by_status": {"to-read": 1, "reading": 0, "finished": 2},
        "pages_read": 96,
        "finished_without_page_count": 1,
    }
