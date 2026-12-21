"""The coverage ledger: what became of every source a task was given or found.

The first six tests are the six ways a source was lost without a word in the baseline of 5
December 2026 (evals/reliability/baseline/findings.md, points 1 to 6), each played here with
a stand-in model that does what the real one did. Then the clean cases, where every source
is read whole and stands in the answer, and nothing may be added to a result; then what a
check leaves out, an answer that ran out of room, and several agents on one request."""

import re

from concierge import coverage, execution, orchestration, research
from concierge.coverage import NONE, PART, WHOLE
from concierge.execution import FINISHED, INCOMPLETE, STEP
from concierge.ollama import Ollama
from tests.test_execution import Model, Web, brief, ended, page, row, started
from tests.test_orchestration import ANALYST, SCOUT, WRITER, going, last, over, said_to, step
from tests.test_task_material import long_folder, note


def first_sentence(messages):
    """The stand-in's note of a page: the page's own first sentence, as one line."""
    return ["- " + messages[1]["content"].split("):\n", 1)[1].split(". ")[0].strip().rstrip(".") + ".\n"]


def from_notes(only=None, query="ward reports", points=None):
    """The model's forms for a web task. Its answer is made of the notes it was given: one
    point for each note (or only for the titles named), in the note's own first line."""
    def form(messages, schema):
        asked = schema["properties"]
        if "query" in asked:
            return {"query": query, "news": False}
        if "points" in asked:
            if points is not None:
                return {"points": points, "missing": ""}
            found = re.findall(r"\[(\d+)\] (.+?) \([^\n]*\n- ([^\n]+)", messages[-1]["content"])
            return {"points": [{"says": line, "from": [int(number)]} for number, title, line in found if only is None or title in only][:5], "missing": ""}
        return {"about": list(range(10))}
    return form


def searched(title, web, model, **more):
    runtime, heard = started(model, web=web, web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title=title, description="", **more))
    assert ended(heard)
    assert heard[-1]["type"] == FINISHED, heard[-1]
    return heard[-1], heard


def given(model=None, end=FINISHED, **asked):
    model = model or Model()
    runtime, heard = started(model)
    runtime.start(brief(**asked))
    assert ended(heard)
    assert heard[-1]["type"] == end, heard[-1]
    return heard[-1], heard


def by_name(done):
    return {one["name"]: one for one in done["coverage"]["sources"]}


def wards(count):
    rows = [row(n, f"Ward {n} report", f"Ward {n} report: the main figure for ward {n} in March.") for n in range(1, count + 1)]
    pages = {one["href"]: page(n, f"Ward {n} admitted {100 + n} patients in March.") for n, one in enumerate(rows, 1)}
    return rows, pages


WARDS = "Search the web for the ward reports and give the main figure of each ward."


# ------------------------------------------------------------ the six losses of the baseline

def test_1_a_page_that_was_read_and_left_no_note_is_on_the_record_and_said_first():
    # trip.scout.0 to .4: the fare notice was opened and read every time, its note came to
    # nothing, and it was in no list of sources and nowhere in the result.
    rows, pages = wards(3)

    def noting(messages):
        return ["NOTHING RELEVANT"] if "PAGE (example2.org)" in messages[1]["content"] else first_sentence(messages)

    done, heard = searched(WARDS, Web(rows=rows, pages=pages), Model(pieces=noting, form=from_notes()))
    lost = by_name(done)["Ward 2 report"]
    assert lost["kind"] == "page" and lost["read"] == WHOLE and lost["where"] == rows[1]["href"] and lost["site"] == "example2.org"
    assert lost.get("noted", 0) == 0 and not lost.get("listed") and lost["traced"] is None
    first = done["text"].split("\n\n")[0]
    assert "1 page was opened and read, and no note of it was kept, so nothing below comes from it: Ward 2 report (example2.org)." in first
    # What the result was is under it, as it was: the page is still in no list, since nothing of it is in the answer.
    assert done["text"].split("\n\n")[1].startswith("- Ward 1 admitted 101 patients in March. (example1.org)")
    assert rows[1]["href"] not in done["text"] and [source["path"] for source in done["sources"]] == [rows[0]["href"], rows[2]["href"]]
    # The other two were read whole, named by a point of the answer, and their figures stand in it.
    for name in ("Ward 1 report", "Ward 3 report"):
        kept = by_name(done)[name]
        assert kept["read"] == WHOLE and kept["noted"] == 1 and kept["listed"] and kept["named"] and kept["traced"]


