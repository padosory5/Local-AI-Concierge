"""How the user writes, for drafts that sound like them (25 December 2026).

Noir learns from three things and nothing else: work of theirs that they tick, what they change in its drafts,
and what they tell it to change. Code reads the changes, and no model does. A habit is learned the second time
it comes up, since one change says too much: tried on made-up edits, code took harmless words for a habit after
one and nothing false after two (evals/school/how-you-write/). A corrected figure, a fixed typo and pasted text
teach nothing, and opposite changes cancel.

What goes out with a draft is only what is kept here and shown on the page: up to three of the ticked pieces
with a post or an essay, and the list of habits with every draft (`voice`; the app's side puts it in a run's
brief itself, so a page can't add to it). The pieces wait until the user has chosen, blind, between a draft made
with them and one made without. No habit is measured and listed ("12 words a sentence"): in the trial such a
list added nothing and once pushed too far.

Kept in `writing.json` in the data folder. Nothing here is tuned against any checker, and nothing claims to be.
"""

from __future__ import annotations

import json
import random
import re
import threading
from datetime import datetime, timezone
from difflib import SequenceMatcher
from hashlib import sha256
from pathlib import Path

from .browser.host import read_json, write_whole
from .ollama import OllamaError
from .plans import Stopped

FILE_NAME = "writing.json"
TIMES = 2                # how often a change has to come up before it is a habit
MOST_SENT = 3            # pieces that go with one draft, at most
SENT_WORDS = 400         # of one piece, at most
LEAST_WORDS = 40         # a shorter piece says too little of how someone writes
MOST_PIECES = 12
MOST_CHANGES = 2000
MOST_HABITS = 10         # habits that go with one draft, at most
MAX_TEXT = 20_000
MAX_NAME = 120
SAME_RUN = 8             # words in a row that a draft may not share with a piece

TYPED, FILE, PASTED = "typed", "file", "pasted"
WITH, WITHOUT, CANT_TELL = "with", "without", "cant"

NOT_KNOWN = "That piece isn't there any more."
TOO_SHORT = "{name} has {words} words. Noir needs at least {least} to see how you write."
NO_WORDS = "Noir can't read any words in {name}."
ENOUGH = f"Noir keeps at most {MOST_PIECES} pieces. Take one off first."
NO_PIECES = "Pick something you wrote first."
NO_PAIR = "Those two drafts are gone. Compare two again."
EMPTY_DRAFT = "One of the two drafts came back empty. Try again."
BROKEN_DRAFT = "One of the two drafts came back broken. Try again."

# ---------------------------------------------------------------- what code can read of a text

WORD = re.compile(r"[^\W\d_]+(?:['\u2019][^\W\d_]+)?")
SHORT = re.compile(r"\b(?:\w+n['\u2019]t|(?:i|you|he|she|it|we|they|that|there|what|who)['\u2019](?:s|m|re|ve|ll|d))\b", re.I)
LONG = re.compile(r"\b(?:do|does|did|is|are|was|were|have|has|had|can|could|would|should|will) not\b|\bcannot\b|\b(?:it|that|there) is\b|\bI (?:am|have|will|would)\b", re.I)
DASH = re.compile(r"\u2014|\u2013| - ")
LIST = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s", re.M)
NUMBER = re.compile(r"(?<![^\W\d_])(?:\d[\d,.]*\d|\d)")  # the 3 of m3 is no figure
UNIT = re.compile(r"\d[ \t]*(?:m\d?|km|cm|mm|kg|g|l|L|s|h|min|V|A|W|N|Pa|Hz|C|K|J|mol|%|percent|dollars)(?:[/^\u00b2\u00b3\d]\w*)*\b|\d[ \t]*[%\u03a9\u00b0$]")
WORKED = re.compile(r"[=\u2248]|\$[^$]+\$|\\[(\[]")  # worked sums: how long a sentence is there says nothing of how someone writes
LEAN = {"the", "a", "an", "and", "or", "but", "of", "to", "in", "on", "at", "it", "is", "was", "are", "were", "be", "that", "this", "for", "with", "as", "by", "so", "not",
        "too", "also", "there", "they", "them", "than", "then", "its", "has", "had", "have", "which", "who", "what", "when", "from", "into", "their", "well", "more",
        # Words that only join a sentence go when it is split, and say nothing of the word.
        "although", "though", "because", "whereas", "whether", "unless", "before", "during", "through", "between", "against", "without", "within", "should", "another", "itself", "themselves"}
STANDS = 0.3          # of a draft's words still there, in their order, for a word that is gone to have been taken out
LEAST_LETTERS = 6        # a shorter word that went says nothing
OPPOSITE = {"shorter": "longer", "longer": "shorter", "short forms": "written out", "written out": "short forms",
            "told:shorter": "told:longer", "told:longer": "told:shorter", "told:formal": "told:casual", "told:casual": "told:formal"}

