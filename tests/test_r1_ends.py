"""R1's first milestone (6 December 2026): how a run ends, told as it is.

An answer that ran out of room ends Incomplete with what the model wrote, and never Finished.
Every Failed says why in plain words and carries its cause. The model's own words are kept
apart from code's lines. A broken helper form falls back where there is a way to go on. And
Ollama's own troubles are told apart: slow, an error of its own, a line it sent that can't be
read. Each test is a failure path or a state transition of evals/reliability/r1-design.md
(sections 1, 2.1, 3.1 and 8), played with the stand-in model and web of tests/test_execution.py,
and, for Ollama itself, with a small server on 127.0.0.1."""

from __future__ import annotations

import socket
import threading
from pathlib import Path

import pytest
import requests

from concierge import execution, noir
from concierge import ollama as ollama_module
from concierge.agents import store
from concierge.agents.runner import clean_answer
from concierge.conversations import ChatBook
from concierge.coverage import CUT_LEFT_OUT, CUT_OFF, Ledger
from concierge.engine import NoirEngine
from concierge.events import Error
from concierge.execution import (ALL_LEFT_OUT, CAUSES, CHECK_NOT_MADE, CUT_POINT, FAILED, FINISHED, INCOMPLETE, JUDGE_UNANSWERED, JUDGE_UNREAD,
                                 NO_POINT_SHOWN, OLLAMA_SAID, QUERY_BROKE, RAN_OUT, SEARCH_EMPTY, STEP, TOO_SLOW, WENT_WRONG, WROTE_NOTHING, _partial)
from concierge.ollama import BROKEN_FORM, MALFORMED, MODEL_ERROR, SLOW, UNREACHABLE, UNREACHED, UNREADABLE_LINE, Ollama, OllamaError
from concierge.orchestration import KEPT_BEFORE, NOT_FINISHED_KEPT, STEP_RAN_OUT
from tests.test_coverage import Full, first_sentence, from_notes, given, searched, wards, WARDS
from tests.test_execution import Model, Web, brief, ended, started
from tests.test_orchestration import ANALYST, FINDINGS, REPORT, WRITER, going, last, of, over, step, studies, two
from tests.test_replay import BROKEN, Offline
from tests.test_task_material import note

TRIP = note("Trip costs", "The fare is 88 dollars and the hotel is 140 dollars a night.")
IN_THE_TASK = "Rewrite this email to sound more professional: hi bob, can u send me the numbers for march by friday"


def broken(content: str, reason: str = "stop", tokens: tuple[int, int] = (1200, 40)) -> OllamaError:
    """What chat_json raises for a reply that is not JSON, since R1."""
    return OllamaError(BROKEN_FORM, MALFORMED, content=content, reason=reason, tokens=tokens)


class Breaks(Model):
    """The stand-in model, whose form comes back broken (or Ollama fails) where `breaks(schema)` says so."""

    def __init__(self, breaks, error, **more):
        super().__init__(**more)
        self.breaks, self.error = breaks, error

    def chat_json(self, model, messages, schema, think=None, keep_alive=None, options=None):
        if self.breaks(schema):
            self.forms.append((messages, schema))
            raise self.error
        return super().chat_json(model, messages, schema, think=think, keep_alive=keep_alive, options=options)


def asks(*names):
    return lambda schema: all(name in schema.get("properties", {}) for name in names)


def papers(tmp_path) -> dict:
    folder = tmp_path / "Papers"
    folder.mkdir(exist_ok=True)
    (folder / "lease.txt").write_text("The lease ends on 31 August 2027. The rent is 950 dollars a month, paid on the first.", encoding="utf-8")
    return {"name": "Papers", "kind": "folder", "where": str(folder), "allowed": True}


def lease(tmp_path, model, end, title="When does the lease end?"):
    return given(model, end=end, capabilities=["documents"], resources=[papers(tmp_path)], title=title, description="")


def failed(model, **asked):
    done, heard = given(model, end=FAILED, **asked)
    assert done["cause"] in CAUSES, done
    return done, heard


def steps(heard):
    return [(event["text"], event.get("stage")) for event in heard if event["type"] == STEP]


# ------------------------------------------------------------ Ollama: a broken form, slow, its own errors

def test_a_form_that_comes_back_broken_is_said_in_plain_words_and_carries_the_whole_reply():
    model = Offline(BROKEN, reason="length", read=1278, written=2818)
    with pytest.raises(OllamaError) as raised:
        model.chat_json("noir", [{"role": "user", "content": "Fill the form."}], {"type": "object"})
    error = raised.value
    # The words a user sees (in the chat too: decision 5) hold none of the reply, and no "{" or "JSON".
    assert str(error) == BROKEN_FORM and "{" not in str(error) and "JSON" not in str(error)
    assert (error.kind, error.content, error.reason, error.tokens) == (MALFORMED, BROKEN, "length", (1278, 2818))
    # Still raised from the ValueError: folderwatch tells a bad reply from a missing model by it.
    assert isinstance(error.__cause__, ValueError)


class Server:
    """A small HTTP server on 127.0.0.1 that answers every request with `script(connection, done)`."""

    def __init__(self, script):
        self.script, self.done = script, threading.Event()
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(8)
        self.url = f"http://127.0.0.1:{self.sock.getsockname()[1]}"
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        while not self.done.is_set():
            try:
                connection, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._one, args=(connection,), daemon=True).start()

    def _one(self, connection):
        try:
            asked = b""
            while b"\r\n\r\n" not in asked:
                asked += connection.recv(65536)
            head, body = asked.split(b"\r\n\r\n", 1)
            length = next((int(line.split(b":")[1]) for line in head.split(b"\r\n") if line.lower().startswith(b"content-length:")), 0)
            while len(body) < length:
                body += connection.recv(65536)
            self.script(connection, self.done)
        except OSError:
            pass
        finally:
            connection.close()

    def close(self):
        self.done.set()
        self.sock.close()


STREAM_HEAD = b"HTTP/1.1 200 OK\r\nContent-Type: application/x-ndjson\r\nTransfer-Encoding: chunked\r\n\r\n"


