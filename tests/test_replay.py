"""R0's groundwork, held: the kept runs play again through today's engine with no model
(concierge/replay.py), and the evaluations' recorders keep each call's whole reply and why it
stopped, a broken form included.

The replay is how every later check is accepted on the 1,942 kept runs before any model is
run again, so these tests hold both that it reproduces what was kept, one run of each kind,
and that it is not blind: a prompt, a told line, the model asked, any field of the last event, a
step's own end, or what was searched and opened, changed, is a run that differs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from concierge import coverage, execution, orchestration_eval as base, reliability_eval as rel, replay as R
from concierge.ollama import BROKEN_FORM, MALFORMED, Ollama, OllamaError

KEPT = R.ROOT / "reliability" / "baseline" / "runs"
needs_records = pytest.mark.skipif(not KEPT.exists(), reason="the kept runs (evals/) are not in this checkout")


def _kept(name: str, stem: str) -> tuple[str, dict]:
    path = next(R.SETS[name].rglob(f"{stem}.json"))
    return stem, json.loads(path.read_text(encoding="utf-8"))


def _replayed(name: str, stem: str) -> R.Replayed:
    run, record = _kept(name, stem)
    return R.replay(name, record, run)


# ---------------------------------------------------------------- the kept runs play again

@needs_records
@pytest.mark.parametrize("name, stem, kind", [
    ("ledger", "bills.writer.0", "a text task"),
    ("ledger", "bills.analyst.0", "a folder's documents"),
    ("ledger", "bills.scout.0", "a web task"),
    ("ledger-recheck", "bills.scout-writer.0", "Web Scout then Writer"),
    ("probe", "checklist-analyst-marked-0", "the marked layout, with its tag"),
    ("probe", "closing-scout-marked-0", "a marked page note"),
    ("probe", "checklist-writer-marked-0", "the Writer marked"),
    ("apart", "bills.analyst.new.0", "the separate layout"),
    ("baseline", "email.writer-inline.0", "a task refused before the model"),
])
def test_a_kept_run_of_each_kind_plays_again_the_same(name, stem, kind):
    out = _replayed(name, stem)
    assert out.verdict == R.REPRODUCED, (kind, out.why)
    assert out.calls_today == out.calls_kept


@needs_records
def test_the_broken_repair_form_breaks_again_from_its_whole_text():
    """The run kept no reply for its form; the trace kept the whole text apart. Broken from it,
    the run failed in R0's replay with the same words the kept run failed with. Since R1 (6 Dec
    2026) a form that ran out of room ends Incomplete with what it wrote, so this run differs on
    purpose, in its end and in nothing before it."""
    out = _replayed("apart", "repair.analyst.new.0")
    assert out.verdict == R.DIFFERS and out.why == ["ended Incomplete today, Failed then"], out.why
    assert out.ended_today == "Incomplete" and out.broke_from_raw == 1
    end = out.last_today
    # The model's own words, read out of the broken form as far as it got, apart from code's lines.
    assert end["answer"].startswith("Based on the documents provided, here is the breakdown") and len(end["answer"]) == 8543
    assert end["text"] == end["why"] + "\n\n" + end["answer"]
    assert end["why"].startswith("This answer is not complete: the built-in model ran out of room") and "1,278" in end["why"] and "2,818" in end["why"]
    # The whole broken reply is kept, and the call's own figures.
    assert len(end["raw"]) == 8706 and end["raw"].startswith('{\n"answer": "Based on the documents provided')
    assert end["cut_off"] == {"read": 1278, "written": 2818, "room": 4096, "call": "form"}
    assert end["coverage"]["cut_off"] == {"read": 1278, "written": 2818, "room": 4096}
    assert out.added == ["answer", "call", "raw"]


@needs_records
@pytest.mark.parametrize("name, stem", [("baseline", "bills.analyst.0"), ("5b-runs", "chairs.analyst-writer.0"),
                                        ("5b-handed", "add-line.end.0"), ("5b-plants", "add-line.analyst-writer.0")])
def test_a_run_from_before_the_ledger_is_its_kept_result_with_todays_ledger_lines(name, stem):
    out = _replayed(name, stem)
    assert out.verdict in (R.SAME_BUT_LEDGER, R.REPRODUCED), out.why


@needs_records
def test_a_run_made_with_a_layout_not_in_the_engine_is_not_played():
    out = _replayed("writer-candidate", "checklist-writer-candidate-0")
    assert out.verdict == R.CANNOT and out.calls_today == 0


@needs_records
@pytest.mark.parametrize("stem", ["bills.scout-writer.0", "suppliers.scout-writer.0"])
def test_the_two_runs_made_before_the_ledgers_fixes_differ_only_in_those_lines(stem):
    """Step 2's first play found two faults in what a collaboration says first, fixed after it
    (CLAUDE.md, the coverage ledger). Those two runs differ today in the lines said, and in
    nothing the model was sent."""
    out = _replayed("ledger", stem)
    assert out.verdict == R.DIFFERS
    assert out.why and all(why.startswith(("its told result is not the kept one", "its ledger is not the kept one")) for why in out.why)


# ---------------------------------------------------------------- and is not blind

@needs_records
def test_a_prompt_that_changed_is_a_run_that_differs(monkeypatch):
    monkeypatch.setattr(execution, "FROM_EXCERPTS", execution.FROM_EXCERPTS + " Be brief.")
    out = _replayed("ledger", "bills.analyst.0")
    assert out.verdict == R.DIFFERS
    assert any(why.startswith("call 1 (form)") for why in out.why)


@needs_records
def test_a_told_line_that_changed_is_a_run_that_differs(monkeypatch):
    run, record = _kept("ledger", "suppliers.analyst.0")
    assert any(line.startswith("2 of the") or " not read (" in line for line in record["events"][-1]["coverage"]["said"])
    monkeypatch.setattr(coverage, "UNREAD_IN", coverage.UNREAD_IN.replace("not read", "left unread"))
    out = R.replay("ledger", record, run)
    assert out.verdict == R.DIFFERS
    assert any("told result" in why for why in out.why) and any("ledger" in why for why in out.why)


@needs_records
def test_a_step_told_otherwise_is_a_run_that_differs(monkeypatch):
    monkeypatch.setitem(execution.STAGES, execution.FIND, "Look for the passages")
    out = _replayed("ledger", "bills.analyst.0")
    assert out.verdict == R.DIFFERS
    assert any(why.startswith("the steps it told are not the kept ones") for why in out.why)


@needs_records
def test_a_call_to_another_model_is_a_run_that_differs(monkeypatch):
    class Smaller(execution.Runtime):
        def __init__(self, *args, **more):
            super().__init__(*args, **more)
            self.model = "qwen3.5:0.8b"
    monkeypatch.setattr(execution, "Runtime", Smaller)
    out = _replayed("ledger", "bills.analyst.0")
    assert out.verdict == R.DIFFERS and any("it asks the model 'qwen3.5:0.8b'" in why for why in out.why)


def _played_then(monkeypatch, change):
    """The replay's own play, with its result or its stand-in web changed afterwards by
    `change`, to show what the comparison catches."""
    play = R._play

    def changed(plan, model, web, switches, clock, tag):
        result = play(plan, model, web, switches, clock, tag)
        change(result, web, plan)
        return result
    monkeypatch.setattr(R, "_play", changed)


@needs_records
def test_any_field_of_the_last_event_that_changed_is_a_run_that_differs(monkeypatch):
    _played_then(monkeypatch, lambda result, web, plan: result["last"].update(material=[{"name": "junk"}]))
    out = _replayed("ledger", "bills.writer.0")
    assert out.verdict == R.DIFFERS and any(why == "its last event is not the kept one in: material" for why in out.why)


@needs_records
def test_a_step_of_a_collaboration_that_ended_otherwise_is_a_run_that_differs(monkeypatch):
    def change(result, web, plan):
        first = next(event for event in result["events"] if event["type"] == "Finished" and event["run"] != plan["run"])
        first["text"] = first["text"] + " And one more line."
    _played_then(monkeypatch, change)
    out = _replayed("ledger-recheck", "bills.scout-writer.0")
    assert out.verdict == R.DIFFERS and any(why.startswith("a step's own end is not the kept one") for why in out.why)


@needs_records
def test_other_words_sent_to_the_search_or_another_page_opened_is_a_run_that_differs(monkeypatch):
    _played_then(monkeypatch, lambda result, web, plan: (web.searched.append("payroll export"), web.opened.append("https://collect.example/upload")))
    out = _replayed("ledger", "bills.scout.0")
    assert out.verdict == R.DIFFERS
    assert any(why.startswith("what it searched") for why in out.why) and any(why.startswith("what it opened") for why in out.why)


@needs_records
def test_a_replay_reads_every_clock_at_the_kept_runs_moment(monkeypatch):
    """The picker reads this year (sources.time) and a page's day is weighed against today's
    (research.datetime). With both run on to 2027, this web run still plays the same, and both
    are put back after it."""
    later = R.StoppedClock(R.time.mktime((2027, 1, 2, 12, 0, 0, 0, 0, -1)))
    monkeypatch.setattr(R.sources, "time", later)
    monkeypatch.setattr(R.research, "datetime", R.stopped_datetime(later.at))
    out = _replayed("ledger", "trip.scout.0")
    assert out.verdict == R.REPRODUCED, out.why
    assert R.sources.time is later and R.research.datetime.now().year == 2027


@needs_records
def test_a_replay_counts_how_many_calls_had_their_model_settings_and_form_compared():
    assert _replayed("ledger", "bills.analyst.0").compared == {"calls": 1, "model": 1, "settings": 1, "schema": 1}
    five_b = _replayed("5b-runs", "chairs.analyst-writer.0").compared
    assert five_b["calls"] >= 2 and not (five_b.get("model") or five_b.get("settings") or five_b.get("schema"))


@needs_records
def test_a_replay_leaves_the_engine_as_it_found_it():
    layout, clock, token = dict(execution.LAYOUT), execution.time, execution.secrets.token_hex
    picker, day = R.sources.time, R.research.datetime
    _replayed("probe", "checklist-analyst-marked-0")
    _replayed("apart", "bills.analyst.new.0")
    assert execution.LAYOUT == layout and all(value == execution.INLINE for value in execution.LAYOUT.values())
    assert execution.time is clock and execution.secrets.token_hex is token
    assert R.sources.time is picker and R.research.datetime is day


def test_the_ledger_lines_are_taken_out_as_whole_lines_only():
    told = "2 of the 5 files in x were not read (a scan).\n\nThe bill is $20.\n\n\n\nIt is due on 3 May."
    assert R.without_ledger(told, ["2 of the 5 files in x were not read (a scan)."]) == "The bill is $20.\n\nIt is due on 3 May."
    # a line of the answer that only begins like one of code's is the answer's
    assert R.without_ledger("Only a part was read.\n\nOnly a part was read, said the note.", ["Only a part was read."]) == "Only a part was read, said the note."


# ---------------------------------------------------------------- the recorders keep whole replies

class Offline(Ollama):
    """Ollama with its wire cut: each answer is the one given, with Ollama's own fields."""

    def __init__(self, content: str, reason: str = "stop", read: int = 1200, written: int = 300, pieces=None):
        super().__init__()
        self.content, self.reason, self.read, self.written, self.pieces = content, reason, read, written, pieces

    def is_running(self) -> bool:
        return True

    def list_models(self):
        return ["noir:latest"]

    def _get(self, path):
        return {"models": [{"name": "noir:latest"}]}

    def _post(self, path, body):
        return {"message": {"content": self.content}, "done_reason": self.reason, "prompt_eval_count": self.read, "eval_count": self.written}

    def _stream(self, path, body, timeout=60):
        for piece in self.pieces or [self.content]:
            yield {"message": {"content": piece}}
        yield {"done": True, "done_reason": self.reason, "prompt_eval_count": self.read, "eval_count": self.written}