# What each habit is called on the page and to the Writer, what the user did, and what is said under the change that made it one.
HABITS = {
    "shorter": ("Write shorter sentences", "You cut or split them", "you made the sentences shorter again, so drafts will keep them short"),
    "longer": ("Join short sentences into longer ones", "You joined them", "you joined the sentences again, so drafts will do the same"),
    "short forms": ("Write short forms: don't, it's, I'd", "You changed to them", "you changed to short forms again, so drafts will use them"),
    "written out": ("Write words out: do not, it is, I would", "You wrote them out", "you wrote the short forms out again, so drafts will too"),
    "answer first": ("Put the answer first, then the working", "You moved it", "you moved the answer to the front again, so drafts will start with it"),
    "units": ("Write the unit after every number", "You added them", "you added the units again, so drafts will have them"),
    "no lists": ("Write in sentences, not lists", "You took the list out", "you took the list out again, so drafts will be in sentences"),
    "no dashes": ("Leave out dashes", "You took them out", "you took the dashes out again, so they stay out of your drafts"),
}
# What someone asks a draft to change that is about how it is written. Anything else they ask is about that one draft.
ASKED = {
    "shorter": r"\b(?:shorter|shorten|too long|(?:more )?concise|briefer|less wordy|too wordy)\b|짧게|줄여|너무 길",
    "longer": r"\b(?:longer|too short|more detail(?:ed)?)\b|길게|더 자세",
    "simpler": r"\b(?:simpler|simplify|simple(?:r)? words|plain(?:er)? (?:words|english)|easier words|less fancy|too fancy|big words)\b|쉬운 말|쉽게",
    "casual": r"\b(?:less formal|too formal|more casual|informal|more relaxed)\b|덜 딱딱|편하게",
    "formal": r"\b(?:more formal|less casual|too casual)\b|격식",
    "like me": r"\b(?:sounds? (?:more )?like (?:me|a student)|more like me|too (?:robotic|ai)|like ai|less like (?:a )?(?:robot|ai))\b|ai 같",
    "no lists": r"\b(?:no|not|without|don'?t use|stop using)\b[^.]{0,12}\b(?:bullets?|bullet points?|lists?)\b",
    "first person": r"\bfirst person\b|1인칭",
}
ASKED_WORDS = 12         # a longer request is about one draft, not about how someone writes
ONE_PLACE = re.compile(r"\d|\b(?:question|part|paragraph|sentence|intro|introduction|conclusion|ending|first|second|third|last|title|this (?:one|line|bit))\b", re.I)
TURNED = re.compile(r"\b(?:not|don'?t|do not|never|stop|isn'?t|no longer)\b", re.I)


def sentences(text: str) -> list[str]:
    return [one for one in (each.strip() for each in re.split(r"(?<=[.!?])\s+|\n+", text or "")) if WORD.search(one)]


def words(text: str) -> list[str]:
    return [one.lower().replace("\u2019", "'") for one in WORD.findall(UNIT.sub("", text or ""))]  # a unit is no word


def count(text: str) -> int:
    return len(str(text or "").split())


def _measure(text: str) -> dict:
    lengths = [len(words(one)) for one in sentences(text)] or [0]
    short, full = len(SHORT.findall(text)), len(LONG.findall(text))
    return {"sentences": len(sentences(text)), "each": sum(lengths) / len(lengths), "short": short, "full": full,
            "share": short / (short + full) if short + full else None, "dashes": len(DASH.findall(text)), "lists": len(LIST.findall(text))}


def _names(text: str) -> set[str]:
    """The words written with a capital inside a sentence: names, which a user putting one right teaches nothing by."""
    return {one.lower().replace("\u2019", "'") for each in sentences(text) for one in WORD.findall(each)[1:] if one[:1].isupper()}


