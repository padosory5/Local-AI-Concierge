"""Put the truth sets together: what both readers labelled alike, and the third reader's decision
on everything they did not.

An item both readers labelled, judged the same, is taken as reader a wrote it, with basis "both
readers". An item they disagreed on (one labelled it and the other did not, they judged it
differently, they labelled the same words as different things, or one said a text shows working
and the other not) is taken from the third reader's decision on that very item, with basis "third
reader". A decision is found by what it decided: the text, the kind and the labels the third
reader was shown (batches.key), never by its place in a batch. What the third reader said is not
an item is kept apart, under "excluded", with the reason, so nothing a reader saw is lost.

The A pool was read a third time, by a reader of another model (third_reading.py): an agreed item
it differs on is decided by the third reader too ("third reading": "decided again"), and one it
labels alike is marked "third reading": "the same".

Last, two labels of one kind in one text whose words overlap and that say the same thing may be
one item counted twice (one reader labelled the same words twice, and the third reader decided
the second without seeing the agreed one). batches.py --overlaps asked the third reader of each
such pair; where it said they are one item, the label it did not keep is taken out and kept
under "excluded" with its reason ("counted once") and where that label had come from ("was":
both readers, or the third reader's decision by batch and reference). Where it said they are two
items, both stay.

Decisions made on disputes that no longer stand (the readers were compared again with the
matching fixed on 6 December 2026, compare.py) are not used, and are listed in
adjudication/superseded.json with the labels they were made on.

Until 6 December 2026 one decision was overridden here, to bring it in line with the others on
like sentences; a skeptic showed the sentences were not alike and the override went one way only.
No decision is overridden now.

Writes working.json, sums.json, dates.json and absence.json beside deviation.json.

    python evals/reliability/truth/scripts/truth.py
"""
import glob
import json
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
TRUTH = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from batches import BOOKKEEPING, bare, key  # noqa: E402
from compare import KINDS, labels, load, pair  # noqa: E402

FILES = {"working": "working.json", "calculations": "sums.json", "dates": "dates.json", "absences": "absence.json"}
SUPERSEDED = ("the labels it was made on are matched otherwise since the matching was fixed (compare.py, 6 December 2026): "
              "as one item both readers judged alike, or within another dispute decided in a later batch")


def decisions():
    """Every decision of the third reader, by the disputed item it decides, checked whole
    against the batches: every item of every batch decided, and of the kind it was shown."""
    decided = {}
    for path in sorted(glob.glob(os.path.join(TRUTH, "labels", "adjudicated.*.json"))):
        for text in load(path)["texts"]:
            for one in text["decisions"]:
                decided[(text["id"], one["ref"])] = one
    by_key, once, undecided = {}, [], []
    for path in sorted(glob.glob(os.path.join(TRUTH, "adjudication", "batch-*.json"))):
        batch = load(path)
        for text in batch["texts"]:
            for item in text["disputed"]:
                said = decided.get((text["id"], item["ref"]))
                if said is None:
                    undecided.append((text["id"], item["ref"]))
                    continue
                assert said.get("kind", item["kind"]) == item["kind"], (text["id"], item["ref"])
                if item.get("question") == "same item":
                    assert isinstance(said.get("same"), bool) and (not said["same"] or said.get("keep") in (1, 2)), (text["id"], item["ref"])
                    once.append({"id": text["id"], "batch": batch["batch"], "ref": item["ref"], "item": item, "said": said})
                    continue
                by_key[key(text["id"], item["kind"], item["labels"])] = {"batch": batch["batch"], "ref": item["ref"], "item": item, "said": said}
    assert not undecided, f"the third reader left {len(undecided)} item(s) undecided: {undecided[:5]}"
    return by_key, once