def chunk(text: str) -> bytes:
    data = text.encode("utf-8")
    return f"{len(data):x}\r\n".encode() + data + b"\r\n"


# Taken before any test runs: conftest's the_internet_kept_out replaces it for every test.
REAL_REQUEST = requests.sessions.Session.request


@pytest.fixture
def here_only(monkeypatch):
    """Requests to this computer's own small servers go through; anything else is still kept out."""
    def request(self, method, url, *args, **kwargs):
        if not str(url).startswith("http://127.0.0.1:"):
            raise requests.ConnectionError("a test reached for the internet, and tests have none")
        return REAL_REQUEST(self, method, url, *args, **kwargs)
    monkeypatch.setattr(requests.sessions.Session, "request", request)


@pytest.fixture
def quick(monkeypatch, here_only):
    """Ollama's own timeouts (two minutes and more) shortened, so a stall is heard in half a second."""
    real = requests.post

    def post(*args, **kwargs):
        kwargs["timeout"] = 0.5
        return real(*args, **kwargs)
    monkeypatch.setattr(ollama_module.requests, "post", post)


@pytest.fixture
def server(here_only):
    made = []

    def make(script):
        made.append(Server(script))
        return made[-1]
    yield make
    for one in made:
        one.close()


def test_ollama_that_stalls_before_its_first_byte_is_slow(quick, server):
    ollama = Ollama(server(lambda connection, done: done.wait(5)).url)
    with pytest.raises(OllamaError) as form:
        ollama.chat_json("noir", [{"role": "user", "content": "Fill it."}], {"type": "object"})
    with pytest.raises(OllamaError) as stream:
        list(ollama.chat("noir", [{"role": "user", "content": "Go."}]))
    for raised in (form, stream):
        # The chat's words stay what they were; the kind tells the runtime it was slow.
        assert raised.value.kind == SLOW and str(raised.value) == UNREACHABLE


def test_ollama_that_stalls_in_the_middle_of_an_answer_is_slow(quick, server):
    def one_piece_then_nothing(connection, done):
        connection.sendall(STREAM_HEAD + chunk('{"message": {"content": "Hel"}}\n'))
        done.wait(5)

    ollama, got = Ollama(server(one_piece_then_nothing).url), []
    with pytest.raises(OllamaError) as raised:
        for piece in ollama.chat("noir", [{"role": "user", "content": "Go."}]):
            got.append(piece)
    # requests raises a ConnectionError there, not a Timeout: told apart by its first argument, urllib3's ReadTimeoutError.
    assert got == ["Hel"] and raised.value.kind == SLOW
    assert isinstance(raised.value.__cause__, requests.ConnectionError) and not isinstance(raised.value.__cause__, requests.Timeout)


def test_a_port_nobody_answers_on_is_unreachable(quick):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()  # nobody listens there now
    with pytest.raises(OllamaError) as raised:
        Ollama(f"http://127.0.0.1:{port}").chat_json("noir", [{"role": "user", "content": "Fill it."}], {"type": "object"})
    assert raised.value.kind == UNREACHED and str(raised.value) == UNREACHABLE


def test_a_line_of_ollamas_stream_that_is_not_json_is_ollamas_own_error(server):
    def garbled(connection, done):
        connection.sendall(STREAM_HEAD + chunk('{"message": {"content": "One. "}}\n') + chunk("<html>bad gateway</html>\n") + b"0\r\n\r\n")

    got = []
    with pytest.raises(OllamaError) as raised:
        for piece in Ollama(server(garbled).url).chat("noir", [{"role": "user", "content": "Go."}]):
            got.append(piece)
    # It used to escape as a JSONDecodeError, and a task then ended "... (JSONDecodeError)".
    assert got == ["One. "] and raised.value.kind == MODEL_ERROR and str(raised.value) == UNREADABLE_LINE
    assert raised.value.detail == "<html>bad gateway</html>" and "JSON" not in str(raised.value)


