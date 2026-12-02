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

import threading
import time
from collections.abc import Callable
from pathlib import Path

from . import research
from .agents import files
from .agents.runner import best_sentence, clean_answer
from .attachments import MAX_CHARS, MAX_CHARS_PER_FILE, read_attachments
from .noir import KEEP_ALIVE, NOIR_MODEL
from .ollama import Ollama, OllamaError

# The ways a task can be done, in the order they are tried.
DOCUMENTS, WEB, TEXT = "documents", "web", "text"
# What the window is told. Every one carries the run it is about.
QUEUED, STARTED, STEP, APPROVAL, WORDS, FINISHED, FAILED, STOPPED = (
    "Queued", "Started", "Step", "Approval", "Text", "Finished", "Failed", "Stopped")

TOP_PASSAGES = 6  # more than a chat question gets: a task often wants several facts at once
NOTE_CHARS = 2000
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


def _agent(brief: dict) -> dict:
    return brief.get("agent") or {}


def _words(brief: dict) -> str:
    task = brief.get("task") or {}
    return "\n".join(part.strip() for part in (task.get("title", ""), task.get("description", "")) if part and part.strip())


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


class Runtime:
    """Does tasks, one at a time (the model answers one thing at a time), and tells the
    window what happens. tell is called from the thread a task runs on."""

    def __init__(self, tell: Callable[[dict], None], ollama: Ollama | None = None, model: str = NOIR_MODEL,
                 look_up=research.look_up, web_allowed=research.allowed):
        self.tell = tell
        self.ollama = ollama or Ollama()
        self.model = model
        self.look_up = look_up
        self.web_allowed = web_allowed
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
        if WEB in can and (TEXT not in can or research.wants_lookup(_words(brief))):
            return WEB, ""
        if TEXT in can:
            return TEXT, ""
        if DOCUMENTS in can:
            return "", f"{name} answers from a folder of documents. Attach a folder to the task, and give {name} access to it."
        return "", next((NOT_YET[key] for key in can if key in NOT_YET), f"{name} can't be started from a task yet.")

    def start(self, brief: dict) -> dict:
        state = self.state()
        if not state["connected"]:
            return {"ok": False, "why": state["why"]}
        way, why = self.way(brief)
        why = why or _unreadable(brief, way)
        if why:
            return {"ok": False, "why": why}
        run = _Run(brief)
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
        self.tell({"type": kind, "run": run.id, **more})

    def _step(self, run: _Run, text: str) -> None:
        if run.stopped.is_set():
            raise _Stop
        self._say(run, STEP, text=text)

    def _ask(self, run: _Run, text: str, detail: str, yes: str) -> None:
        """Wait for a yes. A no, or Stop, ends the run with nothing more done."""
        run.answered.clear()
        self._say(run, APPROVAL, text=text, detail=detail, yes=yes, no="Cancel")
        run.answered.wait()
        if run.stopped.is_set() or not run.yes:
            raise _Stop

    def _work(self, run: _Run, way: str) -> None:
        began = time.time()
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
                        WEB: "It will search the web: the task's words go to a search engine. Nothing else leaves this computer."}[way]
                self._ask(run, "Search the web for this?" if web and not asks else "Start this task?", plan, "Search" if web and not asks else "Go ahead")
            self._say(run, STARTED, way=way, model=MODEL_NAME)
            self._gather(run)
            if not self._turn.acquire(blocking=False):
                self._say(run, QUEUED, text="Waiting for the model: another task is using it")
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
            self._say(run, FINISHED, text=text, sources=sources, seconds=round(time.time() - began, 1), model=MODEL_NAME)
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
        parts, room = [], MAX_CHARS
        for one in run.brief.get("resources") or []:
            name, kind, where = one.get("name") or "a resource", one.get("kind"), (one.get("where") or "").strip()
            if kind == "note" and where:
                piece = where[:min(NOTE_CHARS, max(room, 0))]
                room -= len(piece)
                parts.append(f"--- {name} (a note) ---\n{piece}")
                self._step(run, f"Read the note {name}")
            elif kind == "file":
                read = read_attachments([where])
                if not read.context:
                    raise _Cant(f"{name} has no words that can be read (a picture, a scan, or a kind of file Noir can't open). Detach it from the task, or attach one it can read.")
                piece = read.context.split("\n\n", 1)[-1][:min(MAX_CHARS_PER_FILE, max(room, 0))]
                room -= len(piece)
                parts.append(piece)
                self._step(run, f"Read {name}")
        run.given = "\n\n".join(parts)

    def _system(self, run: _Run, how: str = HOW_TO_ANSWER) -> str:
        agent = _agent(run.brief)
        who = [f"You are {agent.get('name') or 'an assistant'}.", (agent.get("role") or "").strip(), (agent.get("instructions") or "").strip()]
        return "\n".join(part for part in who if part) + "\n\n" + how

    def _after(self, run: _Run) -> str:
        """Sent back: what it wrote before, and what the user wants different."""
        note, before = (run.brief.get("note") or "").strip(), (run.brief.get("before") or "").strip()
        if not note:
            return ""
        return (f"\n\nYOUR EARLIER RESULT:\n{before[:NOTE_CHARS]}" if before else "") + f"\n\nWHAT THE PERSON WANTS CHANGED: {note}"

    def _wake(self, run: _Run) -> None:
        """Say so when the model has to come into memory first: that wait is real, and silent otherwise."""
        try:
            there = any(str(one.get("name", "")).split(":")[0] == self.model for one in self.ollama.loaded())
        except (AttributeError, OllamaError):
            return
        if not there:
            self._step(run, "Loading the model into memory")

    def _write(self, run: _Run, messages: list[dict]) -> str:
        self._wake(run)
        self._step(run, "Writing the answer")
        written = []
        chunks = self.ollama.chat(self.model, messages, think=False, options={"temperature": 0.3}, keep_alive=KEEP_ALIVE)
        try:
            for piece in chunks:
                if run.stopped.is_set():
                    raise _Stop
                written.append(piece)
                self._say(run, WORDS, text=piece)
        finally:
            close = getattr(chunks, "close", None)
            if close:
                close()  # stopping part-way lets go of the model at once
        return "".join(written).strip()

    def _from_text(self, run: _Run) -> tuple[str, list[dict]]:
        ask = f"TASK: {_words(run.brief)}" + (f"\n\nWHAT YOU WERE GIVEN:\n{run.given}" if run.given else "") + self._after(run)
        return self._write(run, [{"role": "system", "content": self._system(run)}, {"role": "user", "content": ask}]), []

    def _index(self, run: _Run, folder: Path, name: str) -> files.SearchIndex:
        found = files.scan(folder).files
        signature = files.folder_signature(found)
        kept = self._indexes.get(str(folder))
        if kept and kept[0] == signature:
            return kept[1]
        self._step(run, f"Reading the {len(found)} {'file' if len(found) == 1 else 'files'} in {name}")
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
        for one in _given(run.brief, "folder"):
            folder = Path((one.get("where") or "").strip())
            if folder.is_dir():
                index = self._index(run, folder, one.get("name") or folder.name)
                hits += [(one.get("name") or folder.name, passage) for passage in index.search(ask, TOP_PASSAGES)]
        hits = hits[:TOP_PASSAGES]
        if not hits:
            return "I couldn't find anything about that in the folders I was given.", []
        named = ", ".join(dict.fromkeys(passage.path for _, passage in hits))
        self._step(run, f"Found {len(hits)} matching {'passage' if len(hits) == 1 else 'passages'} in {named}")
        excerpts = "\n\n".join(f"[{number}] From {passage.where()}:\n{passage.text}" for number, (_, passage) in enumerate(hits, 1))
        schema = {"type": "object", "required": ["answer", "used"],
                  "properties": {"answer": {"type": "string"}, "used": {"type": "array", "items": {"enum": list(range(1, len(hits) + 1))}}}}
        self._wake(run)
        self._step(run, "Writing the answer from them")
        given = f"\n\nWHAT YOU WERE ALSO GIVEN:\n{run.given}" if run.given else ""
        reply = self.ollama.chat_json(self.model, [{"role": "system", "content": self._system(run, FROM_EXCERPTS) + "\n\n" + excerpts},
                                                   {"role": "user", "content": f"TASK: {ask}" + given + self._after(run)}], schema, think=False)
        answer = clean_answer(reply.get("answer", ""))
        used = sorted({number for number in reply.get("used", []) if isinstance(number, int) and 1 <= number <= len(hits)})
        sources = [{"path": f"{hits[n - 1][0]}: {hits[n - 1][1].where()}", "quote": best_sentence(hits[n - 1][1].text, answer + " " + ask)} for n in used]
        self._say(run, WORDS, text=answer)
        return answer, sources

    def _from_web(self, run: _Run) -> tuple[str, list[dict]]:
        ask = _words(run.brief)
        self._step(run, "Searching the web")
        found = self.look_up(ask, research.wants_lookup(ask) or research.SEARCH)
        sources = [{"path": source.path, "quote": source.quote} for source in found.sources]
        self._step(run, f"Read {len(sources)} {'result' if len(sources) == 1 else 'results'}" if sources else "Read what came back")
        message = research.note(found) + f"\n\nTASK: {ask}" + (f"\n\nWHAT YOU WERE ALSO GIVEN:\n{run.given}" if run.given else "") + self._after(run)
        return self._write(run, [{"role": "system", "content": self._system(run)}, {"role": "user", "content": message}]), sources