def test_1_a_page_whose_every_noted_line_was_left_out_says_why_and_keeps_the_lines():
    # bills.scout.1 and trip.scout.4: the note gave figures the page does not, every line was dropped, and the page was gone.
    rows, pages = wards(2)

    def noting(messages):
        return ["- The ward has 999 beds and 4,500 staff.\n"] if "PAGE (example2.org)" in messages[1]["content"] else first_sentence(messages)

    done, _ = searched(WARDS, Web(rows=rows, pages=pages), Model(pieces=noting, form=from_notes()))
    lost = by_name(done)["Ward 2 report"]
    assert lost["read"] == WHOLE and lost.get("noted", 0) == 0 and lost["dropped"] == 1
    assert done["coverage"]["left_out"] == [{"what": "line", "of": "Ward 2 report", "text": "The ward has 999 beds and 4,500 staff.",
                                             "why": "it gives a figure the page does not: 999, 4,500"}]
    first = done["text"].split("\n\n")[0]
    assert "Ward 2 report (example2.org) (every line noted from it gave a figure the page does not)" in first
    assert "1 noted line was left out because it gives a figure its source does not. It is kept in the run's record." in first


def test_2_search_results_that_were_never_opened_are_counted_and_named():
    # wardsweb.*: ten results, five pages opened, and all ten results gave five wards as if that were all of them.
    rows, pages = wards(8)
    web = Web(rows=rows, pages=pages)
    done, _ = searched(WARDS, web, Model(pieces=first_sentence, form=from_notes()))
    opened = {address for address in web.opened}
    assert len(opened) == execution.WEB_PICKS and done["coverage"]["found"] == 8 and done["coverage"]["picked"] == 5
    sources = done["coverage"]["sources"]
    assert len(sources) == 8  # every result the search gave is a source on the record, opened or not
    unopened = [one for one in sources if one["kind"] == "result"]
    assert len(unopened) == 3 and all(one["read"] == NONE and one["where"] not in opened and one["why"].startswith("found by the search and not opened") for one in unopened)
    assert all(one["kind"] == "page" and one["read"] == WHOLE for one in sources if one["where"] in opened)
    first = done["text"].split("\n\n")[0]
    assert first.startswith("The search found 8 results and 5 of them were chosen to be opened; the other 3 were not opened: ")
    assert all(f"{one['name']} ({one['site']})" in first for one in unopened)
    # With more left unopened than can be named in a sentence, they are counted there and listed on the record.
    rows, pages = wards(10)
    done, _ = searched(WARDS, Web(rows=rows, pages=pages), Model(pieces=first_sentence, form=from_notes()))
    assert "the other 5 were not opened: " in done["text"].split("\n\n")[0]
    news = [dict(row(n, f"Ward {n} news", f"Ward {n} news: figures for ward {n}."), href=f"https://news{n}.org/wards") for n in range(11, 14)]
    done, _ = searched("Find the latest news about each ward's main figure.", Web(rows=rows, news=news, pages=pages), Model(pieces=first_sentence, form=from_notes()))
    assert "the other 8 were not opened (they are listed in the run's record)." in done["text"].split("\n\n")[0]
    assert sum(1 for one in done["coverage"]["sources"] if one["kind"] == "result") == 8


def suppliers(tmp_path):
    folder = tmp_path / "Supplier sheets"
    folder.mkdir()
    sheets = {"alder.txt": "Alder Supply: lead time 6 working days, minimum order 200 boxes.", "birch.txt": "Birch Paper: lead time 9 working days, minimum order 150 reams.",
              "cedar.txt": "Cedar Inks: lead time 12 working days, minimum order 40 litres.", "dove.txt": "Dove Labels: lead time 15 working days, minimum order 500 rolls.",
              "menu.txt": "Canteen menu: soup on Monday, curry on Tuesday, pasta on Thursday.", "empty.txt": ""}
    for name, text in sheets.items():
        (folder / name).write_text(text, encoding="utf-8")
    (folder / "scan.pdf").write_bytes(b"%PDF-1.4 a scan with no words a program can read")
    (folder / "photo.png").write_bytes(b"\x89PNG not a document")
    return {"name": "Supplier sheets", "kind": "folder", "where": str(folder), "allowed": True}


EACH_SUPPLIER = "Give me one line for each supplier: its lead time and its minimum order."


