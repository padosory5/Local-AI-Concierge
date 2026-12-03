"""Running a task for an agent of the workspace.

The workspace window (concierge/ui/workspace) gives an agent a task; this is what does the
work. It is the engine's side of that window, as engine.py is of the chat: the window hands
over a brief (who the agent is, what the task is, what it was given to work from) and is
told what really happens, as small events: a step taken, a question that needs a yes, the
answer's words as they are written, the result. The window draws those and decides nothing.

Code decides here, and the model only reads and writes: which of the agent's capabilities
does this task, what is read (only what the agent was given access to), when to stop and
ask, and what leaves the computer (only the words of a web search, only after a yes).
What goes with a task and can't be read stops it before it starts, with the reason and
what to do about it. In the first real runs (2 Dec 2026) a task to tighten an
introduction whose file was not there came back as an introduction the built-in model
had made up, twice: the second time after the user had been asked whether to carry on
and the model had been told in so many words what it had not been given. So nothing is
left to the model here: what is attached is read, or the task does not run.

What can be started today is what ends in words: working on text, answering from a
folder's documents, and looking something up on the web. An agent that only files things
or works on highlights can't be started from a task yet; `Runtime.way` says why in plain
words, and nothing is started.
"""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import requests

from . import research, researcher, sources
from .agents import files
from .agents.runner import best_sentence, clean_answer
from .attachments import MAX_CHARS, MAX_CHARS_PER_FILE, REST_LEFT_OUT, read_attachments
from .noir import KEEP_ALIVE, NOIR_MODEL
from .ollama import Ollama, OllamaError

# The ways a task can be done, in the order they are tried.
DOCUMENTS, WEB, TEXT = "documents", "web", "text"
# What the window is told. Every one carries the run it is about.
QUEUED, STARTED, STEP, APPROVAL, WORDS, FINISHED, FAILED, STOPPED = (
    "Queued", "Started", "Step", "Approval", "Text", "Finished", "Failed", "Stopped")

TOP_PASSAGES = 6  # more than a chat question gets: a task often wants several facts at once
NOTE_CHARS = 2000
# The stages of a run, as the window may name them before they are reached. Which of them
# a run goes through is decided here, in code, from what the task is and was given
# (_plan); a stage is only ever told as reached by a step that really happened in it.
GIVEN, FOLDER, FIND, SEARCH, PAGES, WRITE, QUEUE = "given", "folder", "find", "search", "pages", "write", "queue"
STAGES = {GIVEN: "Read what goes with the task", FOLDER: "Read the folder's documents", FIND: "Find the passages that matter",
          SEARCH: "Search the web", PAGES: "Open the pages and note what each says", WRITE: "Write the answer"}
FEEDS = {research.WEATHER: "Ask a weather service", research.PRICE: "Ask a price service"}  # one number from one service: no pages to open
MAX_TOLD = 40        # of a folder's file names told with a step; the rest are counted
EXCERPT_CHARS = 220  # of a passage told as found
MAX_RESULTS_TOLD = 8
MATERIAL_CHARS = 4000  # of a file or a passage, kept with a result so the two can be read side by side
MODEL_NAME = "the built-in model"
NO_OLLAMA = "Ollama, the program that runs the model, isn't running. Open the Ollama app."
NO_MODEL = "The built-in model isn't set up yet. Open Noir once and it sets itself up."
WENT_WRONG = "Something went wrong on my side"
HOW_TO_ANSWER = ("You are given a task. Do it, and reply with the result only, in plain words: no greeting, no "
                 "account of what you did, no offer of more. If it can't be done from what you were given, say "
                 "in one sentence what is missing. Never make up a fact, a number or a source.")
FROM_EXCERPTS = ("Do the task using only the numbered excerpts from the person's own files below.\n"
                 "- If the excerpts do not hold what the task needs, say what you could not find. Never guess.\n"
                 "- Do every part of the task, in plain words, as short as it can be.\n"
                 "- Answer in the language the task is written in.\n"
                 "- Put the numbers of the excerpts you used in \"used\", never in the answer text.")
# A task for the web. What went wrong before (2 Dec 2026, "Find the most recent news about AI."):
# the whole sentence went to the search engine, which answered with six index pages (a news
# site's AI section, Google News) whose snippets describe the site; only the first two were
# opened, one refused and the other was 2,000 characters of JavaScript; the model was given
# titles and snippets with no dates and no addresses, was asked for no report, and wrote that
# it had been given JavaScript; and the step said "Read 6 results" of results nobody had read.
# So now: the model writes one short search from the task's words and code checks it; code
# picks which results to open and opens them; the model notes what one page says, one page at
# a time, and code drops a line with a number that page doesn't hold; the model answers from
# those notes; and the report under its answer is written by code from what really happened:
# each page's own title, the day the page itself says it was published or "no date given",
# whether it was read or is only the search engine's snippet, the notes, and its address.
QUERY_NOTE = ("Today is {today}. Turn the task into ONE short search query for a search engine: the subject's key words only, "
              "no instruction words like find, search, sum up, tell me. Anything current means {year}. Say also whether the task asks for news.")
QUERY_SCHEMA = {"type": "object", "properties": {"query": {"type": "string"}, "news": {"type": "boolean"}}, "required": ["query", "news"]}
MAX_QUERY_CHARS, MAX_QUERY_WORDS = 100, 12
# Words that ask for what happened lately: a news search goes with the web search, and the report is newest first.
NEWS_WORDS = re.compile(r"\b(news|headlines?|announc(e|ed|es|ing|ements?)|latest|most recent|recent(ly)?|this (week|month)|today|yesterday"
                        r"|breaking|just (released|launched|announced))\b|뉴스|소식|최신|발표", re.IGNORECASE)
# Left out of the search sent to the news search: with "December 2026" in it, it answered with
# market round-ups that had the date in their titles; without, with the day's own headlines.
DATE_WORDS = re.compile(r"\b20\d\d-\d\d-\d\d\b|\b(january|february|march|april|may|june|july|august|september|october|november|december|20\d\d)\b"
                        r"|20\d\d년|\d{1,2}월|\d{1,2}일", re.IGNORECASE)
SEARCH_AGAIN_SECONDS = 1.5  # the free search answers "no results" to a search it answers a moment later
WEB_RESULTS = 10   # asked of the search engine
WEB_PICKS = 5      # pages opened for one task, one from a site
WEB_SPARES = 2     # opened as well when fewer than WEB_ENOUGH of those could be read
WEB_ENOUGH = 3
NOTE_LINES = researcher.SUMMARY_LINES
LINE_CHARS = 220   # of one noted line
NOTE_TOKENS = 500  # the most the model may write about one page: asked for six lines of a page that is a list, it wrote 1,798 tokens in 10 seconds
# Room in the model's 4,096 tokens, by an estimate that errs high: 0.34 of a token for a plain
# letter (measured up to 0.33 on news pages full of figures) and 1 for any other (0.74 for
# Japanese). A page in Japanese cut by letters alone would have been 3,300 tokens of the room.
PLAIN_TOKENS, OTHER_TOKENS = 0.34, 1.0
PAGE_TOKENS = 2200   # one page, beside the note, the task's words and what is written
NOTES_TOKENS = 1800  # all the notes together, for the answer
ASK_CHARS = 600      # of the task's words, beside one page
# How far back "recent" reaches, by the task's own words: a page that says it is older is left
# out of the answer and listed after the others, said to be older. In the first run of "What
# have AI companies announced this week?" an article of nine weeks before was part of the answer.
RECENT = ((re.compile(r"\b(today|yesterday|tonight)\b|오늘|어제", re.IGNORECASE), 3),
          (re.compile(r"\b(this|past|last) week\b|이번 ?주", re.IGNORECASE), 8))