def test_an_error_ollama_reports_is_its_own_error_with_its_words_kept(server):
    said = "model requires more system memory (9.2 GiB) than is available (6.1 GiB)"

    def in_the_stream(connection, done):
        connection.sendall(STREAM_HEAD + chunk('{"error": "' + said + '"}\n') + b"0\r\n\r\n")

    def refused(connection, done):
        body = ('{"error": "' + said + '"}').encode()
        connection.sendall(b"HTTP/1.1 500 Internal Server Error\r\nContent-Type: application/json\r\n"
                           + f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n".encode() + body)

    with pytest.raises(OllamaError) as streamed:
        list(Ollama(server(in_the_stream).url).chat("noir", [{"role": "user", "content": "Go."}]))
    with pytest.raises(OllamaError) as answered:
        Ollama(server(refused).url).chat_json("noir", [{"role": "user", "content": "Fill it."}], {"type": "object"})
    assert streamed.value.kind == answered.value.kind == MODEL_ERROR
    assert streamed.value.detail == answered.value.detail == said
    assert str(answered.value) == f"Ollama 500: {said}"


# ------------------------------------------------------------ reading a form as far as it got

DOCS = {"type": "object", "properties": {"answer": {"type": "string"}, "used": {"type": "array", "items": {"enum": [1, 2, 3]}}}}
BS = chr(92)  # a backslash, as JSON writes one before an escape


@pytest.mark.parametrize("raw, read", [
    ("", {}),
    ("{", {}),
    ('{"answer": "The fare is 88 dol', {"answer": "The fare is 88 dol"}),        # a string cut part way: kept up to the cut
    ('{"answer": "Yes.", ', {"answer": "Yes."}),                                  # cut between fields
    ('{"answer": "Yes.", "us', {"answer": "Yes."}),                               # cut in a field's name
    ('{"answer": "Yes.", "used": [1, 2', {"answer": "Yes.", "used": [1]}),        # cut in a number: it might have gone on
    ('{"answer": "Yes.", "used": [1, 2,', {"answer": "Yes.", "used": [1, 2]}),
    ('{"answer": "Yes.", "used": [1], "n": 12.5e', {"answer": "Yes.", "used": [1]}),
    ('{"answer": "line one' + BS, {"answer": "line one"}),                       # cut inside an escape
    ('{"answer": "line one' + BS + "n", {"answer": "line one\n"}),
    ('{"answer": "caf' + BS + "u00", {"answer": "caf"}),                          # cut inside a \u sequence
    ('{"answer": "caf' + BS + "u00e9", {"answer": "café"}),
    ('{"answer": "smile ' + BS + "ud83d", {"answer": "smile "}),                  # the first half of a pair, alone
    ('{"answer": "smile ' + BS + "ud83d" + BS + "ude00 ok", {"answer": "smile \U0001F600 ok"}),
    ('{"ok": tr', {}),
    ('{"ok": true', {"ok": True}),
    ('{"points": [{"says": "A.", "from": [1]}, {"says": "B is', {"points": [{"says": "A.", "from": [1]}, {"says": "B is"}]}),
    ('{"points": [{"says": "A.", "from": [1]}, {"sa', {"points": [{"says": "A.", "from": [1]}]}),  # a list's last item only if its text was reached
    ('{"points": [{"says": "A.", "from": [1, ', {"points": [{"says": "A.", "from": [1]}]}),
    ('{"answer": "ok"}', {"answer": "ok"}),
    ('  \n{\n"answer": "x', {"answer": "x"}),
])
def test_a_cut_form_is_read_as_far_as_it_got_and_nothing_is_made_up(raw, read):
    assert _partial(raw, DOCS) == read


def test_the_kept_broken_form_reads_to_its_answer_as_far_as_it_went():
    from tests.test_replay import _replayed, needs_records
    if needs_records.args[0]:
        pytest.skip(needs_records.kwargs["reason"])
    raw = _replayed("apart", "repair.analyst.new.0").last_today["raw"]
    answer = _partial(raw, DOCS)["answer"]
    assert (len(raw), len(answer), len(clean_answer(answer))) == (8706, 8603, 8543) and "{" not in answer


# ------------------------------------------------------------ an answer that ran out of room ends Incomplete

def test_an_answer_that_ran_out_of_room_with_no_words_ends_incomplete_not_failed():
    # Running out of room is decided before "wrote nothing": it ends Incomplete, words or none.
    done, heard = given(Full((3000, 1096), reason="length", pieces=()), end=INCOMPLETE, resources=[TRIP])
    assert done["answer"] == "" and done["text"].startswith(done["why"]) and done["cut_off"] == {"read": 3000, "written": 1096, "room": 4096, "call": "text"}
    assert not any(event["type"] in (FINISHED, FAILED) for event in heard)


def test_a_documents_answer_that_ran_out_of_room_keeps_what_it_wrote_and_its_whole_reply(tmp_path):
    cut = '{"answer": "The lease ends on 31 August 2027 and the rent'
    done, heard = lease(tmp_path, Breaks(asks("answer", "used"), broken(cut, "length", (2100, 1996))), INCOMPLETE)
    assert done["answer"] == "The lease ends on 31 August 2027 and the rent" and done["raw"] == cut
    assert done["cut_off"] == {"read": 2100, "written": 1996, "room": 4096, "call": "form"}
    assert done["coverage"]["cut_off"] == {"read": 2100, "written": 1996, "room": 4096}
    # Why comes first, then the model's words; what the user reads holds no "{" (the raw reply is behind a click).
    assert done["text"].startswith(done["why"]) and done["text"].endswith(done["answer"]) and "{" not in done["text"]
    # Its writing never reached `used`, so it names no source; nothing of it is offered as finished.
    assert done["sources"] == [] and not any(event["type"] == FINISHED for event in heard)


def test_a_documents_answer_that_got_as_far_as_naming_its_files_keeps_them(tmp_path):
    cut = '{"answer": "The lease ends on 31 August 2027.", "used": [1, '
    done, _ = lease(tmp_path, Breaks(asks("answer", "used"), broken(cut, "length", (2100, 1996))), INCOMPLETE)
    assert done["answer"] == "The lease ends on 31 August 2027." and [source["path"] for source in done["sources"]] == ["Papers: lease.txt"]


def test_a_broken_form_that_filled_the_room_by_its_count_is_incomplete_whatever_ollama_said(tmp_path):
    # Read plus written reaching the 4,096 it holds is the model's own count of running out, as for a text answer.
    done, _ = lease(tmp_path, Breaks(asks("answer", "used"), broken('{"answer": "The lease ends', "stop", (3000, 1096))), INCOMPLETE)
    assert done["answer"] == "The lease ends" and done["cut_off"]["call"] == "form"


def test_a_broken_documents_form_with_room_to_spare_fails_in_plain_words(tmp_path):
    reply = '{"answer": "The lease ends on 31 August 2027", "used": [1'
    done, _ = lease(tmp_path, Breaks(asks("answer", "used"), broken(reply, "stop", (1200, 40))), FAILED)
    assert done["cause"] == MALFORMED and done["stage"] == "write"
    assert done["text"] == execution.CAME_BACK_BROKEN.format(read=1200, written=40) and "1,200" in done["text"]
    assert "{" not in done["text"] and "JSON" not in done["text"]
    assert done["raw"] == reply and done["call"] == {"read": 1200, "written": 40, "room": 4096, "reason": "stop"}
    assert done["used"] == {"calls": 1, "read": 1200, "written": 40}


def test_a_web_answer_that_ran_out_of_room_keeps_its_named_points_and_leaves_out_the_one_it_cut():
    rows, pages = wards(3)
    cut = '{"points": [{"says": "Ward 1 admitted 101 patients in March.", "from": [1]}, {"says": "Ward 2 admitted 102 patients in'
    model = Breaks(asks("points"), broken(cut, "length", (2500, 1596)), pieces=first_sentence, form=from_notes())
    runtime, heard = started(model, web=Web(rows=rows, pages=pages), web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title=WARDS, description=""))
    assert ended(heard)
    done = heard[-1]
    assert done["type"] == INCOMPLETE and done["raw"] == cut and done["cut_off"]["call"] == "form"
    assert done["answer"] == "- Ward 1 admitted 101 patients in March."
    # The point it stopped in before naming its notes names none, and is left out as such a point always is: kept, with why.
    assert {"what": "point", "of": "", "text": "Ward 2 admitted 102 patients in", "why": CUT_POINT, "cut": True} in done["coverage"]["left_out"]
    # It rests on the notes its points got as far as naming; every page read is still on the ledger.
    assert [source["path"] for source in done["sources"]] == ["https://example1.org/desks"]
    assert {entry["where"] for entry in done["coverage"]["sources"] if entry["kind"] == "page"} == {row["href"] for row in rows}
    # What the person is told says why it was left out, and nothing about a check it never failed (the review of 6 Dec 2026).
    told = CUT_LEFT_OUT.format(what="1 point of the answer", was="was", it="it", rests="rests", It="It", is_="is")
    assert told in done["text"] and told in done["coverage"]["said"]
    assert "a figure" not in done["text"] and "left out by the checks" not in done["text"] and not done.get("code_wrote")


