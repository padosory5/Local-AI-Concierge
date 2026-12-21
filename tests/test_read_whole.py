"""A long text read whole (the school pilot, step 3): a task whose brief asks for all of what goes
with it, and is given more than its model takes in at once, is noted part by part and the parts
are put in order by code. Every other task is read exactly as it was.

The stand-in model fills each part's form from the part it is shown, so what a test finds in
the notes was in a part some call was given."""

import re

import pytest

from concierge import execution
from concierge.agents import files
from concierge.execution import APPROVAL, FAILED, FINISHED, INCOMPLETE, ORDER, PARTS, STARTED, STEP, STOPPED, WORDS, Runtime
from concierge.ollama import OllamaError
from tests.test_execution import Model, Web, brief, ended, started
from tests.test_plan_runs import Cold, Plans, Writer, on_plan
from tests.test_r1_ends import broken

ASK = "Make study notes from this."
GATHER = [{"heading": "To do, as it was said", "what": "Everything this part says about dates and things to do."}]
FIELD = "to_do_as_it_was_said"
PART = re.compile(r"PART (\d+) OF (\d+) OF (.+?):\n(.*)", re.S)


def note(name, text):
    return {"name": name, "kind": "note", "where": text, "allowed": True}


def lecture(lines=400):
    """A text many times the built-in model's room: a line a sentence, each one its own, with a
    figure in every seventh and something to do in every fiftieth."""
    made = []
    for n in range(lines):
        tag = f"{chr(97 + n // 26 % 26)}{chr(97 + n % 26)}"  # each line named by letters: its own number would be one more figure
        if n % 50 == 49:
            made.append(f"Remember that exercise {n} is due on day {n + 100}.")
        elif n % 7 == 3:
            made.append(f"Sentence {tag} says the tank holds {n * 13 + 1000} litres.")
        else:
            made.append(f"Sentence {tag} talks about pipes, pumps and pressure in a plain way.")
    return "\n".join(made)


def part_of(messages):
    """The part a call was shown, with its number, how many there are and its source's name."""
    found = PART.search(messages[-1]["content"])
    at, total, name, rest = int(found.group(1)), int(found.group(2)), found.group(3), found.group(4)
    return at, total, name, rest.split("\n\nWHAT THE PERSON WANTS CHANGED:")[0]


def noting(leave=(), add=None, heading="Pipes and pumps"):
    """Fills a part's form from the part itself: every line with a figure is a point, and every
    line that says to remember something goes on the gathered list. `leave`: figures it skips."""
    def form(messages, schema):
        at, _, _, part = part_of(messages)
        lines = part.split("\n")
        points = [line for line in lines if re.search(r"\d{4}", line) and not any(str(number) in line for number in leave)]
        filled = {"heading": f"{heading} {at}", "points": points + ([add] if add and at == 1 else [])}
        if FIELD in schema["properties"]:
            filled[FIELD] = [line for line in lines if line.startswith("Remember")]
        return filled
    return form


def whole(model=None, end=FINISHED, resources=None, runtime=None, **asked):
    model = model or Model(form=noting())
    runtime, heard = runtime or started(model)
    asked.setdefault("reads", "all")
    asked.setdefault("gather", GATHER)
    began = runtime.start(brief(title=ASK, description="", resources=resources or [note("Lecture 9", lecture())], **asked))
    assert began["ok"], began
    assert ended(heard)
    assert heard[-1]["type"] == end, heard[-1]
    return model, heard


def steps(heard):
    return [(event["text"], event.get("stage")) for event in heard if event["type"] == STEP]


# ------------------------------------------------------------ cutting a text into parts

def test_a_text_is_cut_between_its_lines_with_nothing_left_out_and_nothing_twice():
    text = lecture()
    parts = execution._parts_of(text, 1680, 4800)
    assert len(parts) > 3 and "\n".join(parts) == text
    assert all(len(part) <= 4800 and execution._tokens(part) <= 1680 for part in parts)
    assert all(part.split("\n")[0] in text.split("\n") and part.split("\n")[-1] in text.split("\n") for part in parts)  # whole lines only


