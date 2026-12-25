from book import STATUSES, InvalidISBNError
from library import BookExistsError, BookNotFoundError, Library
from services.openlibrary_client import OpenLibraryError

MENU = """
--- Library Menu ---
1. Add a book (by ISBN)
2. Remove a book
3. List books
4. Search (ISBN, title or author)
5. Change reading status
6. Statistics
7. Quit"""


def print_books(books, empty_message):
    if not books:
        print(empty_message)
    for book in books:
        print(f"- {book}")


def add_book(library: Library, isbn: str) -> None:
    try:
        book = library.add_book(isbn)
    except BookNotFoundError as exc:
        print(exc)
        title = input("Type the title to add it yourself (empty to cancel): ")
        if not title.strip():
            print("Cancelled.")
            return
        book = library.add_manually(isbn, title, input("Author: "))
    print(f"Added: {book}")


def change_status(library: Library) -> None:
    isbn = input("ISBN: ")
    options = ", ".join(f"{i} = {status}" for i, status in enumerate(STATUSES, start=1))
    number = input(f"New status ({options}): ").strip()
    if number not in ("1", "2", "3"):
        print("Invalid choice.")
        return
    print(f"Updated: {library.set_status(isbn, STATUSES[int(number) - 1])}")


def print_stats(stats: dict) -> None:
    print(f"Books: {stats['total']}")
    for status, count in stats["by_status"].items():
        print(f"  {status}: {count}")
    print(f"Pages read: {stats['pages_read']}")
    if stats["finished_without_page_count"]:
        print(f"  ({stats['finished_without_page_count']} finished without a known page count)")


def run_choice(library: Library, choice: str) -> None:
    if choice == "1":
        add_book(library, input("ISBN: "))
    elif choice == "2":
        print(f"Removed: {library.remove_book(input('ISBN of the book to remove: '))}")
    elif choice == "3":
        print_books(library.list_books(), "The library is empty.")
    elif choice == "4":
        text = input("ISBN, title or author: ").strip()
        if not text:
            print("Type something to search for.")
            return
        book = library.find_book(text)
        print_books([book] if book else library.search_books(text), "No books found.")
    elif choice == "5":
        change_status(library)
    elif choice == "6":
        print_stats(library.stats())
    else:
        print("Invalid choice.")


def main():
    library = Library()
    while True:
        print(MENU)
        try:
            choice = input("Your choice: ").strip()
            if choice == "7":
                break
            run_choice(library, choice)
        except (InvalidISBNError, BookExistsError, BookNotFoundError, OpenLibraryError) as exc:
            print(exc)
        except (EOFError, KeyboardInterrupt):
            print()
            break
    print("Goodbye!")


if __name__ == "__main__":
    main()