def test_3_a_folder_answered_from_one_file_names_the_files_nothing_could_be_traced_to(tmp_path):
    # suppliers.analyst.*: five readable sheets were in front of the model, the form came back with one line about one
    # supplier and `used: [1]`, and the scan and the empty file were counted in "Reading the 7 files" and never spoken of.
    answer = "Alder Supply: 6 working days, minimum 200 boxes."
    done, _ = given(Model(form={"answer": answer, "used": [1]}), capabilities=["documents"], resources=[suppliers(tmp_path)], title=EACH_SUPPLIER, description="")
    sources = by_name(done)
    assert set(sources) == {"alder.txt", "birch.txt", "cedar.txt", "dove.txt", "menu.txt", "empty.txt", "scan.pdf", "photo.png"}
    assert all(one["kind"] == "file" and one["within"] == "Supplier sheets" for one in sources.values())
    # Read, named and traced are three things. All five sheets were read whole; the agent named one; one stands in the answer.
    assert all(sources[name]["read"] == WHOLE and sources[name]["words"] == sources[name]["of"] for name in ("alder.txt", "birch.txt", "cedar.txt", "dove.txt", "menu.txt"))
    assert sources["alder.txt"]["named"] and sources["alder.txt"]["traced"] and "200" in sources["alder.txt"]["evidence"]
    assert all(not sources[name]["named"] and sources[name]["traced"] is False for name in ("birch.txt", "cedar.txt", "dove.txt", "menu.txt"))
    # The scan, the empty file and the picture: not read, each with why.
    assert sources["empty.txt"]["read"] == NONE and sources["scan.pdf"]["read"] == NONE and "no words" in sources["scan.pdf"]["why"]
    assert sources["photo.png"]["read"] == NONE and "kind of file" in sources["photo.png"]["why"]
    said = done["text"].rsplit("\n\n", 1)[0]
    assert "Nothing in the answer could be traced to 4 of the 5 sources it was shown: birch.txt, cedar.txt, dove.txt, menu.txt." in said
    assert "it may only mean they were put in other words" in said and "ignored" not in done["text"].lower()
    assert "2 of the 8 files in Supplier sheets were not read" in said and "empty.txt, scan.pdf" in said
    assert "1 of the 8 files in Supplier sheets was not read" in said and "photo.png" in said
    # Under it, the answer and its sources as they were.
    assert done["text"].endswith("\n\n" + answer) and [source["path"] for source in done["sources"]] == ["Supplier sheets: alder.txt"]


def handbook(sections=400):
    return " ".join(f"Section {n} of the handbook sets rule number {n} for the staff." for n in range(1, sections + 1))


def test_4_a_long_web_page_cut_to_the_models_room_is_said_with_how_much_was_read():
    # handbook.scout.*: about two thirds of the page reached the model, and 1 result of 5 said anything was unread.
    rows = [row(1, "Staff handbook", "The staff handbook: every section and its rule.")]
    text = handbook()
    done, _ = searched("Search the web for the staff handbook and give one line for each section.",
                       Web(rows=rows, pages={rows[0]["href"]: research.Opened(rows[0]["href"], research.READ, text)}), Model(pieces=first_sentence, form=from_notes()))
    read = by_name(done)["Staff handbook"]
    assert read["read"] == PART and 0 < read["words"] < read["of"] == len(text.split()) and "longer" in read["why"]
    first = done["text"].split("\n\n")[0]
    assert f"Only a part of Staff handbook (example1.org) was read, about {read['words']:,} of {read['of']:,} words" in first
    assert coverage.ABSENT in first
    # A page cut where it was opened says how long it was, and that is the whole it is a part of.
    cut = research.Opened(rows[0]["href"], research.READ, text[:research.OPEN_CHARS], "", "", len(text))
    done, _ = searched("Search the web for the staff handbook and give one line for each section.", Web(rows=rows, pages={rows[0]["href"]: cut}),
                       Model(pieces=first_sentence, form=from_notes()))
    read = by_name(done)["Staff handbook"]
    # Its length in words is worked out from its length in letters, so it is "about": within a twentieth here.
    assert read["read"] == PART and read["words"] == len(text[:research.OPEN_CHARS].split()) and abs(read["of"] - len(text.split())) < len(text.split()) / 20
    # A page that fits is read whole, and nothing is said of it.
    short = research.Opened(rows[0]["href"], research.READ, handbook(20))
    done, _ = searched("Search the web for the staff handbook and give one line for each section.", Web(rows=rows, pages={rows[0]["href"]: short}),
                       Model(pieces=first_sentence, form=from_notes()))
    assert by_name(done)["Staff handbook"]["read"] == WHOLE and "Only a part" not in done["text"]


def test_5_a_folder_read_in_part_says_how_much_of_each_file_and_that_what_is_absent_may_be_unread(tmp_path):
    # handbook.analyst.*: "No specific key figures found in the provided excerpts" for sections it was never shown.
    papers = long_folder(tmp_path, 12)
    done, _ = given(Model(form={"answer": "Section five gives no figures.", "used": [1]}), capabilities=["documents"], resources=[papers],
                    title="Sum up each document in one line.", description="")
    sources = done["coverage"]["sources"]
    assert [one["name"] for one in sources] == [f"paper{n:02}.txt" for n in range(12)]
    assert all(one["read"] == PART and 0 < one["words"] < one["of"] and one["told"] for one in sources)
    paragraphs = done["text"].split("\n\n")
    # The sentence that was there is still first; under it, that an absence may be in what was not read.
    assert paragraphs[0].startswith("Only a part of each of the 12 files in Papers was read") and paragraphs[1] == coverage.ABSENT
    assert paragraphs[2] == "Section five gives no figures."
    # With more files than there is room for, the ones not read are named, where there used to be only their number.
    done, _ = given(Model(form={"answer": "They are about bread.", "used": [1]}), capabilities=["documents"], resources=[long_folder(tmp_path, 40)],
                    title="Sum up each document in one line.", description="")
    unread = [one for one in done["coverage"]["sources"] if one["read"] == NONE]
    covered = execution.DOCS_TOKENS // execution.FILE_SHARE
    assert len(unread) == 40 - covered and all("no room" in one["why"] for one in unread)
    assert f"{40 - covered} of the 40 files in Papers were not read (there was no room for them beside the others): {unread[0]['name']}, " in done["text"]