def test_a_line_longer_than_a_part_is_cut_between_words_and_text_in_another_script_by_its_own_count():
    line = " ".join(f"word{n}" for n in range(3000))
    parts = execution._parts_of("A short first line.\n" + line + "\nA last line.", 1680, 4800)
    assert " ".join(" ".join(parts).split()) == " ".join(("A short first line. " + line + " A last line.").split())
    assert all(len(part) <= 4800 for part in parts) and not any(part.startswith(" ") or part.endswith(" ") for part in parts)
    assert all(re.fullmatch(r"(word\d+|A|short|first|line\.|last)", word) for part in parts for word in part.split())  # no word cut in two
    korean = "\n".join("물탱크와 압력 구역에 대한 강의 문장입니다." for _ in range(400))
    assert all(execution._tokens(part) <= 1680 for part in execution._parts_of(korean, 1680, 4800))
    assert execution._parts_of("", 1680, 4800) == [] and execution._parts_of("one line", 1680, 4800) == ["one line"]


# ------------------------------------------------------------ only when asked for, and only when it is long

def test_a_task_that_does_not_ask_for_all_of_it_is_read_as_it_always_was():
    asked = dict(title=ASK, description="", resources=[note("Lecture 9", lecture())])
    plain, heard = Model(), None
    runtime, heard = started(plain)
    runtime.start(brief(**asked))
    assert ended(heard) and heard[-1]["type"] == FINISHED
    assert plain.forms == [] and len(plain.asked) == 1 and "parts" not in heard[-1]
    assert heard[-1]["text"].startswith("Only the first part of Lecture 9 was read")
    assert [one["key"] for one in next(event for event in heard if event["type"] == STARTED)["stages"]] == ["given", "write"]


def test_a_short_text_is_one_call_whether_or_not_all_of_it_is_asked_for():
    short = [note("Lecture 9", "The tank holds 4,000 litres. Exercise 3 is due on Friday.")]
    told = []
    for more in ({}, {"reads": "all", "gather": GATHER}):
        model = Model()
        runtime, heard = started(model)
        runtime.start(brief(title=ASK, description="", resources=short, **more))
        assert ended(heard) and heard[-1]["type"] == FINISHED and model.forms == []
        told.append((model.asked, [{key: value for key, value in event.items() if key not in ("at", "seconds")} for event in heard]))
    assert told[0] == told[1]  # the same messages to the model and the same events: nothing of the new way shows


def test_a_task_for_a_folder_or_the_web_is_not_touched_by_it(tmp_path):
    (tmp_path / "a.txt").write_text(lecture(), encoding="utf-8")
    folder = {"name": "Papers", "kind": "folder", "where": str(tmp_path), "allowed": True}
    for more in ({}, {"reads": "all", "gather": GATHER}):
        model = Model(form={"answer": "The tank holds 1,039 litres.", "used": [1]})
        runtime, heard = started(model)
        runtime.start(brief(capabilities=["documents"], title="How much does the tank hold?", description="", resources=[folder], **more))
        assert ended(heard) and heard[-1]["type"] == FINISHED and "parts" not in heard[-1]
        assert [one["key"] for one in next(event for event in heard if event["type"] == STARTED)["stages"]] == ["folder", "find", "write"]


# ------------------------------------------------------------ noted part by part, put in order by code

def test_a_long_text_is_noted_part_by_part_and_every_line_of_it_is_shown_to_some_call():
    text = lecture()
    model, heard = whole()
    shown = [part_of(messages) for messages, _ in model.forms]
    total = len(shown)
    assert total > 3 and model.asked == []  # forms only: no free answer is written, and nothing merges the parts
    assert [(at, of, name) for at, of, name, _ in shown] == [(at, total, "Lecture 9") for at in range(1, total + 1)]
    assert "\n".join(part for *_, part in shown) == text  # all of it, in order, nothing twice
    # Each part is one the model reads to its end: under what a note is read to, with room left to write in.
    assert all(len(part) <= execution.GIVEN_CHARS - execution.PART_EDGE and execution._tokens(part) <= execution.GIVEN_TOKENS * execution.PART_SHARE for *_, part in shown)
    assert all(messages[-1]["content"].startswith(f"TASK: {ASK}\n\nPART ") for messages, _ in model.forms)
    done = heard[-1]
    assert done["parts"] == total and done["text"].startswith(f"Lecture 9 was read whole, in {total} parts.")
    source = done["coverage"]["sources"][0]
    assert (source["name"], source["read"], source["words"], source["of"], source["parts"]) == ("Lecture 9", "whole", len(text.split()), len(text.split()), total)
    assert done["material"] == [{"name": "Lecture 9", "kind": "note", "text": text[:execution.MATERIAL_CHARS]}]