def lessons(before: str, after: str, asks: str = "", pasted: bool = False) -> list[str]:
    """What one changed part says about how someone writes: keys of HABITS, or "out:<word>" for a word they took out. A word of what
    the assignment asks or rests on (`asks`) is its subject and no habit."""
    before, after = str(before or ""), str(after or "")
    if pasted or not before.strip() or not after.strip():
        return []
    was, now = _measure(before), _measure(after)
    first, then, subject, names = words(before), words(after), set(words(asks)), _names(before)
    came = [one for one in dict.fromkeys(then) if one not in first]
    # A typo put right, or the same word in another form, is no word taken out.
    near = lambda one: one == "cannot" or any(SequenceMatcher(None, one, other).ratio() >= 0.8 for other in came)  # noqa: E731
    gone = [one for one in dict.fromkeys(first) if one not in then and one not in LEAN and len(one) >= LEAST_LETTERS and "'" not in one and one not in subject and one not in names and not near(one)]
    facts = set(NUMBER.findall(before)) != set(NUMBER.findall(after))
    if facts and len(gone) <= 2 and len(came) <= 3 and abs(now["each"] - was["each"]) < 2:
        return []  # a few words changed and a figure with them: the fact was put right
    # Written anew, a part shares few of the draft's words, and every other word of it would look taken out: two such parts taught
    # "leave out better" and "expected" in the first rehearsal in a window. How the new one is written still counts, below.
    stands = sum(match.size for match in SequenceMatcher(None, first, then, autojunk=False).get_matching_blocks())
    out = [f"out:{one}" for one in gone] if stands >= STANDS * len(first) else []
    if was["sentences"] and now["sentences"] and was["lists"] == now["lists"] and not WORKED.search(before + after):
        if now["each"] <= 0.8 * was["each"] and was["each"] >= 7:
            out.append("shorter")
        if now["each"] >= 1.4 * was["each"] and now["each"] >= 7:
            out.append("longer")
    leans = (now["share"] or 0) - (was["share"] or 0) if now["share"] is not None and was["share"] is not None else 0
    if leans >= 0.5 and now["short"] >= 2:
        out.append("short forms")
    if leans <= -0.5 and now["full"] >= 2:
        out.append("written out")
    if len(UNIT.findall(after)) - len(UNIT.findall(before)) >= 2:
        out.append("units")
    if was["lists"] >= 2 and not now["lists"]:
        out.append("no lists")
    if was["dashes"] and not now["dashes"]:
        out.append("no dashes")
    one, other = sentences(before), sentences(after)
    if len(one) > 2 and other:
        last = set(NUMBER.findall(one[-1])) - set(NUMBER.findall(" ".join(one[:-1])))
        if last and last <= set(NUMBER.findall(other[0])):
            out.append("answer first")
    return out


def asked_for(note: str) -> str:
    """Which way of writing a short request is about, or "" where it is about the draft it was said of."""
    said = " ".join(str(note or "").split())
    if not said or len(said.split()) > ASKED_WORDS or ONE_PLACE.search(said):
        return ""
    found = [key for key, pattern in ASKED.items() if re.search(pattern, said, re.I)]
    if "no lists" in found:
        return "no lists" if len(found) == 1 else ""
    return found[0] if len(found) == 1 and not TURNED.search(said) else ""


# ---------------------------------------------------------------- which work a person's own prose goes with

PROSE_NAME = re.compile(r"\b(?:discussion|essay|posts?|reflections?|reflective|responses?|journal|paper|paragraphs?|review|blog|letter|story|narrative|memo|critique|commentary|"
                        r"statement|outline|write-?up|summary|speech|proposal|report|abstract|op-?ed)\b|에세이|토론|감상문|보고서|독후감|글쓰기", re.I)
WORKED_NAME = re.compile(r"\b(?:problem ?sets?|p-?sets?|problems?|homework|hw|worksheets?|exercises?|calculations?|labs?|proofs?|code|coding|program(?:ming)?|quiz)\b|문제|연습", re.I)
PROSE_ASKS = re.compile(r"\b\d+\s+words\b|\bparagraphs?\b|\bessay\b|\bpost\b|\bdiscuss\b|\breflect\b|\brespond\b|\bargue\b|\byour (?:own )?(?:opinion|view|experience|words)\b|\bwhat do you think\b|"
                        r"\bpages?,? double|\bdescribe\b|\bpersuade\b|의견|생각을|서술", re.I)
WORKED_ASKS = re.compile(r"\b(?:calculate|compute|solve|derive|prove|show that|simplify|integrate|differentiate|evaluate|sketch|graph|plot|significant figures|units?|equations?|function|"
                         r"find the|determine the|write a (?:program|function|method))\b|[=\u222b\u2211]|\$|\\\(|구하|계산|증명", re.I)


def is_prose(title: str, asks: str) -> bool:
    """Whether an assignment is writing of the student's own (a post, an essay), which their pieces go with, or worked answers, which they
    don't. By its name where that is plain, else by what it asks; where that leans neither way, no piece goes."""
    prose, worked = bool(PROSE_NAME.search(str(title or ""))), bool(WORKED_NAME.search(str(title or "")))
    if prose != worked:
        return prose
    return len(PROSE_ASKS.findall(str(asks or ""))) > len(WORKED_ASKS.findall(str(asks or "")))


def _script(text: str) -> str:
    letters = [one for one in str(text or "") if one.isalpha()]
    latin = sum(ord(one) < 0x250 for one in letters)
    return "" if not letters else "latin" if latin > 0.6 * len(letters) else "hangul" if sum("\uac00" <= one <= "\ud7a3" for one in letters) > 0.3 * len(letters) else "other"