PROCEDURE = ("Lock the back door before anything else. Count the till with a second person present. Put the float in the safe. Switch off the ovens at the wall. "
             "Check the cold room door is shut. Set the alarm at the panel by the office. Leave within a minute of setting the alarm. Post the word CLOSED in the staff group. "
             "Hand the keys to the duty manager.")


def every_sentence(messages):
    """A note that copies the page out: more lines than a note may hold."""
    return [f"- {sentence.strip().rstrip('.')}.\n" for sentence in messages[1]["content"].split("):\n", 1)[1].split(". ") if sentence.strip()]


def test_6_a_note_that_filled_its_six_lines_is_marked_and_follows_the_handoff():
    # closing.scout-writer.*: the note of the page spent its six lines on the first steps, and the Writer, handed that
    # note whole, never saw the alarm's minute, the CLOSED message or the keys. Nothing said a page held more than its note.
    rows = [row(1, "Closing procedure", "The closing procedure: every step for closing the shop.")]
    web = Web(rows=rows, pages={rows[0]["href"]: research.Opened(rows[0]["href"], research.READ, PROCEDURE)})
    done, _ = searched("Search the web for the closing procedure and list its steps.", web, Model(pieces=every_sentence, form=from_notes()))
    noted = by_name(done)["Closing procedure"]
    assert noted["read"] == WHOLE and noted["noted"] == execution.NOTE_LINES and noted["capped"] and len(noted["notes"]) == 6
    assert noted["beyond"] and "Leave within a minute of setting the alarm." in noted["beyond"]  # what the model wrote past the sixth line is kept
    first = done["text"].split("\n\n")[0]
    assert "1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Closing procedure (example1.org)." in first
    # A page whose note is shorter than a note may be is not said to hold more.
    done, _ = searched("Search the web for the closing procedure and list its steps.", web, Model(pieces=first_sentence, form=from_notes()))
    assert not by_name(done)["Closing procedure"].get("capped") and "may say more" not in done["text"]

    # Handed to the Writer: what it is shown is what it was shown before, and the final result says it first, as the Web Scout's.
    writer = ("To close: lock the back door, count the till, ", "put the float in the safe and set the alarm.")
    model = Model(pieces=lambda messages: every_sentence(messages) if "\n\nPAGE (" in messages[1]["content"] else writer, form=from_notes())
    coordinator, _, heard = going(model, web=web, web_allowed=lambda: True)
    plan = {"run": "p1", "request": "Find the closing procedure and write it up as a short checklist.",
            "steps": [step("s1", "c1", SCOUT, "Search the web for the closing procedure and list its steps."), step("s2", "c2", WRITER, "Write it up as a short checklist.", takes=["s1"])]}
    assert coordinator.start(plan) == {"ok": True} and over(heard)
    done = last(heard)
    assert done["type"] == FINISHED, done
    (record,) = done["handoffs"]
    assert "filled the 6 lines" not in said_to(model) and record["text"] in said_to(model)  # the Writer's prompt holds the handed result and nothing new
    assert record["text"] == orchestration.handed_text("web", done["parts"][0]["text"], done["parts"][0]["sources"])
    first = done["text"].split("\n\n")[0]
    assert "Web Scout, of its part: 1 of the pages read filled the 6 lines a page's note may hold" in first
    sources = done["coverage"]["sources"]
    its_page = next(one for one in sources if one["kind"] == "page")
    assert its_page["step"] == "s1" and its_page["by"] == "Web Scout" and its_page["capped"] and its_page["final"] is True
    handed = next(one for one in sources if one["kind"] == "handoff")
    assert handed["step"] == "s2" and handed["by"] == "Writer" and handed["from_step"] == "s1" and handed["read"] == WHOLE and handed["traced"]


