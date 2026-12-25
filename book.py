from dataclasses import asdict, dataclass
from typing import Optional

STATUSES = ("to-read", "reading", "finished")


class InvalidISBNError(ValueError):
    """The text is not a valid ISBN-10 or ISBN-13."""


def _check_digit_13(first12: str) -> str:
    total = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(first12))
    return str((10 - total % 10) % 10)


def _is_isbn10(text: str) -> bool:
    if not (text[:9].isdigit() and (text[9].isdigit() or text[9] == "X")):
        return False
    digits = [int(d) for d in text[:9]] + [10 if text[9] == "X" else int(text[9])]
    return sum(d * (10 - i) for i, d in enumerate(digits)) % 11 == 0


def normalize_isbn(raw: str) -> str:
    """Strip hyphens and spaces, verify the check digit, return an ISBN-13.

    ISBN-10 is converted to 13 digits too, so the same book cannot be added
    twice under two different numbers.
    """
    text = "".join(raw.split()).replace("-", "").upper()
    if text.isascii():
        if len(text) == 10 and _is_isbn10(text):
            first12 = "978" + text[:9]
            return first12 + _check_digit_13(first12)
        if (
            len(text) == 13
            and text.isdigit()
            and text.startswith(("978", "979"))
            and text[12] == _check_digit_13(text[:12])
        ):
            return text
    raise InvalidISBNError(f"Invalid ISBN: {raw.strip() or '(empty)'}")


@dataclass(frozen=True)
class Book:
    title: str
    author: str
    isbn: str
    year: Optional[int] = None
    pages: Optional[int] = None
    status: str = "to-read"

    def __str__(self) -> str:
        details = [str(self.year)] if self.year else []
        if self.pages:
            details.append(f"{self.pages} pages")
        details.append(f"ISBN: {self.isbn}")
        return f"[{self.status}] {self.title} - {self.author} ({', '.join(details)})"

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(data: dict) -> "Book":
        # Files saved before version 1.2 have only title, author and isbn.
        status = data.get("status")
        return Book(
            title=data["title"],
            author=data["author"],
            isbn=data["isbn"],
            year=data.get("year"),
            pages=data.get("pages"),
            status=status if status in STATUSES else "to-read",
        )
