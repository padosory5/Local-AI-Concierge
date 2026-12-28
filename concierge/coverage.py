"""What became of each source a task was given or found: the coverage ledger.

A result used to say nothing about a source it had lost. Read from the records of the
baseline (evals/reliability/baseline/findings.md, 5 Dec 2026): a page that was opened and
read and whose note came to nothing was in no list; search results that were never opened
were not mentioned (ten ward reports asked for, five given, none of ten results said so);
a folder was answered from one file of five; a long page was cut with no notice; and a page
was noted in six lines with nothing to say it held more.

So every source is written down here once, by the code that handled it, with three things
kept apart, because they are three different questions:

  read    how much of it reached the model (whole, part or none), in words, and why not all
  named   whether the agent itself pointed at it (a form's own field, or its name in the answer)
  traced  whether anything in the answer can be traced to it: a check by code of the figures
          and words the answer shares with what was shown of that source, and nothing more

`traced` is a weak check on purpose. It finds a source nothing in the answer came from, and
it also finds one whose content was put in other words, or translated. So it is never said
as "ignored": the words are "could not be traced to", with what the check is. And it is said
only where the same check did find another source in that answer: where it found none at
all (a translation, say) it tells nothing, and nothing is said.

Nothing here reads a source, changes what a model is shown, or decides what a run does. The
ledger goes on the run's record whole (the Finished event's `coverage`, and the outcome the
coordinator keeps), and what is not whole is said in the result's first lines, in code's
words (decided by the user, 5 Dec 2026, with no change to the window). The window's saved run
keeps the whole ledger too, as `coverage` on the run (store.js), though nothing on the screen
draws it. What a check left out of an answer (a noted line or a point with a figure its source
does not give) is kept here with why, and said to be left out. An answer that filled the
model's room and stopped is recorded apart from the sources: it is not a matter of what was
read.
"""

from __future__ import annotations

import re

WHOLE, PART, NONE = "whole", "part", "none"
NOTE, FILE, PAGE, RESULT, HANDOFF, SERVICE = "note", "file", "page", "result", "handoff", "service"

TRACE_WORDS = 3     # words only this source holds, standing in the answer, before it is said to be traced there; one figure is enough
MAX_NAMED = 5       # of sources named in one sentence of a result; the rest are counted, and all are on the record
EVIDENCE_KEPT = 8   # of the figures and words that were found, kept with a source so the check can be looked at
PASSED_KEPT = 60    # of a source's figures and words that stand in what was handed to the next agent
MAX_LISTED = 200    # sources on one record; past it, files that were only searched or passed over are counted, not listed
A_FIGURE = re.compile(r"\d[\d,.]*\d")  # two digits or more, as execution.A_NUMBER: one digit alone is too often a list's numbering
A_WORD = re.compile(r"[^\W\d_]+")
NOT_DOCUMENTS = ("desktop.ini", "thumbs.db")  # Windows' own files in a folder: nobody gave them to be read

CUT_OFF = ("This answer is not complete: the built-in model ran out of room while writing it and stopped part-way. "
           "It had read {read:,} tokens and written {written:,}, and {room:,} is all it holds at once.")
# The same, of an answer a plan's model wrote (the school pilot, step 2): it has no room of Ollama's, and stops
# only at the most it writes in one answer, which is its own word for why it stopped (`by`: its name).
CUT_OFF_BY = ("This answer is not complete: {by} stopped part-way, at the most it writes in one answer. "
              "It had read {read:,} tokens and written {written:,}.")
