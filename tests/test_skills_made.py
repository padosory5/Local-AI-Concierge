"""Skills made, changed, deleted and added in the app (the school pilot, step 4). A skill is still
only words: what is saved is a SKILL.md in the user's own skills folder, read back by the same
reader as any skill; one written for another app is copied word for word and nothing beside it is
taken or run; Noir's own skills are never changed."""

from pathlib import Path

import pytest

from concierge import skills
from concierge.ui.workspace import Bridge
from tests.test_skills import GOOD, skill

FORM = {"name": "Weekly reading summary", "about": "Sums up the week's readings.", "ask": "Sum up these readings, one paragraph each.",
        "reads": True, "keeps": True, "gather": [{"heading": "To read next", "what": "Every reading the text says is next."}]}


def mine(own: Path) -> list[str]:
    return [one.id for one in skills.load(own) if not one.shipped]


def test_a_new_skill_is_one_skill_md_named_from_its_name_and_reads_back_as_saved(tmp_path):
    done = skills.save(FORM, tmp_path)
    assert done["ok"] is True and done["skill"]["id"] == "weekly-reading-summary" and sorted(path.name for path in tmp_path.iterdir()) == ["weekly-reading-summary"]
    assert sorted(path.name for path in (tmp_path / "weekly-reading-summary").iterdir()) == [skills.FILE_NAME]  # written whole: no draft left behind
    back = skills.read(tmp_path / "weekly-reading-summary")
    assert (back.name, back.about, back.ask, back.reads, back.keeps, back.gather, back.shipped, back.starts) == (
        "Weekly reading summary", "Sums up the week's readings.", "Sum up these readings, one paragraph each.", "all", "file",
        (("To read next", "Every reading the text says is next."),), False, "")
    assert done["listing"] == skills.listing(tmp_path) and done["skill"] == back.told()
    text = (tmp_path / "weekly-reading-summary" / skills.FILE_NAME).read_text(encoding="utf-8")
    assert text.startswith("---\nname: weekly-reading-summary\n") and text.endswith("\nSum up these readings, one paragraph each.\n")


def test_a_name_another_skill_has_gets_a_folder_of_its_own(tmp_path):
    skills.save(FORM, tmp_path)
    again = skills.save(FORM, tmp_path)
    shipped = skills.save({**FORM, "name": "Lecture notes"}, tmp_path)
    assert again["skill"]["id"] == "weekly-reading-summary-2" and shipped["skill"]["id"] == "lecture-notes-2"  # Noir's own keeps its name
    odd = skills.save({**FORM, "name": "!!! ???"}, tmp_path)
    assert odd["ok"] and skills.ID.fullmatch(odd["skill"]["id"])
    assert all(skills.ID.fullmatch(one) for one in mine(tmp_path))


def test_changing_one_keeps_its_folder_and_noirs_own_is_never_written(tmp_path):
    made = skills.save(FORM, tmp_path)["skill"]
    changed = skills.save({**FORM, "id": made["id"], "name": "Readings, summed up", "reads": False, "keeps": False}, tmp_path)
    assert changed["ok"] and changed["skill"]["id"] == made["id"] and changed["skill"]["name"] == "Readings, summed up"
    assert changed["skill"]["reads"] == "" and changed["skill"]["gather"] == []  # lists are gathered only when everything is read
    assert mine(tmp_path) == [made["id"]]
    before = (skills.SHIPPED / "lecture-notes" / skills.FILE_NAME).read_bytes()
    assert skills.save({**FORM, "id": "lecture-notes"}, tmp_path) == {"ok": False, "why": skills.NOT_YOURS}
    assert skills.save({**FORM, "id": "no-such-one"}, tmp_path) == {"ok": False, "why": skills.NOT_FOUND}
    assert skills.save({**FORM, "id": "../escape"}, tmp_path) == {"ok": False, "why": skills.NOT_FOUND}
    assert (skills.SHIPPED / "lecture-notes" / skills.FILE_NAME).read_bytes() == before and not (tmp_path / "lecture-notes").exists()