RECENT_DAYS = 31
OLDER = "older than the task asks for, so left out of the answer"
NOTHING_NEWER = "Nothing newer was found: every page with a date is older than the task asks for."
SNIPPETS_TOLD = 3  # results that could not be opened, listed with the search engine's own words and said to be that
PAGE_EXCERPT = 1200  # of a page's words kept with its source, so a review can see what was read
OPEN_WAIT = research.PAGE_TIMEOUT + 3
# The answer is a form, not free writing: at most five points, each naming the notes it rests
# on, and code writes them out with each point's sites. Written freely from the same notes
# (3 Dec 2026, eight tasks) the model one time in three copied every note out again, 600
# tokens of what is listed right under it, ended with its own list of "Sources", and in a
# summary put one page's finding under another's subject. The form gave five points both
# times of two for every task, each close to its note's own words, in about 1.5 seconds.
FROM_NOTES = ("Do the task using only the numbered notes below. {what}\n"
              "- Fill the form: at most five points, the ones that matter most for the task, each one short sentence in plain words.\n"
              "- With each point give the numbers of the notes it comes from.\n"
              "- Say only what the notes say. Never add a fact, a number, a name or a date from memory.\n"
              "- In \"missing\", say in one sentence what the task asks for that the notes do not hold, or leave it empty.\n"
              "- Write in the language the task is written in.")
NOTES_ARE = "They were taken just now from web pages that were opened."
SNIPPETS_ARE = "They are search results' own short descriptions: none of the pages behind them could be read."
MAX_POINTS = 5
POINT_CHARS = 320
MISSING_LABEL = re.compile(r"^\s*missing\s*[:\-]\s*", re.IGNORECASE)  # the form's other field, where a model writes it at the head of a point
NONE_OPENED = "None of the pages could be opened, so this rests only on the search results' own short descriptions."
NOTHING_SAID = "The pages that could be opened said nothing about this, so this rests only on the search results' own short descriptions."
SOURCES_HEAD = "## Sources, and what each says"
# What goes with a task. A note used to be cut at 2,000 characters where a file got 5,000, and
# a text pasted into a request becomes a note from 1,500, so a pasted report of 9,000
# characters was summed up from its first fifth with nothing said (3 Dec 2026). Measured that
# day with a made-up report with a fact in every paragraph: at 5,200 characters the built-in
# model summed up every paragraph and gave the whole text back corrected (1,306 tokens read,
# 1,208 written); at 6,500 its correction came back 840 characters short. So a note gets what
# a file gets, all of it together stays inside the room by the estimate above (a text in
# Korean of 5,000 characters would be more than the model can hold), and what was cut is said
# on the run's record and in the first lines of the result.
GIVEN_CHARS = MAX_CHARS_PER_FILE
GIVEN_TOKENS = 2400
LEAST_READ = 200  # characters: with less room than this left, a text is said to be unread, not read
CUT_SHORT = "Only the first part of {name} was read: about {read} of its {whole} words. The rest is more than the built-in model can take in at once, so what follows covers that part only."
CUT_UNCOUNTED = "Only the first part of {name} was read, about {read} words: the rest is more than the built-in model can take in at once, so what follows covers that part only."
NOT_READ = "{name} was not read: what came before it filled the room the built-in model has."
# A folder's documents. The search is right for a question and wrong for a task about the
# documents themselves: "Compare these research papers." found one passage of one paper and
# answered that there was no second paper; "Sum up each document in one line." got two of
# three files and summed up two, with nothing said (3 Dec 2026). So a folder short enough to
# read whole is read whole; and for a longer one, when the task's words speak of all of it
# (WHOLE), the files share the room evenly: each gets its start, which says what it is, then
# the passage the search found in it where that is another, then more from its start while
# its share lasts. Six search hits with the start of one more file had the model sum up one
# file of ten, and one passage a file, the search's where it had one, gave "no percentage
# given" for the five files whose passage came from their middle; with the start of each, all
# ten lines were right. The result says first that only a part of each was read, and how
# many files there was no room for at all (FILE_SHARE is the least worth giving one).
DOCS_TOKENS = 2200
FILE_SHARE = 130
WHOLE = re.compile(r"\b(each|every|all|both|compare|comparison|across|these|the (two|three|four|documents?|papers?|files?|studies|reports?|folder))\b", re.IGNORECASE)
PART_OF_EACH = "Only a part of each of the {files} files in {place} was read, about {words} words of each: together they are more than the built-in model can read at once."
SOME_FILES = ("Only a part of {covered} of the {files} files in {place} was read, about {words} words of each: together they are more than the built-in model can read at once. "
              "The other {rest} were not read.")
WHY_NOT_OPENED = {research.BLOCKED: "the site refused", research.EMPTY: "the page came back without its words",
                  research.SKIPPED: "a file or a video, not a page", research.UNREACHED: "no answer in time"}
A_NUMBER = re.compile(r"\d[\d,.]*\d")  # two digits or more: a count, a year, an amount. One digit alone is too often a list's own numbering
A_LINK = re.compile(r"https?://[^\s)>\]]+")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


# Why an agent can't be started, by what it can do. Said to the user as it is.
NOT_YET = {
    "sort_files": "Sorting files works on a folder as files arrive. Starting that from a task isn't connected yet.",
    "note_files": "Writing notes about files works on a folder as files arrive. Starting that from a task isn't connected yet.",
    "highlight": "It works on what you highlight in other programs, not on tasks.",
    "research": "Research in several steps isn't connected to tasks yet. Give it \"Look things up on the web\" for one lookup.",
}


class _Stop(Exception):
    """The user stopped it, or said no."""


class _Cant(Exception):
    """It can't go on, for a reason the user is told as it is."""


class _Run:
    def __init__(self, brief: dict):
        self.id = str(brief.get("run", ""))
        self.brief = brief
        self.stopped = threading.Event()
        self.answered = threading.Event()
        self.yes = False
        self.thread: threading.Thread | None = None
        self.given = ""  # the notes and files that were read, for the model
        self.material: list[dict] = []  # the same, piece by piece, for the person reviewing the result
        self.began = 0.0  # when the work itself began: after any yes it had to wait for
        self.said = ""  # what this run will not do, when it was started under a caution: told as its first step
        self.cut: list[str] = []  # what was read only in part, each as a sentence for the result's first lines


def _agent(brief: dict) -> dict:
    return brief.get("agent") or {}


def _words(brief: dict) -> str:
    task = brief.get("task") or {}
    return "\n".join(part.strip() for part in (task.get("title", ""), task.get("description", "")) if part and part.strip())


# Whether an agent can do a task, before anything starts. Asked by the window while a task
# is being written (which agent to suggest, and why another can't), and asked again by
# start(), so a task never runs as something its agent can't do.
YES, CAUTION, NO = "yes", "caution", "no"
# Words that ask for the web in so many words. Only these stop an agent that can't search:
# research.wants_lookup is right for a question in the chat and far too eager for a task
# ("rewrite this email about today's meeting" needs no search), so what it finds is only said.
ASKS_THE_WEB = re.compile(
    r"\b(search (the )?(web|internet|online)|web search|(on|from|across) the (web|internet)|look(ed)? (\w+ ){0,3}up"
    r"|google (it|this|that|them|for)|find (\w+ ){0,6}online|browse the)\b", re.IGNORECASE)
# A task to rework a text (REWORKS) that speaks of that text as given (POINTS_AT), with nothing
# attached. "Rewrite this email to sound more professional." with no email came back as a
# made-up email about a project timeline, "[Recipient Name]" and all (3 Dec 2026): the same
# thing a missing file once did, and telling the model what it had not been given did not stop
# that either. So code looks. One short line with no colon holds no text and is refused before
# it starts (fit, which asks no model). Anything longer may hold the text after the request, and
# there the model copies out the words to be worked on as a form (TEXT_THERE), and code checks
# that what it copied is really in the task: asked for a plain yes or no it said no to ten of
# twelve tasks that held their text; copying, it was right for 69 of 72 (24 tasks, three times
# each), and its three misses let a task run that had no text, never the other way round.
REWORKS = re.compile(r"^\W*(please |can you |could you |kindly )*(rewrite|reword|rephrase|tighten|shorten|condense|trim|summari[sz]e|sum up|improve|polish|proofread|edit"
                     r"|fix|correct|clean up|simplify|translate|check"
                     # "make" only as in "make this email friendlier": "make my resume" asks for one to be written
                     r"|make\b(?=.*\b(more|less|sound|read|shorter|longer|clearer|simpler|friendlier|politer|\w+er)\b))\b", re.IGNORECASE)