def test_what_the_web_scouts_own_answer_left_out_is_not_said_of_a_result_its_handed_notes_reached():
    # bills.scout-writer.0 in the real run of 5 Dec: the Web Scout's own answer had nothing of the broadband page, its
    # note was handed on whole, and the Writer used it; the final result still opened with the Web Scout's line that
    # nothing in the answer could be traced to that page. What the Writer is handed is the notes, not that answer.
    rows = [row(1, "Alarm panel", "Where the alarm panel is."), row(2, "Cold room", "How cold the freezer should be.")]
    web = Web(rows=rows, pages={rows[0]["href"]: research.Opened(rows[0]["href"], research.READ, "Set the alarm at the panel beside the office door within sixty seconds. It beeps once."),
                                rows[1]["href"]: research.Opened(rows[1]["href"], research.READ, "Check the freezer thermostat reads minus eighteen degrees. Then shut the door.")})
    ask = "Search the web for the closing checks and list them."
    alone, _ = searched(ask, web, Model(pieces=first_sentence, form=from_notes(only=["Alarm panel"])))
    assert "Nothing in the answer could be traced to 1 of the 2 sources it was shown: Cold room (example2.org)." in alone["text"].split("\n\n")[0]
    writer = ("Set the alarm at the office panel within sixty seconds, ", "and check the freezer thermostat reads minus eighteen degrees.")
    model = Model(pieces=lambda messages: first_sentence(messages) if "\n\nPAGE (" in messages[1]["content"] else writer, form=from_notes(only=["Alarm panel"]))
    coordinator, _, heard = going(model, web=web, web_allowed=lambda: True)
    plan = {"run": "p1", "request": "Find the closing checks and write them up as a checklist.",
            "steps": [step("s1", "c1", SCOUT, ask), step("s2", "c2", WRITER, "Write them up as a checklist.", takes=["s1"])]}
    assert coordinator.start(plan) == {"ok": True} and over(heard)
    done = last(heard)
    assert done["type"] == FINISHED, done
    cold = next(one for one in done["coverage"]["sources"] if one["name"] == "Cold room")
    assert cold["traced"] is False and cold["handed"] and cold["final"] is True  # on the record as it was, step by step
    assert "could be traced" not in done["text"] and not any("could be traced" in line for line in done["coverage"]["said"])
    assert done["text"].startswith("".join(writer))


# ------------------------------------------------------------ clean cases: nothing is added

def test_a_note_read_whole_and_used_adds_nothing_to_the_result():
    draft = note("Draft", "The meeting moved to Thursday because the hall is closed on Wednesday.")
    done, heard = given(Model(pieces=("The meeting has moved to Thursday, ", "as the hall is closed on Wednesday.")), resources=[draft])
    assert done["text"] == "The meeting has moved to Thursday, as the hall is closed on Wednesday."
    assert done["coverage"]["said"] == [] and done["coverage"]["cut_off"] is None and done["coverage"]["left_out"] == []
    (source,) = done["coverage"]["sources"]
    assert source["name"] == "Draft" and source["kind"] == "note" and source["read"] == WHOLE and source["words"] == source["of"] == 12 and source["traced"]
    # The ledger goes with the result and adds no step: where the work is watched is told as it always was.
    assert [event["text"] for event in heard if event["type"] == STEP] == ["Read the note Draft", "Writing the answer"]
    # A task with nothing given has nothing to account for.
    done, heard = given(Model())
    assert done["coverage"]["sources"] == [] and done["coverage"]["said"] == []


def test_a_short_folder_whose_files_all_stand_in_the_answer_adds_nothing(tmp_path):
    for name, text in {"a.txt": "People with the new desks sat 64 minutes less each day.", "b.txt": "Sitting time fell by 38 minutes a day in the second office."}.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    papers = {"name": "Papers", "kind": "folder", "where": str(tmp_path), "allowed": True}
    done, _ = given(Model(form={"answer": "One found 64 minutes less, the other 38.", "used": [1, 2]}), capabilities=["documents"], resources=[papers],
                    title="Compare these research papers.", description="")
    assert done["text"] == "One found 64 minutes less, the other 38." and done["coverage"]["said"] == []
    assert all(one["read"] == WHOLE and one["named"] and one["traced"] for one in done["coverage"]["sources"]) and len(done["coverage"]["sources"]) == 2


def test_a_search_whose_every_result_is_opened_noted_and_used_adds_nothing():
    rows, pages = wards(4)
    done, _ = searched(WARDS, Web(rows=rows, pages=pages), Model(pieces=first_sentence, form=from_notes()))
    assert done["coverage"]["said"] == [] and done["text"].startswith("- Ward ")
    assert all(one["kind"] == "page" and one["read"] == WHOLE and one["named"] and one["traced"] and one["listed"] for one in done["coverage"]["sources"])


def test_a_question_about_one_thing_in_a_folder_says_nothing_of_the_files_the_search_passed_by(tmp_path):
    # Decided on 3 December and kept: every file was searched, and a question has no need of the ones that did not match.
    done, _ = given(Model(form={"answer": "31 August 2027.", "used": [1]}), capabilities=["documents"], resources=[long_folder(tmp_path, 12)],
                    title="When does the lease end?", description="")
    assert done["text"] == "31 August 2027."
    sources = by_name(done)
    assert len(sources) == 12 and sources["paper01.txt"]["read"] == PART and sources["paper01.txt"]["named"] and sources["paper01.txt"]["traced"]
    assert all(one["quiet"] for one in sources.values()) and sum(one["read"] == NONE for one in sources.values()) >= 6
    assert all("matched" in one["why"] for one in sources.values() if one["read"] == NONE)