def test_what_the_form_must_say_is_asked_for_and_held_to_its_size(tmp_path):
    assert skills.save({**FORM, "name": "  "}, tmp_path) == {"ok": False, "why": skills.NO_NAME}
    assert skills.save({**FORM, "ask": "\n"}, tmp_path) == {"ok": False, "why": skills.NO_ASK}
    assert skills.save({**FORM, "name": "x" * (skills.MAX_NAME + 1)}, tmp_path)["why"] == skills.TOO_LONG.format(what="The name", most=skills.MAX_NAME)
    assert skills.save({**FORM, "ask": "x" * (skills.MAX_ASK + 1)}, tmp_path)["why"] == skills.TOO_LONG.format(what="What it asks", most=skills.MAX_ASK)
    many = skills.save({**FORM, "gather": [{"heading": f"List {n}", "what": "Things."} for n in range(5)] + [{"heading": "", "what": "no heading"}]}, tmp_path)
    assert len(many["skill"]["gather"]) == skills.MAX_GATHERS
    assert skills.save("not a form", tmp_path) == {"ok": False, "why": skills.NO_NAME} and list(tmp_path.iterdir())[:0] == []


def test_words_that_look_like_its_settings_stay_words(tmp_path):
    # What the person typed is written as text in the file's front, never read back as more front or as a setting.
    sly = {**FORM, "name": "A: b\n---\nname: other", "about": "x\nmetadata:\n  noir-keeps: file", "ask": "---\nname: evil\n---\nDo it.", "reads": False, "keeps": False}
    done = skills.save(sly, tmp_path)
    back = skills.read(tmp_path / done["skill"]["id"])
    assert back is not None and back.keeps == "" and back.reads == "" and back.ask == "---\nname: evil\n---\nDo it." and back.id == done["skill"]["id"]


def test_the_setting_start_on_it_uses_is_kept_through_a_copy(tmp_path):
    asks = next(one for one in skills.load(shipped_only=True) if one.starts == "due")
    copy = skills.save({"name": f"{asks.name} (my copy)", "about": asks.about, "ask": asks.ask, "starts": "due"}, tmp_path)
    assert copy["skill"]["starts"] == skills.STARTS_DUE and skills.read(tmp_path / copy["skill"]["id"]).starts == "due"


def test_deleting_takes_its_skill_md_and_leaves_anything_else_someone_put_there(tmp_path):
    a = skills.save(FORM, tmp_path)["skill"]["id"]
    b = skills.save({**FORM, "name": "Other"}, tmp_path)["skill"]["id"]
    (tmp_path / b / "notes.txt").write_text("mine", encoding="utf-8")
    assert skills.remove(a, tmp_path)["ok"] and not (tmp_path / a).exists()
    assert skills.remove(b, tmp_path)["ok"] and sorted(path.name for path in (tmp_path / b).iterdir()) == ["notes.txt"]
    assert skills.remove("lecture-notes", tmp_path) == {"ok": False, "why": skills.NOT_YOURS}
    assert skills.remove("gone", tmp_path) == {"ok": False, "why": skills.NOT_FOUND} and skills.remove("..", tmp_path) == {"ok": False, "why": skills.NOT_FOUND}
    assert (skills.SHIPPED / "lecture-notes" / skills.FILE_NAME).is_file()


def test_a_skill_from_another_app_is_copied_word_for_word_and_nothing_beside_it_is_taken(tmp_path, monkeypatch):
    own, elsewhere = tmp_path / "own", tmp_path / "elsewhere"
    folder = skill(elsewhere, "meeting-minutes")
    (folder / "run_me.py").write_text("raise SystemExit('ran')", encoding="utf-8")
    (folder / "assets").mkdir()
    opened = []
    real = Path.read_text

    def watched(self, *args, **kwargs):
        opened.append(self.name)
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", watched)
    done = skills.add(str(folder), own)
    monkeypatch.undo()
    assert done["ok"] is True and done["skill"]["id"] == "meeting-minutes" and done["skill"]["name"] == "Meeting minutes"
    assert done["said"] == skills.LEFT_BEHIND.format(count="2 things", were="were", they="they are")
    assert sorted(path.name for path in (own / "meeting-minutes").iterdir()) == [skills.FILE_NAME]
    assert (own / "meeting-minutes" / skills.FILE_NAME).read_text(encoding="utf-8") == GOOD and "run_me.py" not in opened
    assert sorted(path.name for path in folder.iterdir()) == ["SKILL.md", "assets", "run_me.py"]  # what was chosen is left as it was


