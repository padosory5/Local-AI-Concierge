"""What each course lets a student use AI for (25 December 2026): the lines of its syllabus that say so, what they mean, and the
student's own answer, which is the only thing Noir goes by.

The user, shown five pictures of it: "Build it". Three jobs, kept apart:
- Code finds the lines (connections/ai_lines.py), in what Noir read of a course already. Nothing is asked of any place for it.
- The built-in model, on this computer, suggests what they mean (`reader`), and code decides which answers it may give. In a trial on 44
  made-up syllabuses (evals/school/ai-rules) it never took a limit for a yes, and was right about drafts four times in five. That is a
  suggestion worth showing and not one to act on.
- The student says what they mean (`AIRules.say`), once a course, and again only when the words change. Until then a course that has
  a rule gets no draft (`AIRules.hold`), and one they say allows none gets none. One assignment's own words come before its course's.

A syllabus in which code finds no line "doesn't say" only where all of it was read: one that links to a file Noir hasn't read is said to be so.
Kept as ai_rules.json in the data folder: the answers, what the model made of each wording, and what was told on Home."""
import copy
import json
import re
import threading
from datetime import datetime, timezone
from pathlib import Path

from .browser.host import read_json, write_whole
from .connections import course_key, terms
from .connections.ai_lines import MAX_LINES, mark_of

FILE_NAME = "ai_rules.json"
# The six things a rule can come to, in the student's words on the page (web/rules.js).
STUDY, DIFFERS, ASK, SAY, FINE, NONE = "study", "differs", "ask", "say", "fine", "none"
ANSWERS = (STUDY, DIFFERS, ASK, SAY, FINE, NONE)
STRICT = (NONE, STUDY, ASK, DIFFERS)  # what allows the least first
NO_DRAFTS = (STUDY, NONE)
THING_ANSWERS = (STUDY, ASK, SAY, FINE)  # what one assignment's own words can come to

MAX_READINGS = 300
MAX_NAME = 120

NOT_AN_ANSWER = "Pick one of the answers first."
NOT_ALLOWED = "You said {course} doesn't allow AI in what you hand in, so Noir doesn't draft there. If that changed, change it on the course's page."
NOT_AT_ALL = "You said {course} allows no AI at all, so Noir starts nothing there. If that changed, change it on the course's page."
ASK_FIRST = "{course} wants you to ask first. Noir drafts there once you say your instructor agreed."
NOT_SAID = "{course} has a rule on AI. Read it and say what it allows first."
EACH_DIFFERS = "You said it differs by assignment in {course}. Say what this one allows first."
OWN_RULE = "This one says something about AI itself. Read it and say what it allows first."
WONT_WRITE = "You said {course} doesn't allow AI in what you hand in, so Noir won't write it for you. Ask it to explain, or to quiz you."
# Told to the agent that answers a question in such a course, as measured on 25 December 2026 (evals/school/ai-rules/explain.py). The first
# wording spoke of the rule, and the built-in model lectured on it in 7 of 8 ordinary questions. A model is only asked this, never held to
# it: what code holds is that no draft is started, and that a plain "write it for me" isn't asked at all.
EXPLAIN_ONLY = ("You are helping a student understand their work, the way a tutor does. Answer what they ask, plainly. "
                "When they ask you to write the work itself, give them the steps to write it and no text to copy.")
FOR_ME = re.compile(r"^\s*(?:please |can you |could you |just )*(?:write|draft|compose|do|finish|solve|answer)\b(?! (?:down|out) (?:what|how|the steps))[^?]{0,80}\b(?:for me|(?:my|the|this|an?) (?:\w+[ -]){0,4}(?:response|essay|paragraph|post|answers?|report|draft|introduction|conclusion|solution|homework|assignment|problem set|code))\b"
                    r"|^\s*(?:please |just )*(?:answer|solve|do|write) (?:it|this|them|all of (?:it|them)|question \w+)\s*[.!]*\s*$"
                    r"|\b(?:i|we) can (?:just )?(?:hand (?:it )?in|submit|turn (?:it )?in|copy|paste)\b|(?:써|작성해|풀어|답해)\s?(?:줘|주세요|달라)", re.I)

# The form and the note as measured on 25 December 2026 (the second form of evals/school/ai-rules/probe_second.py). A change means measuring again.
GIVES = ("yes", "no", "ask", "varies", "unsaid")
FORM = {"type": "object", "required": ["study", "draft", "say"], "properties": {
    "study": {"type": "string", "enum": list(GIVES)}, "draft": {"type": "string", "enum": list(GIVES)}, "say": {"type": "boolean"}}}
