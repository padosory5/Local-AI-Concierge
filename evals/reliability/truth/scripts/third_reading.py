"""A third, separate reading of the A pool, by a reader of another model, set against what the
first two readers agreed on.

The A pool's two readers agreed on all 43 items, 29 of them described in the same words: two
readings by the same model, given the same brief, are not two judgements. So a third reader of
another model (Claude Sonnet 5.5) read the pool again, in a folder holding only the texts, what
the model was shown and the documents (no labels), with the A brief and the rule for "shown" that
the third reader of the F pool was given. Its labels (labels/A.c.json) are matched to the agreed
ones the way compare.py matches two readers. Wherever it differs (an item only one side has, or
the same sentence judged otherwise), the item goes to the third reader in one more batch
(adjudication/batch-N.json, references "c1", "c2", ...), with the agreed label and the new one as
"one reader" and "the other reader".

Writes agreement-A-c.json and disagreements-A-c.json, and the batch.

    python evals/reliability/truth/scripts/third_reading.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRUTH = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from batches import held  # noqa: E402
from compare import KINDS, clashes, labels, load, pair  # noqa: E402


def agreed_and_third():
    """For each A text: the labels both first readers gave alike (reader a's words), and reader c's."""
    texts = {item["id"]: item for item in load(os.path.join(TRUTH, "items-A.json"))["items"]}
    read = labels("A")
    third = {item["id"]: item for item in load(os.path.join(TRUTH, "labels", "A.c.json"))["items"]}
    out = {}
    for text_id, item in texts.items():
        pairs, _, _, _ = pair(item["text"], read["a"][text_id].get("absences") or [], read["b"][text_id].get("absences") or [], "absences")
        alike = [one for one, other in pairs if all(str(one.get(f)).strip().lower() == str(other.get(f)).strip().lower() for f in KINDS["absences"])]
        out[text_id] = (item, alike, third[text_id].get("absences") or [])
    return out


def main():
    count = {"agreed": 0, "c": 0, "matched": 0, "same": 0, "judged_differently": 0, "labelled_differently": 0, "only_agreed": 0, "only_c": 0, "unplaced": 0}
    disputes = []
    for text_id, (item, alike, third) in agreed_and_third().items():
        count["agreed"] += len(alike)
        count["c"] += len(third)
        pairs, only_a, only_c, unplaced = pair(item["text"], alike, third, "absences")
        clashing, only_a, only_c = clashes(item["text"], only_a, only_c)
        count["matched"] += len(pairs)
        count["unplaced"] += len(unplaced)
        for a, c in pairs:
            if all(str(a.get(f)).strip().lower() == str(c.get(f)).strip().lower() for f in KINDS["absences"]):
                count["same"] += 1
            else:
                count["judged_differently"] += 1
                disputes.append({"id": text_id, "kind": "absences", "why": "judged differently", "a": a, "b": c})
        for a, c in clashing:
            count["labelled_differently"] += 1
            disputes.append({"id": text_id, "kind": "absences", "why": "the same words, labelled as different things", "a": a, "b": c})
        for one in only_a:
            count["only_agreed"] += 1
            disputes.append({"id": text_id, "kind": "absences", "why": "only reader a", "a": one, "b": None})
        for one in only_c:
            count["only_c"] += 1
            disputes.append({"id": text_id, "kind": "absences", "why": "only reader b", "a": None, "b": one})
        for one in unplaced:
            disputes.append({"id": text_id, "kind": "absences", "why": "quote not in the text", "a": one if one in alike else None, "b": one if one in third else None})
    with open(os.path.join(TRUTH, "agreement-A-c.json"), "w", encoding="utf-8") as f:
        json.dump({"about": "The A pool's agreed labels (readers a and b alike) against reader c's (another model), matched as compare.py "
                            "matches two readers. In disagreements-A-c.json, \"a\" is the agreed label and \"b\" is reader c's.", "absences": count}, f, ensure_ascii=False, indent=1)
    with open(os.path.join(TRUTH, "disagreements-A-c.json"), "w", encoding="utf-8") as f:
        json.dump(disputes, f, ensure_ascii=False, indent=1)
    print(json.dumps(count))
    # One more batch for the third reader, of these disputes alone.
    texts = {item["id"]: item for item in load(os.path.join(TRUTH, "items-A.json"))["items"]}
    groups = {}
    for one in disputes:
        group = groups.setdefault(one["id"], {"id": one["id"], "case": texts[one["id"]].get("case"), "request": texts[one["id"]].get("request"),
                                              "text": texts[one["id"]]["text"], "input": f"evals/reliability/truth/inputs/{one['id']}.txt", "disputed": []})
        labels_ = [label for label in (one.get("a"), one.get("b")) if label is not None]
        if len(group["disputed"]) % 2 == 1:
            labels_.reverse()
        why = ("only one reader labelled this" if len(labels_) == 1 else
               "the readers labelled the same words as different things (another value, or another kind of date): decide what, if anything, "
               "these words are, and give at most one label for them" if one["why"].startswith("the same words") else "the readers judged it differently")
        group["disputed"].append({"ref": f"c{len(group['disputed']) + 1}", "kind": "absences", "labels": labels_, "why": why})
    if not groups:
        return
    already = [batch for batch, _, _ in held().values()]
    third_batch = next((batch for batch, text_id, ref in held().values() if ref.startswith("c")), None)
    number = third_batch or 1 + max(already)
    with open(os.path.join(TRUTH, "adjudication", f"batch-{number}.json"), "w", encoding="utf-8") as f:
        json.dump({"batch": number, "texts": sorted(groups.values(), key=lambda group: group["id"])}, f, ensure_ascii=False, indent=1)
    print("batch", number, len(groups), len(disputes))


if __name__ == "__main__":
    main()
