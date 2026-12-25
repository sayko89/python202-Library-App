import main
from conftest import FOX


def test_menu_flow(library, monkeypatch, capsys):
    answers = iter(["1", FOX, "1", "123", "4", "dahl", "3", "2", FOX, "3", "9", "5"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    monkeypatch.setattr(main, "Library", lambda: library)
    main.main()
    output = capsys.readouterr().out
    assert "Added: Fantastic Mr. Fox - Roald Dahl" in output
    assert "Invalid ISBN: 123" in output
    assert "Removed: " in output
    assert "The library is empty." in output
    assert "Invalid choice." in output
    assert "Goodbye!" in output
