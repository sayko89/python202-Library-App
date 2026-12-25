from book import InvalidISBNError
from library import BookExistsError, BookNotFoundError, Library
from services.openlibrary_client import OpenLibraryError

MENU = """
--- Library Menu ---
1. Add a book (by ISBN)
2. Remove a book
3. List books
4. Search (ISBN, title or author)
5. Quit"""


def print_books(books, empty_message):
    if not books:
        print(empty_message)
    for book in books:
        print(f"- {book}")


def run_choice(library: Library, choice: str) -> None:
    if choice == "1":
        print(f"Added: {library.add_book(input('ISBN: '))}")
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
    else:
        print("Invalid choice.")


def main():
    library = Library()
    while True:
        print(MENU)
        try:
            choice = input("Your choice: ").strip()
            if choice == "5":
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