POINTS_AT = re.compile(r"\b(this|these|the (attached|following|above|below|pasted)|my)\s+(\w+\s+){0,2}?(e-?mails?|texts?|notes?|paragraphs?|introductions?|intro|essays?|documents?"
                       r"|drafts?|articles?|letters?|messages?|reports?|posts?|sentences?|papers?|files?|summary|abstract|bio|cv|resume|cover letter|speech|story|copy|writing)\b",
                       re.IGNORECASE)
REWORKS_KO = re.compile(r"고쳐|고치|다듬|요약|번역|바꿔|바꾸|수정|교정")  # the same in Korean, where the verb comes last
BARE_WORDS = 14     # a request this short, on one line with no colon, holds no text to work on
THERE_WORDS = 120   # past this many words the text is plainly there, and nobody is asked
TEXT_THERE = ("A task was written for an assistant that works on text. Split the task in two. \"instructions\": what to do and how (the request, a length, a tone, a format, "
              "a language, who it is for). \"text\": the words to be worked on, copied exactly as they are written in the task. If the task holds only instructions and the "
              "text to work on is not written in it, leave \"text\" empty.")
TEXT_THERE_SCHEMA = {"type": "object", "properties": {"instructions": {"type": "string"}, "text": {"type": "string"}}, "required": ["instructions", "text"]}
NO_TEXT_GIVEN = "This speaks of \u201c{what}\u201d, and no text came with the task. Paste the text into the task, or attach it as a note or a file."
WHY_FITS = {TEXT: "It works on text you give it, on this computer.",
            DOCUMENTS: "It reads folders of documents and names the file each point came from.",
            WEB: "It searches the web and names its sources."}


def _way(brief: dict) -> tuple[str, str]:
    """Which of the agent's capabilities does this task, or why none can: decided from
    what it can do and what it was given, never by asking a model."""
    agent = _agent(brief)
    name = agent.get("name") or "It"
    can = [key for key in agent.get("capabilities") or []]
    if not _words(brief):
        return "", "The task has no words yet. Give it a title."
    if not can:
        return "", f"{name} has no capabilities yet. Edit it and choose what it can do."
    if DOCUMENTS in can and _given(brief, "folder"):
        return DOCUMENTS, ""
    # Asked for the web in so many words, an agent that can search does: "search the web for
    # reviews of ..." holds none of the words wants_lookup goes by, and was answered from memory.
    if WEB in can and (TEXT not in can or research.wants_lookup(_words(brief)) or ASKS_THE_WEB.search(_words(brief))):
        return WEB, ""
    if TEXT in can:
        return TEXT, ""
    if DOCUMENTS in can:
        return "", f"{name} answers from a folder of documents. Attach a folder to the task, and give {name} access to it."
    return "", next((NOT_YET[key] for key in can if key in NOT_YET), f"{name} can't be started from a task yet.")


def _points_at(brief: dict) -> str:
    """The text a task says it was given ("this email"), when it is a task to rework one and
    nothing goes with it; else nothing. Not asked of a result sent back: that one is the text."""
    words = _words(brief)
    if brief.get("resources") or (brief.get("note") or "").strip() or not REWORKS.match(words):
        return ""
    found = POINTS_AT.search(words)
    return " ".join(found.group(0).split()) if found else ""


def _bare(words: str) -> bool:
    """One short line with no colon and no quotation: a request, with no text in it."""
    return "\n" not in words.strip() and not re.search(r"[:\"\u201c\u2018]", words) and len(words.split()) <= BARE_WORDS


def fit(brief: dict) -> dict:
    """Can this agent do this task, with what goes with it? `fit` is YES, CAUTION (it can
    start, and `why` is what it will not do) or NO (it can't, and `why` says so); `way` is
    the capability that would do it; `needs` is the capability the task calls for when
    this agent lacks it, so another agent can be suggested; `line` is `why` in a few words,
    for a list of agents; `said` is one line for the run's own record when it starts
    under a caution. Code decides all of it."""
    agent = _agent(brief)
    name = agent.get("name") or "It"
    can = [key for key in agent.get("capabilities") or [] if key in (TEXT, DOCUMENTS, WEB)]
    words = _words(brief)
    folders = [one for one in brief.get("resources") or [] if one.get("kind") == "folder"]
    explicit, soft = bool(ASKS_THE_WEB.search(words)), bool(research.wants_lookup(words))
    asked = WEB if explicit else DOCUMENTS if folders else TEXT  # what the task itself calls for
    no = lambda why, needs="", line="": {"fit": NO, "way": "", "why": why, "line": line or why, "needs": needs, "said": ""}  # noqa: E731
    way, why = _way(brief)
    if why:
        only_folders = can == [DOCUMENTS] and not folders
        return no(why, asked if words and asked not in can else "","It answers from a folder of documents, and no folder goes with this." if only_folders else "")
    unreadable = _unreadable(brief, way)
    if unreadable:
        blind = folders and DOCUMENTS not in can
        return no(unreadable, DOCUMENTS if blind else "", "It can't read a folder of documents." if blind else "")
    # Of an agent that only searches too, unless the words ask for the web: the Brief offered
    # "Give it to Web Scout" for an email to rewrite, which would have searched for those words.
    if (way == TEXT or (way == WEB and not explicit)) and (what := _points_at(brief)) and _bare(words):
        return no(NO_TEXT_GIVEN.format(what=what), "", "It speaks of a text, and none goes with it.")
    if explicit and WEB not in can:
        return no(f"This asks for a search of the web, and {name} can't search. It would answer from what it already holds, which may be out of date or made up.", WEB,
                  "This asks for a search of the web, and it can't search.")
    # An agent that only searches fits a task that asks for the web, or one about something
    # current with nothing of the user's attached. With a text or file to work on, a word
    # like "today" in the request makes it no search: it was suggested first for
    # "rewrite this email about today's meeting", ahead of the agent that rewrites.
    worked_on = bool(brief.get("resources"))
    if way == WEB and TEXT not in can and not explicit and (worked_on or not soft):
        return {"fit": CAUTION, "way": way, "needs": TEXT, "said": "Searching the web for the task's words: that is all it can do", "line": "It only searches the web, so it would search for these words.",
                "why": f"{name} only searches the web, so it would search for these words. For work on text or files of your own, another agent fits better."}
    # The same holds the other way round: an agent that can't search is cautioned about a task
    # on something current only when nothing goes with it. Seen in the real window, a pasted
    # email about "today's meeting" to shorten came with a warning about up-to-date information.
    # Nor about a task to rework words that are in the task itself: "make this more polite:
    # I can't come tomorrow" was warned about up-to-date information for its "tomorrow".
    reworks_its_own = bool(REWORKS.match(words) or REWORKS_KO.search(words)) and not _bare(words)
    if way != WEB and soft and WEB not in can and not worked_on and not reworks_its_own:
        return {"fit": CAUTION, "way": way, "needs": WEB, "said": "Working only from what it was given: it can't search the web", "line": "It can't search the web, so it will work only from what you give it.",
                "why": f"This may call for up-to-date information. {name} can't search the web, so it will work only from what you give it."}
    return {"fit": YES, "way": way, "why": WHY_FITS[way], "line": WHY_FITS[way], "needs": "", "said": ""}


def _given(brief: dict, kind: str | None = None) -> list[dict]:
    """What goes with the task and the agent may use. Access is given per Space, by the user."""
    return [one for one in brief.get("resources") or [] if one.get("allowed") and (kind is None or one.get("kind") == kind)]


