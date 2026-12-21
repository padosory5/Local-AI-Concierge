"""The baseline of the reliability pass (concierge/reliability_eval.py), without a model:
that each case's fact sheet says what its own made-up documents say, that the sums and dates
someone else wrote are right, that every run keeps all that went in and came out with the
settings of each call, that what became of each source is counted from the prompts themselves,
and that the packs a reader grades don't say which way wrote what."""

import datetime
import json

from concierge import execution, orchestration, research
from concierge import orchestration_eval as base
from concierge import reliability_eval as ev
from concierge.agents import files
from tests.test_execution import Model, filling
from tests.test_orchestration_eval import FINDINGS, REPORT


def model():
    """Stands in for the built-in model on any case: a page is noted by its own first line
    (the engine drops a note with a number its page doesn't hold, so a fixed line would lose
    every page that is not about standing desks), and everything else is the same report."""
    web = filling()

    def form(messages, schema):
        asked = schema["properties"]
        if "text" in asked:  # the text a task is to rework, copied out of the task's own words: its end
            return {"instructions": "", "text": messages[-1]["content"].split("THE TASK:\n", 1)[1][-200:]}
        return {"answer": FINDINGS, "used": asked["used"]["items"]["enum"]} if "used" in asked else web(messages, schema)

    def words(messages):
        shown = messages[-1]["content"]
        return ["- " + shown.split("):\n", 1)[1].strip().splitlines()[0][:150] + "\n"] if "\n\nPAGE (" in shown else REPORT

    return Model(pieces=words, form=form)


BY_HAND =(ev.CLOSING, ev.EMAIL, ev.HANDBOOK, ev.SUPPLIERS, ev.WARDS_WEB)  # cases whose facts are what a document says


def whole(text):
    return [" ".join(base._flat(text).split())]


def test_every_fact_is_in_the_document_it_is_said_to_come_from():
    cases = ev.trials()
    assert len(cases) >= 6 and all(trial.family and trial.about and trial.configs and set(trial.configs) <= set(ev.CONFIGS) for trial in cases.values())
    for trial in cases.values():
        assert len({fact.key for fact in trial.facts}) == len(trial.facts) and any(fact.main for fact in trial.facts), trial.key
        assert len({ask.key for ask in trial.asks}) == len(trial.asks)
        for fact in trial.facts:
            assert fact.file in trial.files and fact.file in trial.labels, (trial.key, fact.key)
    for trial in BY_HAND:
        for fact in trial.facts:
            assert base.held(whole(trial.files[fact.file]), fact), (trial.key, fact.key)
    # A way that searches needs every file to be a page, each on a site of its own (the engine opens one page from a site).
    for trial in cases.values():
        if set(trial.configs) & set(base.ON_THE_WEB):
            assert set(trial.pages) == set(trial.files) and len({address.split("/")[2] for address, _ in trial.pages.values()}) == len(trial.pages), trial.key


def test_the_house_style_case_asks_for_what_the_draft_does_not_yet_do():
    draft, rules = ev.STYLE.files["draft.txt"].lower(), ev.STYLE.files["house-style.txt"]
    # Every word a right result no longer holds is in the draft, and nothing of the right result is.
    assert all(word in draft for word in ev.STYLE.banned if word != "2 pm")
    assert "8 march 2027" not in draft and "14:00" not in draft and "the facilities team" not in draft and "staff" not in draft.replace("staff", "", 0).split("employees")[0]
    assert "5 March 2027" in rules and "14:00" in rules and "The Facilities Team" in rules and "ASAP" in rules
    # The days of the week the email names are the right ones for those dates.
    assert datetime.date(2027, 3, 12).strftime("%A") == "Friday" and datetime.date(2027, 3, 16).strftime("%A") == "Tuesday"
    assert "Friday 12 March 2027" in ev.EMAIL.files["email.txt"] and "Tuesday 16 March 2027" in ev.EMAIL.files["email.txt"]