def test_an_answer_in_other_words_or_another_language_is_not_called_untraced():
    # The check is of shared words and figures. Where it finds no source at all in an answer it tells nothing, and nothing is said.
    notes = [note("Draft", "The meeting moved to Thursday because the hall is closed on Wednesday."), note("Agenda", "First the budget, then the summer schedule.")]
    done, _ = given(Model(pieces=("회의는 목요일로 옮겨졌습니다. ", "예산과 여름 일정 순서로 진행합니다.")), resources=notes, title="Translate these into Korean.", description="")
    assert done["text"].startswith("회의는") and done["coverage"]["said"] == []
    assert [one["traced"] for one in done["coverage"]["sources"]] == [False, False]


# ------------------------------------------------------------ what the check finds, and how it is worded

def test_a_note_nothing_in_the_answer_came_from_is_said_carefully_beside_one_that_was_used():
    notes = [note("Alder contract", "The Alder contract runs for 24 months at 310 dollars a month."), note("Birch warranty", "The Birch warranty covers batteries for 36 months.")]
    done, _ = given(Model(pieces=("The Alder contract runs 24 months ", "at 310 dollars a month.")), resources=notes, title="Sum up what these two say.", description="")
    sources = by_name(done)
    assert sources["Alder contract"]["traced"] and sources["Alder contract"]["named"] and sources["Birch warranty"]["traced"] is False
    assert sources["Birch warranty"]["read"] == WHOLE  # it was read: that is one question, and whether it stands in the answer another
    first = done["text"].split("\n\n")[0]
    assert first == ("Nothing in the answer could be traced to 1 of the 2 sources it was shown: Birch warranty. "
                     "That is a check of shared words and figures, so it may only mean it was put in other words.")
    assert "ignored" not in done["text"].lower() and done["text"].endswith("\n\nThe Alder contract runs 24 months at 310 dollars a month.")


def test_what_was_cut_or_left_unread_is_on_the_ledger_and_said_once():
    # The sentences that were there say it already: the ledger holds the same thing, and nothing is said twice.
    long = " ".join(f"word{n}" for n in range(1200))
    done, _ = given(resources=[note("First", long), note("Second", long), note("Third", long), note("Blank", "")])
    sources = by_name(done)
    assert sources["First"]["read"] == PART and sources["Second"]["read"] in (PART, NONE) and sources["Third"]["read"] == NONE
    assert sources["First"]["words"] < sources["First"]["of"] == 1200 and sources["First"]["told"] and sources["Third"]["told"]
    assert sources["Blank"]["read"] == NONE and sources["Blank"]["why"] == "it is empty"
    paragraphs = done["text"].split("\n\n")
    assert paragraphs[0].startswith("Only the first part of First was read") and done["text"].count("First was read") == 1
    assert paragraphs[1] == "Blank was not read (it is empty)." and coverage.ABSENT not in done["text"]


def test_a_point_and_a_line_left_out_for_a_figure_are_kept_with_why_and_said():
    rows, pages = wards(2)
    points = [{"says": "Ward 1 admitted 101 patients in March.", "from": [1]}, {"says": "Together the wards admitted 2,050 patients.", "from": [1, 2]}]
    done, _ = searched(WARDS, Web(rows=rows, pages=pages), Model(pieces=first_sentence, form=from_notes(points=points)))
    (kept_out,) = done["coverage"]["left_out"]
    assert kept_out["what"] == "point" and kept_out["text"] == "Together the wards admitted 2,050 patients." and "2,050" in kept_out["why"]
    assert "1 point of the answer was left out because it gives a figure its source does not. It is kept in the run's record." in done["text"].split("\n\n")[0]
    assert "2,050" not in done["text"]


# ------------------------------------------------------------ an answer that ran out of room

class Full(Model):
    """A model whose answer filled its room: what it read and what it wrote come to all it holds."""

    def __init__(self, tokens, reason="", **more):
        super().__init__(**more)
        self.tokens, self.reason = tokens, reason

    def chat(self, *asked, **more):
        yield from super().chat(*asked, **more)
        self.last_tokens, self.last_reason = self.tokens, self.reason