UNREAD = "{names} {was} not read ({why})."
UNREAD_IN = "{count} of the {total} files in {place} {was} not read ({why}): {names}."
READ_IN_PART = "Only a part of {name} was read, about {words} of {of} words ({why})."
READ_IN_PART_UNCOUNTED = "Only a part of {name} was read, about {words} words ({why})."
NOT_FOLLOWED = "The search found {found} results and {picked} of them {was} chosen to be opened; the other {rest} {were} not opened{names}."
WOULD_NOT_OPEN = "{count} more {pages} would not open and {is_} not listed below: {names}."
NOTHING_KEPT = "{count} {pages} {was} opened and read, and no note of {it} was kept, so nothing below comes from {it}: {names}."
NOTE_FULL = "{count} of the pages read filled the {limit} lines a page's note may hold, so {it} may say more than {its} note does: {names}."
FEWER_LINES = "To fit beside the task, only the first {lines} lines of each page's note went into the answer."
LEFT_OUT = "{what} {was} left out because {it} {gives} a figure {its} source does not. {It} {is_} kept in the run's record."
CUT_LEFT_OUT = ("{what} {was} left out because the answer stopped before {it} named the notes {it} {rests} on. "
                "{It} {is_} kept in the run's record.")
UNTRACED = ("Nothing in the answer could be traced to {count} of the {total} sources it was shown: {names}. "
            "That is a check of shared words and figures, so it may only mean {it} {was} put in other words.")
ABSENT = "Where it says something is missing or not given, that may stand in what was not read."
NOT_HANDED = "Nothing in what {by} handed over could be traced to {count} of the {total} sources it was shown: {names}."
NOT_REACHED = ("Nothing in this result could be traced to {count} of the {total} sources {by} drew on: {names}. "
               "That is a check of shared words and figures, so it may only mean {it} {was} put in other words.")
OF_ITS_PART = "{by}, of its part: {line}"


def marks(text: str) -> set[str]:
    """The figures and the longer words of a text: what one text can be seen to share with another."""
    text = str(text or "")
    figures = {found.replace(",", "").rstrip(".") for found in A_FIGURE.findall(text)}
    words = {word for word in A_WORD.findall(text.lower()) if len(word) >= (5 if word.isascii() else 2)}
    return figures | words