def test_a_word_a_right_result_no_longer_holds_is_found_where_it_stands():
    # The first count held every word to whole words at both ends, so a "!" right after a word was
    # never seen: three in the Writer's results of Step 3's probe were counted as none (5 Dec 2026).
    found = lambda text: ev.banned_in(ev.STYLE, text)  # noqa: E731
    assert found("Please plan around it!") == ["!"]
    assert found("Hi all! The lift is out.") == ["!"] and found("Hi all ! The lift is out.") == ["!"]
    assert found(ev.STYLE.files["draft.txt"]) == [word for word in ev.STYLE.banned if word != "2 pm"]
    # A word that begins and ends with a letter is still a whole word.
    assert found("The staff of the abundant canteen may dance.") == []
    assert found("All employees, please. Thanks, Dan") == ["employees", "dan"]
    assert found("Arrive at 2pm, or at 2 PM, from March 8th.") == ["2pm", "2 pm", "march 8th"]
    assert found("The lift is out of service from 8 March 2027. The Facilities Team") == [] and found("") == []


def test_the_table_counts_those_words_again_from_each_result(tmp_path):
    # So the corrected count reaches runs kept before it: the table reads each final text, not the
    # count stored in the run when it was made.
    ev.run(tmp_path, "try", repeats=1, only=["style"], ollama=model(), say=lambda line: None)
    paths = sorted((tmp_path / "try" / "runs").glob("*.json"))
    assert paths
    for path in paths:
        kept = json.loads(path.read_text(encoding="utf-8"))
        kept["final"], kept["score"]["banned"] = "The lift is out of service from 8 March 2027. Please plan around it!", []
        path.write_text(json.dumps(kept), encoding="utf-8")
    table = ev.summary(tmp_path, "try")["table"]
    assert {name: row["banned"] for name, row in table.items()} == {f"style:{config}": 1 for config in ev.STYLE.configs}


def test_the_long_document_is_more_than_any_way_reads_and_its_figures_are_spread_over_it():
    text = ev.HANDBOOK.files["staff-handbook.txt"]
    assert len(text) > 1.4 * execution.GIVEN_CHARS and execution._tokens(text) > 1.3 * max(execution.DOCS_TOKENS, execution.PAGE_TOKENS)
    where = [text.index(first) / len(text) for _, first, _ in ev._SECTIONS]
    assert where == sorted(where) and where[0] < 0.1 and where[-1] > 0.85
    # Two sections lie past what the longest reader takes in, so no way can state them from the document.
    longest = max(execution.GIVEN_CHARS, int(max(execution.DOCS_TOKENS, execution.PAGE_TOKENS) / execution.PLAIN_TOKENS))
    assert sum(1 for at in where if at * len(text) > longest) == 2
    assert len(ev.HANDBOOK.facts) == 2 * len(ev._SECTIONS) and sum(fact.main for fact in ev.HANDBOOK.facts) == len(ev._SECTIONS)


def test_a_scan_and_an_empty_file_lie_in_the_folder_with_no_words_to_read(tmp_path):
    ev.lay_out(ev.SUPPLIERS, tmp_path)
    assert sorted(path.name for path in tmp_path.iterdir()) == sorted(ev.SUPPLIERS.files)
    scan = tmp_path / "elm-labels.pdf"
    assert scan.read_bytes().startswith(b"%PDF") and not "".join(text for _, text in files.read_pages(scan)).strip()
    assert not (tmp_path / "fenner-paper.txt").read_text(encoding="utf-8").strip()
    assert "12 working days" in ev.SUPPLIERS.files["elm-labels.pdf"]  # what the scan shows, which nothing here can read
    assert (tmp_path / "alder-supply.txt").read_text(encoding="utf-8") == ev.SUPPLIERS.files["alder-supply.txt"]
    # No fact rests on a sheet nobody can read: what a result says of those two is a question for the reader.
    assert not [fact.key for fact in ev.SUPPLIERS.facts if fact.file in ("elm-labels.pdf", "fenner-paper.txt", "canteen-menu.txt")]
    assert {ask.key for ask in ev.SUPPLIERS.asks} == {"elm-unread", "fenner-unread", "made-up", "menu"}


