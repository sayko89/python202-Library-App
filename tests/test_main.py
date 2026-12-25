import main
from conftest import FOX, MISSING


def test_menu_flow(library, monkeypatch, capsys):
    answers = iter(["1", FOX, "1", "123", "4", "dahl", "3", "5", FOX, "3", "6",
                    "2", FOX, "3", "1", MISSING, "", "1", MISSING, "My Book", "Me", "9", "7"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))
    monkeypatch.setattr(main, "Library", lambda: library)
    main.main()
    output = capsys.readouterr().out
    assert "Added: [to-read] Fantastic Mr. Fox - Roald Dahl (1988, 96 pages" in output
    assert "Invalid ISBN: 123" in output
    assert "Updated: [finished] Fantastic Mr. Fox" in output
    assert "Pages read: 96" in output
    assert "Cancelled." in output
    assert "Added: [to-read] My Book - Me" in output
    assert "Removed: " in output
    assert "The library is empty." in output
    assert "Invalid choice." in output
    assert "Goodbye!" in output
