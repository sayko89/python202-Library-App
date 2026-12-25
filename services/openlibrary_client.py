from typing import List, Optional

import httpx


class OpenLibraryError(Exception):
    """Open Library'ye ulaşılamadı ya da beklenmeyen bir yanıt geldi."""


class OpenLibraryClient:
    BASE_URL = "https://openlibrary.org"
    HEADERS = {
        "User-Agent": "python202-Library-App (https://github.com/sayko89/python202-Library-App)"
    }

    @staticmethod
    def fetch_book_info(isbn: str) -> Optional[dict]:
        """{title, authors} döndürür. Kitap yoksa None, servis hatasında OpenLibraryError."""
        # /isbn/... adresi asıl kayda (/books/...) yönlendirir; httpx bunu
        # follow_redirects=True verilmedikçe takip etmez.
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
        return {"title": edition["title"], "authors": ", ".join(names)}

    @staticmethod
    def _author_names(client: httpx.Client, edition: dict) -> List[str]:
        """Yazar adı alınamazsa kitap yine de eklenebilsin diye hatayı yutar."""
        try:
            keys = [a["key"] for a in edition.get("authors", []) if a.get("key")]
            if not keys and edition.get("works"):
                # Bazı baskılarda yazar yok, yalnızca bağlı olduğu eserde yazıyor.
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
            raise OpenLibraryError("Open Library'ye ulaşılamadı, biraz sonra tekrar dene.") from exc
        if not isinstance(data, dict):
            raise OpenLibraryError("Open Library beklenmeyen bir yanıt döndürdü.")
        return data
