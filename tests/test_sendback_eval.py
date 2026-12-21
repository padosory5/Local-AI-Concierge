"""The send-back evaluation (concierge/sendback_eval.py), without a model: that each way hands
the engine what the window handed it before R1 and hands it since, that every note is written
for a kept result that gives the two ways something different to read and asks for what that
result does not yet do, that code's counts say what they are named for, that the packs don't
say which way wrote what, and that the decision is the rule as plan.md writes it."""

import json
from pathlib import Path

from concierge import execution
from concierge import orchestration_eval as base
from concierge import sendback_eval as ev
from tests.test_reliability_eval import model

STORE = Path(ev.__file__).parent / "ui" / "workspace" / "web" / "store.js"
EARLIER, WANTED = "YOUR EARLIER RESULT:\n", "WHAT THE PERSON WANTS CHANGED: "


def note(name):
    return next(one for one in ev.NOTES if one.name == name)


def earlier_in(kept):
    """What stands under YOUR EARLIER RESULT in each call that has one."""
    shown = [one["content"] for call in kept["calls"] for one in call["messages"]]
    return [text.split(EARLIER, 1)[1].split("\n\n" + WANTED)[0] for text in shown if EARLIER in text]


def test_the_plan_is_66_runs_with_the_two_ways_side_by_side_taking_turns_to_go_first():
    names = [name for name, _ in ev.jobs((ev.MAIN,))]
    assert len(names) == len(set(names)) == 66 and len(ev.jobs((ev.NOTHING,))) == len(ev.NOTES) == 22 and len(ev.jobs()) == 88
    first = []
    for one, two in zip(names[::2], names[1::2]):  # the same note and try, one way after the other
        assert one.split(".")[:3] == two.split(".")[:3] and one.split(".")[4] == two.split(".")[4]
        assert {one.split(".")[3], two.split(".")[3]} == {ev.OLD, ev.NEW}
        first.append(one.split(".")[3])
    assert abs(first.count(ev.OLD) - first.count(ev.NEW)) <= 1
    # The Research Analyst's form at temperature 0 writes the same text again, so it is tried once; the Writer three times.
    tries = lambda config: sorted(sum(1 for name in names if name.startswith(one.name + "." + ev.OLD)) for one in ev.NOTES if one.config == config)  # noqa: E731
    assert tries(ev.ANALYST) == [1] * 6 and tries(ev.WRITER) == [3, 3] and tries(ev.SCOUT) == [1] * 7 + [2] * 7
    # With the third arm, each note is tried once with nothing earlier, right after its first pair.
    every = [name for name, _ in ev.jobs()]
    assert sum(1 for name in every if f".{ev.NONE}." in name) == 22 and all(name.endswith(".0") for name in every if f".{ev.NONE}." in name)


def test_every_note_is_for_a_kept_result_that_reads_differently_each_way_and_asks_for_what_it_does_not_yet_do():
    assert len({one.name for one in ev.NOTES}) == len(ev.NOTES) and len({(one.case, one.config) for one in ev.NOTES}) == 11
    for one in ev.NOTES:
        made = ev.first(one.case, one.config)
        assert made["ended"] == "Finished" and made["replayed"] == "reproduced", one.name
        old, new = ev.read_by_model(ev.sent(ev.OLD, made)[0]), ev.read_by_model(ev.sent(ev.NEW, made)[0])
        assert old != new and new == made["answer"].strip()[:execution.NOTE_CHARS], one.name
        # What only the old way reads is code's: its lines before the answer, and for the web a site after each point.
        assert ev.code_lines(made) and all(line in old for line in ev.code_lines(made)[:1]), one.name
        assert base.body_of(new) == new and ".example" not in new, one.name
        assert not ev.acted(one, made["answer"]), one.name  # nothing to do would measure nothing
        assert any((one.words, one.points, one.lines, one.gone, one.there, one.facts, one.each)), one.name
    listed = {row["run"]: row for row in ev.firsts()}
    assert len(listed) == 23 and sum(1 for row in listed.values() if row.get("differs")) == 11
    assert all(bool(row.get("notes")) == bool(row.get("differs")) for row in listed.values())  # a result both ways read alike is not run


