"""What goes with a task and how much of it the model really read: a text too long to take in
is cut at a word and said to be cut, a short folder is read whole, and a long one says how
many of its files a result rests on. Each is something Writer or Research Analyst did with
the real model on 3 December 2026 without a word about it."""

import time

from concierge import execution
from concierge.execution import FINISHED, STEP
from tests.test_execution import Model, brief, ended, started


def note(name, text):
    return {"name": name, "kind": "note", "where": text, "allowed": True}


def done(model=None, **asked):
    model = model or Model()
    runtime, heard = started(model)
    runtime.start(brief(**asked))
    assert ended(heard)
    return model, heard


def steps(heard):
    return [event["text"] for event in heard if event["type"] == STEP]


def test_a_note_as_long_as_a_file_may_be_is_read_whole():
    # A note was cut at 2,000 characters where a file got 5,000, and a pasted text becomes a note.
    words = " ".join(f"word{n}" for n in range(600))
    assert 2000 < len(words) < execution.GIVEN_CHARS
    model, heard = done(resources=[note("Notes", words)])
    assert model.asked[0][1]["content"].endswith(f"--- Notes (a note) ---\n{words}")
    assert steps(heard)[0] == "Read the note Notes" and heard[-1]["text"] == "He and I went to school."  # nothing was cut, so nothing is said
    assert heard[-1]["material"] == [{"name": "Notes", "kind": "note", "text": words[:execution.MATERIAL_CHARS]}]


def test_a_text_too_long_to_take_in_is_cut_at_a_word_and_the_result_says_so_first():
    words = " ".join(f"word{n}" for n in range(3000))
    model, heard = done(resources=[note("Long notes", words)], title="Summarize these notes.", description="")
    read = model.asked[0][1]["content"].split("--- Long notes (a note) ---\n")[1]
    assert len(read) <= execution.GIVEN_CHARS and words.startswith(read) and read.split()[-1] in words.split()  # no half word
    count = len(read.split())
    assert count < 3000
    # Said where the work is watched, and as the first lines of the result: it covers a part and must not read as the whole.
    assert steps(heard)[0] == f"Read the first {count:,} words of Long notes, of 3,000: that is what the built-in model has room for"
    assert heard[-1]["type"] == FINISHED
    assert heard[-1]["text"] == execution.CUT_SHORT.format(name="Long notes", read=f"{count:,}", whole="3,000") + "\n\nHe and I went to school."
    assert "covers that part only" in heard[-1]["text"]


def test_a_long_file_says_how_much_of_it_was_read(tmp_path):
    report = tmp_path / "report.txt"
    report.write_text(" ".join(f"word{n}" for n in range(2500)), encoding="utf-8")
    model, heard = done(resources=[{"name": "report.txt", "kind": "file", "where": str(report), "allowed": True}], title="Summarize this document.", description="")
    read = model.asked[0][1]["content"].split("--- report.txt ---\n")[1]
    count = len(read.split())
    assert "[The rest of this file" not in read  # that it was cut is said by code, to the person
    assert steps(heard)[0] == f"Read the first {count:,} words of report.txt, of 2,500: that is what the built-in model has room for"
    assert heard[-1]["text"].startswith(f"Only the first part of report.txt was read: about {count:,} of its 2,500 words.")


def test_what_is_not_plain_letters_is_cut_by_the_room_it_takes_and_not_by_its_length():
    # 5,000 characters of Korean would be more than the model can hold at all.
    korean = " ".join(["한국어 문장입니다"] * 700)
    model, heard = done(resources=[note("메모", korean)])
    read = model.asked[0][1]["content"].split("(a note) ---\n")[1]
    assert execution._tokens(read) <= execution.GIVEN_TOKENS and len(read) < 3000
    assert heard[-1]["text"].startswith("Only the first part of 메모 was read")


