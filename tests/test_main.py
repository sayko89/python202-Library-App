import main
from conftest import FOX


def test_menu_flow(library, monkeypatch, capsys):
    answers = iter(["1", FOX, "1", "123", "4", "dahl", "3", "2", FOX, "3", "9", "5"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    monkeypatch.setattr(main, "Library", lambda: library)
    main.main()
    output = capsys.readouterr().out
    assert "Kitap eklendi: Fantastic Mr. Fox - Roald Dahl" in output
    assert "Geçersiz ISBN: 123" in output
    assert "Kitap silindi" in output
    assert "Kütüphane boş." in output
    assert "Geçersiz seçim." in output
    assert "Çıkılıyor..." in output