def test_a_web_answer_cut_inside_its_first_point_says_it_gave_none_and_not_that_a_check_left_it_out():
    rows, pages = wards(3)
    cut = '{"points": [{"says": "Ward 1 admitted 101 patients in March and'
    model = Breaks(asks("points"), broken(cut, "length", (2500, 1596)), pieces=first_sentence, form=from_notes())
    runtime, heard = started(model, web=Web(rows=rows, pages=pages), web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title=WARDS, description=""))
    assert ended(heard)
    done = heard[-1]
    assert done["type"] == INCOMPLETE and done["answer"] == "" and done["code_wrote"] is True
    assert NO_POINT_SHOWN in done["text"] and ALL_LEFT_OUT not in done["text"] and "a figure" not in done["text"]
    assert CUT_LEFT_OUT.format(what="1 point of the answer", was="was", it="it", rests="rests", It="It", is_="is") in done["text"]
    assert done["text"].startswith(CUT_OFF.format(read=2500, written=1596, room=4096))
    # A point a check really left out is still said as before, apart from the one the room cut.
    ledger = Ledger()
    ledger.leave_out("point", "", "Ward 9 admitted 999 patients.", "a figure its notes don't give")
    ledger.leave_out("point", "", "Ward 2 admitted", CUT_POINT, cut=True)
    lines = ledger.lines()
    assert lines[0].startswith("1 point of the answer was left out because it gives a figure") and lines[1].startswith("1 point of the answer was left out because the answer stopped")


def test_a_weather_answer_that_ran_out_of_room_keeps_its_service_as_its_source():
    from concierge import research

    def look_up(question, kind):
        return research.Findings(kind, text="Lisbon: 18 degrees, clear.", sources=[research.Source("https://open-meteo.com", "Open-Meteo")], when="2026-12-03T10:00")

    model = Full((2000, 2096), reason="length", pieces=("18 degrees and clear in",))
    runtime, heard = started(model, look_up=look_up, web=Web(), web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title="What is the weather in Lisbon today?", description=""))
    assert ended(heard)
    done = heard[-1]
    assert done["type"] == INCOMPLETE and done["answer"] == "18 degrees and clear in"
    assert done["sources"] == [{"path": "https://open-meteo.com", "quote": "Open-Meteo"}] and done["cut_off"]["call"] == "text"


def test_work_hands_back_an_incomplete_run_with_everything_a_finished_one_carries():
    runtime, heard = started(Full((3000, 1096), reason="length", pieces=("The fare is 88 dollars. Wait,",)))
    outcome = runtime.work(brief(run="w1", resources=[TRIP]))
    assert outcome["state"] == RAN_OUT
    assert {"way", "text", "told", "sources", "material", "seconds", "limits", "coverage", "ledger", "answer", "why", "cut_off", "raw"} <= set(outcome)
    assert outcome["answer"] == "The fare is 88 dollars. Wait," and outcome["raw"] == "" and outcome["told"].startswith(outcome["why"])
    finished = started(Full((900, 500), reason="stop", pieces=("The fare is 88 dollars.",)))[0].work(brief(run="w2", resources=[TRIP]))
    assert finished["state"] == execution.DONE and finished["answer"] == "The fare is 88 dollars." and "why" not in finished


# ------------------------------------------------------------ an answer with no words, and answers code wrote

def test_a_text_answer_with_no_words_ends_failed_and_says_so():
    for pieces in ((), ("  ", "\n")):
        done, _ = failed(Model(pieces=pieces), resources=[TRIP])
        assert (done["text"], done["cause"], done["stage"]) == (WROTE_NOTHING, "nothing_written", "write")
        # Ollama sent no count for the call (the stand-in reports none): it is a call, and said to be one whose counts were not reported.
        assert done["used"] == {"calls": 1, "read": 0, "written": 0, "unreported": 1}


def test_a_documents_answer_with_no_words_ends_failed(tmp_path):
    done, _ = lease(tmp_path, Model(form={"answer": "  ", "used": [1]}), FAILED)
    assert (done["text"], done["cause"]) == (WROTE_NOTHING, "nothing_written")


def test_a_documents_answer_that_only_code_cleaned_away_was_the_models_and_ends_finished(tmp_path):
    # "Wrote nothing" is measured before clean_answer: code's cleaning must never fail an answer.
    done, _ = lease(tmp_path, Model(form={"answer": "[1]", "used": [1]}), FINISHED)
    assert done["answer"] == "" and "code_wrote" not in done


def test_where_code_wrote_the_answer_it_says_so(tmp_path):
    done, _ = lease(tmp_path, Model(), FINISHED, title="Quantum chromodynamics")
    assert done["code_wrote"] is True and done["answer"] == "" and done["text"] == "I couldn't find anything about that in the folders I was given."
    done, _ = lease(tmp_path, Model(form={"answer": "31 August 2027.", "used": [1]}), FINISHED)
    assert done["answer"] == "31 August 2027." and "code_wrote" not in done


