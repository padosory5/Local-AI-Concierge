"""How well a syllabus tells homework from exams (26 December 2026), as Noir takes it now against how it took it before: by the name
and the course site's word "quiz" alone. No model is asked.
    python evals/school/syllabus-kinds/check.py FILE.json [out.json]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3])); sys.stdout.reconfigure(encoding="utf-8")
from concierge.connections import ai_lines, grading, sorts, taken

rows = []
for one in json.load(open(sys.argv[1], encoding="utf-8"))["syllabuses"]:
    told, parts = ai_lines.lines_of(one["text"]), grading.weights_in_text(one["text"])
    for thing in one["things"]:
        name = thing["title"]
        exam = bool(sorts.EXAM_WORDS.search(name)) and not sorts.NOT_AN_EXAM.search(name)
        before = "exam" if thing["kind"] == "quiz" or exam else "homework"  # sorts.sort_of as it was until 26 December
        read = taken.read(name, thing["kind"], thing["group"], told, parts)
        now = read["as"] if read else "exam" if exam else "homework"
        rows.append({"id": one["id"], "title": name, "kind": thing["kind"], "want": thing["want"], "before": before, "now": now, "by": read["by"] if read else "settled by its name", "words": read["words"] if read else ""})
known = [row for row in rows if row["want"] != "unsaid"]
doubt = [row for row in known if row["by"] != "settled by its name"]
right = lambda some, when: sum(row[when] == row["want"] for row in some)
print(f"{len(rows)} things, {len(known)} the syllabus settles: before {right(known, 'before')} right, now {right(known, 'now')}. In doubt by their names {len(doubt)}: before {right(doubt, 'before')}, now {right(doubt, 'now')}.")
print("told by:", {by: f"{right([r for r in doubt if r['by'] == by], 'now')} of {sum(r['by'] == by for r in doubt)}" for by in ("says", "part", "name")})
for row in known:
    if row["now"] != row["want"]: print("WRONG", row)
print("unsaid, taken as:", [(row["title"], row["now"], row["by"], row["words"][:70]) for row in rows if row["want"] == "unsaid"])
if len(sys.argv) > 2: json.dump(rows, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