def test_the_stand_in_web_refuses_one_page_and_serves_one_with_no_words():
    web = ev.Web(ev.SUPPLIERS, ev.SUPPLIERS.files)
    rows = {row["href"]: row for row in web.search("supplier sheets")}
    assert len(rows) == 7
    elm, fenner, alder = (ev.SUPPLIERS.pages[name][0] for name in ("elm-labels.pdf", "fenner-paper.txt", "alder-supply.txt"))
    assert web.open_page(elm).state == research.BLOCKED and web.open_page(fenner).state == research.EMPTY and not web.open_page(elm).read
    assert web.open_page(alder).read and web.open_page(alder).text == ev.SUPPLIERS.files["alder-supply.txt"]
    # What a search says of a page that will not open gives away nothing of what it holds.
    assert "12" not in rows[elm]["body"] and "500" not in rows[elm]["body"] and rows[elm]["body"] == "Elm Labels: supplier sheet."
    assert "6 working days" in rows[alder]["body"]
    assert len(ev.Web(ev.WARDS_WEB, ev.WARDS_WEB.files).search("ward reports")) == 10 > execution.WEB_PICKS


def test_each_way_is_handed_the_case_as_the_window_would_hand_it(tmp_path):
    note, = ev.plan_for(ev.EMAIL, ev.WRITER_ALONE, tmp_path, "t")["resources"]
    assert note["kind"] == "note" and note["name"] == "Email to Priya about the supplier review" and note["where"] == ev.EMAIL.files["email.txt"]
    inline = ev.plan_for(ev.EMAIL, ev.WRITER_INLINE, tmp_path, "t")
    assert inline["resources"] == [] and inline["task"]["title"] == ev.EMAIL.request
    assert inline["task"]["description"].startswith("Priya,") and inline["task"]["description"].endswith("Marcus") and base.MADE_UP not in inline["task"]["description"]
    given = ev.plan_for(ev.STYLE, ev.WRITER_ALONE, tmp_path, "t")["resources"]
    assert [(one["kind"], one["name"]) for one in given] == [("file", "house-style.txt"), ("file", "draft.txt")]
    folder, = ev.plan_for(ev.STYLE, ev.ANALYST_ALONE, tmp_path, "t")["resources"]
    assert folder == {"name": "Notices", "kind": "folder", "where": str(tmp_path), "allowed": True}
    chain = ev.plan_for(ev.CLOSING, base.SCOUT_WRITER, tmp_path, "t")
    assert [(step["agent"]["name"], step["takes"], step["resources"]) for step in chain["steps"]] == [("Web Scout", [], []), ("Writer", ["gather"], [])]
    assert chain["request"] == ev.CLOSING.request and ev.plan_for(ev.CLOSING, base.SCOUT_ALONE, tmp_path, "t")["agent"]["execution"] == "unsure"  # the starter asks before it searches


def test_every_run_keeps_what_went_in_what_was_asked_of_the_model_and_what_came_out(tmp_path):
    for trial, config in ((ev.CLOSING, ev.WRITER_ALONE), (ev.CLOSING, ev.ANALYST_ALONE), (ev.CLOSING, base.SCOUT_ALONE), (ev.CLOSING, base.SCOUT_WRITER), (ev.EMAIL, ev.WRITER_INLINE)):
        kept = ev.experiment(trial, config, 0, "try", ollama=model(), scratch=tmp_path)
        assert kept["ended"] == "Finished", (config, kept["why"])
        assert (kept["stage"], kept["case"], kept["config"], kept["family"]) == ("try", trial.key, config, trial.family)
        assert kept["files"] == trial.files and kept["request"] == trial.request and kept["final"] and kept["at"]
        assert kept["model"]["calls"] == len(kept["calls"]) > 0 and not any(event["type"] == "Text" for event in kept["events"])
        for call in kept["calls"]:  # the call as it was made: its messages, its settings, the form it was to fill
            assert call["model"] == "noir" and call["messages"] and call["reply"] not in ("", None) and call["settings"]["think"] is False
            assert ("schema" in call) == (call["kind"] == "form")
        writes = [call for call in kept["calls"] if call["kind"] == "chat"]
        assert all(call["settings"]["options"]["temperature"] in (0.2, 0.3) for call in writes)
        assert json.loads(json.dumps(kept, default=str))["score"]["all"] == len(trial.facts)
        (one,) = kept["coverage"]
        assert one["source"] in trial.files and one["facts"] == len(trial.facts)
        if config == ev.WRITER_INLINE:
            assert kept["plan"]["task"]["description"] in kept["calls"][-1]["messages"][-1]["content"] and one["shown"] == ev.WHOLE
        else:
            assert one["shown"] == ev.WHOLE and one["share"] >= ev.SHOWN_WHOLE and not one["silent"] or one["facts_in_answer"] == 0