def test_a_web_answer_with_no_point_to_show_says_why_in_codes_words():
    rows, pages = wards(2)
    # No point at all: code's line says the model gave none.
    done, _ = searched(WARDS, Web(rows=rows, pages=pages), Model(pieces=first_sentence, form=from_notes(points=[])))
    assert done["code_wrote"] is True and done["answer"] == "" and NO_POINT_SHOWN in done["text"] and ALL_LEFT_OUT not in done["text"]
    # Every point left out by the figure check: code's line says so, and they are on the record.
    left = [{"says": "Ward 1 admitted 999 patients in March.", "from": [1]}]
    done, _ = searched(WARDS, Web(rows=rows, pages=pages), Model(pieces=first_sentence, form=from_notes(points=left)))
    assert done["code_wrote"] is True and done["answer"] == "" and ALL_LEFT_OUT in done["text"]
    assert any(one["text"] == left[0]["says"] for one in done["coverage"]["left_out"])
    # A point shown is the model's own words, apart from code's site names and lines.
    done, _ = searched(WARDS, Web(rows=rows, pages=pages), Model(pieces=first_sentence, form=from_notes()))
    assert "code_wrote" not in done and done["answer"] == "- Ward 1 admitted 101 patients in March.\n- Ward 2 admitted 102 patients in March."


# ------------------------------------------------------------ a broken helper form falls back

def test_a_broken_form_for_the_searchs_words_searches_the_tasks_own_words():
    rows, pages = wards(2)
    web = Web(rows=rows, pages=pages)
    done, heard = searched(WARDS, web, Breaks(asks("query"), broken('{"query": "ward rep'), pieces=first_sentence, form=from_notes()))
    assert web.searched == [" ".join(WARDS.split())]
    told = steps(heard)
    assert (QUERY_BROKE, "search") in told and told.index((QUERY_BROKE, "search")) < [text for text, _ in told].index("Searching the web")


def test_ollama_gone_while_the_searchs_words_are_made_still_ends_the_run():
    rows, pages = wards(2)
    web = Web(rows=rows, pages=pages)
    runtime, heard = started(Breaks(asks("query"), OllamaError(UNREACHABLE), pieces=first_sentence, form=from_notes()), web=web, web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title=WARDS, description=""))
    assert ended(heard)
    assert heard[-1]["type"] == FAILED and (heard[-1]["text"], heard[-1]["cause"]) == (UNREACHABLE, "unreachable") and web.searched == []


def test_a_broken_check_of_whether_the_text_is_in_the_task_lets_the_task_run():
    model = Breaks(asks("text"), broken('{"instructions": "Rewrite'), pieces=("Dear Bob, could you send me March's figures by Friday?",))
    done, heard = given(model, title=IN_THE_TASK, description="")
    assert (CHECK_NOT_MADE, "write") in steps(heard) and done["answer"] == "Dear Bob, could you send me March's figures by Friday?"
    # Ollama away during the check ends the run, as it always did.
    done, _ = failed(Breaks(asks("text"), OllamaError(UNREACHABLE)), title=IN_THE_TASK, description="")
    assert done["cause"] == "unreachable"


def test_the_result_pickers_failure_is_told_and_the_run_goes_on_by_code_alone():
    rows, pages = wards(3)
    for error, line in ((broken('{"about": [0, '), JUDGE_UNREAD), (OllamaError(UNREACHABLE), JUDGE_UNANSWERED)):
        done, heard = searched(WARDS, Web(rows=rows, pages=pages), Breaks(asks("about"), error, pieces=first_sentence, form=from_notes()))
        assert (line, "pages") in steps(heard), line
    done, heard = searched(WARDS, Web(rows=rows, pages=pages), Model(pieces=first_sentence, form=from_notes()))
    assert not {JUDGE_UNREAD, JUDGE_UNANSWERED} & {text for text, _ in steps(heard)}


# ------------------------------------------------------------ every failure carries its cause

def test_a_search_that_found_nothing_is_nothing_found():
    for web in (Web(rows=[]), Web(fail=RuntimeError("the search engine refused"))):
        runtime, heard = started(Model(pieces=first_sentence, form=from_notes()), web=web, web_allowed=lambda: True)
        runtime.start(brief(capabilities=["web"], execution="auto", title=WARDS, description=""))
        assert ended(heard)
        assert heard[-1]["type"] == FAILED and (heard[-1]["text"], heard[-1]["cause"]) == (SEARCH_EMPTY, "nothing_found")


def test_pages_none_of_which_said_anything_about_the_task_is_nothing_found():
    # The sentence of the 50 kept probe failures: the text is as it was, the cause is the search's.
    rows, pages = wards(2)
    runtime, heard = started(Model(pieces=lambda messages: ["NOTHING RELEVANT"], form=from_notes()), web=Web(rows=rows, pages=pages), web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title=WARDS, description=""))
    assert ended(heard)
    assert heard[-1]["type"] == FAILED and heard[-1]["cause"] == "nothing_found"
    assert heard[-1]["text"].startswith("The search found pages, and none of them could be opened or said anything about the task.")


@pytest.mark.parametrize("bug", [KeyError, IndexError])
def test_a_bug_is_called_a_bug_and_never_nothing_found(tmp_path, monkeypatch, bug):
    def broken_sentence(*args, **kwargs):
        raise bug("a bug")
    monkeypatch.setattr(execution, "best_sentence", broken_sentence)
    done, _ = lease(tmp_path, Model(form={"answer": "31 August 2027.", "used": [1]}), FAILED)
    assert (done["text"], done["cause"]) == (f"{WENT_WRONG} ({bug.__name__}).", "other")