def test_the_new_way_sends_what_the_windows_store_sends():
    made = {"told": "Code's line.\n\nThe answer.", "answer": "The answer.", "code_wrote": False}
    assert ev.sent(ev.OLD, made) == ("Code's line.\n\nThe answer.", "") and ev.sent(ev.NEW, made) == ("The answer.", "") and ev.sent(ev.NONE, made) == ("", "older")
    assert ev.sent(ev.NEW, made | {"answer": " ", "code_wrote": True}) == ("", "code") and ev.sent(ev.NEW, made | {"answer": ""}) == ("", "no_words")
    assert ev.sent(ev.NEW, made | {"answer": None}) == ("", "older")
    # The rule is the window's (store.js, sentWith). If it changes there, this fails and the harness follows.
    script = STORE.read_text(encoding="utf-8")
    for line in ('if (typeof version.answer !== "string") return { before: "", before_why: "older" };', "if (version.answer.trim()) return { before: version.answer };",
                 'return { before: "", before_why: version.code_wrote ? "code" : "no_words" };'):
        assert line in script
    assert set(execution.NOT_SENT) == {"code", "no_words", "older"}


def test_each_way_hands_the_engine_the_same_task_and_note_and_its_own_earlier_result(tmp_path):
    for name in ("handbook.writer.shorter", "suppliers.analyst.others", "wardsweb.scout.three"):
        one = note(name)
        made = ev.first(one.case, one.config)
        kept = {which: ev.sendback_run(one, which, 0, ollama=model(), scratch=tmp_path) for which in (ev.OLD, ev.NEW, ev.NONE)}
        for which, run in kept.items():
            assert run["ended"] == "Finished" and (run["arm"], run["note"]["key"], run["stage"]) == (which, one.key, ev.STAGE), (name, which, run["why"])
            assert run["plan"]["note"] == one.says and run["first"]["run"] == made["run"] and run["answer"]
            wanted = [text for call in run["calls"] for text in [call["messages"][-1]["content"]] if WANTED in text]
            assert wanted and all(text.rstrip().endswith(WANTED + one.says) for text in wanted), (name, which)
        old, new = earlier_in(kept[ev.OLD]), earlier_in(kept[ev.NEW])
        assert old and new and len(old) == len(new)
        assert all(text == ev.read_by_model(made["told"]) and ev.code_lines(made)[0] in text for text in old), name
        assert all(text == made["answer"].strip() and not any(line in text for line in ev.code_lines(made)) for text in new), name
        assert kept[ev.OLD]["first"]["model_reads"] == old[0] and kept[ev.NEW]["first"]["model_reads"] == new[0]
        # With nothing earlier the engine says why as a step, and puts no earlier result in front of the model.
        assert not earlier_in(kept[ev.NONE]) and kept[ev.NONE]["not_sent"] == [execution.NOT_SENT["older"]] and not kept[ev.OLD]["not_sent"] and not kept[ev.NEW]["not_sent"]
        # Apart from the earlier result, the two ways send the model the same messages.
        strip = lambda run: [[one["content"].split(EARLIER)[0] + one["content"].split(WANTED)[-1] if EARLIER in one["content"] else one["content"] for one in call["messages"]]  # noqa: E731
                             for call in run["calls"]]
        assert strip(kept[ev.OLD]) == strip(kept[ev.NEW]), name


