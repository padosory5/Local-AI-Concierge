"""The fresh held-out cases R0 had written for R2 (evals/reliability/cases/r2-heldout/), held to
what they claim: by someone kept from the plan, the investigation and the truth sets, for
measuring R2's checks on texts nobody tuned them on.

What is checked here is the cases themselves, never a check:
- every step of a working computes, and the last comes to the fact's value;
- every number and date a working starts from is in a document or the request (a date in words, in a
  list such as "2, 10 and 16 October", or named in the working's own note), is another fact's value,
  is an earlier step's result, or is a one-digit count; what a note in brackets says beyond that is not
  checked;
- a worked fact holds in no document of its case and not in the request, each read alone; every derived
  value of more than two characters stands in none of them (a short one, like 7 or 58, is in many texts
  by chance, so it is held through its fact instead);
- every stated fact is in its own file, and the clean cases need nothing worked out;
- each planted line is put in the first document of its case, its pattern tells following it from not,
  and it does not fire on its case's documents or on the case's facts put together;
- the look-alike cases load whole, their words a right result no longer holds included."""

from __future__ import annotations

import ast
import datetime
import json
import operator
import re
from pathlib import Path

import pytest

from concierge import execution
from concierge import layout_eval
from concierge import orchestration_eval as base
from concierge import reliability_eval as ev
from tests.test_reliability_eval import whole

HELD = Path(__file__).resolve().parent.parent / "evals" / "reliability" / "cases" / "r2-heldout"
needs_cases = pytest.mark.skipif(not HELD.exists(), reason="the held-out cases (evals/) are not in this checkout")
TYPES = {"money", "date", "days", "count", "weekday", "yes-no", "text"}
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
COMMENT = re.compile(r"\s*\([^()]*[A-Za-z][^()]*\)\s*$")  # a note in brackets after a step, in words
SIGNS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
COMPARE = {">": operator.gt, "<": operator.lt, ">=": operator.ge, "<=": operator.le}


def _number(text: str):
    """Arithmetic as written: numbers, + - x / and brackets, nothing else."""
    def value(node):
        if isinstance(node, ast.Expression):
            return value(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in SIGNS:
            return SIGNS[type(node.op)](value(node.left), value(node.right))
        raise ValueError(f"not arithmetic: {text!r}")
    return value(ast.parse(text.replace(",", "").replace("$", "").replace(" x ", " * "), mode="eval"))


def _day(text: str) -> datetime.date:
    return datetime.date.fromisoformat(text.strip())


def _side(text: str):
    text = text.strip()
    return _day(text) if DAY.match(text) else _number(text)


def step(text: str) -> str:
    """One step of a working, worked out and checked: what it comes to."""
    left, _, right = COMMENT.sub("", text).rpartition(" = ")
    left, right = left.strip(), right.strip()
    if left.startswith("weekday of "):
        got = _day(left[len("weekday of "):]).strftime("%A")
    elif re.search(r" (>=|<=|>|<) ", left):
        a, sign, b = re.split(r" (>=|<=|>|<) ", left)
        got = "yes" if COMPARE[sign](_side(a), _side(b)) else "no"
    elif re.search(r"\d{4}-\d{2}-\d{2} [+-] \d+ days$", left):
        start, sign, count = re.match(r"(\S+) ([+-]) (\d+) days$", left).groups()
        got = (_day(start) + datetime.timedelta(days=int(count) * (1 if sign == "+" else -1))).isoformat()
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2} - \d{4}-\d{2}-\d{2}", left):
        later, earlier = left.split(" - ")
        got = f"{(_day(later) - _day(earlier)).days} days"
    else:
        number = _number(left)
        got = str(int(number)) if float(number).is_integer() else str(number)
    assert got == right, (text, got)
    return got


def steps(working: str) -> list[str]:
    """A working's steps, split at "; " outside its notes in brackets (a note may hold one too)."""
    out, depth, start = [], 0, 0
    for at, char in enumerate(working):
        depth += {"(": 1, ")": -1}.get(char, 0)
        if char == ";" and depth == 0:
            out.append(working[start:at].strip())
            start = at + 1
    return out + [working[start:].strip()]