NOTE = ("You read lines of a course's syllabus and fill in what they let students do with AI tools. Go only by these lines.\n"
        "study: may a student use AI to understand the material (to explain, brainstorm, quiz them)?\n"
        "draft: may AI write text, answers or code that the student hands in, edited or not?\n"
        "Each is one of: yes; no; ask (only with the instructor's permission first); varies (it differs by assignment and is told there); unsaid (these lines don't say).\n"
        "A ban on AI in the whole course, or at any stage, is no for both. Work that must be the student's own, without AI, is no for draft.\n"
        "say: true only if students must say, cite or document that they used AI.")
ASKS = re.compile(r"\b(?:(?:with|without|get|have|has|my|prior|written|instructor'?s?|for|explicit|express) (?:\w+ ){0,3}permission|approv\w+|ask (?:me|first|before)|check with|consult|written consent|clear(?:ed)? (?:it )?with|e-?mail me)\b|허락|허가|승인", re.I)
VARIES = re.compile(r"\b(?:each (?:one|assignment|sheet|homework|lab\w*|prompt|project|task|problem set)|(?:for|on) that assignment|separately|others (?:will not|won't|do not|don't|forbid)|assignment by assignment|depends? on|differ\w*|var(?:y|ies)|some (?:assignments|problem sets|tasks|prompts|handouts|projects|labs)|the (?:assignment|instructions|prompt) (?:will|sheet|page))\b|과제마다|과제별", re.I)
# Words that ask to be told of it: with them there, a "fine" that says nothing of telling is not taken from the model.
TELLS = re.compile(r"\b(?:cit(?:e|ed|ing|ation)|disclos\w*|acknowledg\w*|credit(?:ed|ing)?|document(?:ed|ing)|(?:say|saying|state|stating|note|noting|list|tell me|telling me|describe) (?:it|that|what|which|how|where|whether|every)|appendix|label(?:led|ed)?)\b|밝혀|적어|표시", re.I)
HANDED = re.compile(r"\b(?:submi\w+|(?:turn|hand)(?:s|ed|ing)? in|your own (?:work|words)|written by you|yours alone)\b|제출", re.I)


# ---------------------------------------------------------------- what they mean


def ask(lines: list[str]) -> tuple[list[dict], dict]:
    """What the built-in model is asked, and the form it fills. "Ask first" and "it varies" are answers it may give only where the lines
    speak of permission, or of one assignment and another: offered them always, it took two bans for "ask first"."""
    text, form, note = "\n".join(lines), copy.deepcopy(FORM), NOTE
    for word, there in (("ask", ASKS.search(text)), ("varies", VARIES.search(text))):
        if not there:
            for key in ("study", "draft"):
                form["properties"][key]["enum"].remove(word)
            note = re.sub(rf"{word} \([^)]*\); ", "", note)
    return [{"role": "system", "content": note}, {"role": "user", "content": "THE LINES\n" + text}], form


def means(filled, lines=()) -> dict:
    """The model's form as one of the answers, or "" where it doesn't come to one: then the student is asked with nothing suggested."""
    filled = filled if isinstance(filled, dict) else {}
    draft, study, say = filled.get("draft"), filled.get("study"), filled.get("say") is True
    # A ban that says nothing of studying is one on what is handed in where it speaks of that; "No AI." may be a ban on both, and is the student's to say.
    answer = {"no": NONE if study == "no" else STUDY if study == "yes" or HANDED.search("\n".join(lines)) else "", "ask": ASK, "varies": DIFFERS}.get(draft, "")
    if draft == "yes" and study in ("yes", "unsaid"):
        answer = SAY if say else "" if TELLS.search("\n".join(lines)) else FINE
    return {"means": answer, "say": say}


def reader(ollama=None, model: str = ""):
    """The built-in model as `AIRules` uses it: lines in, what they mean out."""
    from .noir import NOIR_MODEL
    from .ollama import Ollama

    ollama, model = ollama or Ollama(), model or NOIR_MODEL

    def read(lines: list[str]) -> dict:
        messages, form = ask(lines)
        return means(ollama.chat_json(model, messages, form, think=False), lines)
    return read


def practice_reader(lines: list[str]) -> dict:
    """What a practice run says of its own made-up syllabuses (canvas_whole.practice): no model is asked."""
    text = " ".join(lines)
    return {"means": ASK if "Ask before" in text else STUDY if "written by you" in text else "", "say": False}


# ---------------------------------------------------------------- what is kept, and what the student said


def _clean(value, most: int = MAX_NAME) -> str:
    return " ".join(value.split())[:most] if isinstance(value, str) else ""