def _unreadable(brief: dict, way: str) -> str:
    """Why this task can't start as it is: the first thing that goes with it and can't be
    read, and what to do about it. Nothing to say means everything attached can be read."""
    agent = _agent(brief).get("name") or "the agent"
    found = []
    for one in brief.get("resources") or []:
        name, kind, where = one.get("name") or "A resource", one.get("kind"), (one.get("where") or "").strip()
        if not one.get("allowed"):
            found.append(f"{name} goes with this task, and {agent} has no access to it in this Space. Give {agent} access to it, or detach it from the task.")
        elif kind == "file" and not Path(where).is_file():
            found.append(f"{name} goes with this task, and there is no file there. Point it at the file, or detach it from the task.")
        elif kind == "folder" and way != DOCUMENTS:
            found.append(f"{name} is a folder, and reading one takes the capability \u201cAnswer from a folder of documents\u201d. Give {agent} that, or detach it from the task.")
        elif kind == "folder" and not Path(where).is_dir():
            found.append(f"{name} goes with this task, and there is no folder there. Point it at the folder, or detach it from the task.")
        elif kind == "link":
            found.append(f"{name} is a link, and links aren't opened from a task yet. Detach it from the task.")
    more = f" ({len(found) - 1} more of what goes with it can't be read either.)" if len(found) > 1 else ""
    return found[0] + more if found else ""


def _day_words(day: str) -> str:
    """2026-12-01 as people write it: 1 December 2026."""
    year, month, date = day.split("-")
    return f"{int(date)} {MONTHS[int(month) - 1]} {year}"


def _digits(text: str) -> str:
    return text.replace(",", "")


def _unfounded(text: str, basis: str) -> list[str]:
    """The numbers in a text that what it was written from doesn't hold."""
    held = _digits(basis)
    return [number for number in A_NUMBER.findall(text) if _digits(number).rstrip(".") not in held]


def _tokens(text: str) -> float:
    plain = sum(1 for letter in text if letter.isascii())
    return plain * PLAIN_TOKENS + (len(text) - plain) * OTHER_TOKENS


def _fitting(text: str, room: float) -> str:
    """The start of a text that fits in so many of the model's tokens, by the estimate above."""
    for at, letter in enumerate(text):
        room -= PLAIN_TOKENS if letter.isascii() else OTHER_TOKENS
        if room < 0:
            return text[:at]
    return text


def _reach(ask: str) -> int:
    """How many days back the task's own words reach, for a task that asks for what is recent."""
    return next((days for words, days in RECENT if words.search(ask)), RECENT_DAYS)


def _query(filled: dict, ask: str) -> str:
    """The search the model wrote, if it is one: short, and about the task (it shares a word
    with it). Otherwise the task's own first line, as before: what leaves this computer is
    never more than the task's words."""
    plain = " ".join(ask.split())[:MAX_QUERY_CHARS * 2]
    query = " ".join(str((filled or {}).get("query") or "").replace('"', " ").split())
    shared = sources.words_of(query) & sources.words_of(ask)
    if not query or len(query) > MAX_QUERY_CHARS or len(query.split()) > MAX_QUERY_WORDS or not shared:
        return plain
    return query


def _noted(summary: str, page_text: str) -> tuple[list[str], int]:
    """A page's notes as short lines, and how many were left out because they give a number
    the page doesn't: a made-up figure in a note would be repeated as the page's own."""
    if "NOTHING RELEVANT" in summary.upper():
        return [], 0
    lines, dropped = [], 0
    for raw in summary.splitlines():
        line = re.sub(r"^\s*(?:[-*\u2022]|\d+[.)])\s*", "", raw).replace("**", "").strip()
        if len(line) < 12:
            continue
        if _unfounded(line, page_text):
            dropped += 1
            continue
        lines.append(line[:LINE_CHARS])
    return lines[:NOTE_LINES], dropped


def _points(filled: dict, notes: list[str], sites: list[str]) -> tuple[list[str], int]:
    """The form's points as lines, each with the sites of the notes it names, written here
    and not by the model. A point is left out when it names no note, or gives a number that
    the notes it names don't hold; how many were is told as a step."""
    lines, dropped = [], 0
    for point in ((filled or {}).get("points") or [])[:MAX_POINTS]:
        point = point if isinstance(point, dict) else {}
        says = " ".join(A_LINK.sub("", str(point.get("says") or "")).split())[:POINT_CHARS]
        named = sorted({number for number in point.get("from") or [] if isinstance(number, int) and 1 <= number <= len(notes)})
        if len(says) < 8:
            continue
        if not named or _unfounded(says, " ".join(notes[number - 1] for number in named)):
            dropped += 1
            continue
        lines.append(f"- {says} ({'; '.join(dict.fromkeys(sites[number - 1] for number in named))})")
    return lines, dropped


class _Found:
    """One search result as far as it was followed: picked or not, opened or not, noted or not."""

    def __init__(self, row: dict, site: str):
        self.url, self.site = row.get("href") or "", site
        self.title = " ".join((row.get("title") or "").split()) or site
        self.snippet = " ".join((row.get("body") or "").split())
        self.opened: research.Opened | None = None
        self.lines: list[str] = []
        self.older = False  # it says it is older than the task asks for

    @property
    def read(self) -> bool:
        return bool(self.opened and self.opened.read)

    @property
    def day(self) -> tuple[str, str]:
        """The day the page itself says it was published or last changed, and which of the two."""
        return (self.opened.date, self.opened.dated) if self.opened and self.opened.date else ("", "")

    def dated(self) -> str:
        day, which = self.day
        if not day:
            return "no date found on the page" if self.read else "no date: the page was not opened"
        return f"{which} {_day_words(day)}"

    def how(self) -> str:
        if self.read:
            return "read from the page" + (f" \u00b7 {OLDER}" if self.older else "")
        why = WHY_NOT_OPENED.get(self.opened.state if self.opened else research.UNREACHED, "it could not be opened")
        return f"not opened ({why}): only the search result's own words"

    def went(self) -> str:
        """How it went, for the step that lists the pages: one short line, true to what came back."""
        if not self.read:
            return "not opened: " + WHY_NOT_OPENED.get(self.opened.state if self.opened else research.UNREACHED, "it could not be opened")
        count = f"{len(self.lines)} {'line' if len(self.lines) == 1 else 'lines'} noted" if self.lines else "read: nothing about the task"
        return " · ".join(part for part in (self.dated() if self.day[0] else "", "read: older than the task asks for" if self.older else count) if part)

    def entry(self) -> str:
        """Its part of the report, every word of it from what really came back."""
        body = [f"- {line}" for line in self.lines] if self.read else ([f"\u201c{self.snippet[:research.SNIPPET_CHARS]}\u201d"] if self.snippet else [])
        return "\n".join([f"### {self.title}", f"{self.site} \u00b7 {self.dated()} \u00b7 {self.how()}", *body, self.url])

    def source(self) -> dict:
        day, whose = self.day
        return {"path": self.url, "quote": self.title, "site": self.site, "read": self.read, "date": day, "dated": whose,
                "note": f"{self.dated()} \u00b7 {self.how()}", "excerpt": (self.opened.text[:PAGE_EXCERPT] if self.read else self.snippet)}


