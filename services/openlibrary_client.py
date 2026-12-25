import re
from typing import List, Optional

import httpx


class OpenLibraryError(Exception):
    """Open Library could not be reached or sent an unexpected response."""


class OpenLibraryClient:
    BASE_URL = "https://openlibrary.org"
    HEADERS = {
        "User-Agent": "python202-Library-App (https://github.com/sayko89/python202-Library-App)"
    }

    @staticmethod
    def fetch_book_info(isbn: str) -> Optional[dict]:
        """Return {title, authors, year, pages}, or None if there is no such book.

        Raises OpenLibraryError when the service fails.
        """
        # /isbn/... redirects to the actual record (/books/...); httpx does not
        # follow redirects unless follow_redirects=True is set.
        with httpx.Client(
            base_url=OpenLibraryClient.BASE_URL,
            headers=OpenLibraryClient.HEADERS,
            follow_redirects=True,
            timeout=10.0,
        ) as client:
            edition = OpenLibraryClient._get_json(client, f"/isbn/{isbn}.json")
            if edition is None or not edition.get("title"):
                return None
            names = OpenLibraryClient._author_names(client, edition)
        pages = edition.get("number_of_pages")
        return {
            "title": edition["title"],
            "authors": ", ".join(names),
            "year": OpenLibraryClient._year(edition.get("publish_date")),
            "pages": pages if isinstance(pages, int) and pages > 0 else None,
        }

    @staticmethod
    def _year(publish_date) -> Optional[int]:
        """Open Library dates are free text: "October 1, 1988", "2003", "May 1999"..."""
        match = re.search(r"\b(1[4-9]|20)\d{2}\b", str(publish_date or ""))
        return int(match.group()) if match else None

    @staticmethod
    def _author_names(client: httpx.Client, edition: dict) -> List[str]:
        """Swallow errors here, so a book can be added even without its author."""
        try:
            keys = [a["key"] for a in edition.get("authors", []) if a.get("key")]
            if not keys and edition.get("works"):
                # Some editions have no author; only the work they belong to does.
                work = OpenLibraryClient._get_json(client, f"{edition['works'][0]['key']}.json")
                keys = [a["author"]["key"] for a in (work or {}).get("authors", [])]
            authors = [OpenLibraryClient._get_json(client, f"{key}.json") for key in keys]
        except (OpenLibraryError, KeyError, TypeError):
            return []
        return [a["name"] for a in authors if a and a.get("name")]

    @staticmethod
    def _get_json(client: httpx.Client, path: str) -> Optional[dict]:
        try:
            response = client.get(path)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise OpenLibraryError("Could not reach Open Library, try again in a moment.") from exc
        if not isinstance(data, dict):
            raise OpenLibraryError("Open Library sent an unexpected response.")
        return data