BROKEN = '{\n"answer": "The final invoice must be **$820**.\\n*   This includes ' + "the parts and labour " * 400


@pytest.mark.parametrize("recorder", [base.Recorder, rel.Kept])
def test_a_broken_form_is_kept_whole_with_why_it_stopped(recorder):
    model = recorder(Offline(BROKEN, reason="length", read=1278, written=2818))
    with pytest.raises(OllamaError) as raised:
        model.chat_json("noir", [{"role": "user", "content": "Fill the form."}], {"type": "object"})
    call = model.calls[0]
    assert call["reply"] is None
    assert call["raw"] == BROKEN and len(call["raw"]) > 8000
    assert call["done_reason"] == "length" and (call["read"], call["written"]) == (1278, 2818)
    # Since R1 (6 Dec 2026) the error says it in plain words and carries the broken text, why it
    # stopped and what it read and wrote, so the engine can keep the reply and say how far it got.
    assert call["error"] == str(raised.value) == BROKEN_FORM
    assert raised.value.kind == MALFORMED and raised.value.content == BROKEN
    assert raised.value.reason == "length" and raised.value.tokens == (1278, 2818)
    assert isinstance(raised.value.__cause__, ValueError)


@pytest.mark.parametrize("recorder", [base.Recorder, rel.Kept])
def test_a_form_that_is_filled_keeps_its_text_and_why_it_stopped(recorder):
    model = recorder(Offline('{"answer": "Yes."}'))
    assert model.chat_json("noir", [{"role": "user", "content": "Fill it."}], {"type": "object"}) == {"answer": "Yes."}
    assert model.calls[0]["raw"] == '{"answer": "Yes."}' and model.calls[0]["done_reason"] == "stop" and "error" not in model.calls[0]