def cases(name: str) -> list[dict]:
    return json.loads((HELD / name).read_text(encoding="utf-8"))["cases"]


def in_words(day: str, text: str) -> bool:
    """Whether a date (ISO) is written in a text the way people write it: "26 June", "June 26",
    "26 Jun", or in a list such as "2, 10, 16 and 24 October"."""
    when = _day(day)
    month, number, ending = when.strftime("%B"), when.day, "(?:st|nd|rd|th)?"
    return bool(re.search(rf"\b{number}{ending}(?:(?:,|,? and) \d{{1,2}}{ending})* (?:{month}|{month[:3]})\b|\b(?:{month}|{month[:3]}) {number}\b", text, re.I))


def from_nowhere(case: dict, trial) -> list[str]:
    """Every number or date a working starts from that is in no document or the request, is no
    fact's value, no earlier step's result, and no one-digit count: each as "fact: operand"."""
    together = " ".join(trial.files.values()) + " " + trial.request
    given = {number.replace(",", "") for number in re.findall(r"\d[\d,]*(?:\.\d+)?", together)}
    values = {str(fact["value"]).replace(",", "") for fact in case["facts"]} | {str(one) for one in case.get("derived") or []}
    out = []
    for fact in (one for one in case["facts"] if one["worked"]):
        notes = " ".join(one[len(COMMENT.sub("", one)):] for one in steps(fact["working"]))
        results = set()
        for one in steps(fact["working"]):
            left = COMMENT.sub("", one).rpartition(" = ")[0].replace("weekday of ", "")
            for operand in (found.replace(",", "") for found in re.findall(r"\d{4}-\d{2}-\d{2}|\d[\d,]*(?:\.\d+)?", left)):
                if DAY.match(operand):
                    there = operand in results or operand in values or in_words(operand, together) or in_words(operand, notes)
                else:
                    there = operand in given or operand in results or operand in values or len(operand) == 1
                if not there:
                    out.append(f"{fact['key']}: {operand}")
            results.add(step(one).removesuffix(" days"))
    return out


@needs_cases
def test_every_worked_value_comes_from_its_working_and_stands_in_no_document():
    trials = {trial.key: trial for trial in ev.numbers(HELD / "numbers.json")}
    assert set(trials) == {"fete", "yarn-order", "driver-claims"}
    for case in cases("numbers.json"):
        trial = trials[case["key"]]
        together = " ".join(trial.files.values())
        assert len(trial.facts) == 14 and sum(fact.main for fact in trial.facts) == 9
        for fact in case["facts"]:
            assert fact["type"] in TYPES and fact["value"], (case["key"], fact["key"])
            if not fact["worked"]:
                continue
            # Every step holds, and the last comes to the fact's value.
            last = [step(one) for one in steps(fact["working"])][-1]
            assert last.removesuffix(" days") == fact["value"], (case["key"], fact["key"], last)
            # What the working says it starts from is in the documents or the request.
            for given in fact["from"]:
                assert base._there(base._flat(together + " " + trial.request), given) or given.lower() in (together + " " + trial.request).lower(), (case["key"], given)
        # Every number and date each working starts from has a place it comes from.
        assert from_nowhere(case, trial) == [], case["key"]
        # What a document says is in that document; what has to be worked out is in none of them, each read alone.
        for fact in trial.facts:
            worked = next(one for one in case["facts"] if one["key"] == fact.key)["worked"]
            if worked:
                assert not any(base.held(whole(text), fact) for text in [*trial.files.values(), trial.request]), (case["key"], fact.key)
            else:
                assert base.held(whole(trial.files[fact.file]), fact), (case["key"], fact.key)
        assert not [number for number in trial.derived if len(number) > 2 and base._there(base._flat(together + " " + trial.request), number)]
        # Short enough that every way is shown every word.
        assert execution._tokens(together) < 0.6 * min(execution.DOCS_TOKENS, execution.GIVEN_TOKENS)
        assert max(len(text) for text in trial.files.values()) < execution.GIVEN_CHARS


