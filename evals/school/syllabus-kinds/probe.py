"""A trial before the build (26 December 2026): can a syllabus tell a pretest from an exam? On made-up syllabuses: which part of the
grade a thing is in and the words of the sentences about it, read by code, against the built-in model filling a small form.
It ran on the first version of concierge/connections/taken.py and no longer runs on today's (check.py does): what came of it is heldout-first.txt.
    python evals/school/syllabus-kinds/probe.py FILE.json [out.json]"""
import json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3])); sys.stdout.reconfigure(encoding="utf-8")
from concierge.connections import ai_lines, grading, taken
from concierge.noir import NOIR_MODEL
from concierge.ollama import Ollama

NOTE = ("You read lines of a course's syllabus and say how one kind of its work is done. Go only by these lines, and only by what they say of that kind.\n"
        "words: the words of the lines that tell it, copied exactly; empty where none do.\n"
        "how: homework (done in the student's own time before a deadline: online, at home, open book, before class, for completion, more than one try); "
        "exam (sat at a set time under exam conditions: in class or in section, closed book, proctored, no make-ups); unsaid (the lines don't tell which).")
FORM = {"type": "object", "required": ["words", "how"], "properties": {"words": {"type": "string"}, "how": {"type": "string", "enum": ["homework", "exam", "unsaid"]}}}
ollama = Ollama()


def by_model(title, word, lines):
    told = ollama.chat_json(NOIR_MODEL, [{"role": "system", "content": NOTE}, {"role": "user", "content": "THE LINES\n" + "\n".join(lines) + f"\n\nTHE KIND OF WORK: “{title}”"}], FORM, think=False) or {}
    flat = lambda text: re.sub(r"\W+", " ", text.lower()).strip()
    how, words = told.get("how"), flat(told.get("words") or "")
    return (how if how in ("homework", "exam") and words and words in flat(" ".join(lines)) else ""), told


rows, began = [], time.time()
for one in json.load(open(sys.argv[1], encoding="utf-8"))["syllabuses"]:
    told, parts = ai_lines.lines_of(one["text"]), grading.weights_in_text(one["text"])
    for thing in one["things"]:
        word = taken.called(thing["title"], thing["kind"])
        lines = taken.about(told, word, taken.which(thing["title"], word))
        part, where = taken.part_says(thing["title"], thing["group"], parts) if word else ("", "")
        words = taken.said_in(lines)[0]
        model, raw = by_model(thing["title"], word, lines) if lines else ("", {})
        rows.append({"id": one["id"], "title": thing["title"], "kind": thing["kind"], "group": thing["group"], "want": thing["want"], "word": word, "part": part, "where": where, "lines": lines, "words": words, "model": model, "raw": raw, "name": taken.by_name(thing["title"]), "why": thing.get("why", "")})
asked = [row for row in rows if row["word"]]
print(f"{len(rows)} things, {len(asked)} in doubt, {time.time() - began:.0f} s")
for how in ("part", "words", "model"):
    said = [row for row in asked if row[how]]
    right = [row for row in said if row[how] == row["want"]]; none = [row for row in said if row["want"] == "unsaid"]
    print(f"{how:6} says {len(said):3}: right {len(right)}, wrong {len(said) - len(right) - len(none)}, said where the syllabus doesn't {len(none)}; silent where it does {sum(1 for row in asked if not row[how] and row['want'] != 'unsaid')}")
if len(sys.argv) > 2: json.dump(rows, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for row in rows:
    wrong = [how for how in ("part", "words", "model") if row["word"] and row[how] and row[how] != row["want"]]
    silent = row["word"] and row["want"] != "unsaid" and not row["model"] and not row["part"]
    if wrong or silent or (not row["word"] and row["want"] == "homework" and taken.SAT.search(row["title"])):
        print(f"- {row['id']} {row['title']} [{row['kind']}/{row['group']}] want {row['want']}; part {row['part'] or '-'} ({row['where']}), words {row['words'] or '-'}, model {row['model'] or '-'} {row['raw']}; lines {[line[:110] for line in row['lines']]}")