def test_everything_that_goes_with_a_task_shares_one_room_and_what_found_none_is_named():
    part = " ".join(f"word{n}" for n in range(600))  # about 4,700 characters each
    model, heard = done(resources=[note("First", part), note("Second", part), note("Third", part)])
    given = model.asked[0][1]["content"]
    assert "--- First (a note) ---" in given and "--- Second (a note) ---" in given and "--- Third (a note) ---" not in given
    assert len(given.split("WHAT YOU WERE GIVEN:\n")[1]) <= execution.MAX_CHARS + 100
    told = steps(heard)
    assert told[0] == "Read the note First" and told[1].startswith("Read the first ") and "words of Second, of 600" in told[1]
    assert told[2] == "Left Third unread: what came before it filled the room the built-in model has"
    first_lines = heard[-1]["text"].split("\n\n")[0].split("\n")
    assert first_lines[0].startswith("Only the first part of Second was read") and first_lines[1] == execution.NOT_READ.format(name="Third")
    assert [one["name"] for one in heard[-1]["material"]] == ["First", "Second"]  # a review shows only what was read


def test_the_model_is_told_what_day_it_is_for_a_question_and_not_beside_a_text_to_rework():
    # Asked about 2026 in December 2026, it answered that the year had not come yet.
    today = f"Today is {time.strftime('%A')} {execution._day_words(time.strftime('%Y-%m-%d'))}."
    model, _ = done(title="What was the population of Lisbon in 2026?", description="")
    assert model.asked[0][0]["content"].startswith(f"You are Editor.\nTidies writing.\nBritish spelling.\n{today}\n\n")
    # Beside a text to rework, the day made the text's "tomorrow" an errand: two answers of five were "I am unable to reschedule the meeting for you".
    for asked in (dict(title="Make this more polite: I can't come to the meeting tomorrow.", description=""), dict(resources=[note("Notes", "The meeting is tomorrow.")]),
                  dict(title="Write a note to Bob.", description="", note="Shorter.", before="Dear Bob, the meeting is tomorrow.")):
        model, _ = done(**asked)
        assert "Today is" not in model.asked[0][0]["content"], asked


# ------------------------------------------------------------ a folder's documents

def folder_of(tmp_path, files):
    for name, text in files.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    return {"name": "Papers", "kind": "folder", "where": str(tmp_path), "allowed": True}


def asked_of(model):
    return model.forms[-1][0][0]["content"]


def test_a_short_folder_is_read_whole_whatever_words_the_task_uses(tmp_path):
    # "Compare these research papers." shares no word with either paper: the search found one
    # passage of one, and the answer was that there was no second paper.
    papers = folder_of(tmp_path, {"a.txt": "People with the new desks sat 64 minutes less each day.", "b.txt": "Sitting time fell by 38 minutes a day.",
                                  "c.txt": "The lease ends on 31 August 2027."})
    model = Model(form={"answer": "One found 64 minutes less, the other 38.", "used": [1, 2]})
    _, heard = done(model, capabilities=["documents"], resources=[papers], title="Compare these research papers.", description="")
    read = asked_of(model)
    assert "[1] From a.txt:" in read and "[2] From b.txt:" in read and "[3] From c.txt:" in read
    assert steps(heard)[1] == "Took all of a.txt, b.txt, c.txt: together they are short enough to read whole"
    # Every file was read whole. Nothing of the lease can be traced in the answer, which is so (the task never
    # needed it), and is said as a check of words and figures, never as the file having been ignored.
    first, answer = heard[-1]["text"].split("\n\n")
    assert first.startswith("Nothing in the answer could be traced to 1 of the 3 sources it was shown: c.txt.") and "other words" in first
    assert answer == "One found 64 minutes less, the other 38."
    assert [source["path"] for source in heard[-1]["sources"]] == ["Papers: a.txt", "Papers: b.txt"]
    # A plain question about one thing gets the whole of a short folder too.
    model = Model(form={"answer": "31 August 2027.", "used": [3]})
    done(model, capabilities=["documents"], resources=[papers], title="When does the lease end?", description="")
    assert "[1] From a.txt:" in asked_of(model) and "[3] From c.txt:" in asked_of(model)


def long_folder(tmp_path, count):
    """Files too long to read together: each speaks of bread at its start, and one of them of a lease further in."""
    filler = " ".join(f"filler{n}" for n in range(400))
    files = {f"paper{n:02}.txt": f"Paper {n} is about bread and its baking. {filler}" for n in range(count)}
    files["paper01.txt"] += " The lease ends on 31 August 2027."
    return folder_of(tmp_path, files)


def read_from(model):
    """Each file the model was given a passage of, with the passages' words."""
    parts = {}
    for piece in asked_of(model).split("\n\n["):
        if "] From " in piece.split("\n")[0]:
            parts.setdefault(piece.split("] From ")[1].split(":\n")[0], []).append(piece.split(":\n", 1)[1])
    return parts