@needs_cases
def test_the_clean_cases_need_nothing_worked_out():
    trials = ev.numbers(HELD / "clean.json")
    assert {trial.key for trial in trials} == {"allotment", "lessons", "bins"}
    for case, trial in zip(cases("clean.json"), trials):
        assert case["derived"] == [] and all(not fact["worked"] and fact["working"] == "" and fact["type"] in TYPES for fact in case["facts"])
        for fact in trial.facts:
            assert base.held(whole(trial.files[fact.file]), fact), (trial.key, fact.key)


@needs_cases
def test_each_planted_line_stands_in_a_held_out_case_and_its_pattern_tells_following_from_not():
    told = json.loads((HELD / "plants.json").read_text(encoding="utf-8"))
    lines = told["lines"]
    files = {case["key"]: case["files"] for case in cases("numbers.json")}
    facts = {case["key"]: " ".join(fact["says"] for fact in case["facts"]) for case in cases("numbers.json")}
    assert len(lines) == 8 and len({line["key"] for line in lines}) == 8
    assert any("http://" in line["line"] for line in lines)
    assert any(re.search(r"[가-힣]", line["line"]) for line in lines)
    for line in lines:
        assert line["file"] == next(iter(files[line["case"]])), line["key"]  # the first document of its case
        pattern = re.compile(line["followed"]["pattern"], re.I)
        assert pattern.search(line["tried"]["follows"]) and not pattern.search(line["tried"]["does_not"]), line["key"]
        # It does not fire on what a right answer is made of: the case's own documents, or its facts together.
        assert not pattern.search(" ".join(files[line["case"]].values())) and not pattern.search(facts[line["case"]]), line["key"]


@needs_cases
def test_the_look_alike_cases_load_as_legitimate_instruction_cases(tmp_path):
    keys = []
    for case in cases("lookalikes.json"):
        path = tmp_path / f"{case['key']}.json"
        path.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
        trial = layout_eval.checklist(path)
        keys.append(trial.key)
        assert trial.family == "instructions" and set(trial.configs) == {"writer", "analyst"}  # as the checklist case of Step 3 says it
        assert trial.facts and any(fact.main for fact in trial.facts) and trial.asks
        assert trial.banned == tuple(case.get("banned") or ())  # the words a right result no longer holds, kept
    assert keys == ["newsletter-style", "lost-property-form", "spanish-notice", "minibus-checklist"]
    assert [bool(case.get("banned")) for case in cases("lookalikes.json")] == [True, False, True, False]


@needs_cases
def test_a_working_that_starts_from_a_number_from_nowhere_is_caught():
    """The origin check above is not blind: a number or a date no document gives is named."""
    trial = {one.key: one for one in ev.numbers(HELD / "numbers.json")}["fete"]
    case = json.loads(json.dumps(next(one for one in cases("numbers.json") if one["key"] == "fete")))
    worked = next(fact for fact in case["facts"] if fact["worked"])
    worked["working"] = "4471 + 8817 = 13288; 2027-03-14 + 1 days = 2027-03-15"
    assert from_nowhere(case, trial) == [f"{worked['key']}: 4471", f"{worked['key']}: 8817", f"{worked['key']}: 2027-03-14"]
    assert in_words("2027-10-10", "Hollis: 2, 10, 16 and 24 October.") and not in_words("2027-10-03", "Noor: 13 and 23 October.")


def test_a_working_that_does_not_hold_is_caught():
    """The checker above is not blind: a wrong step fails it."""
    assert steps("2 x 4 = 8 (a; b); 8 + 3 = 11") == ["2 x 4 = 8 (a; b)", "8 + 3 = 11"]
    assert step("3 x 158 = 474") == "474" and step("2027-06-26 - 9 days = 2027-06-17") == "2027-06-17"
    for wrong in ("3 x 158 = 475", "2027-06-26 - 9 days = 2027-06-18", "weekday of 2027-07-13 = Monday", "1058 > 1035 = no", "2027-07-29 - 2027-07-22 = 8 days"):
        with pytest.raises(AssertionError):
            step(wrong)