def _enough(hit: set[str], of: int) -> bool:
    """One figure, or TRACE_WORDS words; where a source holds few marks of its own (a line or two), half of them."""
    return bool(hit) and (any(mark[0].isdigit() for mark in hit) or len(hit) >= min(TRACE_WORDS, max(1, (of + 1) // 2)))


def found_in(mine: set[str], others: set[str], said: set[str]) -> tuple[list[str], bool]:
    """The marks of one source that stand in a text, and whether they are only ones it
    shares with another source. A source that holds nothing of its own (two copies of one
    text) is traced by what it shares: which of the two it came from can't be told."""
    alone = mine - others
    hit = alone & said
    if _enough(hit, len(alone)):
        return sorted(hit), False
    both = mine & said
    if not alone and _enough(both, TRACE_WORDS):
        return sorted(both), True
    return [], False


def reached(entry: dict, text: str, ask: str = "") -> bool | None:
    """Whether anything of a source that was handed on stands in a later text: enough of its
    marks, or its name. None where nothing of it was shown to begin with, or nobody wrote
    down what was handed on."""
    passed = entry.get("passed")
    if passed is None:
        return None
    return _enough(set(passed) & marks(text), len(passed)) or _named(entry, text, ask)


def _count(number: int, one: str, many: str) -> str:
    return f"{number} {one if number == 1 else many}"


def _names(entries: list[dict], why: str = "") -> str:
    """Up to MAX_NAMED of them by name, and how many more there are. `why` names the field
    that says why, where each is to be followed by its own reason."""
    def one(entry: dict) -> str:
        name = entry["name"] + (f" ({entry['site']})" if entry.get("site") and entry["site"] not in entry["name"] else "")
        return name + (f" ({entry[why]})" if why and entry.get(why) else "")
    more = len(entries) - MAX_NAMED
    return ", ".join(one(entry) for entry in entries[:MAX_NAMED]) + (f" and {more} more" if more > 0 else "")


def _named(entry: dict, answer: str, ask: str = "") -> bool:
    """Whether the answer speaks of the source by its name, its file's name, the part of a
    page's title before its colon, or its site, each as whole words. A name that stands in
    the task as well is not counted: an answer repeating the task names nothing."""
    said, asked = answer.lower(), ask.lower()
    name = str(entry.get("name") or "")
    stem = name.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    site = str(entry.get("site") or "")
    # "Dale Freight: supplier sheet" is spoken of as Dale Freight (suppliers.scout-writer.0, 5 Dec 2026).
    known = {name, stem, stem.replace("-", " ").replace("_", " "), re.split(r"\s*[:|–—]\s+|\s+-\s+", name, maxsplit=1)[0], site, site.rsplit(".", 1)[0].replace("-", " ")}
    whole = lambda one, text: re.search(r"(?<!\w)" + re.escape(one) + r"(?!\w)", text)  # noqa: E731
    return any(len(one) >= 4 and whole(one.lower(), said) and not whole(one.lower(), asked) for one in known)


class Ledger:
    """Every source of one run, each written down once by the code that handled it."""

    def __init__(self):
        self.sources: list[dict] = []
        self.left_out: list[dict] = []   # what a check kept out of the answer: what it was, of which source, its words, and why
        self.cut_off: dict | None = None  # the answer filled the model's room and stopped: read, written, room
        self.found = 0                    # results a search gave
        self.picked = 0                   # and how many of them were chosen to be opened
        self.fewer = 0                    # lines of each page's note that went into the answer, where that was fewer than were kept
        self.limit = 0                    # the most lines a page's note may hold
        self.question = False             # a question asked of the course's own files: each answer stands beside the sentences it rests on
        self._shown: list[str] = []       # what of each source reached the step that wrote the answer: the basis of `traced`, kept off the record

    def add(self, name: str, kind: str, read: str, shown: str = "", **more) -> dict:
        """One source. `shown` is what of it the answer was written from, for the check;
        the rest is kept as given, without what is empty."""
        entry = {"name": str(name or "A source"), "kind": kind, "read": read, **{key: value for key, value in more.items() if value not in (None, "", False)}}
        self.sources.append(entry)
        self._shown.append(str(shown or ""))
        return entry

    def show(self, entry: dict, shown: str) -> None:
        """What of a source reached the answer, where that is known only later."""
        self._shown[self.sources.index(entry)] = str(shown or "")

    def leave_out(self, what: str, of: str, text: str, why: str, cut: bool = False) -> None:
        """`cut`: it was left out because the answer ran out of room before it was whole (R1),
        and no check left it out, so it is said apart, with that reason."""
        self.left_out.append({"what": what, "of": of, "text": text, "why": why, **({"cut": True} if cut else {})})

    def trace(self, answer: str, ask: str = "") -> None:
        """Name and trace each source against the model's own words. The task's words are
        left out of the check: an answer that repeats the task has taken nothing from a source."""
        said, asked = marks(answer), marks(ask)
        own = [marks(shown) - asked for shown in self._shown]
        for at, entry in enumerate(self.sources):
            entry["named"] = bool(entry.get("named")) or _named(entry, answer, ask)
            if not self._shown[at].strip():
                entry["traced"] = None  # nothing of it reached the answer: there is nothing to trace
                continue
            others = set().union(*(marks_ for place, marks_ in enumerate(own) if place != at)) if len(own) > 1 else set()
            evidence, shared = found_in(own[at], others, said)
            entry["traced"] = bool(evidence)
            if evidence:
                entry["evidence"] = evidence[:EVIDENCE_KEPT]
            if shared:
                entry["shared"] = True

    def passed(self, handed: str, ask: str = "") -> None:
        """What of each source stands in the result as it is handed to the next agent: the
        marks only it holds (or, with none of its own, all of them), so a later text can be
        checked against them without the source itself; and whether that is enough to say
        something of it was handed on (`handed`), by the same measure as `traced`."""
        there, asked = marks(handed), marks(ask)
        own = [marks(shown) - asked for shown in self._shown]
        for at, entry in enumerate(self.sources):
            if not self._shown[at].strip():
                continue
            others = set().union(*(marks_ for place, marks_ in enumerate(own) if place != at)) if len(own) > 1 else set()
            mine = (own[at] - others) or own[at]
            entry["passed"] = sorted(mine & there)[:PASSED_KEPT]
            entry["handed"] = _enough(mine & there, len(mine))  # one ordinary word of it in the handed text is not it being handed on

    # ------------------------------------------------------------ what is said of it

    def cut_line(self) -> str:
        if not self.cut_off:
            return ""
        return (CUT_OFF_BY if self.cut_off.get("by") else CUT_OFF).format(**self.cut_off)

    def lines(self) -> list[str]:
        """What is not whole, as sentences for the result's first lines. A source whose state
        a sentence of the result already says (`told`) is not said again, and one that was
        only searched for a question (`quiet`) is on the record and not in the result."""
        out: list[str] = []
        open_ = [entry for entry in self.sources if not entry.get("told") and not entry.get("quiet")]
        unread: dict[tuple[str, str], list[dict]] = {}
        for entry in open_:
            if entry["read"] == NONE and entry["kind"] in (NOTE, FILE, HANDOFF):
                unread.setdefault((entry.get("within", ""), entry.get("why", "")), []).append(entry)
        for (within, why), entries in unread.items():
            was = "was" if len(entries) == 1 else "were"
            if within:
                total = sum(1 for entry in self.sources if entry.get("within") == within)
                out.append(UNREAD_IN.format(count=len(entries), total=total, place=within, was=was, why=why, names=_names(entries)))
            else:
                out.append(UNREAD.format(names=_names(entries), was=was, why=why))
        parts = [entry for entry in open_ if entry["read"] == PART]
        for entry in parts[:MAX_NAMED]:
            name = entry["name"] + (f" ({entry['site']})" if entry.get("site") else "")
            said = dict(name=name, words=f"{entry.get('words', 0):,}", of=f"{entry.get('of', 0):,}", why=entry.get("why", ""))
            out.append((READ_IN_PART if entry.get("of") else READ_IN_PART_UNCOUNTED).format(**said))
        results = [entry for entry in self.sources if entry["kind"] == RESULT]
        if results and self.found:
            names = ": " + _names(results) if len(results) <= MAX_NAMED else " (they are listed in the run's record)"
            out.append(NOT_FOLLOWED.format(found=self.found, picked=self.picked, was="was" if self.picked == 1 else "were", rest=len(results),
                                           were="was" if len(results) == 1 else "were", names=names))
        shut = [entry for entry in open_ if entry["kind"] == PAGE and entry["read"] == NONE]
        if shut:
            out.append(WOULD_NOT_OPEN.format(count=len(shut), pages="page" if len(shut) == 1 else "pages", is_="is" if len(shut) == 1 else "are", names=_names(shut, "why")))
        silent = [entry for entry in open_ if entry["kind"] == PAGE and entry["read"] != NONE and not entry.get("noted")]
        if silent:
            one = len(silent) == 1
            out.append(NOTHING_KEPT.format(count=len(silent), pages="page" if one else "pages", was="was" if one else "were", it="it" if one else "them",
                                           names=_names(silent, "no_note" if any(entry.get("dropped") for entry in silent) else "")))
        full = [entry for entry in self.sources if entry.get("capped") and entry.get("listed")]
        if full:
            one = len(full) == 1
            out.append(NOTE_FULL.format(count=len(full), limit=self.limit, it="it" if one else "they", its="its" if one else "their", names=_names(full)))
        if self.fewer:
            out.append(FEWER_LINES.format(lines=self.fewer))
        checked_out = [one for one in self.left_out if not one.get("cut")]
        if checked_out:
            lines, points = (sum(1 for one in checked_out if one["what"] == what) for what in ("line", "point"))
            other = len(checked_out) - lines - points
            what = " and ".join(part for part in (_count(lines, "noted line", "noted lines") if lines else "", _count(points, "point of the answer", "points of the answer") if points else "",
                                                  _count(other, "other sentence", "other sentences") if other else "") if part)
            one = len(checked_out) == 1
            out.append(LEFT_OUT.format(what=what, was="was" if one else "were", it="it" if one else "they", gives="gives" if one else "give", its="its" if one else "their",
                                       It="It" if one else "They", is_="is" if one else "are"))
        cut_out = [one for one in self.left_out if one.get("cut")]
        if cut_out:  # an answer that ran out of room in a point, before it named the notes the point rests on
            one = len(cut_out) == 1
            out.append(CUT_LEFT_OUT.format(what=_count(len(cut_out), "point of the answer", "points of the answer"), was="was" if one else "were",
                                           it="it" if one else "they", rests="rests" if one else "rest", It="It" if one else "They", is_="is" if one else "are"))
        checked = [entry for entry in self.sources if entry.get("traced") is not None and entry["read"] != NONE]
        lost = [entry for entry in checked if not entry["traced"]]
        if lost and len(lost) < len(checked) and not self.question:  # the check found another source in this answer, so it can be read; where it found none, it tells nothing
            one = len(lost) == 1
            out.append(UNTRACED.format(count=len(lost), total=len(checked), names=_names(lost), it="it" if one else "they", was="was" if one else "were"))
        if any(entry["read"] != WHOLE and entry["kind"] != RESULT and not entry.get("quiet") and not entry.get("covered") for entry in self.sources):
            out.append(ABSENT)
        return out

    def record(self) -> dict:
        """The whole ledger, for the run's record. Past MAX_LISTED sources, the files of a
        folder that were only searched or passed over are counted and not listed one by one:
        a folder of two thousand files would otherwise be two thousand lines on every run."""
        listed = self.sources
        if len(listed) > MAX_LISTED:
            spare = [entry for entry in listed if entry.get("spare")]
            keep = max(0, MAX_LISTED - (len(listed) - len(spare)))
            folded: dict[tuple[str, str], int] = {}
            for entry in spare[keep:]:
                folded[(entry.get("within", ""), entry.get("why", ""))] = folded.get((entry.get("within", ""), entry.get("why", "")), 0) + 1
            gone = {id(entry) for entry in spare[keep:]}
            listed = [entry for entry in listed if id(entry) not in gone] + [
                {"name": f"{count:,} more files", "kind": FILE, "read": NONE, "count": count, **({"within": within} if within else {}), **({"why": why} if why else {})}
                for (within, why), count in folded.items()]
        said = [line for line in [self.cut_line(), *self.lines()] if line]
        return {"sources": listed, "left_out": self.left_out, "cut_off": self.cut_off, "said": said,
                **({"found": self.found, "picked": self.picked} if self.found else {})}


def together(parts: list[dict], last: dict) -> tuple[list[dict], list[str]]:
    """Several agents' ledgers as one, for a result written by the last of them: every
    source with the step and agent it belongs to, and for an earlier step's sources whether
    anything of them can be traced in the final text. With it, the sentences for the final
    result's first lines: each step's own, said as that agent's, and what did not come through."""
    sources, said, absent = [], [], False
    untraced = UNTRACED.split("{")[0]
    for part in parts:
        mine = (part.get("coverage") or {})
        entries = [{**entry, "step": part["step"], "by": part["by"]} for entry in mine.get("sources") or []]
        for line in mine.get("said") or []:
            if line == ABSENT:
                absent = True  # about the whole result, whichever step left something unread: said once, last
            elif part is last:
                said.append(line)
            elif not line.startswith(untraced):
                # What an earlier agent's own answer could not be traced to is not said: the next agent is
                # handed its notes as well, and whether a source came through is what NOT_HANDED and NOT_REACHED say.
                said.append(OF_ITS_PART.format(by=part["by"], line=line))
        if part is not last:
            for entry in entries:
                entry["final"] = reached(entry, last.get("text", ""), last.get("ask", ""))
            checked = [entry for entry in entries if entry["final"] is not None]
            dropped = [entry for entry in checked if not entry.get("handed")]
            lost = [entry for entry in checked if entry.get("handed") and not entry["final"]]
            if dropped and len(dropped) < len(checked):
                said.append(NOT_HANDED.format(by=part["by"], count=len(dropped), total=len(checked), names=_names(dropped)))
            if lost and any(entry["final"] for entry in checked):
                one = len(lost) == 1
                said.append(NOT_REACHED.format(by=part["by"], count=len(lost), total=len(checked), names=_names(lost), it="it" if one else "they", was="was" if one else "were"))
        sources += entries
    return sources, said + ([ABSENT] if absent else [])
