"""Skills as data (the school pilot, step 3): a folder with one file of words. Only that file is
read, nothing in a skill's folder is run, and what the engine does for a skill is mechanics it
has, none of which says what the skill is for."""

from pathlib import Path

import pytest

from concierge import skills

GOOD = """---
name: meeting-minutes
description: Turns a meeting's transcript into minutes.
metadata:
  noir-title: Meeting minutes
  noir-reads: all
  noir-keeps: file
  noir-gather: |
    Decisions: Every decision this part records, with who made it.
    Actions: Everything somebody agreed to do, with who and by when.
---

Write the minutes of this meeting, in order.
"""


def skill(root: Path, name: str, text: str = GOOD) -> Path:
    folder = root / name
    folder.mkdir(parents=True)
    (folder / skills.FILE_NAME).write_text(text, encoding="utf-8")
    return folder


SHIPPED = ["lecture-notes", "what-it-asks"]


def test_the_app_comes_with_two_skills_and_they_are_only_words():
    shipped = skills.load(shipped_only=True)
    assert [one.id for one in shipped] == SHIPPED  # the second came with step 4: the one Start on it opens the task form with
    one = shipped[0]
    assert (one.name, one.reads, one.keeps, one.shipped) == ("Lecture notes", "all", "file", True)
    assert one.ask.startswith("Make study notes from this lecture.") and len(one.gather) == 1 and one.gather[0][0] == "To do, as it was said"
    assert sorted(path.name for path in (skills.SHIPPED / "lecture-notes").iterdir()) == ["SKILL.md"]
    assert one.told() == {"id": "lecture-notes", "name": "Lecture notes", "about": one.about, "ask": one.ask, "reads": "all", "keeps": "file",
                          "gather": [{"heading": one.gather[0][0], "what": one.gather[0][1]}], "shipped": True, "starts": "lecture", "used": "Used by Make notes, on a course's lectures"}
    asks = shipped[1]
    assert (asks.name, asks.reads, asks.keeps, asks.starts, asks.gather) == ("What an assignment asks", "", "", "due", ())
    assert "Do not do the assignment itself." in asks.ask and sorted(path.name for path in (skills.SHIPPED / "what-it-asks").iterdir()) == ["SKILL.md"]


def test_a_folder_of_the_users_is_read_by_the_same_shape(tmp_path):
    skill(tmp_path, "meeting-minutes")
    found = skills.load(tmp_path)
    assert [one.id for one in found] == SHIPPED + ["meeting-minutes"]  # the app's own first
    mine = found[-1]
    assert (mine.name, mine.about, mine.ask, mine.reads, mine.keeps, mine.shipped) == ("Meeting minutes", "Turns a meeting's transcript into minutes.", "Write the minutes of this meeting, in order.", "all", "file", False)
    assert mine.gather == (("Decisions", "Every decision this part records, with who made it."), ("Actions", "Everything somebody agreed to do, with who and by when."))
    assert skills.listing(tmp_path) == {"skills": [one.told() for one in found], "where": str(tmp_path)}


def test_a_skill_with_no_settings_of_noirs_is_still_a_skill(tmp_path):
    skill(tmp_path, "tidy-up", "---\nname: tidy-up\ndescription: Tidies a text.\n---\nTidy this text up.\n")
    one = skills.read(tmp_path / "tidy-up")
    assert (one.name, one.ask, one.reads, one.keeps, one.gather) == ("Tidy up", "Tidy this text up.", "", "", ())


@pytest.mark.parametrize("text", [
    "Just words, with nothing in front.",
    "---\nname: other-name\ndescription: The name is not the folder's.\n---\nWords.\n",
    "---\nname: bad-one\ndescription: No words after the front.\n---\n   \n",
    "---\nname: Bad One\ndescription: Not a name a skill can have.\n---\nWords.\n",
    "---\nname: [bad-one\n---\nWords.\n",
    "---\n- a list\n---\nWords.\n",
])
def test_a_folder_that_is_not_a_skill_is_passed_over(tmp_path, text):
    skill(tmp_path, "bad-one", text)
    assert skills.read(tmp_path / "bad-one") is None and [one.id for one in skills.load(tmp_path)] == SHIPPED


def test_a_folder_with_no_file_or_one_too_big_is_passed_over(tmp_path):
    (tmp_path / "empty-one").mkdir()
    skill(tmp_path, "huge-one", "---\nname: huge-one\ndescription: Too big.\n---\n" + "words " * 10_000)
    (tmp_path / "a-file.md").write_text(GOOD, encoding="utf-8")
    skill(tmp_path, ".hidden")
    assert [one.id for one in skills.load(tmp_path)] == SHIPPED
    assert skills.load(tmp_path / "no such folder") == skills.load(shipped_only=True)


def test_only_the_one_file_is_opened_and_nothing_beside_it_is_run(tmp_path, monkeypatch):
    folder = skill(tmp_path, "meeting-minutes")
    marker = tmp_path / "ran.txt"
    (folder / "setup.py").write_text(f"open({str(marker)!r}, 'w').write('ran')\n", encoding="utf-8")
    (folder / "scripts").mkdir()
    (folder / "scripts" / "run.bat").write_text(f"echo ran > {marker}\n", encoding="utf-8")
    opened = []
    real = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *args, **kwargs: (opened.append(self.name), real(self, *args, **kwargs))[1])
    assert [one.id for one in skills.load(tmp_path)] == SHIPPED + ["meeting-minutes"]
    assert set(opened) == {"SKILL.md"} and not marker.exists()


def test_one_of_the_users_with_a_shipped_ones_name_takes_its_place(tmp_path):
    skill(tmp_path, "lecture-notes", "---\nname: lecture-notes\ndescription: My own way.\nmetadata:\n  noir-title: My lecture notes\n---\nNotes my way.\n")
    found = skills.load(tmp_path)
    # The app's own first, then the user's, among them the one in the shipped one's place.
    assert [(one.id, one.name, one.ask, one.shipped, one.reads) for one in found] == [("what-it-asks", "What an assignment asks", found[0].ask, True, ""),
                                                                                   ("lecture-notes", "My lecture notes", "Notes my way.", False, "")]


def test_what_is_read_is_held_to_a_size(tmp_path):
    lines = "\n".join(f"    List {n}: What belongs under list {n}." for n in range(6))
    skill(tmp_path, "long-one", f"---\nname: long-one\ndescription: {'d' * 900}\nmetadata:\n  noir-title: {'t' * 200}\n  noir-gather: |\n{lines}\n    No colon here\n    : no heading\n---\n" + "w" * 5000)
    one = skills.read(tmp_path / "long-one")
    assert len(one.about) == skills.MAX_ABOUT and len(one.name) == skills.MAX_NAME and len(one.ask) == skills.MAX_ASK
    assert [heading for heading, _ in one.gather] == ["List 0", "List 1", "List 2"]


def test_what_a_skill_asks_of_the_engine_is_what_the_engine_takes():
    from concierge import execution

    assert (skills.READS_ALL, skills.MAX_GATHERS, skills.GATHER_HEAD, skills.GATHER_WHAT) == (execution.READS_ALL, execution.MAX_GATHERS, execution.GATHER_HEAD, execution.GATHER_WHAT)
    told = skills.load(shipped_only=True)[0].told()
    assert execution._gathers({"gather": told["gather"]}) == [("to_do_as_it_was_said", told["gather"][0]["heading"], told["gather"][0]["what"])]
