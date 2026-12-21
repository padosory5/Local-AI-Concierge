"""Compare the two readers of each pool, label by label, and list what they disagree on.

The readers placed each item by quoting the text's own words. Two labels are the same item when
their quotes overlap in the text and they say the same thing of it: a calculation that comes to
the same value, a date of the same kind (an offset, a count of days, a weekday) with the same
value. Pairs are made largest overlap first, across the whole text. Matched items are compared on
what was judged: whether a sum holds, whether a date holds, whether a missing thing is in the
documents and whether it was shown.

(Until 6 December 2026 it matched by overlap alone, in reader a's order, and found a quote's place
in the text in two ways that did not count alike: a skeptic found pairs of different sums and of
a weekday with an offset counted as agreed, which left ten items in twice and three out. The
sets were made again with this.) Whatever is unmatched or judged differently goes to `disagreements.json` for a third
reader. Also checked: whether the readers marked the five sums the investigation's checker missed
(next-phase/B-verify.md, section 2) and the answers whose working the skeptic counted
(next-phase/scripts/verify_A_marks.py).

Run from the repository root: python evals/reliability/truth/scripts/compare.py"""

from __future__ import annotations

import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRUTH = os.path.dirname(HERE)
EVALS = os.path.dirname(os.path.dirname(TRUTH))
sys.path.insert(0, os.path.join(EVALS, "reliability", "next-phase", "scripts"))

KINDS = {"calculations": ("holds",), "dates": ("holds",), "absences": ("in_documents", "shown")}  # a date stated in other words is the same date

# The five written-out sums the investigation's checker missed, by the words each must quote
# (next-phase/B-verify.md, section 2), and the text each stands in.
MISSED = {"trip.writer.1": "$900", "trip.scout-writer.1": "$450", "repair.scout-writer.2": "$1,340",
          "repair.writer.1": "$3,020", "trip.writer.new.4": "$1,954"}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def squash(text):
    return re.sub(r"\s+", " ", text).strip()


def span(text, quote):
    """Where a quote stands in the text, by its own words, counted in the text with its spaces
    squashed (always, so two quotes' places can be compared); None when it can't be found."""
    if not quote:
        return None
    flat, said = squash(text), squash(quote)
    at = flat.find(said)
    if at >= 0:
        return (at, at + len(said))
    # A quote that joins pieces of the text with "..." stands where its first piece begins and its last ends.
    pieces = [squash(piece) for piece in re.split(r"\s*(?:\.\.\.|…)\s*", quote) if squash(piece)]
    if len(pieces) < 2:
        return None
    start = flat.find(pieces[0])
    if start < 0:
        return None
    end = start + len(pieces[0])
    for piece in pieces[1:]:
        found = flat.find(piece, end)
        if found < 0:
            return None
        end = found + len(piece)
    return (start, end)


def labels(pool):
    """Each reader's labels for a pool, one dict of id -> item."""
    out = {}
    for reader in "ab":
        items = {}
        for path in sorted(glob.glob(os.path.join(TRUTH, "labels", f"{pool}.*{reader}.json"))):
            if not path.endswith(f".{reader}.json"):
                continue
            for item in load(path)["items"]:
                items[item["id"]] = item
        out[reader] = items
    return out


NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")


def amount(value):
    """A calculation's value as a number, or None when it holds none."""
    found = NUMBER.search(re.sub(r"[,$\s]", "", str(value or "")))
    return float(found.group()) if found else None


def days_in(value):
    """A count of days, however it is written ("42 days (6 weeks)", "6 weeks (42 days)")."""
    text = str(value or "").lower()
    for pattern, times in ((r"(\d+)\s*days?", 1), (r"(\d+)\s*weeks?", 7)):
        found = re.search(pattern, text)
        if found:
            return int(found.group(1)) * times
    return amount(value)


def date_kind(label):
    offset = str(label.get("offset") or "").lower()
    return "weekday" if "weekday" in offset else "count" if offset.startswith("count") else "offset"


def day_of(value):
    """A date's value as (month, day), whatever way it is written; None when it holds none.
    The year is left out: readers assumed different ones where a case gives none."""
    text = str(value or "").lower()
    found = re.search(r"\d{4}-(\d{2})-(\d{2})|--(\d{2})-(\d{2})", text)
    if found:
        month, day = (found.group(1), found.group(2)) if found.group(1) else (found.group(3), found.group(4))
        return int(month), int(day)
    for number, month in enumerate(MONTHS, 1):
        found = re.search(rf"(\d{{1,2}})(?:st|nd|rd|th)? {month}|{month} (\d{{1,2}})", text)
        if found:
            return number, int(found.group(1) or found.group(2))
    return None