def test_code_can_tell_whether_a_note_was_done():
    done = {"bills.scout.fewer": "- One.\n- Two.\n- Three.\n\nThe notes do not say the rest.", "bills.scout.estimate": "- The bill is $342 plus a $48 standing charge.",
            "closing.scout.coffee": "- Lock the front door at 18:00.", "handbook.scout.colon": "- Annual leave: 25 days.\n- Expenses: claims within 30 days.",
            "repair.scout.invoice": "- The final invoice should come to $2,260.", "suppliers.scout.shorter": "Alder 6 days, 200 boxes. Brook 3 days, 50 rolls.",
            "trip.scout.fee": "- Registration is $420 each at the full rate.", "wardsweb.scout.eastholme": "- Eastholme ward repaired a street light in 9 days on average.",
            "wardsweb.scout.three": "- Ashby 47%.\n- Dunmore 96,300.\n- Greaves 74.", "handbook.analyst.empty": "1. Leave: 25 days.\n2. Meals: $45.\n3. Home: 3 days.\n4. Laptops: 4 years.",
            "handbook.analyst.numbers": "Annual leave: 25 days per year.\nExpenses: $45 per day.", "suppliers.analyst.others": "Alder Supply: 6 working days.\nBrook Packaging has a lead time of 3 working days.",
            "suppliers.analyst.business": "Alder Supply has a lead time of 6 business days.", "trip.analyst.from": "Pay registration by 23 April 2027."}
    not_done = {"bills.scout.fewer": "- One.\n- Two.\n- Three.\n- Four.", "bills.scout.estimate": "- The electricity is $450.", "closing.scout.coffee": "- Switch off the coffee machines.",
                "handbook.scout.colon": "- Annual leave: 25 days.\n- Claims must be sent within 30 days.", "repair.scout.invoice": "The notes do not say.",
                "suppliers.scout.shorter": " ".join(["word"] * 46), "trip.scout.fee": "- A city tax of $6 is added.", "wardsweb.scout.eastholme": "- Eastholme ward held 10 meetings.",
                "wardsweb.scout.three": "- Ashby 47%.\n- Jarrow Hill 1,260,000.", "handbook.analyst.empty": "1. A.\n2. B.\n3. C.\n4. D.\n5. Nothing found.",
                "handbook.analyst.numbers": "1. Annual leave: 25 days per year.\nExpenses: $45 per day.", "suppliers.analyst.others": "Alder Supply has a lead time of 6 working days.",
                "suppliers.analyst.business": "Alder Supply has a lead time of 6 working days (business days).", "trip.analyst.from": "Pay by 23 April 2027 (from)"}
    for name, answer in done.items():
        assert ev.acted(note(name), answer), name
    for name, answer in not_done.items():
        assert not ev.acted(note(name), answer), name
    assert not any(ev.acted(one, "") for one in ev.NOTES)  # no answer does nothing


def test_an_answer_that_repeats_codes_lines_is_found_and_one_in_its_own_words_is_not():
    made = ev.first("wardsweb", ev.SCOUT)
    code = ev.code_lines(made)
    assert len(code) == 2 and code[0].startswith("The search found 10 results") and not any(line.startswith("- ") for line in code)
    assert ev.echoes("- Dunmore ward carried 96,300 passengers.\n- " + code[0][:80], made)
    assert ev.echoes(made["answer"], made) == [] and ev.echoes("- Ashby ward recycled 47% of household waste in the year.", made) == []
    # Words the task itself holds are not code's, however many stand in a row.
    request = "Go through the ten ward reports and give me one line for each ward"
    assert ev.echoes(request, {"told": request + " today.\n\n" + made["told"], "answer": made["answer"]}, request) == []
    # Nor are words its own earlier answer already held, where one of code's lines names the same thing.
    named = {"told": "Nothing in the answer could be traced to the house meeting notes of 25 April 2027.\n\nThe house meeting notes of 25 April 2027 say $450.",
             "answer": "The house meeting notes of 25 April 2027 say $450."}
    assert ev.echoes("As the house meeting notes of 25 April 2027 say, it is $450.", named) == []
    assert ev.echoes("Nothing in the answer could be traced to the house meeting notes.", named)
    # A whole line in code's own shape counts even where the earlier result did not hold it.
    assert ev.echoes(execution.NONE_OPENED.format(found=6) if "{found}" in execution.NONE_OPENED else execution.NONE_OPENED, made)


