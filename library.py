import json
import os
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Union

from book import Book, InvalidISBNError, normalize_isbn
from services.openlibrary_client import OpenLibraryClient

# Use the same file no matter which folder the command is run from.
DEFAULT_FILE = Path(__file__).with_name("library.json")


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
        if self.find_book(isbn):
            raise BookExistsError(f"This ISBN is already saved: {isbn}")

        info = OpenLibraryClient.fetch_book_info(isbn)
        if info is None:
            raise BookNotFoundError(f"Not found on Open Library: {isbn}")

        book = Book(info["title"], info["authors"] or "Unknown author", isbn)
        with self._lock:
            # Another request may have added the same book during the network call.
            if self.find_book(isbn):
                raise BookExistsError(f"This ISBN is already saved: {isbn}")
            self._replace_books(self.books + [book])
        return book

    def remove_book(self, isbn: str) -> Book:
        with self._lock:
            book = self.find_book(isbn)
            if book is None:
                raise BookNotFoundError(f"Not in the library: {isbn.strip()}")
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

    def load_books(self) -> None:
        self.books = []
        if not self.filename.exists():
            return
        try:
            data = json.loads(self.filename.read_text(encoding="utf-8"))
            self.books = [Book.from_dict(item) for item in data]
        except (ValueError, KeyError, TypeError):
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