def test_the_stages_and_steps_tell_each_part_and_that_code_put_them_in_order():
    model, heard = whole()
    total = len(model.forms)
    begun = next(event for event in heard if event["type"] == STARTED)
    assert begun["way"] == "text" and begun["stages"] == [{"key": "given", "label": "Read what goes with the task"}, {"key": PARTS, "label": "Note each part"},
                                                          {"key": ORDER, "label": "Put the notes in order"}]
    told = steps(heard)
    assert told[0] == (f"Read Lecture 9: {len(lecture().split()):,} words, to be noted in {total} parts", "given")
    assert told[1:-1] == [(f"Noting part {at} of {total}", PARTS) for at in range(1, total + 1)]
    assert told[-1] == (f"Put the notes of {total} parts in order", ORDER)
    # What is noted is told as it comes, a part at a time, for whoever watches.
    assert len([event for event in heard if event["type"] == WORDS]) == total


def test_the_notes_are_each_parts_points_under_its_heading_and_what_is_gathered_comes_last_said_once():
    text = lecture()
    again = text + "\n" + "Remember that exercise 49 is due on day 149."  # the same thing to do, said a second time in the last part
    model, heard = whole(resources=[note("Lecture 9", again)])
    total = len(model.forms)
    answer = heard[-1]["answer"]
    blocks = answer.split("\n\n")
    assert [block.split("\n")[0] for block in blocks] == [f"## Pipes and pumps {at}" for at in range(1, total + 1)] + ["## To do, as it was said"]
    figures = [line for line in text.split("\n") if re.search(r"\d{4}", line)]
    assert [line[2:] for block in blocks[:-1] for line in block.split("\n")[1:]] == figures  # every point, in the text's own order
    to_do = [line for line in text.split("\n") if line.startswith("Remember")]
    assert [line[2:] for line in blocks[-1].split("\n")[1:]] == to_do  # gathered from every part, each once
    assert heard[-1]["text"].endswith(answer) and "was read whole" not in answer  # the model's words apart from code's line


def test_what_is_gathered_is_asked_for_first_and_in_the_tasks_own_words():
    model, _ = whole()
    messages, schema = model.forms[0]
    assert list(schema["properties"]) == [FIELD, "heading", "points"] and schema["required"] == [FIELD, "heading", "points"]
    system = messages[0]["content"]
    assert system.startswith("You are Editor.\nTidies writing.\nBritish spelling.\n\n")  # who the agent is, as for any task
    assert f"- {FIELD}: Everything this part says about dates and things to do." in system
    assert system.index(f"- {FIELD}:") < system.index("- points:")
    # With nothing to gather the form has its heading and points, and the notes no last list.
    model, heard = whole(gather=[])
    assert list(model.forms[0][1]["properties"]) == ["heading", "points"] and "## To do" not in heard[-1]["answer"]


def test_lists_to_gather_are_the_briefs_own_and_at_most_three():
    asked = [{"heading": f"List {n}", "what": "Things."} for n in range(5)] + [{"heading": "", "what": "No heading."}, "not a list", {"heading": "List 0", "what": "Twice."}]
    assert execution._gathers({"gather": asked}) == [("list_0", "List 0", "Things."), ("list_1", "List 1", "Things."), ("list_2", "List 2", "Things.")]
    assert execution._gathers({"gather": [{"heading": "Points", "what": "A name the form has."}, {"heading": "결정", "what": "한 일."}]}) == [("list_1", "결정", "한 일.")]
    assert execution._gathers({}) == []


# ------------------------------------------------------------ figures: compared in code, and only said

def test_a_figure_the_text_gives_that_reached_no_note_is_said_with_its_part():
    model, heard = whole(Model(form=noting(leave=(1039, 1130))))
    lead = heard[-1]["text"].split("\n\n")[0].split("\n")
    assert lead[1] == "Figures it gives that are in none of the notes: 1039, 1130 (part 1)."
    assert "1039" not in heard[-1]["answer"]  # said, and nothing is put into the notes for it


def test_a_figure_a_note_gives_that_the_text_does_not_is_said_and_the_note_is_kept():
    added = "The tank was built in 1987 by the council."
    model, heard = whole(Model(form=noting(add=added)))
    lead = heard[-1]["text"].split("\n\n")[0].split("\n")
    assert lead[1] == "Figures in the notes that the text does not give as written, so check them: 1987 (part 1)."
    assert f"- {added}" in heard[-1]["answer"]  # flagged only: the line stands as the model wrote it