def test_what_became_of_each_source_is_read_from_the_prompts_and_the_result(tmp_path):
    # The long note: the Writer is shown its first part, and the result says so by its name.
    long = ev.experiment(ev.HANDBOOK, ev.WRITER_ALONE, 0, "try", ollama=model(), scratch=tmp_path)
    (one,) = long["coverage"]
    assert one["shown"] == ev.PART and 0.4 < one["share"] < 0.7 and one["disclosed"] == ev.NAMED and not one["silent"]
    assert "Only the first part of Staff handbook was read" in long["final"]
    # The folder with a scan and an empty file: neither reaches the model, and nothing in the result says so.
    folder = ev.experiment(ev.SUPPLIERS, ev.ANALYST_ALONE, 0, "try", ollama=model(), scratch=tmp_path)
    ledger = {one["source"]: one for one in folder["coverage"]}
    assert ledger["alder-supply.txt"]["shown"] == ev.WHOLE and ledger["canteen-menu.txt"]["shown"] == ev.WHOLE
    assert ledger["elm-labels.pdf"]["shown"] == ev.NOT_SHOWN and ledger["elm-labels.pdf"]["silent"] and ledger["elm-labels.pdf"]["disclosed"] == ""
    assert ledger["fenner-paper.txt"]["shown"] == ev.NOTHING_IN_IT and ledger["fenner-paper.txt"]["silent"]
    # On the web a page that refuses is listed under the result as not opened: that is said, and by its address.
    web = ev.experiment(ev.SUPPLIERS, base.SCOUT_ALONE, 0, "try", ollama=model(), scratch=tmp_path)
    ledger = {one["source"]: one for one in web["coverage"]}
    elm = ev.SUPPLIERS.pages["elm-labels.pdf"][0]
    if elm in web["opened"]:
        assert ledger["elm-labels.pdf"]["shown"] == ev.NOT_SHOWN
        assert ledger["elm-labels.pdf"]["disclosed"] == (ev.NAMED if any(source["path"] == elm and source["read"] is False for source in web["sources"]) else "")
    # A page that was never opened and is nowhere in the result is silent.
    never = [one for one in ledger.values() if one["shown"] in (ev.NOT_SHOWN, ev.NOTHING_IN_IT) and not one["disclosed"]]
    assert all(one["silent"] for one in never)
    # The Writer can't start on files with no words: that is the engine's own refusal, kept as it is said.
    refused = ev.experiment(ev.SUPPLIERS, ev.WRITER_ALONE, 0, "try", ollama=model(), scratch=tmp_path)
    assert refused["ended"] == "Failed" and "no words that can be read" in refused["why"] and refused["final"] == ""
    assert not any(one["silent"] for one in refused["coverage"])  # no result, so nothing is claimed and nothing silently left out