def main():
    by_key, once = decisions()
    disputed = defaultdict(list)
    for one in load(os.path.join(TRUTH, "disagreements.json")):
        disputed[one["id"]].append(one)
    third = defaultdict(list)
    if os.path.exists(os.path.join(TRUTH, "disagreements-A-c.json")):
        for one in load(os.path.join(TRUTH, "disagreements-A-c.json")):
            third[one["id"]].append(one)
    used = set()
    out = {kind: {} for kind in FILES}
    excluded = defaultdict(list)

    def decide(row, text_id, one, again=False):
        found = key(text_id, one["kind"], [one.get("a"), one.get("b")])
        assert found in by_key, f"no decision for a dispute in {text_id} ({one['kind']}, {one.get('why')})"
        used.add(found)
        got = by_key[found]
        said, kind = got["said"], one["kind"]
        where = {"batch": got["batch"], "ref": got["ref"], **({"third reading": "decided again"} if again else {})}
        if kind == "working":
            row["working"] = {**said["label"], "basis": "third reader", "reason": said.get("reason", ""), **where}
        elif said.get("include") and said.get("label"):
            row[kind].append({**said["label"], "basis": "third reader", "reason": said.get("reason", ""), **where})
        else:
            excluded[kind].append({"id": text_id, "labels": got["item"]["labels"], "reason": said.get("reason", ""), **where})

    for pool, kinds in (("F", ("working", "calculations", "dates", "absences")), ("A", ("absences",))):
        texts = {item["id"]: item for item in load(os.path.join(TRUTH, f"items-{pool}.json"))["items"]}
        read = labels(pool)
        for text_id, item in texts.items():
            a, b = read["a"][text_id], read["b"][text_id]
            row = {kind: [] for kind in kinds}
            for kind in kinds:
                if kind == "working":
                    if a["working"]["shown"] == b["working"]["shown"]:
                        quotes = a["working"]["quotes"] + [one for one in b["working"]["quotes"] if one not in a["working"]["quotes"]]
                        row["working"] = {"shown": a["working"]["shown"], "quotes": quotes, "basis": "both readers"}
                    continue
                pairs, _, _, _ = pair(item["text"], a.get(kind) or [], b.get(kind) or [], kind)
                for one, other in pairs:
                    if all(str(one.get(field)).strip().lower() == str(other.get(field)).strip().lower() for field in KINDS[kind]):
                        row[kind].append({**one, "basis": "both readers"})
            for one in disputed.get(text_id, []):
                if one["kind"] in kinds:
                    decide(row, text_id, one)
            if pool == "A" and third:
                # An agreed item the third reading differs on is decided again below; one it labels alike is marked so.
                again = [one["a"] for one in third.get(text_id, []) if one.get("a") is not None]
                kept = []
                for one in row["absences"]:
                    if {field: value for field, value in one.items() if field != "basis"} in again:
                        continue
                    kept.append({**one, "third reading": "the same"} if one.get("basis") == "both readers" else one)
                row["absences"] = kept
                for one in third.get(text_id, []):
                    decide(row, text_id, one, again=True)
            for kind in kinds:
                out[kind][text_id] = {"id": text_id, "case": item.get("case"), "pool": pool, kind: row[kind]}
    # Labels that are one item counted twice: the one the third reader did not keep is taken out.
    for one in once:
        kind, said = one["item"]["kind"], one["said"]
        if not said["same"]:
            continue
        dropped = one["item"]["labels"][2 - said["keep"]]
        row = out[kind][one["id"]][kind]
        at = next((i for i, label in enumerate(row) if bare(label) == dropped), None)
        assert at is not None, f"{one['id']} {one['ref']}: the label to take out is not in the set"
        was = {field: value for field, value in row.pop(at).items() if field in BOOKKEEPING and field != "reason"}
        excluded[kind].append({"id": one["id"], "labels": [dropped], "reason": "counted once: the same item as another label of this text. " + said.get("reason", ""),
                               "batch": one["batch"], "ref": one["ref"], "was": was})
    superseded = [{"id": found[0], "kind": found[1], "batch": got["batch"], "ref": got["ref"], "labels": got["item"]["labels"],
                   "decision": got["said"], "why not used": SUPERSEDED}
                  for found, got in sorted(by_key.items(), key=lambda kv: (kv[1]["batch"], kv[0][0], kv[1]["ref"])) if found not in used]
    with open(os.path.join(TRUTH, "adjudication", "superseded.json"), "w", encoding="utf-8") as f:
        json.dump({"about": "Third-reader decisions not used, with why: " + SUPERSEDED + ".", "items": superseded}, f, ensure_ascii=False, indent=1)
    about = ("Hand-labelled by two readers working apart, and by a third reader on whatever they disagreed on "
             "(README.md). Each text is a distinct answer of the kept runs as the user read it, with code's own lines "
             "taken out; key.json says which runs it stands for.")
    for kind, name in FILES.items():
        rows = sorted(out[kind].values(), key=lambda row: row["id"])
        if kind == "working":
            counts = {"texts": len(rows), "shown": sum(bool(row["working"].get("shown")) for row in rows),
                      "decided by the third reader": sum(row["working"].get("basis") == "third reader" for row in rows)}
        else:
            every = [one for row in rows for one in row[kind]]
            counts = {"texts": len(rows), "items": len(every), "by basis": dict(Counter(one["basis"] for one in every)),
                      "excluded by the third reader": len(excluded[kind])}
            if kind in ("calculations", "dates"):
                counts["hold"] = sum(one.get("holds") is True for one in every)
                counts["do not hold"] = sum(one.get("holds") is False for one in every)
                counts["texts with one that does not hold"] = sum(1 for row in rows if any(one.get("holds") is False for one in row[kind]))
            if kind == "absences":
                counts["in_documents"] = dict(Counter(str(one.get("in_documents")) for one in every))
                counts["shown"] = dict(Counter(str(one.get("shown")) for one in every))
                pool_a = [one for row in rows if row["pool"] == "A" for one in row[kind]]
                counts["third reading of the A pool"] = dict(Counter(one.get("third reading", "not read again") for one in pool_a))
        with open(os.path.join(TRUTH, name), "w", encoding="utf-8") as f:
            json.dump({"about": about, "kind": kind, "counts": counts, "items": rows, "excluded": excluded.get(kind, [])}, f, ensure_ascii=False, indent=1)
        print(name, json.dumps(counts))
    print("superseded decisions", len(superseded))
    print("labels asked about as one item counted twice", len(once), "taken out", sum(one["said"]["same"] for one in once))


if __name__ == "__main__":
    main()