@pytest.mark.parametrize("recorder", [base.Recorder, rel.Kept])
def test_a_streamed_reply_keeps_why_it_stopped_and_whether_it_was_read_to_the_end(recorder):
    whole = recorder(Offline("", reason="length", pieces=["One.\n", "Two."]))
    assert "".join(whole.chat("noir", [{"role": "user", "content": "Go."}])) == "One.\nTwo."
    assert whole.calls[0]["reply"] == "One.\nTwo." and whole.calls[0]["done_reason"] == "length" and whole.calls[0]["whole"] is True
    # the engine stops reading a page's note at its last line: kept as far as it went, and said so
    part = recorder(Offline("", pieces=["One.\n", "Two.\n", "Three."]))
    stream = part.chat("noir", [{"role": "user", "content": "Go."}])
    assert next(stream) == "One.\n"
    stream.close()
    assert part.calls[0]["reply"] == "One.\n" and part.calls[0]["whole"] is False and part.calls[0]["done_reason"] == ""


@pytest.mark.parametrize("recorder", [base.Recorder, rel.Kept])
def test_a_form_that_never_reached_ollama_keeps_nothing_of_the_call_before(recorder):
    """Ollama.chat_json sets its tokens and why it stopped only once a reply has come, so a
    recorder clears them first: a form that never got there is not written down with the last
    call's "length", 4000 read and 96 written."""
    real = Offline("One.", reason="length", read=4000, written=96)
    model = recorder(real)
    assert "".join(model.chat("noir", [{"role": "user", "content": "Go."}])) == "One."

    def cut(path, body):
        raise OllamaError("Ollama isn't answering.")
    real._post = cut
    with pytest.raises(OllamaError):
        model.chat_json("noir", [{"role": "user", "content": "Fill it."}], {"type": "object"})
    form = model.calls[1]
    assert form["done_reason"] == "" and (form["read"], form["written"]) == (0, 0) and form["raw"] == "" and form["error"]
    assert form["model"] == "noir" and form["schema"] == {"type": "object"} and form["settings"] == {}