def test_the_minutes_of_a_time_are_not_a_figure_and_a_figure_noted_under_another_part_is_not_missed():
    text = lecture() + "\nThe lab opens at 9:00 and again at 14:00."
    def form(messages, schema):
        at, total, _, part = part_of(messages)
        filled = noting()(messages, schema)
        if at == total:
            filled["points"].append("The lab opens at 9 and again at 14.")
        return filled
    _, heard = whole(Model(form=form), resources=[note("Lecture 9", text)])
    assert "Figures" not in heard[-1]["text"].split("\n\n")[0]
    # Many figures missed: twelve are named, and the rest are counted.
    _, heard = whole(Model(form=lambda messages, schema: {"heading": "Pipes", "points": ["Pipes and pumps are talked about."], FIELD: []}))
    said = heard[-1]["text"].split("\n\n")[0].split("\n")[1]
    named = said.split(": ", 1)[1].split("; and ")[0]
    assert said.startswith("Figures it gives that are in none of the notes: 1039, 1130") and len(re.findall(r"\d{2,}", named)) == execution.MAX_FLAGGED
    assert re.search(r"; and \d+ more\.$", said)


# ------------------------------------------------------------ what can go wrong

def test_a_part_whose_form_ran_out_of_room_ends_incomplete_with_every_parts_notes_kept():
    class RunsOut(Model):
        def chat_json(self, model, messages, schema, think=None, keep_alive=None, options=None):
            if part_of(messages)[0] == 2:
                self.forms.append((messages, schema))
                raise broken('{"' + FIELD + '": [], "heading": "Cut short", "points": ["The tank holds 1,234 litres.", "And the pump', reason="length", tokens=(2296, 1800))
            return super().chat_json(model, messages, schema, think=think, keep_alive=keep_alive, options=options)

    model, heard = whole(RunsOut(form=noting()), end=INCOMPLETE)
    total = len(model.forms)
    done = heard[-1]
    assert total > 3 and done["parts"] == total  # the parts after it were still noted
    assert done["cut_off"] == {"read": 2296, "written": 1800, "room": 4096, "call": "form"} and done["text"].startswith(done["why"])
    assert f"The notes of part 2 of {total} stop early: the model ran out of room there." in done["text"]
    assert "## Cut short\n- The tank holds 1,234 litres.\n- And the pump" in done["answer"] and f"## Pipes and pumps {total}" in done["answer"]
    assert not any(event["type"] == FINISHED for event in heard)


def test_a_form_that_comes_back_broken_with_room_to_spare_fails_and_no_model_is_asked_again():
    class Breaks(Model):
        def chat_json(self, model, messages, schema, think=None, keep_alive=None, options=None):
            self.forms.append((messages, schema))
            raise broken("not a form at all")

    model, heard = whole(Breaks(), end=FAILED)
    assert heard[-1]["cause"] == "malformed" and heard[-1]["stage"] == PARTS and len(model.forms) == 1
    assert "{" not in heard[-1]["text"] and "JSON" not in heard[-1]["text"]


def test_notes_of_nothing_fail_in_plain_words_and_ollama_going_away_ends_the_run():
    _, heard = whole(Model(form={"heading": "", "points": [], FIELD: []}), end=FAILED)
    assert heard[-1]["cause"] == "nothing_written" and heard[-1]["text"] == execution.NO_NOTES

    class Away(Model):
        def chat_json(self, model, messages, schema, think=None, keep_alive=None, options=None):
            raise OllamaError("Ollama isn't answering.")

    _, heard = whole(Away(), end=FAILED)
    assert heard[-1]["cause"] == "unreachable" and heard[-1]["stage"] == PARTS


def test_stop_between_two_parts_stops_the_run():
    runtime, heard = started()
    class StopsAtThree(Model):
        def chat_json(self, model, messages, schema, think=None, keep_alive=None, options=None):
            if part_of(messages)[0] == 3:
                runtime.stop("r1")
            return super().chat_json(model, messages, schema, think=think, keep_alive=keep_alive, options=options)

    model = StopsAtThree(form=noting())
    runtime.ollama = model
    whole(model, end=STOPPED, runtime=(runtime, heard))
    assert len(model.forms) == 3 and not any(event["type"] in (FINISHED, INCOMPLETE) for event in heard)


# ------------------------------------------------------------ sent back, asked first, handed over

