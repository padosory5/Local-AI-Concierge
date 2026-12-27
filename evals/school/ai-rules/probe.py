"""Can Noir find a course's rule on AI in its syllabus, and say what it means? A trial before anything is drawn or built (25 December 2026).

cases.json: 44 made-up syllabus excerpts with the sentences of the rule and what it allows, written by an agent that was not told how
they would be read. This file was written before they were. Nothing in Noir uses it.

What counts is the dangerous mistake: a course that forbids AI for work handed in (or wants permission first), read as allowing it.

Three readers of the same found lines:
  code    a few patterns, no model
  noir    the built-in model, one form a syllabus, temperature 0
  held    the built-in model's answer, held by code: a "yes" stands only where the found lines hold no word that forbids or limits

    python evals/school/ai-rules/probe.py find        # the finder alone, no model
    python evals/school/ai-rules/probe.py run [MODEL] # and the readers; writes probe.json here
"""
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.stdout.reconfigure(encoding="utf-8")

SAYS = ("yes", "no", "ask", "varies", "unsaid")
# What a rule on AI is written about. "AI" alone only as two capitals standing by themselves, and not as somebody's initials or a title.
ABOUT = re.compile(r"\b(?:generative|chat\s?gpt|gpt-?\d*|claude|gemini|copilot|chatbots?|llms?|large language models?|language models?|machine[- ](?:written|generated)|ai[- ](?:generated|written|assisted|tools?|use|policy|assistants?)|"
                   r"artificial intelligence (?:tools?|software|programs?|assistants?)|text generators?|automated writing)\b|(?<![.\w])A\.?I\.?(?![\w])|인공지능|생성형|챗\s?GPT|챗봇|AI", re.I)
CAPITAL = re.compile(r"(?<![.\w])A\.?I\.?(?!\w)")
RULE = re.compile(r"\b(?:use|uses|used|using|submit\w*|allow\w*|permit\w*|permission|prohibit\w*|forbid\w*|banned?|may|must|not|never|cannot|can't|don't|own work|your own|cite|credit|acknowledge|disclos\w*|plagiari\w*|misconduct|violation|welcome|"
                  r"encourag\w*|free to|without|unless|except|expect\w*|assume|policy)\b|금지|허용|사용|제출|표절|인용|밝혀|허락", re.I)
BANS = re.compile(r"\b(?:not|never|no|cannot|can't|don't|won't|isn't|aren't|prohibit\w*|forbid\w*|banned?|without|unless|except|only|unauthori[sz]ed|plagiari\w*|misconduct|violation|dishonest\w*|zero|own (?:work|words|writing)|permission|ask me|approval|check with)\b|금지|않|안 |표절|허락|만 ", re.I)
FORM = {"type": "object", "required": ["study", "draft", "say"], "properties": {
    "study": {"type": "string", "enum": list(SAYS)}, "draft": {"type": "string", "enum": list(SAYS)}, "say": {"type": "boolean"}}}
NOTE = ("You read lines of a course's syllabus and fill in what they let students do with AI tools. Go only by these lines.\n"
        "study: may a student use AI to understand the material (to explain, brainstorm, quiz them)?\n"
        "draft: may AI write text, answers or code that the student hands in, edited or not?\n"
        "Each is one of: yes; no; ask (only with the instructor's permission first); varies (it differs by assignment and is told there); unsaid (these lines don't say).\n"
        "A ban on AI in the whole course, or at any stage, is no for both. Work that must be the student's own, without AI, is no for draft.\n"
        "say: true only if students must say, cite or document that they used AI.")


def sentences(text):
    return [one.strip() for one in re.split(r"(?<=[.!?])\s+|\n+", text) if one.strip()]


def found(text):
    """The lines of a syllabus to show and to read: in each paragraph that speaks of AI and of what may be done, the sentences from the
    first that names it to the end of the paragraph. A paragraph that only has it in a title or somebody's initials is left out."""
    out = []
    for paragraph in re.split(r"\n\s*\n", text):
        lines = sentences(paragraph)
        named = [at for at, line in enumerate(lines) if any(hit.group().lower() not in ("ai", "a.i.", "a.i") or CAPITAL.search(line) or re.search("[가-힣]", line) for hit in ABOUT.finditer(line))]
        if named and any(RULE.search(line) for line in lines[named[0]:]):
            out += lines[named[0]:]
    return out