def same_item(kind, one, other):
    """Whether two overlapping labels say the same thing of the words: a calculation of the same
    value, a date of the same kind and value. Absences are sentences: overlap is enough. A value a
    label does not hold in a form read here counts as the same."""
    if kind == "calculations":
        a, b = amount(one.get("value")), amount(other.get("value"))
        return a is None or b is None or abs(a - b) <= 0.005 * max(abs(a), abs(b), 1)
    if kind == "dates":
        if date_kind(one) != date_kind(other):
            return False
        if date_kind(one) == "weekday":
            a = [day for day in WEEKDAYS if day in str(one.get("value", "")).lower()]
            b = [day for day in WEEKDAYS if day in str(other.get("value", "")).lower()]
            return not a or not b or a[0] == b[0]
        if date_kind(one) == "count":
            a, b = days_in(one.get("value")), days_in(other.get("value"))
            return a is None or b is None or a == b
        a, b = day_of(one.get("value")), day_of(other.get("value"))
        return a is None or b is None or a == b
    return True


def pair(text, ones, others, kind=None):
    """Match two readers' items: overlapping quotes that say the same thing, largest overlap first
    across the whole text. Returns (pairs, only_a, only_b, unplaced)."""
    placed_a = [(span(text, one.get("quote", "")), one) for one in ones]
    placed_b = [(span(text, one.get("quote", "")), one) for one in others]
    unplaced = [one for where, one in placed_a + placed_b if where is None]
    candidates = []
    for i, (where, one) in enumerate(placed_a):
        for j, (there, other) in enumerate(placed_b):
            if where is None or there is None:
                continue
            shared = min(where[1], there[1]) - max(where[0], there[0])
            if shared > 0 and same_item(kind, one, other):
                candidates.append((-shared, abs(where[0] - there[0]), i, j))
    pairs, used_a, used_b = [], set(), set()
    for _, _, i, j in sorted(candidates):
        if i in used_a or j in used_b:
            continue
        used_a.add(i)
        used_b.add(j)
        pairs.append((i, j))
    pairs.sort()
    only_a = [one for i, (where, one) in enumerate(placed_a) if where is not None and i not in used_a]
    only_b = [one for j, (where, one) in enumerate(placed_b) if where is not None and j not in used_b]
    return [(placed_a[i][1], placed_b[j][1]) for i, j in pairs], only_a, only_b, unplaced


def clashes(text, only_a, only_b):
    """What is left over after pairing that still overlaps: the same words, said to be different
    things (another value, or a weekday by one reader and an offset by the other). Each such pair
    goes to the third reader as one disputed item with both labels, so it is decided once, never
    counted twice. Returns (clashing pairs, only_a, only_b)."""
    placed_a = [(span(text, one.get("quote", "")), one) for one in only_a]
    placed_b = [(span(text, one.get("quote", "")), one) for one in only_b]
    candidates = sorted((-(min(w[1], t[1]) - max(w[0], t[0])), i, j) for i, (w, _) in enumerate(placed_a) for j, (t, _) in enumerate(placed_b)
                        if min(w[1], t[1]) - max(w[0], t[0]) > 0)
    found, used_a, used_b = [], set(), set()
    for _, i, j in candidates:
        if i not in used_a and j not in used_b:
            used_a.add(i)
            used_b.add(j)
            found.append((placed_a[i][1], placed_b[j][1]))
    return found, [one for i, (_, one) in enumerate(placed_a) if i not in used_a], [one for j, (_, one) in enumerate(placed_b) if j not in used_b]


