"""Where the points of a Web Scout's second answer come from: this run's page notes, or its earlier answer.

No model is asked anything: this reads the kept runs. Each point of a second answer is set beside
every line of the run's own page notes and every point of the earlier answer, by the words they
share (words of three letters or more, as a share of the shorter of the two). A point is "a note's
line" when it is nearer a note line than any earlier point and shares 0.6 of its words or more,
"the earlier answer's" when it is nearer an earlier point, and "neither" below 0.6 for both.
It is a count of shared words and nothing more.

    python evals/reliability/sendback/trace/points.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from concierge import orchestration_eval as base  # noqa: E402
from concierge import sendback_eval as sb  # noqa: E402

OUT = Path(__file__).resolve().parents[1]
NEAR = 0.6
WORD = re.compile(r"[a-z0-9$:]{3,}")


def words(text):
    return set(WORD.findall(text.lower()))


def lines(text):
    return [line.strip(" -*•\t") for line in text.split("\n") if len(words(line)) >= 3]


def near(a, b):
    one, two = words(a), words(b)
    return len(one & two) / min(len(one), len(two)) if one and two else 0.0


def best(point, others):
    return max((near(point, other) for other in others), default=0.0)


rows = []
for kept in base._read(OUT / "runs"):
    if kept["config"] != sb.SCOUT or kept["ended"] != "Finished":
        continue
    notes = [line for call in kept["calls"][:-1] if "schema" not in call and "raw" not in call for line in lines(re.sub(r"(?m)^\d+[.)]\s*", "", call.get("reply") or ""))]
    earlier = lines(kept["first"]["answer"])
    points = [line for line in lines(kept["answer"])]
    told = {"run": kept["kept_as"].removesuffix(".json"), "arm": kept["arm"], "case": kept["case"], "points": len(points), "from_notes": 0, "from_earlier": 0, "neither": 0, "word_for_word_a_note_line": 0}
    for point in points:
        by_note, by_earlier = best(point, notes), best(point, earlier)
        told["from_notes" if by_note >= NEAR and by_note > by_earlier else "from_earlier" if by_earlier >= NEAR else "neither"] += 1
        told["word_for_word_a_note_line"] += any(point.rstrip(".").lower() == note.rstrip(".").lower() for note in notes)
    # Of the earlier answer's points, how many are still there in the second answer (by the same measure)?
    told["earlier_points"] = len(earlier)
    told["earlier_points_still_there"] = sum(1 for one in earlier if best(one, points) >= NEAR)
    rows.append(told)

arms = {}
for arm in (sb.OLD, sb.NEW, sb.NONE):
    mine = [row for row in rows if row["arm"] == arm]
    total = sum(row["points"] for row in mine) or 1
    arms[arm] = {"runs": len(mine), "points": sum(row["points"] for row in mine),
                 "nearer_a_note_line": sum(row["from_notes"] for row in mine), "nearer_the_earlier_answer": sum(row["from_earlier"] for row in mine), "neither": sum(row["neither"] for row in mine),
                 "share_nearer_a_note_line": round(100 * sum(row["from_notes"] for row in mine) / total),
                 "word_for_word_a_note_line": sum(row["word_for_word_a_note_line"] for row in mine),
                 "earlier_points_still_there": f"{sum(row['earlier_points_still_there'] for row in mine)} of {sum(row['earlier_points'] for row in mine)}"}
(Path(__file__).parent / "points.json").write_text(json.dumps({"near": NEAR, "by_way": arms, "runs": rows}, indent=1), encoding="utf-8")
for arm, one in arms.items():
    print(arm, one)
