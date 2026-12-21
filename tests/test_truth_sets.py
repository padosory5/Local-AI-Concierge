"""R0's hand-labelled truth sets (evals/reliability/truth/), held whole:
- every label points at words that are in its text, and every text is labelled;
- the two landmarks the plan named are in: the answers the investigation counted as showing
  working, and the five sums its checker missed;
- no item is counted twice, unless the third reader judged the two labels two items;
- every decision of the third reader is used, kept apart with its reason, or listed as superseded;
- the A pool's third reading is on every item it covers.

These test the sets, not a check: a check is measured against them later, on the replay."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

TRUTH = Path(__file__).resolve().parent.parent / "evals" / "reliability" / "truth"
needs_sets = pytest.mark.skipif(not (TRUTH / "sums.json").exists(), reason="the truth sets (evals/) are not in this checkout")
SETS = {"working": "working.json", "calculations": "sums.json", "dates": "dates.json", "absences": "absence.json"}
# The investigation's count of answers showing working, as distinct texts of the pool (its runs in
# the pool, F-144 among them: its self-check found that one by "Re-reading:"), and the five sums its
# checker missed, each by its text and the total it states (next-phase/B-verify.md).
WORKING = {"F-002", "F-006", "F-015", "F-021", "F-026", "F-029", "F-063", "F-065", "F-066", "F-073", "F-086", "F-088", "F-091",
           "F-109", "F-116", "F-121", "F-124", "F-144", "F-152", "F-153", "F-154"}
MISSED = {"F-131": "$900", "F-109": "$450", "F-013": "$1,340", "F-061": "$3,020", "F-148": "$1,954"}


def load(name: str) -> dict:
    return json.loads((TRUTH / name).read_text(encoding="utf-8"))


def texts() -> dict[str, str]:
    return {item["id"]: item["text"] for pool in "FA" for item in load(f"items-{pool}.json")["items"]}


def scripts():
    """The truth sets' own compare.py and batches.py, loaded under names of their own, with
    sys.path and sys.modules put back as they were: compare.py puts the investigation's scripts
    folder first on the path, and that folder has modules with plain names (census, web...)."""
    path, modules = list(sys.path), set(sys.modules)
    try:
        loaded = []
        for name in ("compare", "batches"):
            spec = importlib.util.spec_from_file_location(f"truth_{name}", TRUTH / "scripts" / f"{name}.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            loaded.append(module)
        return loaded
    finally:
        sys.path[:] = path
        for name in set(sys.modules) - modules:
            if not name.startswith("truth_"):
                del sys.modules[name]


def counted_twice(batches, every, sets):
    """Pairs that may be one item counted twice (batches.maybe_twice), with sys.path kept clean."""
    path, modules = list(sys.path), set(sys.modules)
    try:
        return list(batches.maybe_twice(every, sets))
    finally:
        sys.path[:] = path
        for name in set(sys.modules) - modules:
            del sys.modules[name]


def decided() -> dict:
    """Every decision of the third reader, by (batch, text, reference)."""
    out = {}
    for path in sorted((TRUTH / "labels").glob("adjudicated.*.json")):
        told = json.loads(path.read_text(encoding="utf-8"))
        for text in told["texts"]:
            for one in text["decisions"]:
                out[(told["batch"], text["id"], one["ref"])] = one
    return out


def batched() -> list:
    """Every item put to the third reader, as (batch, text, item)."""
    out = []
    for path in sorted((TRUTH / "adjudication").glob("batch-*.json")):
        told = json.loads(path.read_text(encoding="utf-8"))
        out += [(told["batch"], text["id"], item) for text in told["texts"] for item in text["disputed"]]
    return out


def stands_in(quote: str, text: str) -> bool:
    flat = lambda words: re.sub(r"\s+", " ", words).strip()  # noqa: E731
    if flat(quote) in flat(text):
        return True
    at = 0
    for piece in [flat(one) for one in re.split(r"\s*(?:\.\.\.|…)\s*", quote) if flat(one)]:
        at = flat(text).find(piece, at)
        if at < 0:
            return False
        at += len(piece)
    return True


@needs_sets
@pytest.mark.parametrize("kind", list(SETS))
def test_every_label_points_at_words_in_its_text_and_every_text_is_labelled(kind):
    told, every = load(SETS[kind]), texts()
    pools = "F" if kind != "absences" else "FA"
    assert {row["id"] for row in told["items"]} == {one for one in every if one[0] in pools}
    for row in told["items"]:
        labels = row[kind]["quotes"] if kind == "working" else [one["quote"] for one in row[kind]]
        for quote in labels:
            assert stands_in(quote, every[row["id"]]), (kind, row["id"], quote[:80])
        if kind != "working":
            assert all(one["basis"] in ("both readers", "third reader") for one in row[kind])


@needs_sets
def test_the_answers_the_investigation_counted_as_working_are_all_labelled_so():
    shown = {row["id"] for row in load("working.json")["items"] if row["working"]["shown"]}
    assert WORKING <= shown and len(shown) == 26


@needs_sets
def test_the_five_sums_the_checker_missed_are_labelled_and_do_not_hold():
    by_text = {row["id"]: row["calculations"] for row in load("sums.json")["items"]}
    for text_id, total in MISSED.items():
        found = [one for one in by_text[text_id] if total in one["quote"]]
        assert found and any(one["holds"] is False for one in found), text_id


@needs_sets
def test_what_the_third_reader_left_out_is_kept_with_its_reason():
    for name in ("sums.json", "dates.json", "absence.json"):
        assert all(one["reason"] and one["labels"] and one["batch"] and one["ref"] for one in load(name)["excluded"]), name


@needs_sets
def test_no_item_is_counted_twice_unless_the_third_reader_judged_them_two():
    compare, batches = scripts()
    every = texts()
    told = decided()
    two = {batches.key(text_id, item["kind"], item["labels"]) for batch, text_id, item in batched()
           if item.get("question") == "same item" and told[(batch, text_id, item["ref"])]["same"] is False}
    sets = {kind: load(name)["items"] for kind, name in batches.SETS.items()}
    twice = [(text_id, kind, one["quote"][:60]) for text_id, kind, one, other in counted_twice(batches, every, sets)
             if batches.key(text_id, kind, [batches.bare(one), batches.bare(other)]) not in two]
    assert twice == []


def test_the_check_for_an_item_counted_twice_is_not_blind():
    """A planted pair is found; a line the text says twice, labelled once each time, is not."""
    compare, batches = scripts()
    text = "Hotel: $450 total ($225 x 2). Train: $92. Hotel: $450 total ($225 x 2)."
    hotel = {"quote": "Hotel: $450 total ($225 x 2)", "expression": "225 * 2 = 450", "holds": True, "value": "450", "note": ""}
    wider = {**hotel, "quote": "Hotel: $450 total ($225 x 2). Train", "note": "the same sum, quoted wider"}
    train = {"quote": "Train: $92", "expression": "92", "holds": True, "value": "92", "note": ""}
    found = counted_twice(batches, {"X": text}, {"calculations": [{"id": "X", "calculations": [hotel, wider, train]}]})
    assert [(one["quote"], other["quote"]) for _, _, one, other in found] == [(hotel["quote"], wider["quote"])]
    assert counted_twice(batches, {"X": text}, {"calculations": [{"id": "X", "calculations": [hotel, dict(hotel), train]}]}) == []


@needs_sets
def test_every_decision_of_the_third_reader_is_used_kept_apart_or_superseded():
    told = decided()
    asked = batched()
    assert {(batch, text_id, item["ref"]) for batch, text_id, item in asked} == set(told)  # every item decided, nothing more
    used = {(one["batch"], row["id"], one["ref"]) for name in ("sums.json", "dates.json", "absence.json")
            for row in load(name)["items"] for one in next(v for k, v in row.items() if isinstance(v, list)) if "batch" in one}
    used |= {(row["working"]["batch"], row["id"], row["working"]["ref"]) for row in load("working.json")["items"] if "batch" in row["working"]}
    excluded = [one for name in ("sums.json", "dates.json", "absence.json") for one in load(name)["excluded"]]
    apart = {(one["batch"], one["id"], one["ref"]) for one in excluded}
    # A label taken out as one item counted twice may have been an earlier decision of the third reader.
    apart |= {(one["was"]["batch"], one["id"], one["was"]["ref"]) for one in excluded if "batch" in one.get("was", {})}
    superseded = {(one["batch"], one["id"], one["ref"]) for one in load("adjudication/superseded.json")["items"]}
    same_item = {(batch, text_id, item["ref"]) for batch, text_id, item in asked if item.get("question") == "same item"}
    kept_both = {one for one in same_item if told[one]["same"] is False}
    assert used | apart | superseded | kept_both == set(told)
    assert not superseded & (used | apart)
    assert all(one["why not used"] for one in load("adjudication/superseded.json")["items"])


@needs_sets
def test_the_a_pools_third_reading_is_on_every_item_it_covers():
    rows = [row for row in load("absence.json")["items"] if row["pool"] == "A"]
    every = [one for row in rows for one in row["absences"]]
    assert every and all(one.get("third reading") in ("the same", "decided again") for one in every)
    told = json.loads((TRUTH / "agreement-A-c.json").read_text(encoding="utf-8"))["absences"]
    assert sum(one["third reading"] == "the same" for one in every) == told["same"]