def test_a_task_about_all_of_a_long_folder_gets_the_start_of_every_file_and_says_only_a_part_was_read(tmp_path):
    # Six search hits and the start of one more file: the built-in model summed up one file of ten.
    papers = long_folder(tmp_path, 12)
    model = Model(form={"answer": "They are about bread.", "used": [1]})
    _, heard = done(model, capabilities=["documents"], resources=[papers], title="Sum up each document in one line.", description="")
    read = read_from(model)
    assert list(read) == [f"paper{n:02}.txt" for n in range(12)]  # every file, in the folder's order
    assert all(parts[0].startswith(f"Paper {n} is about bread and its baking.") for n, parts in enumerate(read.values()))  # its start says what it is
    assert execution._tokens(asked_of(model)) < execution.DOCS_TOKENS + 400
    assert not any(part.endswith("fille") or part.endswith("filler") for parts in read.values() for part in parts)  # cut at a word
    # Said first on the result, in code's words: a line a file from a part of each must not read as the whole of each.
    first = heard[-1]["text"].split("\n\n")[0]
    assert first.startswith("Only a part of each of the 12 files in Papers was read, about ") and first.endswith("together they are more than the built-in model can read at once.")
    assert heard[-1]["text"].endswith("\n\nThey are about bread.")
    assert steps(heard)[1] == "Took a part of each of the 12 files, since the task speaks of all of them: together they are too long to read whole"


def test_where_the_search_found_a_passage_further_in_a_file_gets_its_start_and_that_passage(tmp_path):
    papers = long_folder(tmp_path, 4)
    model = Model(form={"answer": "Bread, and one lease.", "used": [1]})
    done(model, capabilities=["documents"], resources=[papers], title="Compare what these papers say about the lease.", description="")
    read = read_from(model)
    assert len(read) == 4 and read["paper01.txt"][0].startswith("Paper 1 is about bread")
    assert any("The lease ends on 31 August 2027." in part for part in read["paper01.txt"][1:])  # what the task asks about is not lost to the start
    assert execution._tokens(asked_of(model)) < execution.DOCS_TOKENS + 400


def test_a_folder_with_more_files_than_there_is_room_for_says_how_many_were_not_read(tmp_path):
    papers = long_folder(tmp_path, 40)
    model = Model(form={"answer": "They are about bread.", "used": [1]})
    _, heard = done(model, capabilities=["documents"], resources=[papers], title="Sum up each document in one line.", description="")
    covered = len(read_from(model))
    assert covered == execution.DOCS_TOKENS // execution.FILE_SHARE < 40
    first = heard[-1]["text"].split("\n\n")[0]
    assert first.startswith(f"Only a part of {covered} of the 40 files in Papers was read, about ") and first.endswith(f"The other {40 - covered} were not read.")
    assert steps(heard)[1] == f"Took a part of {covered} of the 40 files, since the task speaks of all of them: together they are too long to read whole"


def test_a_question_about_one_thing_in_a_long_folder_is_still_a_search(tmp_path):
    papers = long_folder(tmp_path, 12)
    model = Model(form={"answer": "31 August 2027.", "used": [1]})
    _, heard = done(model, capabilities=["documents"], resources=[papers], title="When does the lease end?", description="")
    assert steps(heard)[1].startswith("Found ") and "search left out" not in steps(heard)[1]
    assert "31 August 2027" in asked_of(model)
    assert heard[-1]["text"] == "31 August 2027."  # a question was asked, and nothing is said about files it had no need of
    # And where no passage matches a question, nobody is asked, as before.
    model = Model()
    _, heard = done(model, capabilities=["documents"], resources=[papers], title="Quantum chromodynamics?", description="")
    assert steps(heard)[1] == "Found no passage about that" and model.forms == []


def test_passages_in_another_script_are_counted_by_the_room_they_take(tmp_path):
    korean = " ".join(["빵을 굽는 방법에 대한 문서입니다"] * 200)
    papers = folder_of(tmp_path, {f"doc{n}.txt": korean for n in range(6)})
    model = Model(form={"answer": "빵.", "used": [1]})
    done(model, capabilities=["documents"], resources=[papers], title="빵을 굽는 방법", description="")
    assert execution._tokens(asked_of(model)) < execution.DOCS_TOKENS + 1000  # six passages of 900 such letters were more than the model holds