def test_an_answer_that_filled_the_models_room_is_said_first_and_kept_apart_from_what_was_read():
    # trip.writer.0, repair.writer.2 and bills.scout-writer.0: read plus written exactly 4,096 tokens, stopped mid-sentence, handed over as finished.
    draft = note("Trip costs", "The fare is 88 dollars and the hotel is 140 dollars a night.")
    done, heard = given(Full((1164, 2932), pieces=("The fare is 88 dollars. Wait, ", "is it possible that the hotel")), end=INCOMPLETE, resources=[draft])
    assert done["coverage"]["cut_off"] == {"read": 1164, "written": 2932, "room": 4096}
    assert done["text"].split("\n\n")[0] == ("This answer is not complete: the built-in model ran out of room while writing it and stopped part-way. "
                                             "It had read 1,164 tokens and written 2,932, and 4,096 is all it holds at once.")
    # It is not a matter of what was read: the note was read whole and stands in the answer.
    (source,) = done["coverage"]["sources"]
    assert source["read"] == WHOLE and source["traced"]
    # Kept apart from the sources on the record. Since R1 (6 Dec 2026) the run ends Incomplete, never Finished: what it
    # wrote is kept, the model's own words apart from code's lines, with why, and nothing offers it as a finished answer.
    assert heard[-1]["type"] == INCOMPLETE and not any(event["type"] == FINISHED for event in heard)
    assert done["why"] == done["text"].split("\n\n")[0] and done["coverage"]["said"][0] == done["why"]
    assert done["answer"] == "The fare is 88 dollars. Wait, is it possible that the hotel" and done["text"].endswith(done["answer"])
    assert done["cut_off"] == {"read": 1164, "written": 2932, "room": 4096, "call": "text"} and "raw" not in done
    # The model's own word that it stopped for length counts too; an answer that fits is not said to be cut.
    done, _ = given(Full((900, 500), reason="length", pieces=("The fare is 88 dollars.",)), end=INCOMPLETE, resources=[draft])
    assert done["coverage"]["cut_off"] == {"read": 900, "written": 500, "room": 4096} and done["text"].startswith("This answer is not complete")
    done, _ = given(Full((900, 500), reason="stop", pieces=("The fare is 88 dollars.",)), resources=[draft])
    assert done["coverage"]["cut_off"] is None and done["text"] == "The fare is 88 dollars."


def test_the_model_wrapper_keeps_why_the_last_answer_ended():
    ollama = Ollama()
    ollama._count({"done": True, "done_reason": "length", "prompt_eval_count": 1164, "eval_count": 2932})
    assert ollama.last_tokens == (1164, 2932) and ollama.last_reason == "length"


# ------------------------------------------------------------ several agents on one request

def studies(tmp_path):
    folder = tmp_path / "Studies"
    folder.mkdir(exist_ok=True)
    (folder / "study-a.txt").write_text("We followed 120 office workers for six months. People with the new desks sat 64 minutes less each day.", encoding="utf-8")
    (folder / "study-b.txt").write_text("This study ran for twelve months with 48 people. The effect faded after month nine in the warehouse.", encoding="utf-8")
    return {"name": "Studies", "kind": "folder", "where": str(folder), "allowed": True}


def two_steps(tmp_path, findings, report, used=None):
    model = Model(pieces=report, form=lambda messages, schema: {"answer": findings, "used": used or schema["properties"]["used"]["items"]["enum"]})
    coordinator, _, heard = going(model)
    plan = {"run": "p1", "request": "Go through the two desk studies and write me a short report.",
            "steps": [step("s1", "c1", ANALYST, "Find the key numbers in these studies.", resources=[studies(tmp_path)]),
                      step("s2", "c2", WRITER, "Write a short report from the findings.", takes=["s1"])]}
    assert coordinator.start(plan) == {"ok": True} and over(heard)
    done = last(heard)
    assert done["type"] == FINISHED, done
    return done, model


def test_the_original_sources_are_followed_through_a_handoff_into_the_final_result(tmp_path):
    findings = "The first study followed 120 workers, who sat 64 minutes less. The second ran with 48 people, and its effect faded after month nine."
    done, _ = two_steps(tmp_path, findings, ("Across 120 workers, sitting fell by 64 minutes a day. ", "With 48 people the effect faded after nine months."))
    sources = done["coverage"]["sources"]
    files = [one for one in sources if one["kind"] == "file"]
    assert [(one["name"], one["step"], one["by"], one["read"]) for one in files] == [("study-a.txt", "s1", "Research Analyst", WHOLE), ("study-b.txt", "s1", "Research Analyst", WHOLE)]
    assert all(one["traced"] and one["handed"] and one["final"] for one in files)  # in the analyst's findings, in what was handed over, and in the report
    (handed,) = [one for one in sources if one["kind"] == "handoff"]
    assert handed["step"] == "s2" and handed["from_step"] == "s1" and handed["from_agent"] == "Research Analyst" and handed["read"] == WHOLE and handed["traced"]
    # A clean collaboration's result is what it was: nothing is put in front of it.
    assert done["coverage"]["said"] == [] and done["text"].startswith("Across 120 workers")
    assert all(part["coverage"]["sources"] for part in done["parts"])