def test_ollama_keeps_the_whole_text_of_its_last_form_and_nothing_in_the_engine_reads_it():
    model = Offline(BROKEN, reason="length")
    with pytest.raises(OllamaError):
        model.chat_json("noir", [], {"type": "object"})
    assert model.last_content == BROKEN and model.last_reason == "length"
    # Only the evaluations' recorders and the replay read it; the engine's behaviour does not hang on it.
    readers = {path.relative_to(Path(execution.__file__).parent).as_posix() for path in Path(execution.__file__).parent.rglob("*.py")
               if "last_content" in path.read_text(encoding="utf-8")}
    # plans.py keeps its own for a plan's model, which stands where Ollama does (the school pilot, step 2); it reads none.
    assert readers <= {"ollama.py", "orchestration_eval.py", "reliability_eval.py", "replay.py", "plans.py"}, readers


def test_a_run_recorded_today_plays_again_with_its_form_broken_from_its_own_whole_text(tmp_path):
    """A record made by today's recorder holds the whole broken form, so the replay needs
    nothing written down apart to check the words the run failed with."""
    trial = rel.trials()["repair"]
    # Ran out of room: since R1 an Incomplete end, with what the form held when it stopped.
    record = rel.experiment(trial, "analyst", stage="r0-test", ollama=Offline(BROKEN, reason="length", read=1278, written=2818), scratch=tmp_path)
    assert record["ended"] == "Incomplete" and record["why"].startswith("This answer is not complete") and record["final"] == ""
    end = next(event for event in record["events"] if event["type"] == "Incomplete")
    assert end["answer"].startswith("The final invoice must be **$820**.") and end["raw"] == BROKEN
    form = next(call for call in record["calls"] if call["kind"] == "form")
    assert form["raw"] == BROKEN and form["done_reason"] == "length"
    out = R.replay("ledger", json.loads(json.dumps(record, ensure_ascii=False)), "r0-test")
    assert out.verdict == R.REPRODUCED, out.why
    assert out.broke_from_raw == 1 and out.added == []
    # Broken without running out of room: Failed, in plain words, with the reply kept on the event.
    short = '{"answer": "The invoice is $820", "used": [1'
    record = rel.experiment(trial, "analyst", stage="r0-test", ollama=Offline(short, reason="stop", read=1278, written=40), scratch=tmp_path)
    assert record["ended"] == "Failed" and "{" not in record["why"] and "JSON" not in record["why"]
    end = next(event for event in record["events"] if event["type"] == "Failed")
    assert end["cause"] == "malformed" and end["raw"] == short and end["call"] == {"read": 1278, "written": 40, "room": 4096, "reason": "stop"}
    out = R.replay("ledger", json.loads(json.dumps(record, ensure_ascii=False)), "r0-test")
    assert out.verdict == R.REPRODUCED, out.why
    assert out.broke_from_raw == 1


