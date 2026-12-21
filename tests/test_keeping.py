"""A result kept as a file (the school pilot, step 3): written only where the user said, under a
name nothing has yet, never into a folder of the system's, with what it was made from beside it."""

from pathlib import Path

from concierge import keeping


def test_a_result_is_written_as_markdown_under_its_name_and_says_where(tmp_path):
    told = keeping.keep(tmp_path, "Lecture 9 - Lecture notes", "# Lecture 9\n\n- The tank holds 4,000 litres.\n")
    assert told == {"ok": True, "path": str(tmp_path / "Lecture 9 - Lecture notes.md"), "folder": str(tmp_path), "also": [], "left": []}
    assert (tmp_path / "Lecture 9 - Lecture notes.md").read_bytes() == b"# Lecture 9\n\n- The tank holds 4,000 litres.\n"  # as given, one line end at its end
    assert sorted(path.name for path in tmp_path.iterdir()) == ["Lecture 9 - Lecture notes.md"]


def test_nothing_is_ever_written_over(tmp_path):
    (tmp_path / "Notes.md").write_text("mine", encoding="utf-8")
    assert keeping.where(tmp_path, "Notes") == {"ok": True, "path": str(tmp_path / "Notes (2).md"), "folder": str(tmp_path)}
    first, second = keeping.keep(tmp_path, "Notes", "one"), keeping.keep(tmp_path, "Notes", "two")
    assert (Path(first["path"]).name, Path(second["path"]).name) == ("Notes (2).md", "Notes (3).md")
    assert (tmp_path / "Notes.md").read_text(encoding="utf-8") == "mine"
    assert not any(path.suffix == ".tmp" for path in tmp_path.iterdir())


def test_where_it_would_go_is_said_without_writing_anything(tmp_path):
    assert keeping.where(tmp_path, "Lecture 9") == {"ok": True, "path": str(tmp_path / "Lecture 9.md"), "folder": str(tmp_path)}
    assert list(tmp_path.iterdir()) == []


def test_a_name_is_made_one_a_file_can_have():
    assert keeping.file_name('Week 3: "Pumps" <draft> / notes?') == "Week 3 Pumps draft notes"
    assert keeping.file_name("  ..  ") == "Result" and keeping.file_name(None) == "Result" and keeping.file_name("CON") == "Result" and keeping.file_name("nul.txt") == "Result"
    assert keeping.file_name("강의 9 노트") == "강의 9 노트" and len(keeping.file_name("x" * 300)) == keeping.MAX_NAME
    assert keeping.file_name("Summary.") == "Summary" and keeping.file_name("a\tb\nc") == "a b c"


def test_a_name_can_never_leave_the_folder(tmp_path):
    inside = tmp_path / "notes"
    inside.mkdir()
    told = keeping.keep(inside, "..\\..\\outside", "words")
    assert told["ok"] and Path(told["path"]).parent == inside and sorted(path.name for path in tmp_path.iterdir()) == ["notes"]
    told = keeping.keep(inside, "x", "words", beside=[{"name": "../../other", "kind": "note", "where": "pasted"}])
    assert all(Path(place).parent == inside for place in told["also"]) and sorted(path.name for path in tmp_path.iterdir()) == ["notes"]


def test_a_folder_that_is_not_there_or_is_the_systems_is_refused_in_plain_words(tmp_path, monkeypatch):
    gone = tmp_path / "gone"
    assert keeping.keep(gone, "x", "words") == {"ok": False, "why": keeping.NOT_THERE.format(folder=str(gone))} and not gone.exists()  # no folder is made
    assert keeping.keep("", "x", "words") == {"ok": False, "why": keeping.NO_FOLDER} and keeping.where(None, "x") == {"ok": False, "why": keeping.NO_FOLDER}
    file = tmp_path / "a.txt"
    file.write_text("x", encoding="utf-8")
    assert not keeping.keep(file, "x", "words")["ok"]
    system = tmp_path / "Windows"
    (system / "inside").mkdir(parents=True)
    monkeypatch.setattr(keeping, "SYSTEM_FOLDERS", [system])
    for folder in (system, system / "inside"):
        assert keeping.keep(folder, "x", "words") == {"ok": False, "why": keeping.NOT_ALLOWED.format(folder=str(folder))}
        assert keeping.where(folder, "x")["ok"] is False
    assert list((system / "inside").iterdir()) == []
    assert keeping.keep(Path(tmp_path.anchor), "x", "words")["ok"] is False  # a whole drive is nobody's notes folder


