import pytest

from book import InvalidISBNError, normalize_isbn


@pytest.mark.parametrize("raw, expected", [
    ("9780140328721", "9780140328721"),
    (" 978-0-14-032872-1 ", "9780140328721"),
    ("0140328726", "9780140328721"),
    ("0-8044-2957-x", "9780804429573"),
])
def test_normalize_valid(raw, expected):
    assert normalize_isbn(raw) == expected


@pytest.mark.parametrize("raw", [
    "", "abc", "0000000000000", "9780140328722", "0140328727", "978014032872", "٩780140328721",
])
def test_normalize_invalid(raw):
    with pytest.raises(InvalidISBNError):
        normalize_isbn(raw)
