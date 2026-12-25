import json
import os
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Union

from book import Book, InvalidISBNError, normalize_isbn
from services.openlibrary_client import OpenLibraryClient

# Dosya, komutun hangi klasörden çalıştırıldığına göre değişmesin.
DEFAULT_FILE = Path(__file__).with_name("library.json")


class BookExistsError(Exception):
    """Bu ISBN kütüphanede zaten var."""


class BookNotFoundError(Exception):
    """Kitap kütüphanede ya da Open Library'de yok."""


def _same_isbn_key(isbn: str) -> str:
    """Karşılaştırma için: eski kayıtlardaki geçersiz ISBN'ler olduğu gibi kalır."""
    try:
        return normalize_isbn(isbn)
    except InvalidISBNError:
        return isbn.strip()


def _fold(text: str) -> str:
    """Arama için: I/ı/İ/i aynı sayılır, yani "istanbul" İSTANBUL'u da bulur."""
    return text.casefold().replace("\u0307", "").replace("ı", "i")


class Library:
    def __init__(self, filename: Union[str, Path] = DEFAULT_FILE):
        self.filename = Path(filename)
        self.books: List[Book] = []
        # FastAPI istekleri ayrı thread'lerde çalıştırır; liste ve dosya birlikte korunur.
        self._lock = threading.Lock()
        self.load_books()

    def add_book(self, isbn: str) -> Book:
        """ISBN'i Open Library'de arar ve kitabı kaydeder."""
        isbn = normalize_isbn(isbn)
        if self.find_book(isbn):
            raise BookExistsError(f"Bu ISBN zaten kayıtlı: {isbn}")

        info = OpenLibraryClient.fetch_book_info(isbn)
        if info is None:
            raise BookNotFoundError(f"Open Library'de bulunamadı: {isbn}")

        book = Book(info["title"], info["authors"] or "Bilinmeyen Yazar", isbn)
        with self._lock:
            # Ağ isteği sürerken aynı kitap başka bir istekle eklenmiş olabilir.
            if self.find_book(isbn):
                raise BookExistsError(f"Bu ISBN zaten kayıtlı: {isbn}")
            self._replace_books(self.books + [book])
        return book

    def remove_book(self, isbn: str) -> Book:
        with self._lock:
            book = self.find_book(isbn)
            if book is None:
                raise BookNotFoundError(f"Kütüphanede yok: {isbn.strip()}")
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
        """Başlıkta ya da yazar adında geçen metni arar (büyük/küçük harf fark etmez)."""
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
            # Boş listeyle devam edip üstüne yazmak eski kayıtları silerdi;
            # okunamayan dosyayı kenara al.
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            backup = self.filename.with_name(f"{self.filename.name}.bozuk-{stamp}")
            self.filename.replace(backup)
            print(f"Uyarı: {self.filename.name} okunamadı, {backup.name} olarak saklandı.")

    def _replace_books(self, books: List[Book]) -> None:
        """Önce diske yazar, yazma başarılıysa bellekteki listeyi değiştirir."""
        text = json.dumps([b.to_dict() for b in books], indent=4, ensure_ascii=False)
        # Yazma yarıda kesilirse asıl dosya bozulmasın diye geçici dosya kullanılır.
        temp = self.filename.with_name(self.filename.name + ".tmp")
        temp.write_text(text, encoding="utf-8")
        os.replace(temp, self.filename)
        self.books = books