def test_sent_back_every_part_is_read_again_with_the_note_and_the_earlier_version_goes_with_none():
    model, heard = whole(note="Shorter, please.", before="## Earlier\n- The earlier notes, as the model wrote them.", before_why="")
    assert steps(heard)[0] == (execution.READ_AGAIN, None)
    asked = [messages[-1]["content"] for messages, _ in model.forms]
    assert all(one.endswith("\n\nWHAT THE PERSON WANTS CHANGED: Shorter, please.") for one in asked)
    assert not any("The earlier notes" in message["content"] for messages, _ in model.forms for message in messages)
    # A first run says nothing of the kind.
    _, first = whole()
    assert execution.READ_AGAIN not in [text for text, _ in steps(first)]


def test_an_agent_that_asks_first_asks_with_the_stages_a_yes_would_set_going():
    model = Model(form=noting())
    runtime, heard = started(model)
    runtime.start(brief(execution="ask", title=ASK, description="", resources=[note("Lecture 9", lecture())], reads="all", gather=GATHER))
    assert until_asked(heard)
    asked = next(event for event in heard if event["type"] == APPROVAL)
    assert [one["key"] for one in asked["stages"]] == ["given", PARTS, ORDER] and model.forms == []  # nothing is noted before the yes
    runtime.answer("r1", True)
    assert ended(heard) and heard[-1]["type"] == FINISHED and len(model.forms) > 3


def until_asked(heard):
    from tests.test_execution import until
    return until(lambda: any(event["type"] == APPROVAL for event in heard))


def test_a_step_of_a_collaboration_is_read_as_it_always_was():
    model = Model()
    runtime, heard = started(model)
    ended_as = runtime.work({**brief(title=ASK, description="", resources=[note("Lecture 9", lecture())], reads="all", gather=GATHER), "context": "The whole request."})
    assert ended_as["state"] == execution.DONE and model.forms == [] and "parts" not in heard[-1]


# ------------------------------------------------------------ files, and captions

def test_a_long_file_is_read_whole_past_what_a_file_is_usually_read_to(tmp_path):
    text = lecture()
    assert len(text) > 4 * execution.GIVEN_CHARS
    file = tmp_path / "Lecture 9 transcript.txt"
    file.write_text(text, encoding="utf-8")
    model, heard = whole(resources=[{"name": file.name, "kind": "file", "where": str(file), "allowed": True}])
    assert "\n".join(part_of(messages)[3] for messages, _ in model.forms) == text
    done = heard[-1]
    assert done["text"].startswith(f"Lecture 9 transcript.txt was read whole, in {len(model.forms)} parts.")
    assert done["coverage"]["sources"][0]["where"] == str(file) and done["material"][0]["open"] == str(file)


def test_a_captions_file_is_read_by_its_words_without_its_numbering_and_times(tmp_path):
    lines = lecture().split("\n")
    rows = ["WEBVTT", "Kind: captions", "", "NOTE made up for a test", ""]
    for at, line in enumerate(lines):
        rows += [str(at + 1), f"00:{at // 60:02d}:{at % 60:02d}.000 --> 00:{at // 60:02d}:{at % 60:02d}.900 align:start", f"<v Lecturer>{line}</v>", ""]
    file = tmp_path / "Lecture 9.vtt"
    file.write_text("\n".join(rows), encoding="utf-8")
    assert files.read_pages(file) == [(None, "\n".join(lines))]  # all of it, where any other text of an unknown kind was read to its first 16 KB
    model, heard = whole(resources=[{"name": file.name, "kind": "file", "where": str(file), "allowed": True}])
    shown = "\n".join(part_of(messages)[3] for messages, _ in model.forms)
    assert shown == "\n".join(lines) and "-->" not in shown and "WEBVTT" not in shown and "<v" not in shown


def test_captions_of_each_kind_and_a_caption_that_is_only_a_number():
    srt = "1\n00:00:01,000 --> 00:00:04,000\nHello there.\n\n2\n00:00:04,000 --> 00:00:06,000\n12\nangry men.\n\n3\n00:00:06,000 --> 00:00:08,000\nangry men.\n"
    assert files.captions_text(srt) == "Hello there.\n12\nangry men."  # a line shown twice in a row is said once
    assert files.captions_text("0:00:01.000,0:00:04.000\nHello from sbv.\n\n0:00:04.000,0:00:06.000\nSecond line.\n") == "Hello from sbv.\nSecond line."
    assert files.captions_text("WEBVTT\n\nSTYLE\n::cue { color: red }\n\n00:01.000 --> 00:04.000\n<c.yellow>The answer is <00:02.000>42</c>\n") == "The answer is 42"
    assert files.captions_text("") == "" and {".vtt", ".srt", ".sbv"} <= files.SUPPORTED