def opening(text: str, most: int = SENT_WORDS) -> str:
    """The beginning of a piece, at most `most` words, ended where a sentence ends."""
    text = str(text or "").strip()
    if count(text) <= most:
        return text
    cut = " ".join(text.split(" ")[:most]) if "\n" not in text else text[:[found.end() for found in re.finditer(r"\S+", text)][most - 1]]
    ends = [found.end() for found in re.finditer(r"[.!?][\"'\u201d\u2019)]?(?=\s|$)", cut)]
    return cut[:ends[-1]] if ends and ends[-1] > len(cut) / 2 else cut


def fitting(pieces: list[dict], title: str, asks: str) -> list[dict]:
    """Which of someone's pieces go with this draft: none unless it is writing of their own, only those in its letters, and at most
    MOST_SENT, in the order they are handed over."""
    if not is_prose(title, asks):
        return []
    letters = _script(asks)
    return [{"name": one["name"], "text": opening(one["text"])} for one in pieces if not letters or _script(one["text"]) == letters][:MOST_SENT]


def runs_of(text: str) -> set[tuple[str, ...]]:
    each = [one.lower().replace("\u2019", "'") for one in WORD.findall(text or "")]
    return {tuple(each[at:at + SAME_RUN]) for at in range(len(each) - SAME_RUN + 1)}


def repeated(answer: str, pieces: list[dict], given: str) -> tuple[str, str] | None:
    """The first run of SAME_RUN words a draft's answer shares with one of the pieces and with nothing the assignment gives: the piece's
    name and the words."""
    theirs, open_to_all = runs_of(answer), runs_of(given)
    for one in pieces:
        shared = (theirs & runs_of(one["text"])) - open_to_all
        found = list(WORD.finditer(answer)) if shared else []
        for at in range(len(found)):
            some = found[at:at + SAME_RUN]
            if tuple(each.group().lower().replace("\u2019", "'") for each in some) in shared:
                return one["name"], " ".join(answer[some[0].start():some[-1].end()].split())  # as the draft has it, figures and all
    return None


# ---------------------------------------------------------------- two drafts of one thing, to choose between

ONLY_OPENING = "Write only the opening of your answer, as one part: one or two short paragraphs, 90 to 130 words in all."
NEEDS_MORE = re.compile(r"\b(?:readings?|chapters?|articles?|videos?|watch|lectures?|attached|attachment|films?|textbook|pdf|slides?|podcast|links?|below|above|classmates?|peers?|group)\b|https?://", re.I)
LEAST_ASKED = 25         # words: shorter instructions lean on what was said in class
OWN_TITLE = "a short question of its own"
OWN_QUESTION = """Read the passage and write a discussion post. Should Marlow Ridge keep the fee? Say what you think and why, using the passage. 90 to 130 words.

The passage: A year ago Marlow Ridge began charging households for each bag of rubbish. The average household went from 412 kilograms of rubbish a year to 338. Recycling went up, and the money from the bags more than paid for the scheme. Not everyone came out ahead. Households on a low income can ask for 52 free bags a year, but only 31 percent of those the council thinks are eligible signed up. The form is four pages long and has to be handed in at a council office during working hours. Fly-tipping reports went from 210 to 265. The council votes next month on whether to keep the fee, change it or drop it."""
# What a practice run shows: made up, and no plan is asked.
PRACTICE_PAIR = {
    WITHOUT: "I think Marlow Ridge should keep the fee, but only if the council fixes the way it protects low-income households. The strongest argument is that it worked on its own terms. "
             "The average household sent 338 kilograms of rubbish to landfill in the year after the fee, down from 412 kilograms before, a fall of 18 percent.\n\n"
             "My hesitation is fairness. Households on a low income can apply for 52 free bags a year, yet only 31 percent of the households the council believes are eligible signed up. "
             "A four-page form that must be handed in at an office during working hours is a real barrier.",
    WITH: "I'm for keeping the fee, though not as it is. The main number is hard to argue with. The average household went from 412 kilograms of rubbish to 338, a fall of 18 percent, and the city came out ahead on money.\n\n"
          "My problem is who it works for. The city says low income households can get 52 free bags, but only 31 percent of the households it thinks are eligible signed up. "
          "The form is four pages and has to be handed in at a council office during working hours. I don't see how that is a real protection.",
}


def _clean(value, most: int) -> str:
    return " ".join(str(value).split())[:most] if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""


def _text(value) -> str:
    return re.sub(r"\n{3,}", "\n\n", str(value).replace("\r\n", "\n")).strip()[:MAX_TEXT] if isinstance(value, str) else ""


def _times(n: int) -> str:
    return "twice" if n == 2 else f"{n} times"


