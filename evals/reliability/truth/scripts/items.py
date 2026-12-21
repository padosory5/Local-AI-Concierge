"""R0's truth sets: what the readers are given. Every distinct answer of the kept runs whose case
holds sums, dates or absences, as the user read it with code's own lines taken out
(orchestration_eval.body_of), under an id that says nothing of the agent, layout or set that
wrote it. What each model was shown is written to inputs/<id>.txt, for the readers who need to
know whether something said to be missing had been shown. Which runs an id stands for is kept
apart, in key.json. Read-only on the records.

    python evals/reliability/truth/scripts/items.py
"""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from concierge import orchestration_eval as base, replay  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
POOLS = {
    # sums, dates and the model's working: the cases whose answers have to be worked out, and the checklist,
    # where most of the working the user saw was (8 of the 34 the investigation counted)
    "F": ("trip", "repair", "bills", "chairs", "checklist"),
    # absences: the cases where a source was cut, unread or refused
    "A": ("handbook", "suppliers", "wards", "wardsweb"),
}
SKIPPED = ("writer-candidate",)  # its layout is not in the engine, so no check can be replayed on it


def case_of(path: Path, record: dict) -> str:
    return record.get("case") or path.stem.split(".")[0].split("-")[0]


def shown(record: dict) -> str:
    """Every message the model was sent in the run, call by call, as it was sent."""
    out = []
    for number, call in enumerate(record.get("calls") or [], 1):
        for message in call.get("messages") or []:
            out.append(f"===== call {number} ({call.get('kind')}), {message.get('role')} =====\n{message.get('content', '')}")
    return "\n\n".join(out) + "\n"


def main() -> None:
    texts: dict[tuple[str, str], list] = defaultdict(list)
    for name in replay.SETS:
        if name in SKIPPED:
            continue
        for path, record in replay.records(name):
            if record.get("ended") != "Finished":
                continue
            case = case_of(path, record)
            pool = next((key for key, cases in POOLS.items() if case in cases), None)
            if pool:
                texts[(pool, case, base.body_of(record["final"]))].append((name, path, record))
    items, key = {pool: [] for pool in POOLS}, {}
    (HERE / "inputs").mkdir(exist_ok=True)
    # The order the readers see: by a hash of the text, so neither the set nor the agent groups them.
    for pool, case, text in sorted(texts, key=lambda one: hashlib.sha1(one[2].encode("utf-8")).hexdigest()):
        runs = texts[(pool, case, text)]
        number = len(items[pool]) + 1
        ident = f"{pool}-{number:03d}"
        first = runs[0][2]
        items[pool].append({"id": ident, "case": case, "request": first.get("request") or (first.get("plan") or {}).get("ask", ""), "text": text,
                            "input": f"inputs/{ident}.txt"})
        (HERE / "inputs" / f"{ident}.txt").write_text(shown(first), encoding="utf-8")
        key[ident] = {"case": case, "runs": [f"{name}:{path.relative_to(ROOT).as_posix()}" for name, path, _ in runs]}
    files = {}
    for (pool, case, _), runs in texts.items():
        files.setdefault(case, runs[0][2].get("files") or {})
    for pool, rows in items.items():
        (HERE / f"items-{pool}.json").write_text(json.dumps({"items": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "documents.json").write_text(json.dumps(files, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "key.json").write_text(json.dumps(key, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for pool, rows in items.items():
        print(pool, len(rows), "texts,", sum(len(row["text"].split()) for row in rows), "words")


if __name__ == "__main__":
    main()