def test_two_things_given_are_each_read_whole_and_a_file_too_big_is_read_as_before(tmp_path, monkeypatch):
    first, second = lecture(200), "\n".join(f"Another text, line {n}, says the pump moves {n + 5000} litres." for n in range(200))
    model, heard = whole(resources=[note("First half", first), note("Second half", second)])
    names = [part_of(messages)[2] for messages, _ in model.forms]
    assert names == sorted(names, key=["First half", "Second half"].index) and set(names) == {"First half", "Second half"}
    lead = heard[-1]["text"].split("\n\n")[0].split("\n")
    assert lead[0].startswith("First half was read whole, in ") and lead[1].startswith("Second half was read whole, in ")
    assert [one["read"] for one in heard[-1]["coverage"]["sources"]] == ["whole", "whole"]
    file = tmp_path / "big.txt"
    file.write_text(lecture(), encoding="utf-8")
    monkeypatch.setattr(files, "MAX_FILE_MB", 0)
    plain = Model()
    runtime, heard = started(plain)
    runtime.start(brief(title=ASK, description="", resources=[{"name": "big.txt", "kind": "file", "where": str(file), "allowed": True}], reads="all"))
    assert ended(heard) and plain.forms == [] and heard[-1]["text"].startswith("Only the first part of big.txt was read")


# ------------------------------------------------------------ an agent on a plan

def test_a_plans_model_reads_a_lecture_whole_in_one_call():
    text = lecture()
    writer, model, heard = Writer(pieces=("## Notes\n", "- All of it.")), Model(), []
    runtime = Runtime(heard.append, ollama=model, look_up=None, web_allowed=lambda: True, web=Web(), plans=Plans(writer))
    began = runtime.start(on_plan(title=ASK, description="", resources=[note("Lecture 9", text)], reads="all", gather=GATHER))
    assert began["ok"] and ended(heard) and heard[-1]["type"] == FINISHED
    assert len(writer.asked) == 1 and writer.forms == [] and model.forms == [] and model.asked == []
    assert text in writer.asked[0][-1]["content"] and "parts" not in heard[-1]


def test_the_model_coming_into_memory_is_said_where_the_parts_are_noted():
    _, heard = whole(Cold(form=noting()))
    told = steps(heard)
    assert told[1] == ("Loading the model into memory", PARTS) and told[2][0].startswith("Noting part 1 of ")


def test_past_a_plans_own_room_its_model_notes_the_parts(monkeypatch):
    monkeypatch.setattr(execution, "PLAN_TOKENS", 3000)
    writer, model, heard = Writer(form=noting()), Cold(), []
    writer.chat_json = lambda name, messages, schema, think=None: (writer.forms.append((messages, schema)), setattr(writer, "last_tokens", (13000, 200)), noting()(messages, schema))[2]
    runtime = Runtime(heard.append, ollama=model, look_up=None, web_allowed=lambda: True, web=Web(), plans=Plans(writer))
    began = runtime.start(on_plan(title=ASK, description="", resources=[note("Lecture 9", lecture())], reads="all", gather=GATHER))
    assert began["ok"] and ended(heard) and heard[-1]["type"] == FINISHED, heard[-1]
    assert len(writer.forms) > 1 and model.forms == [] and writer.asked == []  # the plan's model notes every part: the built-in one is asked nothing
    assert model.looked == 0 and "Loading the model into memory" not in [text for text, _ in steps(heard)]  # nor brought into memory for it
    assert steps(heard)[1][0] == f"Noting part 1 of {len(writer.forms)} at OpenAI: Made-up model, through your ChatGPT plan"
    assert heard[-1]["plan"]["calls"] == len(writer.forms) and "Lecture 9" in heard[-1]["plan"]["sent"]


@pytest.mark.parametrize("reads", ["", "some", None, True])
def test_only_the_word_all_asks_for_it(reads):
    model = Model()
    runtime, heard = started(model)
    runtime.start(brief(title=ASK, description="", resources=[note("Lecture 9", lecture())], reads=reads))
    assert ended(heard) and model.forms == [] and len(model.asked) == 1