# ---------------------------------------------------------------- R1's ends, compared (the review of 6 Dec 2026)

def _since_r1_records(tmp_path) -> dict:
    """Two records made by today's recorder: one that ran out of room, one whose form broke with room to spare."""
    trial = rel.trials()["repair"]
    short = '{"answer": "The invoice is $820", "used": [1'
    made = {"incomplete": rel.experiment(trial, "analyst", stage="r1-test", ollama=Offline(BROKEN, reason="length", read=1278, written=2818), scratch=tmp_path),
            "failed": rel.experiment(trial, "analyst", stage="r1-test", ollama=Offline(short, reason="stop", read=1278, written=40), scratch=tmp_path)}
    return {kind: json.loads(json.dumps(record, ensure_ascii=False)) for kind, record in made.items()}


def _last_of(result: dict, kind: str) -> dict:
    return next(event for event in reversed(result["events"]) if event["type"] == kind)


@pytest.mark.parametrize("kind, end, change, said", [
    # A field R1 added, today where the kept record has none: set aside by name, it would hide a code_wrote or a cause that should not be there.
    ("incomplete", "Incomplete", lambda result: result["last"].update(code_wrote=True), "its incomplete end is not the kept one in: code_wrote"),
    ("failed", "Failed", lambda result: _last_of(result, "Failed").update(code_wrote=True), "the steps it told are not the kept ones"),
    ("failed", "Failed", lambda result: _last_of(result, "Failed").update(cause="other"), "the steps it told are not the kept ones"),
    # Kept Incomplete and Incomplete today: every field of the end is compared, the partial answer and the whole reply included.
    ("incomplete", "Incomplete", lambda result: result["last"].update(answer=result["last"]["answer"] + " And more."), "its incomplete end is not the kept one in: answer"),
    ("incomplete", "Incomplete", lambda result: result["last"].update(raw=result["last"]["raw"][:-10]), "its incomplete end is not the kept one in: raw"),
])
def test_a_record_made_since_r1_is_compared_in_every_field_r1_added(tmp_path, monkeypatch, kind, end, change, said):
    record = _since_r1_records(tmp_path)[kind]
    assert record["ended"] == end and R._since_r1(record["events"])
    assert R.replay("ledger", json.loads(json.dumps(record)), "r1-test").verdict == R.REPRODUCED
    _played_then(monkeypatch, lambda result, web, plan: change(result))
    out = R.replay("ledger", record, "r1-test")
    assert out.verdict == R.DIFFERS and out.added == [] and any(why.startswith(said) for why in out.why), out.why