def test_what_goes_with_the_task_that_cant_be_read_or_isnt_there_is_material(tmp_path):
    scan = tmp_path / "scan.png"
    scan.write_bytes(b"\x89PNG\r\n\x1a\n")
    done, _ = failed(Model(), resources=[{"name": "Scan", "kind": "file", "where": str(scan), "allowed": True}])
    assert done["cause"] == "material" and done["text"].startswith("Scan has no words that can be read") and "used" not in done
    # Asked to rework a text that its words point at and do not hold (the model copies out nothing): one call, and said so.
    done, _ = failed(Model(), title=IN_THE_TASK, description="")
    assert done["cause"] == "material" and done["text"] == execution.NO_TEXT_GIVEN.format(what="this email") and done["used"]["calls"] == 1


def test_ollamas_troubles_are_told_in_plain_words_with_ollamas_own_words_kept():
    done, _ = failed(Model(fail=OllamaError(UNREACHABLE)), resources=[TRIP])
    assert (done["text"], done["cause"]) == (UNREACHABLE, "unreachable") and "ollama" not in done
    done, _ = failed(Model(fail=OllamaError(UNREACHABLE, SLOW)), resources=[TRIP])
    assert (done["text"], done["cause"]) == (TOO_SLOW, "slow")
    done, _ = failed(Model(fail=OllamaError("Ollama 500: CUDA error: out of memory", MODEL_ERROR, detail="CUDA error: out of memory")), resources=[TRIP])
    assert (done["text"], done["cause"], done["ollama"]) == (OLLAMA_SAID, "model_error", "CUDA error: out of memory")
    assert all("JSON" not in text and "{" not in text for text in (TOO_SLOW, OLLAMA_SAID, WROTE_NOTHING))


def test_a_failure_counts_every_call_the_run_made_before_it():
    rows, pages = wards(2)
    model = Breaks(asks("points"), OllamaError(UNREACHABLE), pieces=first_sentence, form=from_notes())
    runtime, heard = started(model, web=Web(rows=rows, pages=pages), web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title=WARDS, description=""))
    assert ended(heard)
    # The search's words, the picker, a note of each page and the answer that failed: every call, the failed one too.
    assert heard[-1]["type"] == FAILED and heard[-1]["used"]["calls"] == len(model.asked) + len(model.forms) == 5


# ------------------------------------------------------------ several agents on one request

def writer_runs_out(**more):
    return Full((3000, 1096), reason="length", pieces=REPORT,
                form=lambda messages, schema: {"answer": FINDINGS, "used": schema["properties"]["used"]["items"]["enum"]}, **more)


def test_a_step_that_ran_out_of_room_ends_the_collaboration_incomplete(tmp_path):
    coordinator, _, heard = going(writer_runs_out())
    assert coordinator.start(two(studies(tmp_path))) == {"ok": True} and over(heard)
    done = last(heard)
    assert done["type"] == INCOMPLETE and of(heard, "c1")[-1]["type"] == FINISHED and of(heard, "c2")[-1]["type"] == INCOMPLETE
    assert not any(event["type"] == FINISHED for event in of(heard, "p1"))
    assert done["step"] == "s2" and done["why"] == of(heard, "c2")[-1]["why"] and done["cut_off"]["call"] == "text"
    # The partial is the Writer's, kept on its part; it is no answer of the collaboration's, and handed to nobody.
    assert done["answer"] == "" and [(part["step"], part["state"]) for part in done["parts"]] == [("s1", "finished"), ("s2", "incomplete")]
    assert done["parts"][1]["answer"] == "".join(REPORT) and done["parts"][1]["handed"] == ""
    assert [part["step"] for part in done["done"]] == ["s1"] and done["done"][0]["answer"] == FINDINGS
    assert [(record["from"], record["to"]) for record in done["handoffs"]] == [("s1", "s2")]
    assert done["text"].startswith(STEP_RAN_OUT.format(name="Writer", ask="Write a short report from the findings.") + " "
                                   + KEPT_BEFORE.format(names="Research Analyst", its="its", parts="part", that="that", is_="is"))
    assert [(one["step"], one["by"]) for one in done["coverage"]["cut_off"]] == [("s2", "Writer")]


def test_an_incomplete_part_is_never_taken_as_finished_and_the_finished_ones_are(tmp_path):
    coordinator, _, heard = going(writer_runs_out())
    coordinator.start(two(studies(tmp_path)))
    assert over(heard)
    parts = last(heard)["parts"]
    again = {**two(studies(tmp_path)), "run": "p2", "done": parts}
    said = coordinator.check(again)
    assert said == {"ok": False, "why": NOT_FINISHED_KEPT.format(name="Writer"), "step": "s2"}
    assert coordinator.check({**again, "done": last(heard)["done"]}) == {"ok": True}


def test_a_finished_collaborations_answer_is_its_last_steps_and_a_failed_ones_cause_is_its_steps(tmp_path):
    coordinator, _, heard = going()
    coordinator.start(two(studies(tmp_path)))
    assert over(heard)
    done = last(heard)
    assert done["type"] == FINISHED and done["answer"] == "".join(REPORT)
    assert [(part["state"], part["answer"]) for part in done["parts"]] == [("finished", FINDINGS), ("finished", "".join(REPORT))]
    coordinator, _, heard = going(Model(fail=OllamaError(UNREACHABLE, SLOW), form=lambda messages, schema: {"answer": FINDINGS, "used": [1]}))
    coordinator.start(two(studies(tmp_path)))
    assert over(heard)
    assert last(heard)["type"] == FAILED and last(heard)["cause"] == "slow"


# ------------------------------------------------------------ the chat (decision 5)

class BrokenForms(Ollama):
    """Ollama for the chat whose forms come back broken, through the real chat_json."""

    def _post(self, path, body):
        return {"message": {"content": '{"choice": "ch'}, "done_reason": "stop", "prompt_eval_count": 900, "eval_count": 6}

    def chat(self, model, messages, think=None, options=None, keep_alive=None):
        return iter(["Tokyo."])

    def capabilities(self, name):
        return ["completion"]

    def show(self, name):
        return {"system": "You are Noir."}

    def models(self):
        return []

    def refresh(self, *args):
        pass

    def loaded(self):
        return []