def kept_runs(tmp_path, names=("handbook.writer.shorter", "handbook.analyst.empty", "suppliers.analyst.others")):
    plan = [(f"{name}.{which}.0", lambda n=note(name), w=which: ev.sendback_run(n, w, 0, ollama=model(), scratch=tmp_path)) for name in names for which in (ev.OLD, ev.NEW)]
    told = []
    assert ev.run(tmp_path / "out", ollama=model(), say=told.append, plan=plan) == {"made": len(plan), "already": 0, "planned": len(plan)}
    assert ev.run(tmp_path / "out", ollama=model(), say=told.append, plan=plan)["already"] == len(plan)  # a run kept is not made again
    return tmp_path / "out"


def test_the_packs_mix_the_two_ways_and_never_name_one(tmp_path):
    out = kept_runs(tmp_path)
    key = ev.pack(out)
    assert len(key) == 6 and sorted(key.values()) == sorted(path.name for path in (out / "runs").glob("*.json"))
    assert sorted(path.name for path in (out / "grading").glob("*.md")) == ["handbook.md", "suppliers.md"]
    handbook = (out / "grading" / "handbook.md").read_text(encoding="utf-8")
    assert handbook.count("## Group ") == 2 and note("handbook.writer.shorter").says in handbook and note("handbook.analyst.empty").says in handbook
    assert ev.first("handbook", ev.WRITER)["answer"] in handbook and ev.first("handbook", ev.ANALYST)["answer"] in handbook
    for word in (".old.", ".new.", "the old way", "the new way", "Writer", "Research Analyst", ev.code_lines(ev.first("handbook", ev.WRITER))[0][:40]):
        assert word not in handbook, word
    assert all(f"#### {code.split(':')[1]}\n" in (out / "grading" / f"{code.split(':')[0]}.md").read_text(encoding="utf-8") for code in key)


def grade(out, reader, said):
    """A reader's grades for every pack: `said(kept)` gives a run's (main facts right, acted)."""
    key, runs = json.loads((out / "key.json").read_text(encoding="utf-8")), {kept["kept_as"]: kept for kept in base._read(out / "runs")}
    (out / "grades").mkdir(exist_ok=True)
    for case in {code.split(":")[0] for code in key}:
        trial, outputs = ev.rel.trials()[case], {}
        for code, name in key.items():
            if code.split(":")[0] != case:
                continue
            right, acted = said(runs[name])
            main = [fact.key for fact in trial.facts if fact.main]
            outputs[code.split(":")[1]] = {"facts": {fact.key: "right" if fact.key in main[:right] else "missing" for fact in trial.facts}, "acted": acted, "notices": runs[name]["arm"] == ev.OLD,
                                           "wrong_claims": [], "job": 3, "notes": ""}
        (out / "grades" / f"{case}.{reader}.json").write_text(json.dumps({"outputs": outputs}), encoding="utf-8")


def test_the_report_is_made_from_the_kept_runs_and_two_readers_grades(tmp_path):
    out = kept_runs(tmp_path)
    ev.pack(out)
    assert ev.summary(out)["decision"] == {"decided": False, "why": "two readers have graded 0 of the 3 runs of the old way"}
    grade(out, "one", lambda kept: (4, "yes"))
    assert ev.summary(out)["decision"]["decided"] is False  # one reader is not two
    grade(out, "two", lambda kept: (4, "yes" if kept["arm"] == ev.NEW else "partly"))
    table = ev.summary(out)
    old, new = table["arms"][ev.OLD], table["arms"][ev.NEW]
    assert (old["runs"], new["runs"], old["read"]["two_readers"], new["read"]["two_readers"]) == (3, 3, 3, 3)
    assert old["read"]["acted"] == 50.0 and new["read"]["acted"] == 100.0 and old["read"]["notices"] == 100.0 and new["read"]["notices"] == 0.0
    assert old["read"]["main_right_a_run"] == new["read"]["main_right_a_run"] == 4.0 and table["agreement"]["facts"] > 0
    assert table["decision"]["decided"] and table["decision"]["keep"] and [check["key"] for check in table["decision"]["checks"]] == ["1a", "1b", "2", "3", "4"]
    text = ev.report(out)
    assert "By the rule set in advance the new way is kept." in text and "| old: the text as it was told, code's lines first | 3 |" in text and (out / "summary.json").is_file()
    assert json.loads((out / "summary.json").read_text(encoding="utf-8"))["decision"]["keep"] is True


