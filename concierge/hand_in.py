"""Handing in: everything up to the press that is the student's own (25 December 2026).

Noir opens the hand-in page in their own browser with the draft they checked ready to go in, and they press Submit.
This module is the app's side of it:

- `as_html`, `as_text`: what goes, as the page takes it: the answers alone, with none of Noir's own notes. Which parts
  go, and in what order, the page hands over (web/handing.js), since the draft is kept there.
- `make_pdf`: the same as a PDF, each question on a page of its own, printed by the browser that is already on the
  computer. It is kept in Noir's own folder and shown to the student there.
- `stands`: in code's words, how the thing stands at the place it is handed in at: until when, how often, handed in or not.
- `HandIns`: what was opened, when, and what came of it. After a page was opened its place is looked at a few times,
  so that "it's there" and "you opened it and it still isn't there" are both said by themselves.
- `FILL`: with Noir's helper in the student's browser, and only once they switched it on, the page opens with the answer
  in its box. Noir hands the helper one order for one assignment, good for two minutes and for one filling. The helper
  has no code for pressing Submit (browser/extension/background.js).

Nothing here hands anything in, reads a page, or knows a sign-in.
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path

from .browser.host import read_json, safe_name, write_whole

FILE_NAME = "hand_in.json"
FOLDER = "hand in"  # in the app's own folder: the PDFs made to hand in
KATEX = Path(__file__).resolve().parent / "ui" / "workspace" / "web" / "vendor" / "katex"
MAX_PIECES = 60
MAX_TEXT = 100_000  # characters of one hand-in: a browser takes no message over 1 MB, and a letter of Korean is six of it
MAX_KEPT = 200  # of what was opened
PRINT_SECONDS = 40
SHOWN_PAGES = 8  # pages of a PDF shown before it goes; of more, only how many
OLD_SECONDS = 120  # a reading older than this is asked for again as the sheet opens
LOOK_AFTER = (90, 300, 900)  # seconds after a page was opened: its place is looked at again
BACK_SECONDS = 45  # between two looks when the student comes back to Noir's window
BACK_HOURS = 2
WAIT_MINUTES = 10  # after a page was opened, before "it isn't handed in yet" is said
SKEW_MINUTES = 5       # a place's clock and this computer's are taken to be no further apart than this
FORGET_DAYS = 2  # past its due date, what was opened and never handed in is no longer brought up; the due list still has it
FILL_SECONDS = 6  # for the helper to say it opened the page; after that the student's own browser is asked to

TYPED, FILE, OWN_FILE = "typed", "file", "own"

NOTHING_TO_GO = "There is nothing in this draft to hand in yet."
TOO_LONG = "This is too long to hand over at once. Hand it in as a file."
NOT_THERE = "Noir can't find this one at the place it was listed any more. Open it there yourself."
NO_BROWSER = "Making a PDF needs Chrome or Edge on this computer. Use a file of your own, or copy the text."
NOT_MADE = "The PDF couldn't be made. Use a file of your own, or copy the text."
NOT_OPENED = "Your browser couldn't be opened. Open the page yourself: your answer is copied."
NO_LINK = "The place it is listed at gives no page for it. Open it there yourself: your answer is copied."
FILE_GONE = "That file isn't there any more. Choose it again."
PRACTICE = "This is a practice run, so no page is opened and no file is made."

FILL = {
    "title": "Put my answer in the page for me",
    "told": ["When you press Open the hand-in page, Noir's helper opens it in your browser and puts your answer in the box, once.",
             "Only where everything matches: the same assignment, you signed in, and an empty box. Otherwise it touches nothing, and your answer is copied as it is now.",
             "It can't press Submit. That is always you.",
             "This is more than reading. Canvas may save what is in the box as a draft right away. It isn't handed in, but it is at your school.",
             "Quizzes, exams, timed work, discussions and other sites are never filled."],
    "warning": "Canvas's rules don't allow programs to act in it outside the ways it supports, and some schools tell students not to let AI tools act in Canvas. It's your account, so the choice is yours.",
    "agree": "I understand, and I want Noir to put my answers in the box.",
    "go": "Switch it on",
}
# How a filling went, as the helper says it.
FILLED = {
    "opened": "The page is open in your browser. Your answer goes in the box as soon as the page shows it: press Start Assignment or Text Entry there if you see it.",
    "filled": "Your answer is in the box, in your browser. Read it there, then press Submit.",
    "written": "Something is written in the box already, so Noir left it alone. Your answer is copied, if you want it in its place.",
    "other": "The page that opened isn't this assignment's, so Noir left it alone. Your answer is copied.",
    "person": "Someone else is signed in to Canvas in that browser, so Noir left the page alone.",
    "timed": "The page has a timer on it. Noir puts nothing into timed work.",
    "signed_out": "You're signed out in that browser. Sign in there, then press Open the page again.",
    "no_box": "The page showed no box to put it in. Your answer is copied: click in the box and press Ctrl V.",
    "failed": "The answer didn't go into the box. It is copied: click in the box and press Ctrl V.",
}


# ---------------------------------------------------------------- what goes, as a page takes it

# A formula as a draft may write one: $$...$$, \[...\], \(...\), and $...$ where what is between looks like maths ("$5 and $10" is money). In code a dollar is a dollar.
# "\$5" is a dollar written so that it opens nothing, and a dollar before a slash or a bracket ("$/unit", "($)") is a unit's.
MATHS = re.compile(r"(?P<code>```.*?(?:```|\Z)|`[^`\n]+`)|(?P<money>\\\$)|\$\$(?P<block>.+?)\$\$|\\\[(?P<bracket>.+?)\\\]|\\\((?P<paren>.+?)\\\)|(?<![\\$\w])\$(?![\s/),;:])(?P<line>[^$\n]+?)(?<!\s)\$(?![\w$])", re.S)
SURE_MATHS = re.compile(r"[\\^_{}]")
A_SIGN = re.compile(r"[=<>+*/]")
A_WORD = re.compile(r"(?<![A-Za-z])(?!(?:sin|cos|tan|log|ln|exp|max|min|mod|gcd|det|lim)(?![A-Za-z]))[A-Za-z]{2,}")
AN_AMOUNT = re.compile(r"\d[\d.,]*(?:[KMB]|bn)")  # "$5M$" is money; "$2k$" is twice k
# Words of a sentence, which no formula has: what stands between two amounts, and not between a formula's two dollars.
IN_PROSE = re.compile(r"(?<![A-Za-z])(?:and|at|that|is|are|the|for|to|of|per|or|about|each|with|from|so|then|you|it|on|was|be|by|as)(?![A-Za-z])|[.;]\s+[A-Z]", re.I)
A_NUMBER = re.compile(r"[-+]?\d[\d.,]*")  # "$990$": a number alone is written as the number, since nothing about it needs drawing
HELD = re.compile("\ue000(\\d+)\ue001")  # where a formula stood, while the words around it are read
STARTS_AT = re.compile("\ue002(\\d+)\ue002")  # the number a list of a draft starts at, where that is not 1
# Two stars are bold at the edge of a word and a power inside one ("x**2 + y**2"): taken for bold, the powers were gone from what was handed in.
BOLD = re.compile(r"(?<![A-Za-z0-9_*])\*\*(?=\S)([^*\n]+?)(?:(?<=[:.!?])\*\*(?!\*)|(?<=\S)\*\*(?![A-Za-z0-9_*]))")
# One star each side of a word or more is slanted; between spaces or figures it is a product, and in a formula the formula's.
SLANTED = re.compile(r"(?<![\w*^$\\])\*(?=[^\s*$])([^*\n$]+?)(?<=[^\s*$^])\*(?![\w*$])")
CODE = re.compile(r"`([^`\n]+)`")
THREE_STARS = re.compile(r"(?<![\w*])\*\*\*(?=\S)([^*\n]+?)(?<=\S)\*\*\*(?![\w*])")  # bold and slanted both: bold is what is kept of it


def is_maths(body: str) -> bool:
    """Whether what stands between two dollars is a formula, and not the words between two amounts ("$5/unit, and at 100 that is 500$")."""
    if SURE_MATHS.search(body):
        return True
    said = A_WORD.findall(body)
    if body[:1].isdigit() and any(len(one) > 2 for one in said) and (IN_PROSE.search(body) or not A_SIGN.search(body)):
        return False
    if A_SIGN.search(body):
        return True
    return bool(re.search(r"[A-Za-z]", body)) and (not said if re.search(r"\s", body) else not AN_AMOUNT.fullmatch(body))


def _hold(text: str) -> tuple[str, list[tuple[str, bool]]]:
    held: list[tuple[str, bool]] = []
    text = re.sub("[\ue000-\ue003]", "", text)

    def one(hit) -> str:
        if hit.group("code"):
            return hit.group(0)
        if hit.group("money"):
            return "$"
        block = hit.group("block") or hit.group("bracket")
        body = block or hit.group("paren") or hit.group("line")
        if hit.group("line") and A_NUMBER.fullmatch(body):
            return body
        if hit.group("line") and (not is_maths(body) or " | " in body and text[text.rfind("\n", 0, hit.start()) + 1:].lstrip().startswith("|")):
            return hit.group(0)  # not maths, or two cells of a table with a dollar in each
        held.append((body.strip(), bool(block)))
        return f"\ue000{len(held) - 1}\ue001"

    return MATHS.sub(one, text), held


def pieces_of(told) -> list[dict]:
    """The parts handed over, each {"head", "text"}, with nothing empty among them."""
    out = []
    for one in told[:MAX_PIECES] if isinstance(told, list) else []:
        text = one.get("text") if isinstance(one, dict) else None
        if isinstance(text, str) and text.strip():
            head = one.get("head") if isinstance(one.get("head"), str) else ""
            out.append({"head": " ".join(head.split())[:120], "text": text.replace("\r", "").strip()})
    return out


def has_formulas(pieces: list[dict]) -> bool:
    return any(_hold(one["text"])[1] for one in pieces)


def _line(text: str, held: list, maths: str) -> str:
    """One line's words as markup: everything escaped, then what a draft marks (**bold**, `code`) and its formulas."""
    code: list[str] = []  # held apart while the words around it are marked: two stars in code are code's
    said = CODE.sub(lambda hit: f"\ue003{code.append(hit.group(1)) or len(code) - 1}\ue003", html.escape(text, quote=False))
    said = re.sub("\ue003(\\d+)\ue003", lambda hit: f"<code>{code[int(hit.group(1))]}</code>", SLANTED.sub(r"<em>\1</em>", BOLD.sub(r"<strong>\1</strong>", THREE_STARS.sub(r"**\1**", said))))

    def formula(hit) -> str:
        body, block = held[int(hit.group(1))]
        if maths == "print":  # drawn by the maths library as the page is printed
            return f'<span class="m" data-block="{int(block)}">{html.escape(body)}</span>'
        return html.escape(f"$${body}$$" if block else f"\\({body}\\)", quote=False)  # as a course site's own box writes one

    return HELD.sub(formula, said)


