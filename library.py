import json
import os
import threading
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Union

from book import STATUSES, Book, InvalidISBNError, normalize_isbn
from services.openlibrary_client import OpenLibraryClient

# Use the same file no matter which folder the command is run from.
DEFAULT_FILE = Path(__file__).with_name("library.json")
UNKNOWN_AUTHOR = "Unknown author"


class BookExistsError(Exception):
    """This ISBN is already in the library."""


class BookNotFoundError(Exception):
    """The book is not in the library or not on Open Library."""


def _same_isbn_key(isbn: str) -> str:
    """Key for comparing ISBNs; invalid ones from old files are kept as they are."""
    try:
        return normalize_isbn(isbn)
    except InvalidISBNError:
        return isbn.strip()


def _fold(text: str) -> str:
    """For searching: Turkish I/ı/İ/i count as one letter, so "istanbul" finds "İSTANBUL"."""
    return text.casefold().replace("\u0307", "").replace("ı", "i")


class Library:
    def __init__(self, filename: Union[str, Path] = DEFAULT_FILE):
        self.filename = Path(filename)
        self.books: List[Book] = []
        # FastAPI runs requests in separate threads; this guards the list and the file together.
        self._lock = threading.Lock()
        self.load_books()

    def add_book(self, isbn: str) -> Book:
        """Look the ISBN up on Open Library and save the book."""
        isbn = normalize_isbn(isbn)
        self._check_is_new(isbn)

        info = OpenLibraryClient.fetch_book_info(isbn)
        if info is None:
            raise BookNotFoundError(f"Not found on Open Library: {isbn}")

        author = info["authors"] or UNKNOWN_AUTHOR
        return self._save_new(Book(info["title"], author, isbn, info["year"], info["pages"]))

    def add_manually(self, isbn: str, title: str, author: str = "") -> Book:
        """Save a book with typed-in details, for books Open Library does not have."""
        if not title.strip():
            raise ValueError("The title cannot be empty.")
        return self._save_new(
            Book(title.strip(), author.strip() or UNKNOWN_AUTHOR, normalize_isbn(isbn))
        )

    def set_status(self, isbn: str, status: str) -> Book:
        if status not in STATUSES:
            raise ValueError(f"Status must be one of: {', '.join(STATUSES)}")
        with self._lock:
            old = self._get_book(isbn)
            new = replace(old, status=status)
            self._replace_books([new if b is old else b for b in self.books])
        return new

    def remove_book(self, isbn: str) -> Book:
        with self._lock:
            book = self._get_book(isbn)
            self._replace_books([b for b in self.books if b is not book])
        return book

    def list_books(self) -> List[Book]:
        return list(self.books)

    def find_book(self, isbn: str) -> Optional[Book]:
        key = _same_isbn_key(isbn)
        for book in self.books:
            if _same_isbn_key(book.isbn) == key:
                return book
        return None

    def search_books(self, text: str) -> List[Book]:
        """Find books whose title or author contains the text (case-insensitive)."""
        needle = _fold(text.strip())
        return [
            b for b in self.books
            if needle in _fold(b.title) or needle in _fold(b.author)
        ]

    def stats(self) -> dict:
        """Books per status, and pages of the finished books whose length is known."""
        finished = [b for b in self.books if b.status == "finished"]
        return {
            "total": len(self.books),
            "by_status": {s: sum(b.status == s for b in self.books) for s in STATUSES},
            "pages_read": sum(b.pages or 0 for b in finished),
            "finished_without_page_count": sum(not b.pages for b in finished),
        }

    def _get_book(self, isbn: str) -> Book:
        book = self.find_book(isbn)
        if book is None:
            raise BookNotFoundError(f"Not in the library: {isbn.strip()}")
        return book

    def _check_is_new(self, isbn: str) -> None:
        if self.find_book(isbn):
            raise BookExistsError(f"This ISBN is already saved: {isbn}")

    def _save_new(self, book: Book) -> Book:
        with self._lock:
            # Checked under the lock: another request may have just added the same book.
            self._check_is_new(book.isbn)
            self._replace_books(self.books + [book])
        return book

    def load_books(self) -> None:
        self.books = []
        if not self.filename.exists():
            return
        try:
            data = json.loads(self.filename.read_text(encoding="utf-8"))
            self.books = [Book.from_dict(item) for item in data]
        except (ValueError, KeyError, TypeError, AttributeError):
            # Starting empty and saving over the file would erase the old records,
            # so move the unreadable file aside.
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            backup = self.filename.with_name(f"{self.filename.name}.broken-{stamp}")
            self.filename.replace(backup)
            print(f"Warning: could not read {self.filename.name}, kept it as {backup.name}.")

    def _replace_books(self, books: List[Book]) -> None:
        """Write to disk first; change the list in memory only if that succeeds."""
        text = json.dumps([b.to_dict() for b in books], indent=4, ensure_ascii=False)
        # A temporary file keeps the real one intact if writing is interrupted.
        temp = self.filename.with_name(self.filename.name + ".tmp")
        temp.write_text(text, encoding="utf-8")
        os.replace(temp, self.filename)
        self.books = books
