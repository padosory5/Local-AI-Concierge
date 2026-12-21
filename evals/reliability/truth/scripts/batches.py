"""Group what the two readers disagreed on into batches for a third reader, text by text.

Each disputed item gets a reference (d1, d2, ...) within its text. The two readers' labels are
shown as "one reader" and "the other reader", in an order fixed by the item's place in the text,
so the third reader can't tell which reader is which. Read-only on the labels.

    python evals/reliability/truth/scripts/batches.py          the first six batches (as made)
    python evals/reliability/truth/scripts/batches.py --more   one more batch: the disputes no batch holds
    python evals/reliability/truth/scripts/batches.py --overlaps   one more batch: labels that may be one item counted twice

The first six were made once and are not made again: a third reader decided them. When the
readers were compared again with the matching fixed (6 December 2026, compare.py), a few
disputes were new; `--more` puts only those in one more batch, with references of their own
("e1", "e2", ...), so no decision already made is moved or shown twice.

`--overlaps` reads the sets truth.py put together and asks one question more of the third
reader: two labels of one kind in one text whose words overlap and that say the same thing of
them (compare.same_item) may be one item counted twice. That happens when one reader labelled the
same words twice: one of its labels matched the other reader's, and the third reader, shown the
other alone, decided it without seeing the agreed one. Each such pair becomes an item with
"question": "same item" and references "s1", "s2", ...; a line the text itself repeats, labelled
once for each time it stands there, is not asked about. The two labels are shown in turn one
way and the other, so their order does not say which both readers gave.
"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TRUTH = os.path.dirname(HERE)
BATCHES = 6


def load(name):
    with open(os.path.join(TRUTH, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    disputed = load("disagreements.json")
    texts = {}
    for pool in ("F", "A"):
        texts.update({item["id"]: item for item in load(f"items-{pool}.json")["items"]})
    by_text = defaultdict(list)
    for one in disputed:
        by_text[one["id"]].append(one)
    groups = []
    for text_id in sorted(by_text):
        items = []
        for number, one in enumerate(by_text[text_id], 1):
            labels = [label for label in (one.get("a"), one.get("b")) if label is not None]
            if number % 2 == 0:
                labels.reverse()
            items.append({"ref": f"d{number}", "kind": one["kind"], "labels": labels,
                          "why": "only one reader labelled this" if len(labels) == 1 else "the readers judged it differently"})
        item = texts[text_id]
        groups.append({"id": text_id, "case": item.get("case"), "request": item.get("request"), "text": item["text"],
                       "input": f"evals/reliability/truth/inputs/{text_id}.txt", "disputed": items})
    # Batches of about equal size by disputed items, keeping each text whole.
    groups.sort(key=lambda group: -len(group["disputed"]))
    batches = [[] for _ in range(BATCHES)]
    for group in groups:
        min(batches, key=lambda batch: sum(len(g["disputed"]) for g in batch)).append(group)
    out = os.path.join(TRUTH, "adjudication")
    os.makedirs(out, exist_ok=True)
    for number, batch in enumerate(batches, 1):
        batch.sort(key=lambda group: group["id"])
        with open(os.path.join(out, f"batch-{number}.json"), "w", encoding="utf-8") as f:
            json.dump({"batch": number, "texts": batch}, f, ensure_ascii=False, indent=1)
        print(number, len(batch), sum(len(g["disputed"]) for g in batch))


def key(text_id, kind, labels):
    """A disputed item by its text, its kind and the labels it was shown with, in any order."""
    return (text_id, kind, frozenset(json.dumps(label, ensure_ascii=False, sort_keys=True) for label in labels if label is not None))


def held():
    """Every disputed item some batch already holds, by its key, with the batch and reference."""
    out = {}
    folder = os.path.join(TRUTH, "adjudication")
    for name in sorted(os.listdir(folder)):
        if name.startswith("batch-") and name.endswith(".json"):
            batch = load(os.path.join("adjudication", name))
            for text in batch["texts"]:
                for item in text["disputed"]:
                    out[key(text["id"], item["kind"], item["labels"])] = (batch["batch"], text["id"], item["ref"])
    return out


BOOKKEEPING = ("basis", "reason", "batch", "ref", "third reading")
SAME_ITEM = ("these two labels of one kind point at overlapping words of the text and say the same thing of them: "
             "decide whether they are one item of the text counted twice, or two different items")


def bare(label):
    """A label as a reader gave it, without what truth.py added about where it came from."""
    return {field: value for field, value in label.items() if field not in BOOKKEEPING}


SETS = {"calculations": "sums.json", "dates": "dates.json", "absences": "absence.json"}


def maybe_twice(texts, sets):
    """Every pair of labels of one kind in one text whose words overlap and that say the same thing
    of them, as (text id, kind, one, other). `texts` maps a text's id to its words, `sets` a kind to
    its rows. A line the text says more than once, labelled once for each time, is not a pair."""
    sys.path.insert(0, HERE)
    from compare import span, squash, same_item

    for kind, rows in sets.items():
        for row in rows:
            text = texts[row["id"]]
            labels = row[kind]
            for i, one in enumerate(labels):
                for other in labels[i + 1:]:
                    here, there = span(text, one["quote"]), span(text, other["quote"])
                    if not here or not there or min(here[1], there[1]) <= max(here[0], there[0]) or not same_item(kind, one, other):
                        continue
                    if squash(one["quote"]) == squash(other["quote"]) and squash(text).count(squash(one["quote"])) > 1:
                        continue  # the text says it more than once, and each time is labelled
                    yield row["id"], kind, one, other


def overlaps(prefix="s"):
    """One more batch: every pair of labels of one kind in one text that may be one item counted twice."""
    texts = {}
    for pool in ("F", "A"):
        texts.update({item["id"]: item for item in load(f"items-{pool}.json")["items"]})
    already = held()
    by_text, found = defaultdict(list), 0
    sets = {kind: load(name)["items"] for kind, name in SETS.items()}
    for text_id, kind, one, other in maybe_twice({i: item["text"] for i, item in texts.items()}, sets):
        shown = [bare(one), bare(other)][::-1 if found % 2 else 1]
        if key(text_id, kind, shown) not in already:
            by_text[text_id].append((kind, shown))
            found += 1
    if not by_text:
        print("no labels that may be counted twice")
        return
    number = 1 + max(batch for batch, _, _ in already.values())
    groups = []
    for text_id in sorted(by_text):
        item = texts[text_id]
        groups.append({"id": text_id, "case": item.get("case"), "request": item.get("request"), "text": item["text"],
                       "input": f"evals/reliability/truth/inputs/{text_id}.txt",
                       "disputed": [{"ref": f"{prefix}{count}", "kind": kind, "question": "same item", "labels": shown, "why": SAME_ITEM}
                                    for count, (kind, shown) in enumerate(by_text[text_id], 1)]})
    with open(os.path.join(TRUTH, "adjudication", f"batch-{number}.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": number, "texts": groups}, f, ensure_ascii=False, indent=1)
    print(number, len(groups), sum(len(g["disputed"]) for g in groups))


SAME_WORDS = ("the readers labelled the same words as different things (another value, or another kind of date): "
              "decide what, if anything, these words are, and give at most one label for them")


def more(prefix="e"):
    """One more batch, of the disputes in disagreements.json that no batch holds."""
    disputed, already = load("disagreements.json"), held()
    texts = {}
    for pool in ("F", "A"):
        texts.update({item["id"]: item for item in load(f"items-{pool}.json")["items"]})
    by_text = defaultdict(list)
    for one in disputed:
        if key(one["id"], one["kind"], [one.get("a"), one.get("b")]) not in already:
            by_text[one["id"]].append(one)
    number = 1 + max(batch for batch, _, _ in already.values())
    groups = []
    for text_id in sorted(by_text):
        items = []
        for count, one in enumerate(by_text[text_id], 1):
            labels = [label for label in (one.get("a"), one.get("b")) if label is not None]
            if count % 2 == 0:
                labels.reverse()
            why = (SAME_WORDS if one.get("why") == "the same words, labelled as different things"
                   else "only one reader labelled this" if len(labels) == 1 else "the readers judged it differently")
            items.append({"ref": f"{prefix}{count}", "kind": one["kind"], "labels": labels, "why": why})
        item = texts[text_id]
        groups.append({"id": text_id, "case": item.get("case"), "request": item.get("request"), "text": item["text"],
                       "input": f"evals/reliability/truth/inputs/{text_id}.txt", "disputed": items})
    with open(os.path.join(TRUTH, "adjudication", f"batch-{number}.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": number, "texts": groups}, f, ensure_ascii=False, indent=1)
    print(number, len(groups), sum(len(g["disputed"]) for g in groups))


if __name__ == "__main__":
    overlaps() if "--overlaps" in sys.argv else more() if "--more" in sys.argv else main()