def test_the_chat_shows_a_broken_form_in_plain_words(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "agents_dir", lambda: tmp_path / "agents")
    monkeypatch.setattr(noir, "data_dir", lambda: tmp_path)
    engine = NoirEngine(BrokenForms())
    engine.book = ChatBook(None)
    engine.chat = noir.NoirChat(engine.ollama)
    from concierge.agents.builder import AgentBuilder
    from concierge.agents.planner import IdeaPlanner
    engine.builder = AgentBuilder(engine.ollama, "noir", None, engine.blueprints)
    engine.planner = IdeaPlanner(engine.ollama, "noir", None, lambda: None, engine.blueprints)
    errors = [event.text for event in engine.send("which of these two job offers should I take?") if isinstance(event, Error)]
    # It showed "The model did not return valid JSON: {" and the reply's first 200 characters.
    assert errors == [BROKEN_FORM] and "{" not in errors[0] and "JSON" not in errors[0]


# ------------------------------------------------------------ the review's findings (6 Dec 2026), each held

class StopsWhileWriting(Model):
    """Writes nothing (or a form with no answer) while the run is stopped from outside."""

    def __init__(self, **more):
        super().__init__(**more)
        self.runtime = None

    def chat(self, model, messages, think=None, options=None, keep_alive=None):
        self.asked.append(messages)
        self.runtime.stop("r1")
        yield from ()

    def chat_json(self, model, messages, schema, think=None, keep_alive=None, options=None):
        self.forms.append((messages, schema))
        if "answer" in schema.get("properties", {}):
            self.runtime.stop("r1")
            return {"answer": "", "used": []}
        return super().chat_json(model, messages, schema, think=think, keep_alive=keep_alive, options=options)


def test_a_stop_pressed_while_the_model_wrote_nothing_is_a_stop_not_wrote_nothing(tmp_path):
    for asked in ({"resources": [TRIP]}, {"capabilities": ["documents"], "resources": [papers(tmp_path)], "title": "When does the lease end?", "description": ""}):
        model = StopsWhileWriting()
        runtime, heard = started(model)
        model.runtime = runtime
        runtime.start(brief(**asked))
        assert ended(heard)
        assert heard[-1]["type"] == execution.STOPPED and not any(event["type"] == FAILED for event in heard), heard[-1]


class StopsAfterRunningOut(Full):
    def __init__(self, *args, **more):
        super().__init__(*args, **more)
        self.runtime = None

    def chat(self, *asked, **more):
        yield from super().chat(*asked, **more)
        self.runtime.stop("r1")


def test_a_stop_that_comes_after_an_answer_ran_out_of_room_is_a_stop():
    model = StopsAfterRunningOut((3000, 1096), reason="length", pieces=("The fare is 88 dollars. Wait,",))
    runtime, heard = started(model)
    model.runtime = runtime
    runtime.start(brief(resources=[TRIP]))
    assert ended(heard)
    assert heard[-1]["type"] == execution.STOPPED and not any(event["type"] in (INCOMPLETE, FINISHED) for event in heard)


class FillsTheRoom(Model):
    """A form that came back whole, JSON and all, and filled the model's room doing it."""

    def chat_json(self, model, messages, schema, think=None, keep_alive=None, options=None):
        filled = super().chat_json(model, messages, schema, think=think, keep_alive=keep_alive, options=options)
        self.last_tokens, self.last_reason = (3000, 1096), "length"
        return filled


def test_a_whole_form_that_filled_the_room_is_incomplete_with_nothing_broken_to_keep(tmp_path):
    done, heard = lease(tmp_path, FillsTheRoom(form={"answer": "The lease ends on 31 August 2027.", "used": [1]}), INCOMPLETE)
    assert done["answer"] == "The lease ends on 31 August 2027." and done["cut_off"] == {"read": 3000, "written": 1096, "room": 4096, "call": "form"}
    assert "raw" not in done and done["text"].startswith(done["why"]) and not any(event["type"] == FINISHED for event in heard)


def test_a_broken_web_answer_with_room_to_spare_fails_in_plain_words():
    rows, pages = wards(2)
    reply = '{"points": [{"says": "Ward 1 admitted 101 patients", "from": [1'
    model = Breaks(asks("points"), broken(reply, "stop", (1500, 30)), pieces=first_sentence, form=from_notes())
    runtime, heard = started(model, web=Web(rows=rows, pages=pages), web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title=WARDS, description=""))
    assert ended(heard)
    done = heard[-1]
    assert done["type"] == FAILED and done["cause"] == MALFORMED and done["raw"] == reply
    assert done["call"] == {"read": 1500, "written": 30, "room": 4096, "reason": "stop"} and "{" not in done["text"] and "JSON" not in done["text"]


@pytest.mark.parametrize("raw", ['{"a": 01, "b": 2}', '{"a": \u0661\u0662', "[" * 3000, '{"a":' * 3000, '{"answer": "x", "used": [1e999999'])
def test_reading_a_cut_form_never_raises_whatever_it_holds(raw):
    assert isinstance(_partial(raw, DOCS), dict)


def test_a_call_whose_counts_ollama_reported_is_not_called_unreported():
    done, _ = failed(Full((900, 500), reason="stop", pieces=()), resources=[TRIP])
    assert done["cause"] == "nothing_written" and done["used"] == {"calls": 1, "read": 900, "written": 500}


def test_a_stream_that_ends_with_no_last_line_from_ollama_is_unreachable_and_not_an_answer(server):
    def cut_short(connection, done):
        connection.sendall(STREAM_HEAD + chunk('{"message": {"content": "The fare is"}}\n') + b"0\r\n\r\n")

    ollama = Ollama(server(cut_short).url)
    for read in (lambda: list(ollama.chat("noir", [{"role": "user", "content": "Go."}])),
                 lambda: list(ollama.chat_parts("noir", [{"role": "user", "content": "Go."}]))):
        with pytest.raises(OllamaError) as raised:
            read()
        assert raised.value.kind == UNREACHED and raised.value.detail == ollama_module.STOPPED_EARLY and str(raised.value) == UNREACHABLE

    def whole(connection, done):
        connection.sendall(STREAM_HEAD + chunk('{"message": {"content": "The fare is 88."}}\n')
                           + chunk('{"message": {"content": ""}, "done": true, "done_reason": "stop", "prompt_eval_count": 9, "eval_count": 4}\n') + b"0\r\n\r\n")

    assert list(Ollama(server(whole).url).chat("noir", [{"role": "user", "content": "Go."}])) == ["The fare is 88."]