def _joined(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


class Writing:
    """What Noir knows of how the user writes. `plans`: who writes the two drafts of a comparison. `source()`: what a course site holds
    of what they typed there, each {"id", "title", "course", "when", "text", "asks"}. With no path, nothing is kept."""

    def __init__(self, path: Path | None = None, plans=None, source=None, practice: bool = False, now=None):
        self._path = path
        self._plans = plans
        self._source = source or (lambda: [])
        self.practice = practice
        self._now = now or (lambda: datetime.now(timezone.utc))
        self._lock = threading.RLock()
        self._pair: dict | None = None
        self._stopped = threading.Event()
        self._kept = self._read()

    # ------------------------------------------------------------ what is kept

    def _read(self) -> dict:
        """The file as it can be used: one changed by hand stops nothing."""
        found = read_json(self._path, {}) if self._path else {}
        rows = lambda key: [one for one in found.get(key) if isinstance(one, dict)] if isinstance(found.get(key), list) else []  # noqa: E731
        pieces = [self._piece(one.get("id"), one.get("name"), one.get("course"), one.get("text"), one.get("from"), one.get("added")) for one in rows("pieces")]
        table = lambda key: {str(at): one for at, one in found.get(key).items() if isinstance(one, dict)} if isinstance(found.get(key), dict) else {}  # noqa: E731
        changes = {at: {"draft": _clean(one.get("draft"), 80), "title": _clean(one.get("title"), MAX_NAME), "when": _clean(one.get("when"), 40), "mark": _clean(one.get("mark"), 40),
                        "lessons": [each for each in one.get("lessons") if isinstance(each, str)]} for at, one in table("changes").items() if isinstance(one.get("lessons"), list)}
        notes = {at: {"title": _clean(one.get("title"), MAX_NAME), "says": _clean(one.get("says"), 200), "when": _clean(one.get("when"), 40), "draft": _clean(one.get("draft"), 80),
                      "key": one["key"]} for at, one in table("notes").items() if one.get("key") in ASKED}
        texts = lambda key: [one for one in found.get(key) if isinstance(one, str)] if isinstance(found.get(key), list) else []  # noqa: E731
        chose = found.get("chose") if found.get("chose") in (WITH, WITHOUT, CANT_TELL) else ""
        return {"use": found.get("use") is not False, "on": found.get("on") is True, "chose": chose, "pieces": [one for one in pieces if one["text"]][:MOST_PIECES],
                "changes": changes, "notes": notes, "refused": texts("refused"), "past": texts("past")}

    @staticmethod
    def _piece(ident, name, course, text, source, added) -> dict:
        text = _text(text)
        return {"id": _clean(ident, 200) or sha256(text.encode()).hexdigest()[:16], "name": _clean(name, MAX_NAME) or "Something you wrote", "course": _clean(course, MAX_NAME), "text": text,
                "from": source if source in (TYPED, FILE, PASTED) else PASTED, "added": _clean(added, 40)}

    def _save(self) -> None:
        if self._path:
            write_whole(self._path, json.dumps({"version": 1, **self._kept}, ensure_ascii=False, indent=1).encode("utf-8"))

    def _stamp(self) -> str:
        return self._now().astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # ------------------------------------------------------------ what is learned from changes and requests

    def learn(self, changes: list | None = None, notes: list | None = None) -> dict:
        """Read what the user changed in drafts and asked to have changed. Each change is {"id", "draft", "title", "before", "after",
        "asks", "pasted"}, `draft` telling one draft from another; each request {"id", "draft", "title", "says"}. The same change handed over
        again, or changed once more, is one change."""
        with self._lock:
            old = json.dumps([self._kept["changes"], self._kept["notes"]])
            for one in changes if isinstance(changes, list) else []:
                if not isinstance(one, dict) or not _clean(one.get("id"), 200) or not isinstance(one.get("before"), str) or not isinstance(one.get("after"), str):
                    continue
                ident = _clean(one["id"], 200)
                mark = sha256("\x00".join([one["before"], one["after"], str(one.get("asks") or ""), str(bool(one.get("pasted")))]).encode()).hexdigest()[:16]
                kept = self._kept["changes"].get(ident)
                if (kept and kept["mark"] == mark) or f"{ident}@{mark}" in self._kept["past"]:
                    continue
                found = lessons(one["before"][:MAX_TEXT], one["after"][:MAX_TEXT], str(one.get("asks") or ""), one.get("pasted") is True)
                if found:
                    self._kept["changes"][ident] = {"draft": _clean(one.get("draft"), 80) or ident, "title": _clean(one.get("title"), MAX_NAME), "when": self._stamp(), "mark": mark, "lessons": found}
                else:
                    self._kept["changes"].pop(ident, None)  # put back as it was, or put right: what it had taught goes
            for one in notes if isinstance(notes, list) else []:
                key = asked_for(one.get("says")) if isinstance(one, dict) else ""
                ident = _clean(one.get("id"), 200) if isinstance(one, dict) else ""
                if key and ident and ident not in self._kept["notes"] and ident not in self._kept["past"]:
                    self._kept["notes"][ident] = {"draft": _clean(one.get("draft"), 80) or ident, "title": _clean(one.get("title"), MAX_NAME), "says": _clean(one["says"], 200), "when": self._stamp(), "key": key}
            for table in ("changes", "notes"):
                self._kept[table] = dict(list(self._kept[table].items())[-MOST_CHANGES:])
            if json.dumps([self._kept["changes"], self._kept["notes"]]) != old:
                self._save()
            return self.listing()

    def _seen(self) -> dict[str, list[dict]]:
        """Each lesson with what taught it, oldest first. A word counts once a draft: the parts of one draft share a subject."""
        seen: dict[str, list[dict]] = {}
        for ident, one in self._kept["changes"].items():
            for key in dict.fromkeys(one["lessons"]):
                had = seen.setdefault(key, [])
                if not key.startswith("out:") or all(each["draft"] != one["draft"] for each in had):
                    had.append({"id": ident, **one})
        for ident, one in self._kept["notes"].items():
            had = seen.setdefault(f"told:{one['key']}", [])
            if all(each["draft"] != one["draft"] for each in had):
                had.append({"id": ident, **one})
        return seen

    def _own_words(self) -> set[str]:
        return {word for one in self._kept["pieces"] for word in words(one["text"])}

    def habits(self) -> list[dict]:
        """What the user keeps changing, each {"keys", "says", "why", "at" (the change that made it a habit), "picked", "out", "line"}: `line`
        is what the Writer is told. Words taken out in the same drafts are one row."""
        with self._lock:
            seen, own = self._seen(), self._own_words()
            learned = {key: had for key, had in seen.items() if len(had) - len(seen.get(OPPOSITE.get(key, ""), [])) >= TIMES and key not in self._kept["refused"]
                       and not (key.startswith("out:") and key[4:] in own)}  # a word their own pieces use is no word they avoid
        rows: list[dict] = []
        together: dict[tuple, list[str]] = {}
        for key, had in learned.items():
            if key.startswith("out:"):
                together.setdefault(tuple(one["id"] for one in had), []).append(key)
        at = {one["id"]: one for had in learned.values() for one in had}
        titles = lambda had: ", ".join(dict.fromkeys(one["title"] for one in had if one["title"]))  # noqa: E731
        why = lambda did, had: f"{did} {_times(len(had))}" + (f": {titles(had)}" if titles(had) else "")  # noqa: E731
        for ids, keys in together.items():
            out = [key[4:] for key in keys]
            said, them, stay = _joined([f"\u201c{one}\u201d" for one in out]), "it" if len(out) == 1 else "them", "it stays" if len(out) == 1 else "they stay"
            rows.append({"keys": keys, "out": out, "says": f"Leave out {said}", "why": why(f"You took {them} out", [at[one] for one in ids]), "at": ids[TIMES - 1],
                         "picked": f"you took out {said} again, so {stay} out of your drafts", "line": f"Leave out {said}."})
        for key, had in learned.items():
            if key in HABITS:
                says, did, picked = HABITS[key]
                rows.append({"keys": [key], "out": [], "says": says, "why": why(did, had), "at": had[TIMES - 1]["id"], "picked": picked, "line": f"{says}."})
        for key, had in learned.items():
            if key.startswith("told:"):
                said = had[-1]["says"].strip(" .!\"\u201c\u201d")
                said = f"\u201c{said[:1].upper()}{said[1:]}\u201d"
                rows.append({"keys": [key], "out": [], "says": said, "why": f"You told Noir this on {len(had)} drafts", "at": had[TIMES - 1]["id"], "picked": f"you asked for this again, so drafts will start that way: {said}",
                             "line": f"They have asked this of {len(had)} earlier drafts: {said}"})
        return rows

    def refuse(self, keys: list) -> dict:
        """ "Not me": these are never learned again, until all of it is forgotten."""
        with self._lock:
            for key in keys if isinstance(keys, list) else []:
                if isinstance(key, str) and (key in HABITS or key.startswith(("out:", "told:"))) and key not in self._kept["refused"]:
                    self._kept["refused"].append(key[:MAX_NAME])
            self._save()
            return self.listing()

    # ------------------------------------------------------------ their own work

    def offers(self) -> list[dict]:
        """What they typed at a course site and could tick, newest first, without the text whole."""
        with self._lock:
            had = {one["id"] for one in self._kept["pieces"]}
        out = []
        for one in self._typed():
            if count(one["text"]) >= LEAST_WORDS:
                out.append({"id": one["id"], "title": one.get("title") or "", "course": one.get("course") or "", "place": one.get("place") or "", "words": count(one["text"]), "starts": self._starts(one["text"]), "had": one["id"] in had})
        return out

    def _typed(self) -> list[dict]:
        try:
            return [one for one in self._source() if isinstance(one, dict) and one.get("id") and isinstance(one.get("text"), str)]
        except Exception:  # noqa: BLE001 - a reading that can't be read offers nothing, and stops nothing
            return []

    @staticmethod
    def _starts(text: str, most: int = 110) -> str:
        said = " ".join(text.split())
        if len(said) <= most:
            return said
        ends = [found.end() for found in re.finditer(r"[.!?](?=\s)", said[:most])]
        return said[:ends[-1]] if ends and ends[-1] >= most / 3 else said[:most].rsplit(" ", 1)[0].rstrip(",;:") + "\u2026"  # whole sentences where there are any

    def take(self, picked: list) -> dict:
        """Keep what the user ticked: each {"id"} of an offer, or {"name", "text", "from"} of a file or pasted text. Nothing of it is used
        in a draft before the two drafts were compared, or the user said to use it anyway."""
        with self._lock:
            typed = {one["id"]: one for one in self._typed()}
            made = []
            for one in picked if isinstance(picked, list) else []:
                if not isinstance(one, dict):
                    continue
                if one.get("id") in typed:
                    found = typed[one["id"]]
                    piece = self._piece(found["id"], found.get("title"), found.get("course"), found["text"], TYPED, self._stamp())
                elif isinstance(one.get("text"), str):
                    piece = self._piece("", one.get("name"), one.get("course"), one["text"], one.get("from") if one.get("from") in (FILE, PASTED) else PASTED, self._stamp())
                else:
                    return {**self.listing(), "ok": False, "why": NOT_KNOWN}
                if count(piece["text"]) < LEAST_WORDS:
                    return {**self.listing(), "ok": False, "why": TOO_SHORT.format(name=piece["name"], words=count(piece["text"]), least=LEAST_WORDS)}
                made.append(piece)
            kept = [one for one in self._kept["pieces"] if one["id"] not in {piece["id"] for piece in made}]
            if not made and not kept:
                return {**self.listing(), "ok": False, "why": NO_PIECES}
            if len(kept) + len(made) > MOST_PIECES:
                return {**self.listing(), "ok": False, "why": ENOUGH}
            self._kept["pieces"] = [*made, *kept]
            self._save()
            return {**self.listing(), "ok": True, "why": ""}

    def drop(self, ident: str) -> dict:
        with self._lock:
            self._kept["pieces"] = [one for one in self._kept["pieces"] if one["id"] != ident]
            if not self._kept["pieces"]:
                self._kept.update(on=False, chose="")  # what was compared is gone: other pieces are other words
            self._save()
            return self.listing()

    def use(self, on: bool) -> dict:
        """Whether drafts follow any of this."""
        with self._lock:
            self._kept["use"] = on is True
            self._save()
            return self.listing()

    def use_pieces(self) -> dict:
        """The user's own word that their pieces go with drafts, with no comparison or against how it came out."""
        with self._lock:
            self._kept["on"] = bool(self._kept["pieces"])
            self._save()
            return self.listing()

    def forget(self) -> dict:
        """All of it. The drafts keep their changes, and every window hands those over again as it opens: what was forgotten is known by its
        id and its mark alone, with none of the words, and is not learned from twice."""
        with self._lock:
            self._pair = None
            past = [*self._kept["past"], *(f"{ident}@{one['mark']}" for ident, one in self._kept["changes"].items()), *self._kept["notes"]][-2 * MOST_CHANGES:]
            self._kept = {"use": True, "on": False, "chose": "", "pieces": [], "changes": {}, "notes": {}, "refused": [], "past": past}
            self._save()
            return self.listing()

    # ------------------------------------------------------------ what the page shows, and what goes with a draft

    def listing(self) -> dict:
        with self._lock:
            kept = self._kept
            shown = [{key: one[key] for key in ("keys", "says", "why", "at", "picked")} for one in self.habits()]
            return {"practice": self.practice, "use": kept["use"], "on": kept["on"], "chose": kept["chose"], "habits": shown,
                    "pieces": [{"id": one["id"], "name": one["name"], "course": one["course"], "words": count(one["text"]), "starts": self._starts(one["text"], 160), "from": one["from"]} for one in kept["pieces"]],
                    "sent": MOST_SENT, "least": LEAST_WORDS}

    def voice(self, thing: str = "", course: str = "", title: str = "") -> dict | None:
        """What goes with a draft of this thing: the pieces that may (never the one that is their answer to it; its own course's first), for
        the draft to choose from by what it asks, and the habits as lines. None where there is nothing, or drafts don't follow this."""
        with self._lock:
            kept = self._kept
            if not kept["use"]:
                return None
            same = lambda one: one["id"] == thing or bool(title and one["name"] == title and one["course"] == course)  # noqa: E731
            mine = [one for one in kept["pieces"] if not same(one)] if kept["on"] else []
            mine = sorted(mine, key=lambda one: not course or one["course"] != course)
            habits = self.habits()[:MOST_HABITS]
        if not mine and not habits:
            return None
        return {"pieces": [{"name": one["name"], "text": one["text"]} for one in mine], "habits": [one["line"] for one in habits], "says": [one["says"] for one in habits],
                "out": [word for one in habits for word in one["out"]]}

    # ------------------------------------------------------------ the blind choice

    def _question(self) -> tuple[str, str, str]:
        """What the two drafts answer: something they already did whose instructions stand on their own, best one that is not among the
        pieces, else a question of Noir's own with all it needs in it. (Its id, its name, what it asks.)"""
        had = {one["id"] for one in self._kept["pieces"]}
        fits = [one for one in self._typed() if count(one.get("asks")) >= LEAST_ASKED and not NEEDS_MORE.search(one["asks"]) and is_prose(one.get("title"), one["asks"])
                and (one["id"] not in had or len(had) > 1)]
        fits.sort(key=lambda one: one["id"] in had)
        return (fits[0]["id"], _clean(fits[0].get("title"), MAX_NAME), fits[0]["asks"]) if fits else ("", OWN_TITLE, OWN_QUESTION)

    def compare(self, key: str) -> dict:
        """Two drafts of one thing by the model `key`, one with the user's pieces and one without, both with their habits. Which is which stays
        here until they choose (`choose`)."""
        with self._lock:
            pieces = [dict(one) for one in self._kept["pieces"]]
            if not pieces:
                return {"ok": False, "why": NO_PIECES}
            thing, title, asks = self._question()
            habits = self.habits()[:MOST_HABITS] if self._kept["use"] else []
            self._stopped = stopped = threading.Event()
        if self.practice:
            return self._shown(dict(PRACTICE_PAIR), OWN_TITLE, "")
        state = self._plans.state(key) if self._plans is not None else {"ok": False, "why": ""}
        if not state["ok"]:
            return {"ok": False, "why": state["why"]}
        from . import drafting
        sent = {"pieces": [{"name": one["name"], "text": opening(one["text"])} for one in pieces if one["id"] != thing and _script(one["text"]) == _script(asks)][:MOST_SENT],
                "habits": [one["line"] for one in habits]}
        if not sent["pieces"]:
            sent["pieces"] = [{"name": one["name"], "text": opening(one["text"])} for one in pieces if one["id"] != thing][:MOST_SENT]
        got: dict[str, object] = {}

        def write(which: str) -> None:
            voice = sent if which == WITH else {**sent, "pieces": []}
            messages = [{"role": "system", "content": drafting.HOW + drafting.voice_words(voice)},
                        {"role": "user", "content": drafting.said([("", f"{asks}\n\n{ONLY_OPENING}")], [], [], "", voice=voice)}]
            try:
                writer = self._plans.writer(key, stopped)
                filled = writer.chat_json(writer.model, messages, drafting.SCHEMA, think=False)
                got[which] = "\n\n".join(part["answer"] for part in drafting.parts_of(filled) if part["answer"])
            except (OllamaError, Stopped, OSError) as error:
                got[which] = error
            except Exception as error:  # noqa: BLE001 - said as a draft that came back broken, never as a page that hangs
                got[which] = OllamaError(BROKEN_DRAFT, "malformed", detail=type(error).__name__)

        going = [threading.Thread(target=write, args=(which,), daemon=True) for which in (WITH, WITHOUT)]
        for one in going:
            one.start()
        for one in going:
            one.join()
        if stopped.is_set():
            return {"ok": False, "why": "", "stopped": True}
        for one in got.values():
            if isinstance(one, Exception):
                return {"ok": False, "why": BROKEN_DRAFT if getattr(one, "kind", "") == "malformed" else str(one)}
        if not all(str(one).strip() for one in got.values()):
            return {"ok": False, "why": EMPTY_DRAFT}
        return self._shown({which: str(text) for which, text in got.items()}, title, state.get("plan") or "")

    def _shown(self, texts: dict[str, str], title: str, plan: str) -> dict:
        order = [WITH, WITHOUT]
        random.SystemRandom().shuffle(order)
        with self._lock:
            self._pair = {"id": sha256(f"{self._stamp()}{random.random()}".encode()).hexdigest()[:12], "order": order}
            return {"ok": True, "why": "", "pair": self._pair["id"], "title": title, "own": title == OWN_TITLE, "plan": plan, "first": texts[order[0]], "second": texts[order[1]]}

    def stop(self) -> dict:
        self._stopped.set()
        return {"ok": True}

    def choose(self, pair: str, pick: str) -> dict:
        """ "first", "second", or anything else for "I can't tell". Only the one made with their pieces switches the pieces on."""
        with self._lock:
            if not self._pair or self._pair["id"] != pair:
                return {**self.listing(), "ok": False, "why": NO_PAIR}
            chose = self._pair["order"][("first", "second").index(pick)] if pick in ("first", "second") else CANT_TELL
            self._pair = None
            self._kept.update(chose=chose, on=chose == WITH)
            self._save()
            return {**self.listing(), "ok": True, "why": ""}