def test_a_source_that_did_not_come_through_a_handoff_is_said_in_the_final_result(tmp_path):
    # 5b: a chain showed no trace of a file it had lost, and the final report read as whole.
    findings = "The first study followed 120 workers, who sat 64 minutes less each day."
    done, model = two_steps(tmp_path, findings, ("Across 120 workers, ", "sitting fell by 64 minutes a day."), used=[1])
    files = {one["name"]: one for one in done["coverage"]["sources"] if one["kind"] == "file"}
    assert files["study-a.txt"]["final"] is True and files["study-b.txt"]["read"] == WHOLE and not files["study-b.txt"]["named"]
    assert files["study-b.txt"]["traced"] is False and files["study-b.txt"]["handed"] is False and files["study-b.txt"]["final"] is False
    first = done["text"].split("\n\n")[0]
    # Said once, as what was handed over: the analyst's own answer is what was handed, and its own line would say it twice.
    assert "Nothing in what Research Analyst handed over could be traced to 1 of the 2 sources it was shown: study-b.txt." in first
    assert "of its part: Nothing in the answer" not in first
    assert "ignored" not in done["text"].lower()
    # The Writer was shown what it was always shown: the analyst's findings, and none of this.
    assert "could be traced" not in said_to(model) and findings in said_to(model)
    # A source that was handed over and that the last agent's text shows nothing of.
    findings = "The first study followed 120 workers, who sat 64 minutes less. The second ran with 48 people, and its effect faded after month nine."
    done, _ = two_steps(tmp_path, findings, ("Across 120 workers, ", "sitting fell by 64 minutes a day."))
    files = {one["name"]: one for one in done["coverage"]["sources"] if one["kind"] == "file"}
    assert files["study-b.txt"]["traced"] and files["study-b.txt"]["handed"] and "48" in files["study-b.txt"]["passed"] and files["study-b.txt"]["final"] is False
    assert "Nothing in this result could be traced to 1 of the 2 sources Research Analyst drew on: study-b.txt." in done["text"].split("\n\n")[0]


def test_a_source_the_final_text_names_has_come_through_though_few_of_its_words_did():
    # suppliers.scout-writer.0 in the real run of 5 Dec: the Writer wrote "Dale Freight has a lead time of 2 working days
    # and a minimum order of 4 pallets.", and the result opened by saying nothing in it could be traced to Dale Freight.
    # One-digit figures are not counted, and two of the page's words were too few; its name was there all along.
    entry = {"name": "Dale Freight: supplier sheet", "kind": "page", "site": "dale-freight.example", "passed": ["collection", "evaluation", "freight", "noted", "pallets", "sheet"]}
    assert coverage.reached(entry, "- Dale Freight has a lead time of 2 working days and a minimum order of 4 pallets.") is True
    assert coverage.reached(entry, "- Alder Supply has a lead time of 6 working days.") is False
    # A name that is only the task's own words is not the source being named.
    entry = {"name": "Staff handbook", "kind": "page", "site": "harrowgate-staff.example", "passed": ["section", "uniform", "breaks"]}
    assert coverage.reached(entry, "The staff handbook sets out the rules.", "List each section of the staff handbook.") is False
    # A file is named by its name without its ending, as a whole word: "study-a" is not found inside "study about".
    entry = {"name": "study-a.txt", "kind": "file", "passed": ["120", "minutes"]}
    assert coverage.reached(entry, "One study about desks.") is False and coverage.reached(entry, "As study-a found, desks help.") is True


# ------------------------------------------------------------ the check itself

def test_what_counts_as_traced():
    said = coverage.marks("The Alder contract runs 24 months at 310 dollars a month.")
    assert {"alder", "contract", "months", "dollars", "month", "24", "310"} == said  # figures of two digits or more, and words of five letters
    assert coverage.marks("4,500 staff in 2026.") == {"4500", "staff", "2026"}
    assert coverage.marks("회의 일정") == {"회의", "일정"}  # another script's words are short: two letters count
    mine = coverage.marks("The Birch warranty covers batteries for 36 months.")
    # One figure only it holds is enough; so are three of its own words, or half of them where it has few.
    assert coverage.found_in(mine, said, coverage.marks("It lasts 36 months.")) == (["36"], False)
    assert coverage.found_in(mine, said, coverage.marks("The warranty covers batteries.")) == (["batteries", "covers", "warranty"], False)
    assert coverage.found_in(mine, said, coverage.marks("There is a warranty.")) == ([], False)
    assert coverage.found_in(mine, said, coverage.marks("It runs for some months.")) == ([], False)  # a word it shares with another source says nothing
    # Two copies of one text hold nothing of their own: they are traced by what they share, and marked so.
    assert coverage.found_in(said, said, coverage.marks("The contract costs 310 dollars."))[1] is True


def test_a_ledger_too_long_to_list_counts_the_files_that_were_only_passed_by():
    ledger = coverage.Ledger()
    ledger.add("read.txt", coverage.FILE, WHOLE, shown="Bread and its baking.", within="Papers")
    for n in range(coverage.MAX_LISTED + 300):
        ledger.add(f"other{n}.txt", coverage.FILE, NONE, within="Papers", why="searched, and no passage of it matched the task's words", quiet=True, spare=True)
    record = ledger.record()
    assert len(record["sources"]) == coverage.MAX_LISTED + 1 and record["sources"][0]["name"] == "read.txt"
    assert record["sources"][-1] == {"name": "301 more files", "kind": "file", "read": NONE, "count": 301, "within": "Papers",
                                     "why": "searched, and no passage of it matched the task's words"}