def test_no_words_and_too_many_are_refused_and_nothing_is_written(tmp_path):
    assert keeping.keep(tmp_path, "x", "  \n ") == {"ok": False, "why": keeping.NOTHING_TO_KEEP}
    assert keeping.keep(tmp_path, "x", "가" * keeping.MAX_TEXT_BYTES) == {"ok": False, "why": keeping.TOO_BIG}
    assert list(tmp_path.iterdir()) == []


def test_what_it_was_made_from_is_put_beside_it_a_file_copied_and_pasted_text_written_out(tmp_path):
    source = tmp_path / "downloads" / "Lecture 9.vtt"
    source.parent.mkdir()
    source.write_text("WEBVTT\n\n00:01.000 --> 00:02.000\nHello.\n", encoding="utf-8")
    folder = tmp_path / "notes"
    folder.mkdir()
    told = keeping.keep(folder, "Lecture 9 - notes", "the notes", beside=[{"name": "Lecture 9.vtt", "kind": "file", "where": str(source)}, {"name": "Pasted text", "kind": "note", "where": "What was pasted."},
                                                                          {"name": "Papers", "kind": "folder", "where": str(source.parent)}, "not a thing"])
    assert told["ok"] and told["also"] == [str(folder / "Lecture 9.vtt"), str(folder / "Lecture 9 - notes - Pasted text.txt")] and told["left"] == []
    assert (folder / "Lecture 9.vtt").read_text(encoding="utf-8") == source.read_text(encoding="utf-8") and source.exists()  # copied, never moved
    assert (folder / "Lecture 9 - notes - Pasted text.txt").read_text(encoding="utf-8") == "What was pasted.\n"
    # Kept a second time, the copy goes under another name: the first is not written over.
    again = keeping.keep(folder, "Lecture 9 - notes", "the notes", beside=[{"name": "Lecture 9.vtt", "kind": "file", "where": str(source)}])
    assert again["also"] == [str(folder / "Lecture 9 (2).vtt")]


def test_a_file_already_in_that_folder_stays_as_it_is_and_one_that_is_gone_or_too_big_is_said(tmp_path, monkeypatch):
    here = tmp_path / "Lecture 9.txt"
    here.write_text("the words", encoding="utf-8")
    told = keeping.keep(tmp_path, "Lecture 9 - notes", "the notes", beside=[{"name": "Lecture 9.txt", "kind": "file", "where": str(here)}, {"name": "Gone.txt", "kind": "file", "where": str(tmp_path / "Gone.txt")}])
    assert told["also"] == [str(here)] and told["left"] == [{"name": "Gone.txt", "why": keeping.GONE}]
    assert sorted(path.name for path in tmp_path.iterdir()) == ["Lecture 9 - notes.md", "Lecture 9.txt"]
    other = tmp_path / "elsewhere"
    other.mkdir()
    big = other / "big.txt"
    big.write_text("x" * 2000, encoding="utf-8")
    monkeypatch.setattr(keeping, "MAX_BESIDE_MB", 0.001)
    told = keeping.keep(tmp_path, "Second", "the notes", beside=[{"name": "big.txt", "kind": "file", "where": str(big)}])
    assert told["ok"] and told["also"] == [] and told["left"][0]["name"] == "big.txt" and not (tmp_path / "big.txt").exists()


def test_at_most_a_few_things_are_put_beside_a_result(tmp_path):
    told = keeping.keep(tmp_path, "x", "words", beside=[{"name": f"Note {n}", "kind": "note", "where": "text"} for n in range(keeping.MAX_BESIDE + 4)])
    assert len(told["also"]) == keeping.MAX_BESIDE