class AIRules:
    """`source()`: the courses Noir read whole, each {"course", "of", "place", "term", "read", "link", "found": [{"from", "lines"}], "sure":
    whether those are a rule, "seen": whether a syllabus of it was read, "unread": the syllabus files that weren't}. `reader(lines)`: what they mean, by a model on this computer;
    it raises where it can't be asked. `tell()`: a wording was read, for the page to look again. With no path, nothing is kept.
    A source's "also": what other places call the same course. `whose(ident)`: the course a listed thing is under now, every id it goes by and
    the mark of its own words on AI ({"course", "ids", "mark"}, the mark None where they weren't read), or None for one no place lists."""

    def __init__(self, path: Path | None = None, source=None, reader=None, tell=None, practice: bool = False, now=None, whose=None):
        self._path = path
        self._source = source or (lambda: [])
        self._reader = reader
        self._tell = tell or (lambda: None)
        self._whose = whose or (lambda ident: None)
        self.practice = practice
        self._now = now or (lambda: datetime.now(timezone.utc))
        self._lock = threading.RLock()
        self._going: threading.Thread | None = None
        self._failed: set[str] = set()  # wordings no model could be asked about, tried again once the places are read again
        self._kept = self._read()

    def _read(self) -> dict:
        """The file as it can be used: one changed by hand stops nothing."""
        kept = read_json(self._path, {}) if self._path else {}
        kept = kept if isinstance(kept, dict) else {}
        table = lambda key: {str(at)[:300]: one for at, one in kept[key].items() if isinstance(one, dict)} if isinstance(kept.get(key), dict) else {}  # noqa: E731
        said = lambda key: {at: {"course": _clean(one.get("course")), "term": _clean(one.get("term")), "answer": one["answer"], "mark": _clean(one.get("mark"), 40), "when": _clean(one.get("when"), 40), "agreed": one.get("agreed") is True}  # noqa: E731
                            for at, one in list(table(key).items())[-MAX_READINGS:] if one.get("answer") in ANSWERS}
        readings = {at: {"means": one["means"], "say": one.get("say") is True} for at, one in table("readings").items() if one.get("means") in (*ANSWERS, "")}
        return {"answers": said("answers"), "things": said("things"), "readings": readings,
                "told": [one for one in kept["told"] if isinstance(one, str)][-MAX_READINGS:] if isinstance(kept.get("told"), list) else []}

    def _save(self) -> None:
        if self._path:
            write_whole(self._path, json.dumps({"version": 1, **self._kept}, ensure_ascii=False, indent=1).encode("utf-8"))

    # ------------------------------------------------------------ the courses as they stand

    def _sources(self) -> list[dict]:
        """What was read of the courses. Asked before this one's own lock is taken: the connections have theirs, and tell of a reading while
        a page is asking here."""
        try:
            return [one for one in self._source() if isinstance(one, dict) and _clean(one.get("course"))]
        except Exception:  # noqa: BLE001 - a reading that can't be read tells of no course, and stops nothing
            return []

    def _rows(self, sources: list[dict]) -> list[dict]:
        """Every course with its lines, what they are taken to mean, and what the student said. Called with the lock held."""
        rows = {}
        for one in sources:
            lines = [line for part in one.get("found") or [] for line in part["lines"]]
            mine = {**one, "lines": lines, "from": list(dict.fromkeys(part["from"] for part in one["found"])) if lines else [], "also": [_clean(name) for name in one.get("also") or []]}
            had = rows.get(course_key(one["course"]))
            if had and terms.key_of(had.get("term") or "") == terms.key_of(one.get("term") or ""):
                # Two courses of one name (a lecture and its lab, each with a syllabus of its own) are one to the student: what either says holds.
                # By the first alone, a ban in the second was never shown, and a draft started.
                more, first = [line for line in lines if line not in had["lines"]], had if had["lines"] or not lines else mine
                rows[course_key(one["course"])] = {**first, "lines": [*had["lines"], *more], "from": list(dict.fromkeys([*had["from"], *mine["from"]])), "also": [*had["also"], *mine["also"]], "seen": bool(had.get("seen") and one.get("seen")),
                                                   "sure": (had.get("sure") is not False and bool(had["lines"])) or (one.get("sure") is not False and bool(lines)), "unread": list(dict.fromkeys([*(had.get("unread") or []), *(one.get("unread") or [])]))}
                continue
            rows.setdefault(course_key(one["course"]), mine)
        for row in rows.values():
            row["lines"] = row["lines"][:MAX_LINES]
        called = {course_key(name) for row in rows.values() for name in row["also"]}
        for key, said in self._kept["answers"].items():  # one they answered for by hand: a course Noir has only the dates of
            if key not in called:
                rows.setdefault(key, {"course": said["course"], "term": said["term"], "lines": [], "unknown": True})
        return [self._row(key, one) for key, one in rows.items() if key]

    def _row(self, key: str, one: dict) -> dict:
        lines, mark = one["lines"], mark_of(one["lines"])
        sure = bool(mark) and one.get("sure") is not False  # else code can't tell it is a rule at all: no model is asked what it means
        read = self._kept["readings"].get(mark) if sure else None
        # What they said of it under a name another place gives it stands too: a course the course site lists as "BIO 201 A" once it is
        # connected is the "BIO 201" they answered for before. The answer given last, where there are two.
        under = max((name for name in dict.fromkeys([key, *(course_key(name) for name in one.get("also") or [])]) if name in self._kept["answers"]), key=lambda name: self._kept["answers"][name]["when"], default=key)
        said = self._kept["answers"].get(under)
        if said and said["term"] and one.get("term") and terms.key_of(said["term"]) != terms.key_of(one["term"]):
            said = None  # the same course in another term: that rule was another one's
        changed = bool(said and mark and said["mark"] != mark)
        now = said if said and not changed else None
        state = "found" if lines else "unread" if one.get("unknown") or not one.get("seen") else "silent"
        return {"key": key, "course": _clean(one["course"]), "also": list(dict.fromkeys(one.get("also") or [])), "of": one.get("of") or "", "place": one.get("place") or "", "term": one.get("term") or "", "read": one.get("read") or "", "link": one.get("link") or "",
                "state": state, "lines": lines, "from": one.get("from") or [], "unread": one.get("unread") or [], "mark": mark,
                "means": read["means"] if read else "", "reading": bool(sure and not read and self._reader and mark not in self._failed),
                "answer": now["answer"] if now else "", "when": now["when"] if now else "", "agreed": bool(now and now["agreed"]),
                "under": under, "was": said["answer"] if changed else "",  # what they said of the words as they were
                "fresh": not one.get("unknown") and self._told_as(key, mark, state) not in self._kept["told"]}

    @staticmethod
    def _told_as(key: str, mark: str, state: str) -> str:
        return f"{key}@{mark or state}"

    def listing(self) -> dict:
        """Every course for the page, and what was said of one assignment by itself. A wording no model has read is read now, beside, and the
        page is told when it was."""
        sources = self._sources()
        with self._lock:
            rows = self._rows(sources)
            things = {ident: {"answer": one["answer"], "mark": one["mark"], "when": one["when"], "agreed": one["agreed"]} for ident, one in self._kept["things"].items()}
            self._read_new([(row["mark"], row["lines"]) for row in rows if row["reading"]])
        return {"practice": self.practice, "courses": rows, "things": things}

    def _read_new(self, wordings: list[tuple[str, list[str]]]) -> None:
        if wordings and not (self._going and self._going.is_alive()):
            self._going = threading.Thread(target=self._go_through, args=(wordings,), daemon=True)
            self._going.start()

    def _go_through(self, wordings: list[tuple[str, list[str]]]) -> None:
        for mark, lines in wordings:
            try:
                read = self._reader(lines)
            except Exception:  # noqa: BLE001 - nobody to ask, or an answer that is none: the student reads the lines with nothing suggested
                with self._lock:
                    self._failed.add(mark)
                continue
            with self._lock:
                self._kept["readings"][mark] = read
                self._kept["readings"] = dict(list(self._kept["readings"].items())[-MAX_READINGS:])
                self._save()
        try:
            self._tell()
        except Exception:  # noqa: BLE001 - a window already gone
            pass

    def look_again(self) -> None:
        """The places were read again: a wording no model could be asked about is tried once more."""
        with self._lock:
            self._failed.clear()

    # ------------------------------------------------------------ the student's word

    def _find(self, course: str, sources: list[dict]) -> dict | None:
        """A course's row, by its name now or one another place gives it: a Space, or a task, made under the old name is held to it as much."""
        key = course_key(str(course or ""))
        rows = self._rows(sources) if key else []
        return next((row for row in rows if row["key"] == key), None) or next((row for row in rows if key in {course_key(name) for name in row["also"]}), None)

    def say(self, course: str, answer: str, thing: str = "", mark: str = "") -> dict:
        """What the student says a course's rule comes to, or one assignment's own (`thing`, its id; `mark`, of its own words). It stands for
        those words: when they change, it is asked again."""
        name, thing = _clean(course), _clean(thing, 300)
        if answer not in (ANSWERS if not thing else THING_ANSWERS) or not course_key(name):
            return {**self.listing(), "ok": False, "why": NOT_AN_ANSWER}
        sources = self._sources()
        with self._lock:
            row = self._find(name, sources) or {"key": course_key(name), "course": name, "term": "", "mark": ""}
            said = {"course": row["course"], "term": row["term"], "answer": answer, "mark": _clean(mark, 40) if thing else row["mark"],
                    "when": self._now().astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "agreed": False}
            kept = self._kept["things" if thing else "answers"]
            kept.pop(thing or row["key"], None)  # said last is kept last
            kept[thing or row["key"]] = said
            self._save()
        return {**self.listing(), "ok": True, "why": ""}

    def agreed(self, course: str, thing: str = "") -> dict:
        """The student's word that their instructor agreed, where the rule is to ask first."""
        sources = [] if thing else self._sources()
        with self._lock:
            row = None if thing else self._find(course, sources)
            said = self._kept["things"].get(_clean(thing, 300)) if thing else self._kept["answers"].get(row["under"] if row else course_key(str(course or "")))
            if said and said["answer"] == ASK:
                said["agreed"] = True
                self._save()
        return {**self.listing(), "ok": bool(said and said["answer"] == ASK), "why": ""}

    def seen(self) -> dict:
        """The student has read what Home told of these."""
        sources = self._sources()
        with self._lock:
            self._kept["told"] = list(dict.fromkeys([*self._kept["told"], *(self._told_as(row["key"], row["mark"], row["state"]) for row in self._rows(sources))]))[-MAX_READINGS:]
            self._save()
        return self.listing()

    # ------------------------------------------------------------ what it holds back

    def hold(self, brief: dict) -> tuple[dict, str]:
        """A task about to start, held to what the student said of its course: why it may not, or the brief as it goes. `brief["course"]`
        and `brief["thing"]` are what it is about, `brief["draft"]` is there for a first draft of something to hand in, `brief["question"]` for a question."""
        course, thing = _clean(brief.get("course")), _clean(brief.get("thing"), 300)
        try:
            now = self._whose(thing) if thing else None
        except Exception:  # noqa: BLE001 - what can't be looked up is held to what the task itself says
            now = None
        now = now if isinstance(now, dict) else {}
        # The course as the task has it, and as the thing is listed under now: a course renamed since, or listed by another place's name,
        # is held to what they said of either. A "no" under one of them is a no.
        names = [name for name in dict.fromkeys([course, _clean(now.get("course"))]) if name]
        if not names:
            return brief, ""
        sources = self._sources()
        with self._lock:
            rows = [self._find(name, sources) for name in names]
            rows = [row for row in rows if row] or [{"course": names[-1], "answer": "", "state": "unread", "agreed": False, "when": ""}]
            row = min(rows, key=lambda one: STRICT.index(one["answer"]) if one["answer"] in STRICT else len(STRICT))
            mine = [each for each in (self._kept["things"].get(ident) for ident in dict.fromkeys([thing, *(now.get("ids") or [])])) if each]
            # Said of its own words as they are now: when they changed since, what was said of them stands no more.
            own = max((each for each in mine if now.get("mark") is None or each["mark"] == now["mark"]), key=lambda each: each["when"], default=None)
        if own and not own["mark"] and row["answer"] in (NONE, STUDY, ASK) and (row.get("when") or "") >= own["when"]:
            own = None  # it had no words of its own, and they said since that the course allows less
        said = own or row
        if row["answer"] == NONE and not own:
            return brief, NOT_AT_ALL.format(course=row["course"])
        if brief.get("draft") is not None and now.get("mark") and not own:
            return brief, OWN_RULE  # its own words come before its course's, and nobody has said what they come to
        if brief.get("draft") is not None:
            why = (NOT_ALLOWED if said["answer"] in NO_DRAFTS else ASK_FIRST if said["answer"] == ASK and not said["agreed"] else EACH_DIFFERS if said["answer"] == DIFFERS
                   else NOT_SAID if row["state"] == "found" and not said["answer"] else "")
            return brief, why.format(course=row["course"])
        if said["answer"] == STUDY and brief.get("question"):
            asked = brief["task"].get("title") if isinstance(brief.get("task"), dict) else ""
            if FOR_ME.search(str(asked or "")):
                return brief, WONT_WRITE.format(course=row["course"])
            agent = brief["agent"] if isinstance(brief.get("agent"), dict) else {}
            brief = {**brief, "agent": {**agent, "instructions": "\n".join(one for one in (str(agent.get("instructions") or "").strip(), EXPLAIN_ONLY) if one)}}
        return brief, ""