def _cells(line: str) -> list[str]:
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", line.strip("|"))] if line.startswith("|") and line.endswith("|") and len(line) > 2 else []


def _is_rule(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-+:?", cell) for cell in cells)


def _blocks(text: str) -> list[tuple[str, object]]:
    """A draft's words as the window shows them: every line its own paragraph, lists, headings, tables and blocks of code."""
    out: list[tuple[str, object]] = []
    lines, at = text.split("\n"), 0
    while at < len(lines):
        raw, line = lines[at], lines[at].strip()
        at += 1
        if line.startswith("```"):
            code = []
            while at < len(lines) and not lines[at].strip().startswith("```"):
                code.append(lines[at])
                at += 1
            at += 1
            out.append(("pre", "\n".join(code)))
            continue
        if not line:
            out.append(("gap", ""))
            continue
        numbered, dotted, headed = re.match(r"(\d+)[.)]\s+(.*)$", line), re.match(r"[-*•]\s+(.*)$", line), re.match(r"#{1,6}\s+(.*)$", line)
        cells = _cells(line)
        within, below = bool(out) and out[-1][0] == "table", _cells(lines[at].strip()) if at < len(lines) else []
        # A line between bars is a table's where more of it follows: "|x - 3| < 2 and so |x|" by itself is a sentence.
        if cells and (within or _is_rule(below) or len(cells) > 1 and len(below) == len(cells)):
            if within and len(out[-1][1]) == 1 and _is_rule(cells):
                continue  # the rule under a table's head
            if within:
                out[-1][1].append(cells)
            else:
                out.append(("table", [cells]))
        elif numbered or dotted:
            kind = "ol" if numbered else "ul"
            if out and out[-1][0] == kind:
                out[-1][1].append(numbered.group(2) if numbered else dotted.group(1))
            else:
                out.append((kind, [numbered.group(2) if numbered else dotted.group(1)]))
                if numbered and numbered.group(1) != "1":
                    out[-1] = ("ol", [f"\ue002{numbered.group(1)}\ue002{numbered.group(2)}"])  # a list that starts further on keeps its number
        else:
            out.append(("h", headed.group(1)) if headed else ("p", raw.strip()))
    return [one for one in out if one[0] != "gap"]


def _marked(text: str, maths: str) -> str:
    words, held = _hold(text)
    out = []
    for kind, what in _blocks(words):
        say = lambda one: _line(one, held, maths)  # noqa: E731
        if kind == "pre":
            out.append(f"<pre>{html.escape(HELD.sub(lambda hit: held[int(hit.group(1))][0], what), quote=False)}</pre>")
        elif kind in ("ul", "ol"):
            first = STARTS_AT.match(what[0])
            start = f' start="{first.group(1)}"' if first else ""
            out.append(f"<{kind}{start}>" + "".join(f"<li>{say(STARTS_AT.sub('', one))}</li>" for one in what) + f"</{kind}>")
        elif kind == "table":
            out.append("<table>" + "".join("<tr>" + "".join(f"<td>{say(cell)}</td>" for cell in row) + "</tr>" for row in what) + "</table>")
        else:
            out.append(f"<p>{f'<strong>{say(what)}</strong>' if kind == 'h' else say(what)}</p>")
    return "".join(out)


def as_html(pieces: list[dict]) -> str:
    """What goes, as a course site's own box takes it when it is pasted or put there."""
    return "".join((f"<p><strong>{html.escape(one['head'], quote=False)}</strong></p>" if one["head"] else "") + _marked(one["text"], "site") for one in pieces)


def as_text(pieces: list[dict]) -> str:
    """The same as plain words, for a box that takes no formatting."""
    def plain(text: str) -> str:
        code: list[str] = []  # held apart, so that bold words with code among them lose their stars, and the code keeps its own
        said = re.sub(r"```.*?(?:```|\Z)|`[^`\n]+`", lambda hit: f"\ue003{code.append(hit.group(0)) or len(code) - 1}\ue003", re.sub("[\ue000-\ue003]", "", text), flags=re.S)
        return re.sub("\ue003(\\d+)\ue003", lambda hit: code[int(hit.group(1))], SLANTED.sub(r"\1", BOLD.sub(r"\1", THREE_STARS.sub(r"**\1**", said))).replace("\\$", "$"))

    return "\n\n".join((f"{one['head']}\n" if one["head"] else "") + plain(one["text"]) for one in pieces)


# ---------------------------------------------------------------- the PDF

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title><link rel="stylesheet" href="{katex}/katex.min.css">
<style>@page {{ size: Letter; margin: 25mm 22mm; }} body {{ margin: 0; font: 11.5pt/1.55 Cambria, "Times New Roman", serif; color: #111; }} h1 {{ margin: 0; font-size: 16pt; }} .c {{ margin: 1mm 0 8mm; color: #444; }}
h2 {{ margin: 0 0 3mm; font-size: 12.5pt; }} p {{ margin: 0 0 3mm; }} pre {{ font: 9.5pt/1.45 Consolas, monospace; white-space: pre-wrap; }} code {{ font-family: Consolas, monospace; font-size: 0.92em; }}
table {{ border-collapse: collapse; margin: 0 0 4mm; }} td {{ padding: 1mm 3mm; border: 0.3mm solid #999; }} li {{ margin-bottom: 1.5mm; }} section + section.new {{ break-before: page; }}</style></head>
<body><h1>{title}</h1><div class="c">{course}</div>{body}<script src="{katex}/katex.min.js"></script>
<script>for (const one of document.querySelectorAll(".m")) try {{ katex.render(one.textContent, one, {{ displayMode: one.dataset.block === "1", throwOnError: true, trust: false, strict: "ignore" }}); }} catch (error) {{ one.textContent = one.textContent; }}</script></body></html>"""


def as_page(pieces: list[dict], title: str, course: str) -> str:
    """The whole of it as a page to print. Each part with a name of its own (a question) starts a new page: a site that
    marks by question asks the student which page each is on."""
    body = "".join(f'<section{" class=new" if one["head"] else ""}>' + (f"<h2>{html.escape(one['head'], quote=False)}</h2>" if one["head"] else "") + _marked(one["text"], "print") + "</section>" for one in pieces)
    return PAGE.format(title=html.escape(title), course=html.escape(course), body=body, katex=KATEX.as_uri())


class Printer:
    """The browser that is on the computer, asked to print one page of Noir's own to a PDF: no window, an empty profile of
    its own that is thrown away, and no way to any site."""

    def find(self) -> str:
        from .browser.own import Chromium

        found = Chromium().find() if sys.platform == "win32" else None
        return found[1] if found else ""

    def make(self, page: str, to: Path) -> bool:
        exe = self.find()
        with tempfile.TemporaryDirectory(prefix="noir-print-", ignore_cleanup_errors=True) as folder:
            source, made = Path(folder) / "page.html", Path(folder) / "made.pdf"
            source.write_text(page, encoding="utf-8")
            try:
                subprocess.run([exe, "--headless=new", "--disable-gpu", f"--user-data-dir={Path(folder) / 'profile'}", "--no-first-run", "--no-default-browser-check", "--disable-sync", "--disable-extensions",
                                "--host-resolver-rules=MAP * ~NOTFOUND", "--allow-file-access-from-files", "--no-pdf-header-footer", f"--print-to-pdf={made}", source.as_uri()],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=PRINT_SECONDS, check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                raw = made.read_bytes()
            except (OSError, subprocess.SubprocessError):
                return False
            if not raw.startswith(b"%PDF"):
                return False
            write_whole(to, raw)
            return True


def pages_of(path: Path, heads: list[str]) -> list[dict]:
    """Which pages each named part is on, by the words each page begins with: [{"head", "from", "to"}], counted from 1.
    Nothing where one can't be told: a wrong page number would be worse than none."""
    from .connections import paper

    plain = lambda text: " ".join(str(text).split())  # noqa: E731
    texts = [plain(one) for one in paper.page_texts(path)]
    starts, at = [], 0
    for index, head in enumerate(heads):
        found = 0 if not index else next((page for page in range(at + 1, len(texts)) if texts[page].startswith(plain(head))), None)
        if found is None:
            return []
        starts.append(found)
        at = found
    return [{"head": head, "from": start + 1, "to": starts[index + 1] if index + 1 < len(starts) else len(texts)} for index, (head, start) in enumerate(zip(heads, starts))]


# ---------------------------------------------------------------- how it stands, in code's words


def _moment(value) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")) if value else None
    except ValueError:
        return None


def _stamp(when: datetime) -> str:
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def at_words(value, now: datetime, day: bool = False) -> str:
    """"today 23:59", "Sunday 23:59", "Tue 19 Jan 23:59": when something is, on this computer's clock."""
    when = _moment(value)
    if when is None:
        return ""
    local, here = (when if when.tzinfo is None else when.astimezone()), now.astimezone()
    days = (local.date() - here.date()).days
    name = {0: "today", 1: "tomorrow", -1: "yesterday"}.get(days, f"{local:%A}" if 1 < days < 7 else f"{local:%a} {local.day} {local:%b}")
    return name if day or when.tzinfo is None else f"{name} {local:%H:%M}"


def stands(line: dict, due: str, day: bool, now: datetime) -> dict:
    """How one thing stands where it is handed in: {"says", "strong" (the words of it to make bold), "hold": why it can't be handed in, or ""}."""
    name, sure = line["name"], bool(line.get("sure"))
    until, last = _moment(line.get("until")), _moment(due)
    over = bool(last and last.tzinfo and last < now) or bool(last and last.tzinfo is None and last.date() < now.astimezone().date())
    when = at_words(due, now, day)
    if line.get("closed"):
        return {"says": f"{name} isn't taking it: {line['closed']}", "strong": "", "hold": f"{name} isn't taking this one now."}
    if until and until < now:
        return {"says": f"{name} stopped taking it {at_words(line['until'], now)}.", "strong": "", "hold": f"{name} isn't taking this one any more."}
    tries, used = line.get("tries") or 0, line.get("used") or 0
    if tries and used >= tries:
        return {"says": f"You've handed it in {'once' if used == 1 else f'{used} times'}, and {name} takes no more.", "strong": "", "hold": f"{name} takes no more tries at this one."}
    if until and last and abs((until - last).total_seconds()) >= 60 if until and last and last.tzinfo else until and not last:
        strong = at_words(line["until"], now)
        said = f"It {'was' if over else 'is'} due {when}. {name} takes it until {strong}" if when else f"{name} takes it until {strong}"
        said += ", marked late" if over else ""
    elif over:
        strong, said = when, f"It was due {when}. {name if sure else 'The place'} may mark it late"
    else:
        strong, said = when, f"{name} takes it until {when}" if until else f"It's due {when}" if when else "It has no due date"
    left = tries - used if tries else 0
    if left:
        said += f". You have {left} {'try' if left == 1 else 'tries'} left"
    elif sure and not over:
        said += ", as many times as you like" if until else ". You can hand it in as many times as you like"
    said += "."
    if line.get("in"):
        said += f" You handed it in {at_words(line['at'], now)} already." if line.get("at") else " You've handed it in already."
    elif line.get("tells"):
        said += " Nothing is handed in yet."
    if line.get("group"):
        said += " It is a group's: one of you hands it in for everyone."
    return {"says": said, "strong": strong, "hold": ""}


def _pages(one: dict) -> str:
    return f"page {one['from']}" if one["from"] == one["to"] else f"pages {one['from']} to {one['to']}"


def steps(line: dict, way: str, title: str, on: list[dict]) -> list[list[dict]]:
    """What is left for the student on the page, each step as runs of words: {"t"} plain, {"b"} what the page calls it, {"k"} a key."""
    t, b, k = (lambda words: {"t": words}), (lambda words: {"b": words}), (lambda key: {"k": key})
    paste = [t("Click in the box and press "), k("Ctrl"), k("V"), t(".")]
    choose = [t("When it asks for a file, press "), k("Ctrl"), k("V"), t(" and then "), k("Enter"), t(". Or drag the file in from the folder Noir opened.")]
    if line.get("by_page"):
        said = ", ".join(f"{one['head']} on {_pages(one)}" for one in on)
        where = [t(f"Say which page each question is on: {said}." if on else "Say which page each question is on, if it asks.")]
        return [[t("Press "), b(title), t(" in the list there, and choose to hand in a PDF.")], choose, where, [t("Press "), b("Submit"), t(". It's handed in only then.")]]
    if line.get("reply"):
        return [[t("Press "), b("Reply"), t(" there.")], paste, [t("Read it, then press "), b("Post Reply"), t(".")]]
    if not line.get("sure"):
        first = [t("Find where the page takes your work: often "), b("Start Assignment"), t(".")]
    else:
        first = [t("Press "), b("Start Assignment"), t(" or "), b("Text Entry" if way == TYPED else "File Upload"), t(" if the page shows it.")]
    return [first, paste if way == TYPED else choose, [t("Read it, then press " if way == TYPED else "Check it is the right file, then press "), b("Submit"), t(".")]]


# ---------------------------------------------------------------- what was opened, and what came of it


def _show(path: Path) -> None:
    """The folder a file is in, with the file picked out, in the system's own file window."""
    if sys.platform == "win32":
        subprocess.Popen(f'explorer /select,"{path}"')  # noqa: S603 - a file of Noir's own, or one the student chose
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(path)])


def _open(address: str) -> bool:
    import webbrowser

    return bool(webbrowser.open(address))


class HandIns:
    """What the page asks of the app's side about handing in, and what is remembered of it. `places` are Noir's connections:
    where a thing is handed in and how it stands there (`handing`), a look at one thing's course now (`look_at`), and the
    helper in the student's browser (`filler`). `say`: a notice by the clock."""

    def __init__(self, path: Path | None, places, printer=None, opener=None, show=None, say=None, practice: bool = False, now=None, nap=time.sleep, after=LOOK_AFTER):
        self._path, self._places, self.practice = path, places, practice
        self._printer, self._opener, self._show = printer or Printer(), opener or _open, show or _show
        self._say = say or (lambda notice: None)
        self._now, self._nap, self._after = now or (lambda: datetime.now(timezone.utc)), nap, tuple(after)
        self._lock = threading.RLock()
        kept = read_json(path, {}) if path else {}
        self._fill = {"on": False, "agreed": ""}
        if isinstance(kept.get("fill"), dict) and isinstance(kept["fill"].get("agreed"), str) and kept["fill"]["agreed"]:
            self._fill = {"on": kept["fill"].get("on") is True, "agreed": kept["fill"]["agreed"]}
        self._opened = [one for one in kept["opened"] if self._readable(one)][-MAX_KEPT:] if isinstance(kept.get("opened"), list) else []
        self._looked = 0.0  # when the places were last looked at because the student came back

    @staticmethod
    def _readable(one) -> bool:
        return isinstance(one, dict) and all(isinstance(one.get(name), str) for name in ("title", "course", "key", "place", "at", "version", "in")) and isinstance(one.get("ids"), list) \
            and bool(one["ids"]) and all(isinstance(each, str) for each in one["ids"]) and _moment(one["at"]) is not None and _moment(one["at"]).tzinfo is not None

    def _keep(self) -> None:
        if self._path:
            try:
                write_whole(self._path, json.dumps({"fill": self._fill, "opened": self._opened[-MAX_KEPT:]}, ensure_ascii=False).encode("utf-8"))
            except OSError:
                pass  # known until Noir closes

    # -- before anything is opened

    def look(self, told: dict) -> dict:
        """Everything the sheet says before the press: where the thing can be handed in and how it stands there, and what would go, as it would go.
        A place not read just now is asked again beside it, and the page is told when that is in."""
        seen = self._places.handing(told.get("ids"))
        if not seen.get("ok"):
            return {"ok": False, "why": seen.get("why") or NOT_THERE}
        pieces, now, lines = pieces_of(told.get("pieces")), self._now(), []
        for one in seen["places"]:
            said = stands(one, seen["due"], seen["day"], now)
            read = _moment(one.get("seen"))
            lines.append({"key": one["key"], "name": one["name"], "ways": list(one["ways"]), "why": one.get("why", ""), **said, "pdf": one.get("pdf", True), "takes": one.get("takes", ""), "reply": bool(one.get("reply")), "by_page": bool(one.get("by_page")),
                          "tells": bool(one.get("tells")), "read": one.get("seen") or "", "fresh": bool(read and (now - read).total_seconds() < OLD_SECONDS), "fills": self._fills(one), "can_fill": self._fillable(one)})
        words = as_text(pieces)
        if told.get("ask") is True and any(not one["fresh"] for one in lines) and not self.practice:
            self._places.look_at(told.get("ids"))
        return {"ok": True, "places": lines, "html": as_html(pieces), "text": words, "formulas": has_formulas(pieces), "nothing": "" if pieces else NOTHING_TO_GO, "long": TOO_LONG if len(words) > MAX_TEXT else "", "practice": self.practice}

    def pdf(self, told: dict) -> dict:
        """What would go, as a PDF in Noir's own folder: {"ok", "path", "name", "pages": pictures, "more", "on": which page each question is on}."""
        from .connections import paper

        pieces = pieces_of(told.get("pieces"))
        if not pieces:
            return {"ok": False, "why": NOTHING_TO_GO}
        if self.practice or not self._path:
            return {"ok": False, "why": PRACTICE}
        if not self._printer.find():
            return {"ok": False, "why": NO_BROWSER}
        title, course = str(told.get("title") or "Assignment"), str(told.get("course") or "")
        number = told.get("number") if isinstance(told.get("number"), int) and not isinstance(told.get("number"), bool) else 1
        # The thing's own number is in its folder's name: of two "Peer review"s of one course, the second took the first one's place.
        which = next((str(one) for one in told.get("ids") or [] if isinstance(one, str) and one), "")
        mark = (re.findall(r"\d+", which) or [""])[-1] if re.search(r"\d$", which) else sha256(which.encode("utf-8")).hexdigest()[:8] if which else ""
        folder = self._path.parent / FOLDER / safe_name(course or "course") / safe_name(f"{safe_name(title)[:60]} {mark}") / f"version {number}"
        to, try_ = folder / f"{safe_name(title)}.pdf", 2
        page = as_page(pieces, title, course)
        while True:  # the one made before may be open in a reader, which holds it: the next goes beside it
            try:
                if to.exists():
                    to.unlink()
                break
            except OSError:
                to = folder / f"{safe_name(title)} ({try_}).pdf"
                try_ += 1
                if try_ > 9:
                    return {"ok": False, "why": NOT_MADE}
        try:
            made = self._printer.make(page, to)
        except OSError:
            made = False
        if not made:
            return {"ok": False, "why": NOT_MADE}
        heads = [one["head"] for one in pieces]
        try:
            on = pages_of(to, heads) if all(heads) else []
            shown = paper.shown(str(to), "all")
        except Exception:  # noqa: BLE001 - the file is made; that it can't be shown here is no reason to hold it back
            on, shown = [], []
        return {"ok": True, "path": str(to), "name": to.name, "pages": shown[:SHOWN_PAGES], "more": max(0, len(shown) - SHOWN_PAGES), "on": on}

    # -- the press

    def open(self, told: dict) -> dict:
        """The hand-in page, opened in the student's own browser on their press: {"ok", "how": "opened" or "helper", "steps", "id"}. The page
        has copied the answer (or the file's place) already. Nothing is handed in by this."""
        seen = self._places.handing(told.get("ids"))
        line = next((one for one in seen.get("places", []) if one["key"] == told.get("key")), None) if seen.get("ok") else None
        if not line:
            return {"ok": False, "why": seen.get("why") or NOT_THERE}
        way, now = told.get("way") if told.get("way") in (TYPED, FILE, OWN_FILE) else TYPED, self._now()
        held = stands(line, seen["due"], seen["day"], now)["hold"]
        if held:
            return {"ok": False, "why": held}
        if self.practice:
            return {"ok": False, "why": PRACTICE}
        file = Path(str(told.get("path") or "")) if way != TYPED else None
        if file is not None and not file.is_file():
            return {"ok": False, "why": FILE_GONE}
        pieces = pieces_of(told.get("pieces"))
        if way != OWN_FILE and not pieces:
            return {"ok": False, "why": NOTHING_TO_GO}
        if not line.get("link"):
            return {"ok": False, "why": NO_LINK}
        order = uuid.uuid4().hex
        how = "helper" if way == TYPED and self._fills(line) and self._filled_by(order, line, seen["title"], as_html(pieces), told) else "opened"
        if how == "opened" and not self._opener(line.get("open") or line["link"]):
            return {"ok": False, "why": NOT_OPENED}
        if file is not None:
            try:
                self._show(file)
            except OSError:
                pass  # its place is copied all the same
        with self._lock:
            ids = [str(one) for one in told.get("ids")]
            self._opened = [one for one in self._opened if not set(one["ids"]) & set(ids)]
            self._opened.append({"ids": ids, "title": seen["title"], "course": seen["course"], "key": line["key"], "place": line["name"], "at": _stamp(now), "due": seen["due"], "day": seen["day"], "way": way,
                                 "version": str(told.get("version") or "") if way != OWN_FILE else "", "number": told.get("number") if isinstance(told.get("number"), int) and way != OWN_FILE else 0, "had": line.get("at", "") if line.get("in") else "", "was": bool(line.get("in")),
                                 "in": "", "order": order if how == "helper" else "", "name": file.name if file else ""})
            self._keep()
        if line.get("tells"):
            threading.Thread(target=self._watch, args=(ids, _stamp(now)), name="noir-hand-in", daemon=True).start()
        on = [one for one in told.get("on") if isinstance(one, dict) and all(isinstance(one.get(name), int) for name in ("from", "to")) and isinstance(one.get("head"), str)] if isinstance(told.get("on"), list) and way == FILE else []
        return {"ok": True, "how": how, "order": order if how == "helper" else "", "steps": steps(line, way, seen["title"], on), "tells": bool(line.get("tells")), "place": line["name"]}

    # -- afterwards

    def _watch(self, ids: list[str], at: str) -> None:
        """A few looks at the place in the minutes after its page was opened, until it says it has the work."""
        before = 0
        for after in self._after:
            self._nap(after - before)
            before = after
            with self._lock:
                mine = next((one for one in self._opened if one["ids"] == ids and one["at"] == at), None)
                if not mine or mine["in"] or mine.get("dropped"):
                    return
            try:
                self._places.look_at(ids)
            except Exception:  # noqa: BLE001 - the next look, or the usual reading, will see
                pass

    def back(self) -> dict:
        """The student came back to Noir's window. Where a page was opened in the last hours and nothing is known of it since, its place is looked at now."""
        now, asked = self._now(), []
        with self._lock:
            if time.monotonic() - self._looked >= BACK_SECONDS or not self._looked:
                asked = [one["ids"] for one in self._opened if not one["in"] and not one.get("dropped") and (now - _moment(one["at"])) < timedelta(hours=BACK_HOURS)]
                if asked:
                    self._looked = time.monotonic()
        for ids in asked:
            self._places.look_at(ids)
        return self.listing()

    def heard(self) -> None:
        """The places were read again: which of the opened ones are there now. Said by the clock, once each."""
        told, changed = [], False
        with self._lock:
            for one in self._opened:
                if one["in"] or one.get("dropped"):
                    continue
                line = self._line(one)
                if not line or not line.get("in"):
                    continue
                since = _moment(one["at"])
                when = _moment(line.get("at"))
                # Handed in before the page was opened is not this one: the place says a later time for this, or, where it says no time, that it has it now and had not.
                # The place's clock and this computer's may be some minutes apart; one it already had is told from it by its own time.
                had = _moment(one.get("had"))
                if when is not None and (when < since - timedelta(minutes=SKEW_MINUTES) or had is not None and when <= had) or when is None and one.get("was"):
                    continue
                one["in"], one["told"] = _stamp(when or self._now()), when is not None  # where the place says no time, it is when Noir saw it there
                changed = True
                told.append(one)
            if changed:
                self._keep()
        for one in told:
            self._say({"title": f"{one['place']} has {one['title']}"[:60], "text": f"{self._arrived(one)}.", "open": one["ids"][0]})

    def _arrived(self, one: dict) -> str:
        return f"{'Handed in' if one.get('told') is not False else 'Seen there'} {at_words(one['in'], self._now())}"

    def _line(self, one: dict) -> dict | None:
        seen = self._places.handing(one["ids"])
        return next((line for line in seen["places"] if line["key"] == one["key"]), None) if seen.get("ok") else None

    def listing(self) -> dict:
        """What was opened and how it stands, and whether the helper puts answers in the page: {"opened", "fill"}. A row's `state` is "in", "not_in"
        (the place was read since and has nothing), or "waiting"."""
        now, rows = self._now(), []
        with self._lock:
            opened = [dict(one) for one in self._opened if not one.get("dropped")]
        for one in opened:
            row = {name: one.get(name) for name in ("ids", "title", "course", "key", "place", "at", "version", "number", "way", "in", "order")}
            if one["in"]:
                rows.append({**row, "state": "in", "says": self._arrived(one)})
                continue
            line, since = self._line(one), _moment(one["at"])
            due = _moment(one.get("due"))
            if not line or not line.get("tells") or (due and due.tzinfo and now - due > timedelta(days=FORGET_DAYS)):
                rows.append({**row, "state": "waiting", "says": ""})
                continue
            read = _moment(line.get("seen"))
            late = bool(due and due.tzinfo and due < now)
            when = at_words(one.get("due"), now, bool(one.get("day")))
            looked = bool(read and read > since and now - since >= timedelta(minutes=WAIT_MINUTES))
            if one.get("was"):
                # It has the one handed in before: "nothing from you" would be untrue. Where it says no time, a new one can't be told from that.
                says = f"You opened its page {at_words(one['at'], now)}. {one['place']} has the one you handed in before" + (", and Noir has seen nothing newer there." if one.get("had") else ", and doesn't say when it got it, so Noir can't tell whether this one arrived.")
                rows.append({**row, "state": "waiting", "says": says, "before": looked or not one.get("had")})
                continue
            says = f"You opened its page {at_words(one['at'], now)}, and {one['place']} still has nothing from you." + (f" It {'was' if late else 'is'} due {when}." if when else "")
            rows.append({**row, "state": "not_in" if looked else "waiting", "says": says})
        return {"opened": rows, "fill": self._fill_told()}

    def drop(self, ids) -> dict:
        """The student doesn't want to be reminded of one they opened."""
        with self._lock:
            for one in self._opened:
                if isinstance(ids, list) and set(one["ids"]) & {str(each) for each in ids}:
                    one["dropped"] = True
            self._keep()
        return self.listing()

    # -- the helper in the student's own browser

    def _fill_told(self) -> dict:
        helper = self._places.filler()
        status = helper.status() if helper else {}
        return {"here": bool(status.get("here")), "on": self._fill["on"], "agreed": bool(self._fill["agreed"]), "there": bool(status.get("there")), "old": bool(status.get("old")), "steps": status.get("steps") or [], "folder": status.get("folder") or "",
                "sites": [one["host"] for one in status.get("sites") or []], **{name: FILL[name] for name in ("title", "told", "warning", "agree", "go")}}

    def _fillable(self, line: dict) -> bool:
        """Whether this is a page of the kind the helper knows: a box to type in, at a site read whole, which said who is signed in."""
        return bool(not self.practice and not line.get("reply") and TYPED in line.get("ways", ()) and all(line.get(name) for name in ("site", "course", "assignment", "me")))

    def _fills(self, line: dict) -> bool:
        """Whether the helper can put a typed answer in this very page: switched on, there now, let into that site, and the page one of the kind it knows."""
        if not self._fill["on"] or not self._fillable(line):
            return False
        helper = self._places.filler()
        status = helper.status() if helper else {}
        return bool(status.get("there") and not status.get("old") and not status.get("paused") and any(f"https://{one['host']}" == line["site"] for one in status.get("sites") or []))

    def _filled_by(self, order: str, line: dict, title: str, markup: str, told: dict) -> bool:
        """The page is the helper's to open and fill: one order, for this assignment and this person. Whether it took it in a few seconds;
        where it didn't, the order is taken back and the student's own browser is asked to open the page."""
        helper = self._places.filler()
        if len(markup) > MAX_TEXT:
            return False
        number = told.get("number") if isinstance(told.get("number"), int) and not isinstance(told.get("number"), bool) else 0
        helper.fill({"id": order, "site": line["site"], "course": line["course"], "assignment": line["assignment"], "user": line["me"], "title": title, "says": f"Version {number}" if number else "Your answer", "html": markup})
        for _ in range(FILL_SECONDS * 4):
            if helper.filled(order):
                return True
            self._nap(0.25)
        helper.fill(None)
        return bool(helper.filled(order))

    def filled(self, order: str) -> dict:
        """How one filling went so far, in words."""
        helper = self._places.filler()
        how = helper.filled(str(order)) if helper and order else ""
        if how and how != "opened":
            helper.fill(None)  # it is over, one way or the other: the answer is not left lying in the helper's orders
        return {"how": how, "says": FILLED.get(how, "")}

    def switch(self, on: bool, agreed: bool = False) -> dict:
        """The student switched filling on, having agreed to what it says of itself, or off."""
        with self._lock:
            if on and not (agreed is True or self._fill["agreed"]):
                return {**self.listing(), "ok": False, "why": "Tick the box first."}
            if on:
                done = self._places.let_fill(True)
                if not done.get("ok"):
                    return {**self.listing(), "ok": False, "why": done.get("why", "")}
                self._fill = {"on": True, "agreed": self._fill["agreed"] or _stamp(self._now())}
            else:
                self._fill["on"] = False
                self._places.let_fill(False)
            self._keep()
        return {**self.listing(), "ok": True, "why": ""}

    def start(self) -> None:
        """As Noir opens: the helper is told again whether it fills, and an answer handed to it last time is not left with it."""
        helper = self._places.filler()
        if helper:
            helper.fill(None)
        if self._fill["on"]:
            self._places.let_fill(True)


__all__ = ["FILE_NAME", "FOLDER", "FILL", "FILLED", "TYPED", "FILE", "OWN_FILE", "LOOK_AFTER", "WAIT_MINUTES", "Printer", "HandIns", "as_html", "as_text", "as_page", "pages_of", "pieces_of", "has_formulas", "stands", "steps", "at_words"]