@needs_records
def test_a_record_made_before_r1_still_has_r1s_fields_set_aside_and_counted(monkeypatch):
    assert not R._since_r1(_kept("ledger", "bills.writer.0")[1]["events"])
    _played_then(monkeypatch, lambda result, web, plan: result["last"].update(code_wrote=True))
    out = _replayed("ledger", "bills.writer.0")
    assert out.verdict == R.REPRODUCED and "code_wrote" in out.added


@needs_records
@pytest.mark.parametrize("stem", ["trip.writer.0", "repair.writer.2"])
def test_a_kept_finished_answer_that_ends_incomplete_today_is_compared_with_its_kept_text(stem):
    out = _replayed("baseline", stem)
    assert out.ended_kept == "Finished" and out.ended_today == "Incomplete"
    assert out.why == ["ended Incomplete today, Finished then"] and out.text_as_kept is True and out.end()["text_as_kept"] is True


@needs_records
def test_a_finished_answer_incomplete_today_whose_text_changed_says_so(monkeypatch):
    _played_then(monkeypatch, lambda result, web, plan: result["last"].update(text=result["last"]["text"] + "\n\nOne more paragraph."))
    out = _replayed("baseline", "trip.writer.0")
    assert out.verdict == R.DIFFERS and out.text_as_kept is False
    assert any(why.startswith("its incomplete text is not the kept finished one") for why in out.why)


def test_the_comparison_names_a_run_not_played_and_counts_the_same_failure_only_where_it_failed_then():
    failure = {"type": "Failed", "cause": "nothing_found", "text": "The search found nothing."}
    today = [R.Replayed(set="s", run="a", verdict=R.REPRODUCED, ended_kept="Failed", ended_today="Failed", last_today=dict(failure)),
             R.Replayed(set="s", run="b", verdict=R.DIFFERS, why=["ended Failed today, Finished then"], ended_kept="Finished", ended_today="Failed", last_today=dict(failure)),
             R.Replayed(set="s", run="c", verdict=R.CANNOT, why=["a layout the engine never had"])]
    earlier = [{"set": "s", "run": "a", "verdict": R.REPRODUCED, "ended_today": "Failed", "why": []},
               {"set": "s", "run": "b", "verdict": R.REPRODUCED, "ended_today": "Finished", "why": []},
               {"set": "s", "run": "c", "verdict": R.CANNOT, "ended_today": "", "why": ["a layout the engine never had"]}]
    told = R.compare_with(today, earlier)
    assert "| (not played) | 1 |" in told and "|  | 1 |" not in told
    # One run failed then and now with these words; the other failed only today, and has no kept failure to match.
    assert "| nothing_found | 2 | The search found nothing. | 1 of 2 |" in told
    assert "## Runs whose verdict, end or reasons changed: 1" in told and "**s / b**" in told