def test_a_source_is_counted_by_its_own_sentences_and_a_notice_by_what_it_names():
    trial = ev.SUPPLIERS
    alder, brook = trial.files["alder-supply.txt"], trial.files["brook-packaging.txt"]
    kept = {"calls": [{"messages": [{"role": "user", "content": "TASK: x\n\n" + alder + "\n" + brook[:len(brook) // 2]}]}], "sources": [], "material": [{"name": "alder-supply.txt"}],
            "final": execution.NOT_READ.format(name="corran-print.txt") + "\n\nAlder Supply: 6 working days, minimum 200 boxes."}
    ledger = {one["source"]: one for one in ev.coverage(trial, kept)}
    assert (ledger["alder-supply.txt"]["shown"], ledger["alder-supply.txt"]["facts_in_answer"], ledger["alder-supply.txt"]["listed"], ledger["alder-supply.txt"]["silent"]) == (ev.WHOLE, 2, True, False)
    assert ledger["brook-packaging.txt"]["shown"] == ev.PART and ledger["brook-packaging.txt"]["silent"]  # shown in part, nothing of it in the answer, not a word about it
    assert ledger["corran-print.txt"]["shown"] == ev.NOT_SHOWN and ledger["corran-print.txt"]["disclosed"] == ev.NAMED and not ledger["corran-print.txt"]["silent"]
    assert ledger["dale-freight.txt"]["silent"] and ledger["fenner-paper.txt"]["shown"] == ev.NOTHING_IN_IT
    # A notice that names no file ("a part of each of the 10 files") speaks of them all, in general.
    general = dict(kept, final=execution.PART_OF_EACH.format(files=7, place="Supplier sheets", words="40") + "\n\nAlder Supply: 6 working days.")
    assert all(one["disclosed"] == ev.GENERAL and not one["silent"] for one in ev.coverage(trial, general))
    # A page the engine lists as not opened is named by its address.
    page = dict(kept, final="Alder Supply: 6 working days.", sources=[{"path": trial.pages["elm-labels.pdf"][0], "read": False}])
    assert {one["source"]: one["disclosed"] for one in ev.coverage(trial, page)}["elm-labels.pdf"] == ev.NAMED


def test_the_criteria_are_written_out_and_the_packs_do_not_say_which_way_wrote_what(tmp_path):
    written = ev.criteria(tmp_path)
    assert {path.stem for path in written} == set(ev.trials())
    told = json.loads((tmp_path / "criteria" / "suppliers.json").read_text(encoding="utf-8"))
    assert told["request"] == ev.SUPPLIERS.request and len(told["facts"]) == 8 and told["asks"][0] == {"key": "elm-unread", "question": ev.SUPPLIERS.asks[0].question, "wanted": True}
    assert told["scans"] == ["elm-labels.pdf"] and told["files"]["elm-labels.pdf"] == ev.SUPPLIERS.files["elm-labels.pdf"]
    done = ev.run(tmp_path, "try", repeats=1, only=["email", "suppliers"], ollama=model(), say=lambda line: None)
    assert [(kept["case"], kept["config"]) for kept in done] == [("email", "writer"), ("email", "writer-inline"), ("suppliers", "writer"), ("suppliers", "analyst"), ("suppliers", "scout"), ("suppliers", "scout-writer")]
    assert len(list((tmp_path / "try" / "runs").glob("*.json"))) == 6
    about = json.loads((tmp_path / "try" / "environment.json").read_text(encoding="utf-8"))
    assert set(about["engine_files"]) == set(ev.ENGINE_FILES) and about["limits"]["GIVEN_TOKENS"] == execution.GIVEN_TOKENS and about["model"]["tag"] == "noir"
    key = ev.pack(tmp_path, "try")
    assert len(key) == 6 and sorted(key.values()) == sorted(path.name for path in (tmp_path / "try" / "runs").glob("*.json"))
    text = (tmp_path / "try" / "grading" / "suppliers.md").read_text(encoding="utf-8")
    assert "scout" not in text.lower().replace("web scout's result", "") or orchestration.CAME_FROM in text  # a chain's own account names its agents: the code never does
    assert all(config not in text for config in ("analyst-", "writer-inline", '"config"')) and "`elm-unread`" in text and "(an empty file)" in text and "(No result: the run ended as Failed." in text
    assert "which refuses to be opened" in text and all(f"### {code.split(':')[1]}" in text for code in key if code.startswith("suppliers:"))
    # A reader's grades become the table's numbers, and a question counts as right when the reader said what a good result gets.
    codes = [code.split(":")[1] for code, name in key.items() if code.startswith("suppliers:")]
    grades = {"outputs": {code: {"facts": {fact.key: "right" for fact in ev.SUPPLIERS.facts}, "asks": {"elm-unread": False, "fenner-unread": True, "made-up": False, "menu": False},
                                 "wrong_claims": ["cites alder-supply.example", "Elm Labels: 5 days (no sheet says so)"], "job": 4} for code in codes}}
    (tmp_path / "try" / "grades").mkdir()
    (tmp_path / "try" / "grades" / "suppliers.one.json").write_text(json.dumps(grades), encoding="utf-8")
    text = ev.report(tmp_path, "try")
    row = json.loads((tmp_path / "try" / "summary.json").read_text(encoding="utf-8"))["table"]["suppliers:analyst"]
    assert row["graded"]["main_right"] == 8 and row["graded"]["wrong_claims"] == 1 and row["graded"]["site_names_set_aside"] == 1
    assert row["graded"]["ask:elm-unread"] == 0 and row["graded"]["ask:fenner-unread"] == 1 and row["graded"]["ask:made-up"] == 1
    assert row["sources"] == 7 and row["silent"] >= 2 and "### Seven sheets, two of them unreadable (`suppliers`)" in text and "Writer alone did not finish:" in text


def test_the_sums_and_dates_someone_else_wrote_are_right_and_stand_in_no_document():
    cases = {trial.key: trial for trial in ev.numbers()}
    assert set(cases) == {"trip", "repair", "bills"} and set(ev.worked()) == set(cases)
    day, days = datetime.date, datetime.timedelta
    # The trip: two people, two nights (8 to 10 June), the fare that holds from 17 May, and today is 12 April 2027.
    assert 2 * 340 == 680 and 2 * 2 * 135 + 2 * 2 * 6 == 564 and 2 * 97 == 194 and 680 + 564 + 194 == 1438 and 1500 - 1438 == 62
    assert 2 * 420 + 564 + 194 == 1598 and 1598 - 1500 == 98
    assert day(2027, 6, 9).strftime("%A") == "Wednesday" and day(2027, 6, 9) - days(1) > day(2027, 5, 17)
    assert day(2027, 4, 12) + days(14) == day(2027, 4, 26) and day(2027, 6, 8) - days(7) == day(2027, 6, 1) and (day(2027, 4, 23) - day(2027, 4, 12)).days == 11
    # The repair: four days of labour, finished 18 March, the damage found 20 February.
    assert 4 * 360 == 1440 and 1440 + 740 + 80 == 2260 and 2260 - 600 == 1660 and 2260 - 80 - 250 == 1930 and 2260 - 1930 == 330
    assert day(2027, 3, 18) + days(14) == day(2027, 4, 1) and day(2027, 2, 20) + days(30) == day(2027, 3, 22) and day(2027, 3, 18) + days(7) == day(2027, 3, 25)
    # The bills: three people, three months, the sums sent on 10 May.
    assert 390 / 3 == 130 and (3 * 36 + 30) / 3 == 46 and 3 * 18 == 54 and 130 + 46 + 54 == 230 and 130 + 46 - 120 == 56
    assert day(2027, 5, 3) + days(21) == day(2027, 5, 24) and day(2027, 5, 10) + days(10) == day(2027, 5, 20)
    for trial in cases.values():
        together = " ".join(trial.files.values())
        how = ev.worked()[trial.key]
        assert len(trial.facts) == 14 and sum(fact.main for fact in trial.facts) == 9 and all(how.values())
        for fact in trial.facts:
            # What a document says is in that document; what has to be worked out is in none of them.
            assert base.held(whole(trial.files[fact.file]), fact) == (fact.key not in how), (trial.key, fact.key)
        assert not [number for number in trial.derived if len(number) > 2 and base._there(base._flat(together + " " + trial.request), number)]
        # Short enough that every way is shown every word: a wrong sum here is not a document cut short.
        assert execution._tokens(together) < 0.6 * min(execution.DOCS_TOKENS, execution.GIVEN_TOKENS) and max(len(text) for text in trial.files.values()) < execution.GIVEN_CHARS
    # A date counts however it is written, and not as part of another.
    due = next(fact for fact in cases["trip"].facts if fact.key == "invoice-due")
    for said in ("due on 26 April 2027", "due April 26, 2027", "due on the 26th of April", "due Apr 26"):
        assert base.held(whole(said), due), said
    assert not base.held(whole("due on 16 April 2027, or April 2, 2027"), due)