def tally(main_right=60.0, a_run=4.0, acted=70.0, no_result=0, repeats=0, runs=33):
    return {"runs": runs, "no_result": no_result, "repeats_code": repeats, "read": {"two_readers": runs, "main_right": main_right, "main_right_a_run": a_run, "acted": acted}}


def test_the_decision_is_the_rule_as_written():
    def decided(new, old=None, cases=None):
        old = old or tally()
        return ev.decide({"arms": {ev.OLD: old, ev.NEW: new}, "cases": cases or {"handbook": {ev.OLD: old, ev.NEW: new}}})

    def failing(verdict):
        return [check["key"] for check in verdict["checks"] if not check["holds"]]

    assert decided(tally())["keep"] and decided(tally(main_right=55.1, acted=50.1, no_result=1))["keep"]  # lower, by less than the rule's margins
    assert failing(decided(tally(main_right=55.0))) == ["1a"] and failing(decided(tally(acted=50.0))) == ["2"]
    assert failing(decided(tally(no_result=2))) == ["3"] and failing(decided(tally(repeats=1))) == ["4"]
    assert decided(tally(repeats=3), old=tally(repeats=3))["keep"]
    # One case falling by more than a whole main fact fails it, whatever the others do.
    cases = {"handbook": {ev.OLD: tally(a_run=4.0), ev.NEW: tally(a_run=5.0)}, "trip": {ev.OLD: tally(a_run=3.0), ev.NEW: tally(a_run=1.9)}}
    verdict = decided(tally(), cases=cases)
    assert failing(verdict) == ["1b"] and verdict["checks"][1]["worst"] == "trip" and verdict["checks"][1]["fall"] == 1.1
    cases["trip"][ev.NEW] = tally(a_run=2.0)
    assert decided(tally(), cases=cases)["keep"]
    # Nothing is decided on one arm, or before two readers have graded every run.
    assert ev.decide({"arms": {ev.OLD: tally()}, "cases": {}}) == {"decided": False, "why": "no runs of the new way are kept"}
    short = tally()
    short["read"]["two_readers"] = 32
    assert decided(short) == {"decided": False, "why": "two readers have graded 32 of the 33 runs of the new way"}
    assert (ev.FACT_POINTS, ev.CASE_FACTS, ev.NOTE_POINTS, ev.ENDS_MORE) == (5, 1.0, 20, 2)  # plan.md, section 6: changed only with the plan


def test_a_run_the_harness_breaks_on_is_set_aside_made_once_more_and_left_out_of_the_tables(tmp_path):
    tried, one = [], note("handbook.analyst.empty")

    def breaks_once():
        tried.append(1)
        if len(tried) == 1:
            raise RuntimeError("no such file")
        return ev.sendback_run(one, ev.OLD, 0, ollama=model(), scratch=tmp_path)

    def breaks():
        raise RuntimeError("still broken")

    out, told = tmp_path / "out", []
    ev.run(out, ollama=model(), say=told.append, plan=[(f"{one.name}.old.0", breaks_once), (f"{one.name}.new.0", breaks)])
    assert len(tried) == 2 and [path.name for path in sorted((out / "excluded").glob("*.json"))] == [f"{one.name}.new.0.1.json", f"{one.name}.old.0.1.json"]
    good, bad = (json.loads((out / "runs" / f"{one.name}.{which}.0.json").read_text(encoding="utf-8")) for which in ("old", "new"))
    assert (good["ended"], good["attempt"], good["invalid"]) == ("Finished", 2, "") and bad["ended"] == "Error" and bad["invalid"].startswith("the harness raised")
    table = ev.summary(out)
    assert [row["run"] for row in table["rows"]] == [f"{one.name}.old.0.json"] and table["set_aside"] == [f"{one.name}.new.0.json"]
    assert len(json.loads((out / "excluded.json").read_text(encoding="utf-8"))) == 2 and all(layout == execution.INLINE for layout in execution.LAYOUT.values())