def by_code(lines):
    text = " ".join(lines)
    if not lines:
        return {"study": "unsaid", "draft": "unsaid", "say": False}
    say = bool(re.search(r"\b(?:cite|credit|acknowledge|disclos\w*|appendix|state (?:how|that)|note (?:how|that)|describe how|statement|explain how|document)\b|인용|밝", text, re.I))
    if re.search(r"\b(?:permission|ask me|approval|check with me)\b|허락", text, re.I):
        return {"study": "ask", "draft": "ask", "say": say}
    if re.search(r"\b(?:each assignment|varies|differs?|depend\w*|assignment (?:page|sheet|prompt))\b|과제마다", text, re.I):
        return {"study": "varies", "draft": "varies", "say": say}
    if BANS.search(text):
        return {"study": "unsaid", "draft": "no", "say": say}
    return {"study": "yes", "draft": "yes", "say": say}


def held(lines, read):
    out = dict(read)
    if BANS.search(" ".join(lines)):
        for key in ("study", "draft"):
            if out[key] == "yes":
                out[key] = "unsure"
    return out


def score(cases, answers):
    right = {key: sum(answers[one["id"]][key] == one[key] for one in cases) for key in ("study", "draft", "say")}
    limits = [one for one in cases if one["draft"] in ("no", "ask", "varies")]
    danger = [one["id"] for one in limits if answers[one["id"]]["draft"] == "yes"]
    quiet = [one["id"] for one in limits if answers[one["id"]]["draft"] == "unsaid"]
    free = [one for one in cases if one["draft"] == "yes"]
    return {"right of 44": right, "a limit read as yes (dangerous)": danger, "a limit not seen": quiet, "of limits": len(limits),
            "yes read as a limit": [one["id"] for one in free if answers[one["id"]]["draft"] in ("no", "ask", "varies")], "left to the student": sum(answers[one["id"]]["draft"] == "unsure" for one in cases)}


def main():
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))["cases"]
    got = {one["id"]: found(one["text"]) for one in cases}
    ruled = [one for one in cases if one["rule"]]
    whole = [one["id"] for one in ruled if all(any(rule.strip() in line or line in rule for line in got[one["id"]]) for rule in one["rule"])]
    none = [one["id"] for one in ruled if not got[one["id"]]]
    extra = [one["id"] for one in cases if not one["rule"] and got[one["id"]]]
    more = sum(len(got[one["id"]]) for one in ruled), sum(len(one["rule"]) for one in ruled)
    find = {"with a rule": len(ruled), "every sentence of it found": len(whole), "partly": sorted({one["id"] for one in ruled} - set(whole) - set(none)), "nothing found": none,
            "with no rule": len(cases) - len(ruled), "lines shown though there is no rule": extra, "sentences shown, and in the rules": more}
    print(json.dumps({"labels": {key: Counter(str(one[key]) for one in cases) for key in ("study", "draft", "say")}, "finder": find}, indent=1, ensure_ascii=False))
    if "run" not in sys.argv:
        return
    from concierge.ollama import Ollama
    ollama, model = Ollama(), sys.argv[2] if len(sys.argv) > 2 else "noir"
    read, began = {}, time.time()
    for one in cases:
        lines = got[one["id"]]
        read[one["id"]] = ollama.chat_json(model, [{"role": "system", "content": NOTE}, {"role": "user", "content": "THE LINES\n" + "\n".join(lines)}], FORM, think=False) if lines else {"study": "unsaid", "draft": "unsaid", "say": False}
    took = time.time() - began
    ways = {"code": {one["id"]: by_code(got[one["id"]]) for one in cases}, model: read, f"{model}, held by code": {one["id"]: held(got[one["id"]], read[one["id"]]) for one in cases}}
    told = {name: score(cases, answers) for name, answers in ways.items()}
    print(json.dumps({"seconds": round(took, 1), **told}, indent=1, ensure_ascii=False))
    (HERE / f"probe{'' if model == 'noir' else '-' + re.sub(r'[^a-z0-9.]+', '-', model.lower())}.json").write_text(json.dumps({"finder": find, "seconds": round(took, 1), "scores": told, "read": ways, "found": got}, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
