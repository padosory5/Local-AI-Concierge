"""A second try at reading a course's rule on AI, made after seeing where the first went wrong (probe.py, probe.json), so what it says of
these same 44 cases is kinder than new ones would be.

  noir    the built-in model again, but code decides which answers it may give: "ask" only where the lines speak of permission, "varies" only
          where they speak of one assignment and another
  claude  the Claude plan, all the found lines in one call, as a term's courses could be read once

    python evals/school/ai-rules/probe_second.py noir|claude      # each writes second-<which>.json here
"""
import copy
import json
import re
import sys
import time
from pathlib import Path

import probe

ASKS = re.compile(r"\b(?:permission|approv\w+|ask (?:me|first|before)|check with|consult|written consent|clear(?:ed)? (?:it )?with|e-?mail me)\b|허락|허가|승인", re.I)
VARIES = re.compile(r"\b(?:each (?:one|assignment|sheet)|assignment by assignment|depends? on|differ\w*|var(?:y|ies)|some (?:assignments|problem sets|tasks)|the (?:assignment|instructions|prompt) (?:will|sheet|page))\b|과제마다|과제별", re.I)


def main(which):
    cases = json.loads((probe.HERE / "cases.json").read_text(encoding="utf-8"))["cases"]
    got = {one["id"]: probe.found(one["text"]) for one in cases}
    read, began, used = {one["id"]: {"study": "unsaid", "draft": "unsaid", "say": False} for one in cases if not got[one["id"]]}, time.time(), None
    if which == "noir":
        from concierge.ollama import Ollama
        ollama = Ollama()
        for one in cases:
            lines = "\n".join(got[one["id"]])
            if not lines:
                continue
            form, note = copy.deepcopy(probe.FORM), probe.NOTE
            for word, there in (("ask", ASKS.search(lines)), ("varies", VARIES.search(lines))):
                if not there:
                    for key in ("study", "draft"):
                        form["properties"][key]["enum"].remove(word)
                    note = re.sub(rf"{word} \([^)]*\); ", "", note)
            read[one["id"]] = ollama.chat_json("noir", [{"role": "system", "content": note}, {"role": "user", "content": "THE LINES\n" + lines}], form, think=False)
    else:
        from concierge import plans
        from concierge.accounts import CLAUDE_CODE
        book = plans.Plans()
        book.use(CLAUDE_CODE, True)  # in this trial's own temporary folder
        key = next(each["key"] for plan in book.listing(True)["plans"] if plan["id"] == CLAUDE_CODE for each in plan["models"] if "Sonnet" in each["name"])
        writer = book.writer(key)
        row = {**copy.deepcopy(probe.FORM), "required": ["id", *probe.FORM["required"]]}
        row["properties"] = {"id": {"type": "string"}, **row["properties"]}
        asked = "\n\n".join(f"COURSE {name}\n" + "\n".join(lines) for name, lines in got.items() if lines)
        filled = writer.chat_json(writer.model, [{"role": "system", "content": probe.NOTE + "\nEach course is read by itself, under its own id."}, {"role": "user", "content": asked}],
                                  {"type": "object", "required": ["courses"], "properties": {"courses": {"type": "array", "items": row}}}, think=False)
        read.update({one["id"]: {key: one[key] for key in ("study", "draft", "say")} for one in filled["courses"]})
        used = list(writer.last_tokens)
    told = {"seconds": round(time.time() - began, 1), "tokens read and written": used, **probe.score(cases, read),
            "bans read as ask first": [one["id"] for one in cases if one["draft"] == "no" and read[one["id"]]["draft"] == "ask"],
            "a limit on asking read as yes": [one["id"] for one in cases if one["study"] in ("no", "ask", "varies") and read[one["id"]]["study"] == "yes"],
            "draft wrong": {one["id"]: [one["draft"], read[one["id"]]["draft"]] for one in cases if one["draft"] != read[one["id"]]["draft"]}}
    print(which, json.dumps(told, indent=1, ensure_ascii=False))
    (probe.HERE / f"second-{which}.json").write_text(json.dumps({"scores": told, "read": read}, indent=1, ensure_ascii=False), encoding="utf-8")


main(sys.argv[1])