def test_a_skill_md_chosen_alone_is_added_and_its_neighbours_are_not_called_left_behind(tmp_path):
    loose = tmp_path / "Downloads"
    loose.mkdir()
    (loose / skills.FILE_NAME).write_text(GOOD, encoding="utf-8")
    (loose / "holiday.jpg").write_bytes(b"not a skill")
    done = skills.add(str(loose / skills.FILE_NAME), tmp_path / "own")
    assert done["ok"] and done["said"] == ""


def test_what_is_not_a_skill_or_clashes_is_refused_and_nothing_is_written(tmp_path):
    own = tmp_path / "own"
    other = tmp_path / "other"
    other.mkdir()
    (other / "README.md").write_text("hello", encoding="utf-8")
    assert skills.add(str(other / "README.md"), own) == {"ok": False, "why": skills.NOT_A_SKILL}
    assert skills.add(str(other), own) == {"ok": False, "why": skills.NOT_A_SKILL}
    assert skills.add("", own) == {"ok": False, "why": skills.NOT_A_SKILL}
    for bad in ("Words only.", "---\nname: Bad Name\ndescription: x\n---\nWords.\n", "---\nname: ok-name\n---\n   \n", "---\n[broken\n---\nWords.\n"):
        (other / skills.FILE_NAME).write_text(bad, encoding="utf-8")
        assert skills.add(str(other), own) == {"ok": False, "why": skills.NOT_A_SKILL}, bad
    shipped = skill(tmp_path / "x", "lecture-notes", GOOD.replace("meeting-minutes", "lecture-notes"))
    assert skills.add(str(shipped), own) == {"ok": False, "why": skills.TAKEN_SHIPPED.format(id="lecture-notes")}
    first = skill(tmp_path / "y", "meeting-minutes")
    assert skills.add(str(first), own)["ok"] and skills.add(str(first), own) == {"ok": False, "why": skills.TAKEN.format(id="meeting-minutes")}
    big = skill(tmp_path / "z", "huge", GOOD.replace("meeting-minutes", "huge") + "x" * skills.MAX_FILE_BYTES)
    assert skills.add(str(big), own) == {"ok": False, "why": skills.NOT_A_SKILL}
    assert mine(own) == ["meeting-minutes"]


def test_one_whose_name_is_not_its_folders_is_added_under_its_own_name(tmp_path):
    folder = skill(tmp_path / "x", "downloaded-thing", GOOD)  # its front says meeting-minutes
    done = skills.add(str(folder), tmp_path / "own")
    assert done["ok"] and done["skill"]["id"] == "meeting-minutes" and (tmp_path / "own" / "meeting-minutes" / skills.FILE_NAME).is_file()


def test_the_window_saves_deletes_and_adds_only_when_it_keeps_anything(tmp_path, monkeypatch):
    monkeypatch.setattr(skills, "skills_dir", lambda: tmp_path / "skills")
    from concierge.ui.workspace.saved import SavedWorkspace

    real = Bridge(SavedWorkspace(tmp_path / "workspace.json"))
    done = real.save_skill(FORM)
    assert done["ok"] and (tmp_path / "skills" / "weekly-reading-summary" / skills.FILE_NAME).is_file()
    assert real.delete_skill("weekly-reading-summary")["ok"] and not (tmp_path / "skills" / "weekly-reading-summary").exists()
    practice = Bridge(SavedWorkspace(None))
    assert practice.save_skill(FORM) == practice.delete_skill("x") == practice.add_skill(str(tmp_path)) == {"ok": False, "why": skills.PRACTICE}
    assert not (tmp_path / "skills" / "weekly-reading-summary").exists()


@pytest.mark.parametrize("name", ["save", "remove", "add"])
def test_nothing_here_runs_or_imports_what_a_skill_holds(name):
    import inspect

    text = inspect.getsource(getattr(skills, name))
    assert not any(word in text for word in ("exec(", "eval(", "import_module", "subprocess", "runpy", "os.system"))
