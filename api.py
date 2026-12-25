from functools import lru_cache
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from book import InvalidISBNError
from library import BookExistsError, BookNotFoundError, Library
from services.openlibrary_client import OpenLibraryError

app = FastAPI(
    title="Library API",
    description="ISBN ile kitap ekleyen küçük kütüphane servisi. Kitap bilgileri Open Library'den gelir.",
    version="1.1.0",
)


@lru_cache
def get_library() -> Library:
    return Library()


class ISBNRequest(BaseModel):
    isbn: str

    model_config = {"json_schema_extra": {"examples": [{"isbn": "9780140328721"}]}}


class BookResponse(BaseModel):
    title: str
    author: str
    isbn: str


class MessageResponse(BaseModel):
    message: str


STATUS_CODES = {
    InvalidISBNError: 422,
    BookExistsError: 409,
    BookNotFoundError: 404,
    OpenLibraryError: 502,
}


def handle_library_error(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=STATUS_CODES[type(exc)], content={"detail": str(exc)})


for error in STATUS_CODES:
    app.add_exception_handler(error, handle_library_error)


@app.get("/books", response_model=List[BookResponse], summary="Kitapları listele ya da ara")
def get_books(q: Optional[str] = None, library: Library = Depends(get_library)):
    books = library.search_books(q) if q else library.list_books()
    return [b.to_dict() for b in books]


@app.get("/books/{isbn}", response_model=BookResponse, summary="Tek kitabı getir")
def get_book(isbn: str, library: Library = Depends(get_library)):
    book = library.find_book(isbn)
    if book is None:
        raise HTTPException(status_code=404, detail=f"Kütüphanede yok: {isbn}")
    return book.to_dict()


@app.post("/books", response_model=BookResponse, status_code=201, summary="ISBN ile kitap ekle")
def add_book(request: ISBNRequest, library: Library = Depends(get_library)):
    return library.add_book(request.isbn).to_dict()


@app.delete("/books/{isbn}", response_model=MessageResponse, summary="Kitap sil")
def delete_book(isbn: str, library: Library = Depends(get_library)):
    book = library.remove_book(isbn)
    return {"message": f"{book.isbn} silindi."}