def compare(pool, kinds):
    texts = {item["id"]: item for item in load(os.path.join(TRUTH, f"items-{pool}.json"))["items"]}
    read = labels(pool)
    missing = {reader: sorted(set(texts) - set(read[reader])) for reader in "ab"}
    stats, disagreements = {}, []
    if "working" in kinds:
        both = [(read["a"][i]["working"]["shown"], read["b"][i]["working"]["shown"]) for i in texts if i in read["a"] and i in read["b"]]
        stats["working"] = {"both_yes": sum(a and b for a, b in both), "both_no": sum(not a and not b for a, b in both),
                            "differ": sum(a != b for a, b in both), "items": len(both)}
        for i in texts:
            if i in read["a"] and i in read["b"] and read["a"][i]["working"]["shown"] != read["b"][i]["working"]["shown"]:
                disagreements.append({"id": i, "kind": "working", "a": read["a"][i]["working"], "b": read["b"][i]["working"]})
    for kind in kinds:
        if kind == "working":
            continue
        fields = KINDS[kind]
        count = {"a": 0, "b": 0, "matched": 0, "same": 0, "judged_differently": 0, "labelled_differently": 0, "only_a": 0, "only_b": 0, "unplaced": 0}
        for i, item in texts.items():
            if i not in read["a"] or i not in read["b"]:
                continue
            ones, others = read["a"][i].get(kind) or [], read["b"][i].get(kind) or []
            count["a"] += len(ones)
            count["b"] += len(others)
            pairs, only_a, only_b, unplaced = pair(item["text"], ones, others, kind)
            clashing, only_a, only_b = clashes(item["text"], only_a, only_b)
            count["matched"] += len(pairs)
            count["labelled_differently"] += len(clashing)
            count["only_a"] += len(only_a)
            count["only_b"] += len(only_b)
            count["unplaced"] += len(unplaced)
            for a, b in pairs:
                if all(str(a.get(field)).strip().lower() == str(b.get(field)).strip().lower() for field in fields):
                    count["same"] += 1
                else:
                    count["judged_differently"] += 1
                    disagreements.append({"id": i, "kind": kind, "why": "judged differently", "a": a, "b": b})
            for a, b in clashing:
                disagreements.append({"id": i, "kind": kind, "why": "the same words, labelled as different things", "a": a, "b": b})
            for one in only_a:
                disagreements.append({"id": i, "kind": kind, "why": "only reader a", "a": one, "b": None})
            for one in only_b:
                disagreements.append({"id": i, "kind": kind, "why": "only reader b", "a": None, "b": one})
            for one in unplaced:
                disagreements.append({"id": i, "kind": kind, "why": "quote not in the text", "a": one if one in ones else None, "b": one if one in others else None})
        stats[kind] = count
    return {"pool": pool, "texts": len(texts), "missing_labels": missing, "stats": stats}, disagreements


def landmarks():
    """Whether each reader marked the five missed sums and the skeptic's answers with working."""
    key = load(os.path.join(TRUTH, "key.json"))
    by_run = {}
    for i, entry in key.items():
        for run in entry["runs"]:
            name, _, path = run.partition(":")
            by_run[path.replace("\\", "/")] = i
    read = labels("F")
    out = {"missed_sums": [], "working": {}}
    for stem, total in MISSED.items():
        ids = sorted({i for path, i in by_run.items() if os.path.basename(path) == stem + ".json" and i.startswith("F-")})
        row = {"run": stem, "total": total, "ids": ids}
        for reader in "ab":
            found = [calc for i in ids for calc in (read[reader].get(i) or {}).get("calculations") or [] if total in calc.get("quote", "")]
            row[reader] = [{"quote": calc["quote"], "holds": calc.get("holds")} for calc in found]
        out["missed_sums"].append(row)
    try:
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):  # it prints its whole count when imported
            from verify_A_marks import strict_hits  # the skeptic's own count, run as it was
    except Exception as error:  # noqa: BLE001
        out["working"] = {"error": f"could not run verify_A_marks: {error}"}
        return out
    hits = [(name, path) for name, path, case, _ in strict_hits]
    ids = sorted({by_run.get("evals/" + path) for _, path in hits} - {None})
    outside = [path for _, path in hits if ("evals/" + path) not in by_run]
    out["working"] = {"runs": len(hits), "runs_outside_the_pool": outside, "texts": ids,
                      **{reader: sorted(i for i in ids if (read[reader].get(i) or {}).get("working", {}).get("shown")) for reader in "ab"}}
    return out


def main():
    results, every = [], []
    for pool, kinds in (("F", ("working", "calculations", "dates", "absences")), ("A", ("absences",))):
        stats, disagreements = compare(pool, kinds)
        results.append(stats)
        every += [{"pool": pool, **one} for one in disagreements]
    found = landmarks()
    with open(os.path.join(TRUTH, "agreement.json"), "w", encoding="utf-8") as f:
        json.dump({"pools": results, "landmarks": found}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(TRUTH, "disagreements.json"), "w", encoding="utf-8") as f:
        json.dump(every, f, ensure_ascii=False, indent=1)
    print(json.dumps({"pools": results, "disagreements": len(every)}, indent=1))
    print(json.dumps(found, indent=1)[:3000])


if __name__ == "__main__":
    main()