class Runtime:
    """Does tasks, one at a time (the model answers one thing at a time), and tells the
    window what happens. tell is called from the thread a task runs on."""

    def __init__(self, tell: Callable[[dict], None], ollama: Ollama | None = None, model: str = NOIR_MODEL,
                 look_up=research.look_up, web_allowed=research.allowed, web=research):
        self.tell = tell
        self.ollama = ollama or Ollama()
        self.model = model
        self.look_up = look_up  # the weather and prices: one number from one service
        self.web_allowed = web_allowed
        self.web = web  # the search itself: its search, news, open_page and searching
        self.runs: dict[str, _Run] = {}
        self._turn = threading.Lock()
        self._indexes: dict[str, tuple[str, files.SearchIndex]] = {}

    # ------------------------------------------------------------ what the window asks

    def state(self) -> dict:
        """Whether a task can be started at all, and why not, in words for the user."""
        try:
            if not self.ollama.is_running():
                return {"connected": False, "why": NO_OLLAMA, "model": ""}
            if not self.ollama.has_model(self.model):
                return {"connected": False, "why": NO_MODEL, "model": ""}
        except OllamaError as error:
            return {"connected": False, "why": str(error), "model": ""}
        return {"connected": True, "why": "", "model": MODEL_NAME}

    def way(self, brief: dict) -> tuple[str, str]:
        """Which of the agent's capabilities does this task, or why none can."""
        return _way(brief)

    def start(self, brief: dict) -> dict:
        state = self.state()
        if not state["connected"]:
            return {"ok": False, "why": state["why"]}
        # The same answer the window was given while the task was written: a task its agent
        # can't do is refused here, wherever it was started from, and never run as something else.
        verdict = fit(brief)
        if verdict["fit"] == NO:
            return {"ok": False, "why": verdict["why"]}
        way = verdict["way"]
        run = _Run(brief)
        run.said = verdict["said"]
        if not run.id or run.id in self.runs:
            return {"ok": False, "why": f"{WENT_WRONG}: that run is already going."}
        self.runs[run.id] = run
        run.thread = threading.Thread(target=self._work, args=(run, way), name=f"task-{run.id}", daemon=True)
        run.thread.start()
        return {"ok": True, "way": way}

    def answer(self, run_id: str, yes: bool) -> None:
        run = self.runs.get(run_id)
        if run:
            run.yes = bool(yes)
            run.answered.set()

    def stop(self, run_id: str) -> None:
        run = self.runs.get(run_id)
        if run:
            run.stopped.set()
            run.answered.set()  # a run waiting for a yes is let go as well

    # ------------------------------------------------------------ one task

    def _say(self, run: _Run, kind: str, **more) -> None:
        if run.began:  # how far into the work this is, by this side's clock: the window adds nothing to it
            more.setdefault("at", round(time.time() - run.began, 2))
        self.tell({"type": kind, "run": run.id, **more})

    def _step(self, run: _Run, text: str, stage: str = "", detail: dict | None = None) -> None:
        """One thing that is happening now or has just happened, the stage it belongs to,
        and what it read or found there, if anything."""
        if run.stopped.is_set():
            raise _Stop
        self._say(run, STEP, text=text, **({"stage": stage} if stage else {}), **({"detail": detail} if detail else {}))

    def _plan(self, run: _Run, way: str) -> list[dict]:
        """The stages this run will go through, in order. Waiting its turn for the model is
        not here: it is told if it happens."""
        given = any(one.get("kind") in ("note", "file") for one in run.brief.get("resources") or [])
        feed = FEEDS.get(research.wants_lookup(_words(run.brief)) or "") if way == WEB else None
        keys = ([GIVEN] if given else []) + {DOCUMENTS: [FOLDER, FIND, WRITE], WEB: [SEARCH, WRITE] if feed else [SEARCH, PAGES, WRITE], TEXT: [WRITE]}[way]
        return [{"key": key, "label": feed if feed and key == SEARCH else STAGES[key]} for key in keys]

    def _ask(self, run: _Run, text: str, detail: str, yes: str) -> None:
        """Wait for a yes. A no, or Stop, ends the run with nothing more done."""
        run.answered.clear()
        self._say(run, APPROVAL, text=text, detail=detail, yes=yes, no="Cancel")
        run.answered.wait()
        if run.stopped.is_set() or not run.yes:
            raise _Stop

    def _work(self, run: _Run, way: str) -> None:
        agent = _agent(run.brief)
        try:
            # What leaves this computer is asked about unless this agent works on its own
            # and the user has already said yes to looking things up; "ask me first"
            # agents ask before anything at all.
            web = way == WEB
            asks = agent.get("execution") == "ask"
            if asks or (web and not (agent.get("execution") == "auto" and self.web_allowed())):
                plan = {DOCUMENTS: "It will read the folders it was given and answer on this computer.",
                        TEXT: "It will work from what it was given, on this computer.",
                        WEB: "It will search the web: a short search made from the task's words goes to a search engine, and the pages it finds are opened. Nothing else leaves this computer."}[way]
                self._ask(run, "Search the web for this?" if web and not asks else "Start this task?", plan, "Search" if web and not asks else "Go ahead")
            run.began = time.time()  # the time a run took is the time it worked, not the time it waited for a yes
            self._say(run, STARTED, way=way, model=MODEL_NAME, stages=self._plan(run, way))
            if run.said:  # never silently: what it can't do for this task is on its record
                self._step(run, run.said)
            self._gather(run)
            if not self._turn.acquire(blocking=False):
                self._say(run, QUEUED, text="Waiting for the model: another task is using it", stage=QUEUE)
                while not self._turn.acquire(timeout=0.2):
                    if run.stopped.is_set():
                        raise _Stop
            try:
                if run.stopped.is_set():
                    raise _Stop
                text, sources = {DOCUMENTS: self._from_documents, WEB: self._from_web, TEXT: self._from_text}[way](run)
            finally:
                self._turn.release()
            if run.stopped.is_set():
                raise _Stop
            if run.cut:  # in code's words, first: a result that covers a part must not read as the whole
                text = "\n".join(run.cut) + "\n\n" + text
            # With the result goes what it was read from, as it was read: a review needs both side by side.
            self._say(run, FINISHED, text=text, sources=sources, material=run.material, seconds=round(time.time() - run.began, 1), model=MODEL_NAME)
        except _Stop:
            self._say(run, STOPPED)
        except _Cant as error:
            self._say(run, FAILED, text=str(error))
        except OllamaError as error:
            self._say(run, FAILED, text=str(error))
        except LookupError:
            self._say(run, FAILED, text="The search found nothing to read. Try again in a moment, or word the task differently.")
        except Exception as error:  # whatever it was, the window must hear that the run is over
            self._say(run, FAILED, text=f"{WENT_WRONG} ({type(error).__name__}).")
        finally:
            self.runs.pop(run.id, None)

    def _gather(self, run: _Run) -> None:
        """Read the notes and files that go with the task, cut to what a small model can
        hold, before any model is asked. start() has already seen that each is there and
        allowed; a file that turns out to hold no words that can be read ends the run."""
        parts, room, tokens = [], MAX_CHARS, float(GIVEN_TOKENS)
        count = lambda text: len(text.split())  # noqa: E731

        def fitted(whole: str) -> str:
            """As much of it as there is room for, ending at the end of a word."""
            piece = _fitting(whole[:max(0, min(GIVEN_CHARS, room))], max(tokens, 0.0))
            if len(piece) < len(whole) and piece and not whole[len(piece)].isspace():
                piece = piece[:max(piece.rfind(" "), piece.rfind("\n"), 0)] or piece
            return piece.rstrip()

        for one in run.brief.get("resources") or []:
            name, kind, where = one.get("name") or "a resource", one.get("kind"), (one.get("where") or "").strip()
            if kind not in ("note", "file") or (kind == "note" and not where):
                continue
            head, whole, total = f"--- {name} (a note) ---", where, 0
            if kind == "file":
                read = read_attachments([where])
                if not read.context:
                    raise _Cant(f"{name} has no words that can be read (a picture, a scan, or a kind of file Noir can't open). Detach it from the task, or attach one it can read.")
                head, _, whole = read.context.split("\n\n", 1)[-1].partition("\n")  # its own heading line, then its words
                if whole.endswith(REST_LEFT_OUT):  # longer than is ever read: how long, the file itself says
                    whole = whole[:-len(REST_LEFT_OUT)]
                    try:
                        total = sum(count(text) for _, text in files.read_pages(Path(where)))
                    except Exception:
                        total = -1
            piece = fitted(whole)
            cut = len(piece) < len(whole) or bool(total)
            if not piece or (cut and len(piece) < LEAST_READ):  # a few words of it would be called reading it
                run.cut.append(NOT_READ.format(name=name))
                self._step(run, f"Left {name} unread: what came before it filled the room the built-in model has", GIVEN)
                continue
            room -= len(piece)
            tokens -= _tokens(piece)
            total = total or (count(whole) if cut else 0)
            if cut:
                run.cut.append((CUT_SHORT if total > 0 else CUT_UNCOUNTED).format(name=name, read=f"{count(piece):,}", whole=f"{total:,}"))
            parts.append(f"{head}\n{piece}")
            run.material.append({"name": name, "kind": kind, "text": (piece if kind == "note" else f"{head}\n{piece}")[:MATERIAL_CHARS], **({"open": where} if kind == "file" else {})})
            said = f"Read the note {name}" if kind == "note" else f"Read {name}"
            if cut:  # said where the work is watched, as well as on the result
                said = f"Read the first {count(piece):,} words of {name}" + (f", of {total:,}" if total > 0 else "") + ": that is what the built-in model has room for"
            self._step(run, said, GIVEN, {"kind": "read", "items": [{"name": name, "what": kind, "words": count(piece)}]})
        run.given = "\n\n".join(parts)

    def _system(self, run: _Run, how: str = HOW_TO_ANSWER, dated: bool = False) -> str:
        agent = _agent(run.brief)
        who = [f"You are {agent.get('name') or 'an assistant'}.", (agent.get("role") or "").strip(), (agent.get("instructions") or "").strip()]
        # The day is a fact it can't know: asked about 2026 in December 2026, it answered that
        # the year had not come yet. It is told only where the task is a question or something
        # to write from nothing. Told it beside a text to rework, the model took the text's
        # "tomorrow" for an errand of its own: "Make this more polite: I can't come to the
        # meeting tomorrow, move it to Thursday." was answered "I am unable to reschedule the
        # meeting for you" two times of five, and never of five without the day (3 Dec 2026).
        who.append(f"Today is {time.strftime('%A')} {_day_words(time.strftime('%Y-%m-%d'))}." if dated else "")
        return "\n".join(part for part in who if part) + "\n\n" + how

    def _after(self, run: _Run) -> str:
        """Sent back: what it wrote before, and what the user wants different."""
        note, before = (run.brief.get("note") or "").strip(), (run.brief.get("before") or "").strip()
        if not note:
            return ""
        before = before.split(SOURCES_HEAD)[0].strip()  # its own words: the list of sources under them was written by code, and is written again
        return (f"\n\nYOUR EARLIER RESULT:\n{before[:NOTE_CHARS]}" if before else "") + f"\n\nWHAT THE PERSON WANTS CHANGED: {note}"

    def _wake(self, run: _Run, stage: str = WRITE) -> bool:
        """Say so when the model has to come into memory first: that wait is real, and silent
        otherwise. It is part of writing, not a stage of its own: the model comes in when it
        is first asked, so told apart it looked done the instant it began (first real run of
        the trail, 2 Dec 2026). Whether it was said."""
        try:
            there = any(str(one.get("name", "")).split(":")[0] == self.model for one in self.ollama.loaded())
        except (AttributeError, OllamaError):
            return False
        if not there:
            self._step(run, "Loading the model into memory", stage)
        return not there

    def _write(self, run: _Run, messages: list[dict]) -> str:
        writing = lambda: self._step(run, "Writing the answer", WRITE, {"kind": "model", "note": MODEL_NAME})  # noqa: E731
        loading = self._wake(run)
        if not loading:
            writing()
        written = []
        chunks = self.ollama.chat(self.model, messages, think=False, options={"temperature": 0.3}, keep_alive=KEEP_ALIVE)
        try:
            for piece in chunks:
                if run.stopped.is_set():
                    raise _Stop
                if loading:  # its first word: only now is it writing, and no longer loading
                    loading = False
                    writing()
                written.append(piece)
                self._say(run, WORDS, text=piece)
        finally:
            close = getattr(chunks, "close", None)
            if close:
                close()  # stopping part-way lets go of the model at once
        return "".join(written).strip()

    def _text_there(self, run: _Run, words: str) -> bool:
        """Whether the words a task is to rework are written in the task: the model copies them
        out, and code looks for what it copied. Empty, or words that are not in the task, means
        they are not there. No answer at all lets the task run."""
        self._wake(run)
        try:
            filled = self._form(TEXT_THERE, "THE TASK:\n" + words, TEXT_THERE_SCHEMA)
        except OllamaError:
            raise
        except Exception:
            return True
        squash = lambda text: " ".join(str(text).split()).lower()  # noqa: E731
        copied = squash(filled.get("text") or "")
        return bool(copied) and copied in squash(words)

    def _from_text(self, run: _Run) -> tuple[str, list[dict]]:
        words = _words(run.brief)
        if not run.given and (what := _points_at(run.brief)) and len(words.split()) <= THERE_WORDS and not self._text_there(run, words):
            raise _Cant(NO_TEXT_GIVEN.format(what=what))
        ask = f"TASK: {_words(run.brief)}" + (f"\n\nWHAT YOU WERE GIVEN:\n{run.given}" if run.given else "") + self._after(run)
        dated = not run.given and not self._after(run) and not (REWORKS.match(words) or REWORKS_KO.search(words))
        return self._write(run, [{"role": "system", "content": self._system(run, dated=dated)}, {"role": "user", "content": ask}]), []

    def _index(self, run: _Run, folder: Path, name: str) -> files.SearchIndex:
        found = files.scan(folder).files
        signature = files.folder_signature(found)
        kept = self._indexes.get(str(folder))
        count = f"{len(found)} {'file' if len(found) == 1 else 'files'}"
        names = [path.relative_to(folder).as_posix() for path in found]
        told = {"kind": "files", "items": names[:MAX_TOLD], "more": max(0, len(names) - MAX_TOLD)}
        if kept and kept[0] == signature:
            # Nothing in the folder has changed since it was last read: say which files the answer rests on all the same.
            self._step(run, f"Using the {count} in {name}, read earlier", FOLDER, told)
            return kept[1]
        self._step(run, f"Reading the {count} in {name}", FOLDER, told)
        passages = []
        for path in found:
            if run.stopped.is_set():
                raise _Stop
            passages += files.passages_of(folder, path)
        index = files.SearchIndex(passages)
        self._indexes[str(folder)] = (signature, index)
        return index

    def _from_documents(self, run: _Run) -> tuple[str, list[dict]]:
        ask = _words(run.brief)
        hits: list[tuple[str, files.Passage]] = []
        everything: list[tuple[str, files.Passage]] = []
        places: dict[str, Path] = {}  # each folder by the name it goes by, so a source can be opened
        for one in _given(run.brief, "folder"):
            folder = Path((one.get("where") or "").strip())
            if folder.is_dir():
                index = self._index(run, folder, one.get("name") or folder.name)
                places[one.get("name") or folder.name] = folder
                everything += [(one.get("name") or folder.name, passage) for passage in index.passages]
                hits += [(one.get("name") or folder.name, passage) for passage in index.search(ask, TOP_PASSAGES)]
        hits = hits[:TOP_PASSAGES]
        of_all = bool(WHOLE.search(ask))  # the task is about the documents themselves, not one thing in them
        if not hits and not (of_all and everything):
            self._step(run, "Found no passage about that", FIND)
            return "I couldn't find anything about that in the folders I was given.", []
        file_of = lambda hit: (hit[0], hit[1].path)  # noqa: E731
        in_all = list(dict.fromkeys(file_of(hit) for hit in everything))
        opening = ""
        if _tokens("\n\n".join(passage.text for _, passage in everything)) <= DOCS_TOKENS:
            hits = everything  # short enough to read whole: nothing rests on which words the task happened to use
        elif of_all:
            found_in = {}  # the passage of each file the search liked best
            for hit in hits:
                found_in.setdefault(file_of(hit), hit)
            room_for = max(1, int(DOCS_TOKENS // FILE_SHARE))
            taken = sorted(list(dict.fromkeys(list(found_in) + in_all))[:room_for], key=in_all.index)  # files the search found first, read in the folder's order
            share = DOCS_TOKENS / len(taken)

            def part(passage: files.Passage, room: float) -> files.Passage:
                piece = _fitting(passage.text, room)
                if len(piece) < len(passage.text) and not passage.text[len(piece)].isspace():
                    piece = piece[:max(piece.rfind(" "), piece.rfind("\n"), 0)] or piece
                return replace(passage, text=piece.rstrip())

            hits = []
            for one in taken:
                # Its start, which says what it is; the passage the search found, where that is another; then on from the start while its share lasts.
                its = [hit for hit in everything if file_of(hit) == one]
                first = [its[0]] + ([found_in[one]] if one in found_in and found_in[one][1] != its[0][1] else [])
                left = share
                for place, (name, passage) in enumerate(first + [hit for hit in its if all(hit[1] != other[1] for other in first)]):
                    cut = part(passage, left / 2 if place == 0 and len(first) == 2 else left)
                    if _tokens(cut.text) < min(FILE_SHARE / 2, _tokens(passage.text)):
                        break
                    hits.append((name, cut))
                    left -= _tokens(cut.text)
            each = sum(len(passage.text.split()) for _, passage in hits) / len(taken)
            said = dict(files=len(in_all), place=", ".join(places), words=f"{max(10, int(round(each, -1))):,}")
            opening = (PART_OF_EACH.format(**said) if len(taken) == len(in_all) else
                       SOME_FILES.format(covered=len(taken), rest=len(in_all) - len(taken), **said))
        else:
            while len(hits) > 1 and _tokens("\n\n".join(passage.text for _, passage in hits)) > DOCS_TOKENS:
                hits.pop()
        named = ", ".join(dict.fromkeys(passage.path for _, passage in hits))
        if hits is everything:
            found = f"Took all of {named}: together they are short enough to read whole"
        elif opening:
            found = (f"Took a part of {'each' if len(taken) == len(in_all) else len(taken)} of the {len(in_all)} files, since the task speaks of all of them: "
                     "together they are too long to read whole")
        else:
            found = f"Found {len(hits)} matching {'passage' if len(hits) == 1 else 'passages'} in {named}"
        self._step(run, found, FIND,
                   {"kind": "passages", "items": [{"file": passage.where(), "text": " ".join(passage.text.split())[:EXCERPT_CHARS]} for _, passage in hits]})
        excerpts = "\n\n".join(f"[{number}] From {passage.where()}:\n{passage.text}" for number, (_, passage) in enumerate(hits, 1))
        schema = {"type": "object", "required": ["answer", "used"],
                  "properties": {"answer": {"type": "string"}, "used": {"type": "array", "items": {"enum": list(range(1, len(hits) + 1))}}}}
        self._wake(run)
        self._step(run, "Writing the answer from them", WRITE, {"kind": "model", "note": MODEL_NAME})
        given = f"\n\nWHAT YOU WERE ALSO GIVEN:\n{run.given}" if run.given else ""
        reply = self.ollama.chat_json(self.model, [{"role": "system", "content": self._system(run, FROM_EXCERPTS) + "\n\n" + excerpts},
                                                   {"role": "user", "content": f"TASK: {ask}" + given + self._after(run)}], schema, think=False)
        answer = clean_answer(reply.get("answer", ""))
        used = sorted({number for number in reply.get("used", []) if isinstance(number, int) and 1 <= number <= len(hits)})
        sources = [{"path": f"{hits[n - 1][0]}: {hits[n - 1][1].where()}", "quote": best_sentence(hits[n - 1][1].text, answer + " " + ask),
                    "open": str(places[hits[n - 1][0]] / hits[n - 1][1].path), "excerpt": hits[n - 1][1].text[:MATERIAL_CHARS]} for n in used]
        self._say(run, WORDS, text=answer)
        return (f"{opening}\n\n{answer}" if opening else answer), sources

    def _form(self, system: str, user: str, schema: dict) -> dict:
        return self.ollama.chat_json(self.model, [{"role": "system", "content": system}, {"role": "user", "content": user}], schema, think=False) or {}

    def _from_feed(self, run: _Run, ask: str, kind: str) -> tuple[str, list[dict]] | None:
        """The weather or a price: one service is asked and the model words its numbers.
        Nothing to say means the service had no answer, and the web is searched instead."""
        self._step(run, FEEDS[kind].replace("Ask a", "Asking a"), SEARCH)
        try:
            found = self.look_up(ask, kind)
        except (requests.RequestException, KeyError, ValueError, TypeError):
            # The service is down, slow, or answered something else. With Open-Meteo's forecast
            # not answering (3 Dec 2026) the task ended "Something went wrong on my side
            # (ReadTimeout)"; the web may still say, and where the answer came from is told.
            self._step(run, f"The {'weather' if kind == research.WEATHER else 'price'} service did not answer: searching the web instead", SEARCH)
            return None
        except LookupError:  # it knows no such place or name: nothing is wrong, and the search below may know
            return None
        if found.kind != kind:
            return None  # it fell back to a search of its own: the search below does that properly
        sources_ = [{"path": source.path, "quote": source.quote} for source in found.sources]
        self._step(run, "Got its answer", SEARCH, {"kind": "results", "items": [{"title": one["quote"] or one["path"], "address": one["path"]} for one in sources_], "more": 0} if sources_ else None)
        message = research.note(found) + f"\n\nTASK: {ask}" + (f"\n\nWHAT YOU WERE ALSO GIVEN:\n{run.given}" if run.given else "") + self._after(run)
        return self._write(run, [{"role": "system", "content": self._system(run)}, {"role": "user", "content": message}]), sources_

    def _search(self, run: _Run, ask: str) -> tuple[str, bool, list[dict]]:
        """The search that is sent, whether news was asked for, and the rows that came back."""
        self._wake(run, SEARCH)
        now = time.localtime()
        try:
            filled = self._form(QUERY_NOTE.format(today=time.strftime("%A %Y-%m-%d", now), year=now.tm_year), ask[:NOTE_CHARS], QUERY_SCHEMA)
        except OllamaError:
            raise
        except Exception:
            filled = {}
        query = _query(filled, ask)
        news = bool(NEWS_WORDS.search(ask))  # decided from the task's words here, not by the model
        self._step(run, "Searching the web" + (" and the news" if news else ""), SEARCH, {"kind": "sent", "note": query})  # the words that leave this computer
        self.web.searching()
        rows, failed = [], None
        for again in (False, True):
            if again:
                if run.stopped.wait(SEARCH_AGAIN_SECONDS):
                    raise _Stop
            try:
                rows = [row for row in self.web.search(query, results=WEB_RESULTS) or [] if row.get("href")]
            except Exception as error:  # tried once more; and the news search may still answer
                failed = error
            if rows:
                break
        found = len(rows)
        if news:
            try:
                seen = {row["href"] for row in rows}
                rows += [row for row in self.web.news(" ".join(DATE_WORDS.sub(" ", query).split()) or query) or [] if row.get("href") and row.get("href") not in seen]
            except Exception:
                pass  # the web search's rows are still there
        if not rows:
            raise LookupError(str(failed or "nothing came back"))
        told = {"kind": "results", "items": [{"title": row.get("title") or row["href"], "address": row["href"]} for row in rows[:MAX_RESULTS_TOLD]], "more": max(0, len(rows) - MAX_RESULTS_TOLD)}
        self._step(run, f"Got {len(rows)} {'result' if len(rows) == 1 else 'results'}"
                   + ("" if found else ": the web search gave none this time, so these are from the news search alone"), SEARCH, told)
        return query, news, rows

    def _open(self, run: _Run, found: list[_Found]) -> None:
        """Open these pages at once. One that hasn't answered in time stays unopened."""
        def one(page: _Found) -> None:
            try:
                page.opened = self.web.open_page(page.url)
            except Exception:
                page.opened = research.Opened(page.url, research.UNREACHED)

        jobs = [threading.Thread(target=one, args=(page,), daemon=True) for page in found]
        for job in jobs:
            job.start()
        until = time.time() + OPEN_WAIT
        for job in jobs:
            job.join(max(0.0, until - time.time()))
        for page in found:
            page.opened = page.opened or research.Opened(page.url, research.UNREACHED)

    def _note_page(self, run: _Run, ask: str, page: _Found) -> int:
        """The model reads one page and notes what it says about the task: the research job's
        own worker, with its note as measured, held here to six lines and to the room there
        is. How many lines were left out for a number the page doesn't give."""
        text = _fitting(page.opened.text, PAGE_TOKENS)
        messages = [{"role": "system", "content": researcher.WORKER_NOTE.format(lines=NOTE_LINES)},
                    {"role": "user", "content": f"QUESTION: {ask[:ASK_CHARS]}\n\nPAGE ({page.site}):\n{text}"}]
        chunks = self.ollama.chat(self.model, messages, think=False, options={"temperature": 0.2, "num_predict": NOTE_TOKENS}, keep_alive=KEEP_ALIVE)
        written = ""
        try:
            for piece in chunks:
                if run.stopped.is_set():
                    raise _Stop
                written += piece
                if sum(1 for line in written.split("\n")[:-1] if line.strip()) >= NOTE_LINES + 2:
                    break  # more lines than are kept: a page that is one long list would be copied out whole
        finally:
            close = getattr(chunks, "close", None)
            if close:
                close()
        page.lines, dropped = _noted(written, text)
        return dropped

    def _from_web(self, run: _Run) -> tuple[str, list[dict]]:
        ask = _words(run.brief)
        kind = research.wants_lookup(ask)
        if kind in FEEDS and (fed := self._from_feed(run, ask, kind)):
            return fed
        query, news, rows = self._search(run, ask)
        # Which results are worth opening: code's scores, with the model's yes or no on each snippet as the tie-break.
        choices = sources.pick(ask[:400], rows, wanted=WEB_PICKS, per_site=1, judge=sources.judge_with(self._form))
        picked = [_Found(choice.row, choice.site) for choice in choices if choice.picked]
        sites = {page.site for page in picked}
        spare = list({choice.site: _Found(choice.row, choice.site) for choice in reversed(choices)  # one from a site, the best of it
                      if not choice.picked and choice.why_not.startswith("beyond") and choice.site not in sites}.values())[::-1][:WEB_SPARES]
        self._step(run, f"Opening {len(picked)} {'page' if len(picked) == 1 else 'pages'}: {', '.join(page.site for page in picked)}", PAGES)
        self._open(run, picked)
        if sum(page.read for page in picked) < WEB_ENOUGH and spare:
            self._step(run, f"Opening {len(spare)} more, since some would not open: {', '.join(page.site for page in spare)}", PAGES)
            self._open(run, spare)
            picked += spare
        left_out = 0
        for page in [page for page in picked if page.read]:
            self._step(run, f"Reading {page.site}", PAGES)
            left_out += self._note_page(run, ask, page)
        useful = [page for page in picked if page.read and page.lines]
        unopened = [page for page in picked if not page.read][:SNIPPETS_TOLD]
        opening = ""
        if news:
            # Newest first, by the day each page itself gives; the undated after, as they were picked.
            # A page that says it is older than the task's words reach is kept out of the answer.
            useful.sort(key=lambda page: page.day[0] or "0", reverse=True)
            since = time.strftime("%Y-%m-%d", time.localtime(time.time() - _reach(ask) * 86400))
            for page in useful:
                page.older = bool(page.day[0]) and page.day[0] < since
            if useful and all(page.older for page in useful):
                opening = NOTHING_NEWER
                for page in useful:
                    page.older = False  # there is nothing else to answer from, and each still shows its date
            useful.sort(key=lambda page: page.older)
        fresh = [page for page in useful if not page.older]
        silent = sum(1 for page in picked if page.read and not page.lines)
        told = [{"title": page.title, "address": page.url, "read": page.read, "went": page.went()} for page in picked]
        self._step(run, f"Read {sum(page.read for page in picked)} of {len(picked)} pages"
                   + (f"; {silent} said nothing about the task" if silent else "")
                   + (f"; {len(useful) - len(fresh)} older than the task asks for" if len(fresh) < len(useful) else "")
                   + (f"; left out {left_out} noted {'line' if left_out == 1 else 'lines'} with a number the page doesn't give" if left_out else ""),
                   PAGES, {"kind": "pages", "items": told})
        today = time.strftime("%A %Y-%m-%d")
        few = sum(page.read for page in picked)
        if fresh:
            what, basis = NOTES_ARE, fresh
            for lines in range(NOTE_LINES, 1, -1):  # fewer lines of each page, until all of them fit beside the task
                notes = [f"[{number}] {page.title} ({page.site}, {page.dated()})\n" + "\n".join(f"- {line}" for line in page.lines[:lines])
                         for number, page in enumerate(fresh, 1)]
                if _tokens("\n\n".join(notes)) <= NOTES_TOKENS:
                    break
            if few < WEB_ENOUGH and few < len(picked):  # said in code's words: the model's form never said what was missing
                opening = opening or f"Only {few} of the {len(picked)} pages could be opened, so this rests on {'that one page' if few == 1 else f'those {few}'}."
        else:  # nothing could be read: said first, in code's words, and the model is told what it is given
            unopened = [page for page in picked if page.snippet and not page.read][:WEB_PICKS]
            if not unopened:
                raise _Cant("The search found pages, and none of them could be opened or said anything about the task. Try again in a moment, or word the task differently.")
            what, basis, opening = SNIPPETS_ARE, unopened, NOTHING_SAID if few else NONE_OPENED
            notes = [f"[{number}] {page.title} ({page.site}): {page.snippet[:research.SNIPPET_CHARS]}" for number, page in enumerate(unopened, 1)]
        schema = {"type": "object", "required": ["points", "missing"], "properties": {
            "points": {"type": "array", "maxItems": MAX_POINTS, "items": {"type": "object", "required": ["says", "from"], "properties": {
                "says": {"type": "string"}, "from": {"type": "array", "minItems": 1, "maxItems": 3, "items": {"enum": list(range(1, len(basis) + 1))}}}}},
            "missing": {"type": "string"}}}
        given = f"\n\nWHAT YOU WERE ALSO GIVEN:\n{run.given[:NOTE_CHARS]}" if run.given else ""
        message = f"Today is {today}.\n\n" + "\n\n".join(notes) + f"\n\nTASK: {ask[:NOTE_CHARS]}" + given + self._after(run)
        self._step(run, "Writing the answer from the notes" if fresh else "Writing the answer from the search results' own words", WRITE, {"kind": "model", "note": MODEL_NAME})
        filled = self._form(self._system(run, FROM_NOTES.format(what=what)), message, schema)
        # The form's other field written as a point ("missing: The notes do not agree ...", 3 Dec 2026): it is that field, and no point of a page's.
        stray = [point for point in filled.get("points") or [] if isinstance(point, dict) and MISSING_LABEL.match(str(point.get("says") or ""))]
        if stray:
            filled = {**filled, "points": [point for point in filled["points"] if point not in stray],
                      "missing": filled.get("missing") or MISSING_LABEL.sub("", str(stray[0]["says"]))}
        points, dropped = _points(filled, notes, [page.site for page in basis])
        if dropped:
            self._step(run, f"Left out {dropped} {'point' if dropped == 1 else 'points'} of the answer with a number the pages it named don't give", WRITE)
        missing = " ".join(A_LINK.sub("", str(filled.get("missing") or "")).split())[:POINT_CHARS]
        if missing and _unfounded(missing, " ".join(notes) + f" {ask} {today}"):
            missing = ""
        answer = "\n".join(points) + (f"\n\n{missing}" if missing else "") if points or missing else "What each page says is listed below."
        self._say(run, WORDS, text=answer)
        listed = useful + [page for page in unopened if page not in useful]
        report = "\n\n".join(part for part in (opening, answer, SOURCES_HEAD, *(page.entry() for page in listed)) if part)
        return report, [page.source() for page in listed]
