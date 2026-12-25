from book import InvalidISBNError
from library import BookExistsError, BookNotFoundError, Library
from services.openlibrary_client import OpenLibraryError

MENU = """
--- Kütüphane Menüsü ---
1. Kitap ekle (ISBN ile)
2. Kitap sil
3. Kitapları listele
4. Kitap ara (ISBN, başlık ya da yazar)
5. Çıkış"""


def print_books(books, empty_message):
    if not books:
        print(empty_message)
    for book in books:
        print(f"- {book}")


def run_choice(library: Library, choice: str) -> None:
    if choice == "1":
        print(f"Kitap eklendi: {library.add_book(input('ISBN: '))}")
    elif choice == "2":
        print(f"Kitap silindi: {library.remove_book(input('Silinecek kitabın ISBN numarası: '))}")
    elif choice == "3":
        print_books(library.list_books(), "Kütüphane boş.")
    elif choice == "4":
        text = input("Aranacak ISBN, başlık ya da yazar: ").strip()
        if not text:
            print("Aramak için bir şey yaz.")
            return
        book = library.find_book(text)
        print_books([book] if book else library.search_books(text), "Kitap bulunamadı.")
    else:
        print("Geçersiz seçim.")


def main():
    library = Library()
    while True:
        print(MENU)
        try:
            choice = input("Seçiminiz: ").strip()
            if choice == "5":
                break
            run_choice(library, choice)
        except (InvalidISBNError, BookExistsError, BookNotFoundError, OpenLibraryError) as exc:
            print(exc)
        except (EOFError, KeyboardInterrupt):
            print()
            break
    print("Çıkılıyor...")


if __name__ == "__main__":
    main()