def test_a_connection_that_times_out_before_it_is_made_is_unreachable(monkeypatch):
    def post(*args, **kwargs):
        raise requests.ConnectTimeout("connect timed out")
    monkeypatch.setattr(ollama_module.requests, "post", post)
    for call in (lambda ollama: ollama.chat_json("noir", [{"role": "user", "content": "Fill it."}], {"type": "object"}),
                 lambda ollama: list(ollama.chat("noir", [{"role": "user", "content": "Go."}]))):
        with pytest.raises(OllamaError) as raised:
            call(Ollama("http://127.0.0.1:9"))
        assert raised.value.kind == UNREACHED and str(raised.value) == UNREACHABLE


# ------------------------------------------------------------ several agents: every Failed and Incomplete, told whole

def test_a_step_refused_because_ollama_went_away_ends_the_collaboration_unreachable_with_what_was_asked(tmp_path):
    model = Model(pieces=REPORT)

    def form(messages, schema):
        model.running = False  # Ollama goes away once the analyst has its answer, before the Writer is admitted
        return {"answer": FINDINGS, "used": schema["properties"]["used"]["items"]["enum"]}
    model.form = form
    coordinator, _, heard = going(model)
    coordinator.start(two(studies(tmp_path)))
    assert over(heard)
    done = last(heard)
    assert done["type"] == FAILED and done["cause"] == "unreachable" and done["stage"] == "s2" and "could not start its step" in done["text"]
    assert done["used"]["calls"] == 1 and [part["step"] for part in done["done"]] == ["s1"] and of(heard, "c2") == []


def test_a_coordinators_own_trouble_is_a_bug_called_a_bug(tmp_path):
    coordinator, runtime, heard = going()

    def work(*args, **kwargs):
        raise RuntimeError("a bug")
    runtime.work = work
    coordinator.start(two(studies(tmp_path)))
    assert over(heard)
    assert last(heard)["type"] == FAILED and last(heard)["cause"] == "other" and last(heard)["text"] == f"{WENT_WRONG} (RuntimeError)."


def test_a_step_whose_form_came_back_broken_ends_the_collaboration_with_the_whole_reply(tmp_path):
    reply = '{"answer": "People with the new desks sat 64 minutes less", "used": [1'
    coordinator, _, heard = going(Breaks(asks("answer", "used"), broken(reply, "stop", (1200, 40)), pieces=REPORT))
    coordinator.start(two(studies(tmp_path)))
    assert over(heard)
    done = last(heard)
    assert done["type"] == FAILED and done["cause"] == MALFORMED and done["stage"] == "s1" and done["raw"] == reply
    assert done["call"] == {"read": 1200, "written": 40, "room": 4096, "reason": "stop"} and done["used"] == {"calls": 1, "read": 1200, "written": 40}
    assert "{" not in done["text"] and "JSON" not in done["text"] and done["done"] == []


def test_an_incomplete_collaboration_tells_every_line_on_its_record_and_where_the_words_came_from(tmp_path):
    folder = studies(tmp_path)
    (Path(folder["where"]) / "scan.png").write_bytes(b"\x89PNG\r\n\x1a\n")  # a file the analyst can't read: a line of its own part
    coordinator, _, heard = going(writer_runs_out())
    coordinator.start(two(folder))
    assert over(heard)
    done = last(heard)
    assert done["type"] == INCOMPLETE and done["coverage"]["said"]
    assert all(line in done["text"] for line in done["coverage"]["said"]), (done["coverage"]["said"], done["text"])
    # The earlier part's own line, which the review found recorded and never told.
    assert "Research Analyst, of its part: 1 of the 3 files in Studies was not read" in done["text"]
    assert "Writer wrote this from Research Analyst's result, which it was handed whole." in done["text"]
    assert done["text"].index(CUT_OFF.format(read=3000, written=1096, room=4096)) < done["text"].index("".join(REPORT))


def test_an_incomplete_collaboration_names_the_parts_kept_before_it(tmp_path):
    folder = studies(tmp_path)
    plan = {"run": "p1", "request": "Compare the studies and write a report.",
            "steps": [step("s1", "c1", ANALYST, "Find the key numbers in these studies.", resources=[folder]),
                      step("s2", "c2", ANALYST, "Find how long each study ran.", resources=[folder]),
                      step("s3", "c3", WRITER, "Write a short report from the findings.", takes=["s1", "s2"])]}
    coordinator, _, heard = going(writer_runs_out())
    coordinator.start(plan)
    assert over(heard)
    done = last(heard)
    assert done["type"] == INCOMPLETE and done["step"] == "s3"
    assert KEPT_BEFORE.format(names="Research Analyst", its="its", parts="parts", that="those", is_="are") in done["text"]
    assert "Research Analyst finished its parts before it, and those are kept." in done["text"]


def test_a_first_step_that_ran_out_ends_it_there_with_nothing_kept_and_nothing_handed(tmp_path):
    cut = '{"answer": "People with the new desks sat 64 minutes less each day and'
    coordinator, _, heard = going(Breaks(asks("answer", "used"), broken(cut, "length", (2100, 1996)), pieces=REPORT))
    coordinator.start(two(studies(tmp_path)))
    assert over(heard)
    done = last(heard)
    assert done["type"] == INCOMPLETE and done["step"] == "s1" and done["done"] == [] and of(heard, "c2") == []
    assert done["parts"][0]["answer"] == "People with the new desks sat 64 minutes less each day and" and done["handoffs"] == []
    assert done["text"].startswith(STEP_RAN_OUT.format(name="Research Analyst", ask="Find the key numbers in these studies."))
    assert "finished its" not in done["text"] and "wrote this from" not in done["text"]
