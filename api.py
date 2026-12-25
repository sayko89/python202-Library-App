from functools import lru_cache
from typing import Dict, List, Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, model_validator

from book import InvalidISBNError
from library import BookExistsError, BookNotFoundError, Library
from services.openlibrary_client import OpenLibraryError

app = FastAPI(
    title="Library API",
    description="A small library service that adds books by ISBN. Book details come from Open Library.",
    version="1.2.0",
)


@lru_cache
def get_library() -> Library:
    return Library()


Status = Literal["to-read", "reading", "finished"]


class AddBookRequest(BaseModel):
    isbn: str
    title: Optional[str] = Field(None, pattern=r"\S", description="Give this to skip Open Library.")
    author: Optional[str] = None

    model_config = {"json_schema_extra": {"examples": [{"isbn": "9780140328721"}]}}

    @model_validator(mode="after")
    def author_needs_title(self):
        if self.author is not None and self.title is None:
            raise ValueError("author can only be given together with title")
        return self


class StatusRequest(BaseModel):
    status: Status


class BookResponse(BaseModel):
    title: str
    author: str
    isbn: str
    year: Optional[int]
    pages: Optional[int]
    status: Status


class StatsResponse(BaseModel):
    total: int
    by_status: Dict[str, int]
    pages_read: int
    finished_without_page_count: int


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


@app.get("/books", response_model=List[BookResponse], summary="List or search books")
def get_books(
    q: Optional[str] = None,
    status: Optional[Status] = None,
    library: Library = Depends(get_library),
):
    books = library.search_books(q) if q else library.list_books()
    return [b.to_dict() for b in books if status in (None, b.status)]


@app.get("/books/{isbn}", response_model=BookResponse, summary="Get one book")
def get_book(isbn: str, library: Library = Depends(get_library)):
    book = library.find_book(isbn)
    if book is None:
        raise HTTPException(status_code=404, detail=f"Not in the library: {isbn}")
    return book.to_dict()


@app.post("/books", response_model=BookResponse, status_code=201, summary="Add a book by ISBN")
def add_book(request: AddBookRequest, library: Library = Depends(get_library)):
    if request.title is not None:
        return library.add_manually(request.isbn, request.title, request.author or "").to_dict()
    return library.add_book(request.isbn).to_dict()


@app.patch("/books/{isbn}", response_model=BookResponse, summary="Change the reading status")
def update_status(isbn: str, request: StatusRequest, library: Library = Depends(get_library)):
    return library.set_status(isbn, request.status).to_dict()


@app.delete("/books/{isbn}", response_model=MessageResponse, summary="Remove a book")
def delete_book(isbn: str, library: Library = Depends(get_library)):
    book = library.remove_book(isbn)
    return {"message": f"{book.isbn} removed."}


@app.get("/stats", response_model=StatsResponse, summary="Reading statistics")
def get_stats(library: Library = Depends(get_library)):
    return library.stats()
