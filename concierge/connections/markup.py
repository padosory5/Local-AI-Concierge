"""What a course site's page says, kept in the shape the site shows it.

A course site keeps an assignment's instructions and a syllabus as HTML. Until 23 December 2026 Noir
kept only their words (canvas._paragraphs), which loses what a student reads by: the numbers of a list,
what is bold, a subscript, a table, a formula. The user asked for an assignment's questions shown "same
as the questions on website", so a page is read here into blocks a window can draw without ever being
handed the site's HTML: paragraphs, headings, list items with the number the site would show, tables,
and inside each the runs of text with what they are (bold, a link, a formula, a picture's own words).

Code reads it, with the standard library's reader, and it never raises: a page is whatever a site or a
file changed by hand holds. Nothing here is run, loaded or fetched; a link is kept as an address only.

Text a page hides by its style (shown to nobody who looks at the page, there for a program that reads
it) is found and marked, never dropped and never passed on as if it were shown: `text_of` leaves it out,
`hidden_in` hands it over for the user to read. That finds the plain ways of hiding (no display, no size,
white on white, off the screen-reader's own class); it is not a promise that nothing else is hidden.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

MAX_MARKUP = 200_000  # characters of one page
MAX_BLOCKS = 1500
MAX_RUN = 4000  # characters of one run of text
MAX_CELLS = 2000  # of one table

P, HEAD, ITEM, PRE, QUOTE, TABLE = "p", "h", "li", "pre", "quote", "table"
BLOCK_TAGS = {"p", "div", "section", "article", "header", "footer", "main", "figure", "figcaption", "address", "dl", "dt", "dd", "details", "summary", "center", "form", "fieldset"}
HEAD_TAGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}
INLINE = {"b": "b", "strong": "b", "i": "i", "em": "i", "u": "u", "ins": "u", "sub": "sub", "sup": "sup", "code": "code", "kbd": "code", "tt": "code", "samp": "code", "var": "i", "cite": "i"}
NOT_SHOWN = {"script", "style", "head", "title", "template", "noscript", "object", "embed", "svg", "math", "select", "textarea", "button"}
VOID = {"br", "img", "hr", "input", "meta", "link", "source", "track", "wbr", "area", "base", "col", "param"}
# What a site adds for a screen reader after a link that leaves it. Not the instructor's words, and not hidden text worth showing.
SITE_OWN = re.compile(r"^\s*\(?links? to an external site\.?\)?\s*$|^\s*opens? in (?:a )?new (?:tab|window)\.?\s*$", re.I)
HIDDEN_STYLE = re.compile(
    r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0(?:\.0+)?(?:px|pt|em|rem|%)?\s*(?:;|$|!)|font-size\s*:\s*1px|opacity\s*:\s*0(?:\.0+)?\s*(?:;|$|!)|"
    r"(?<![-\w])color\s*:\s*(?:#fff(?:fff)?\b|white\b|transparent\b|rgba?\(\s*255\s*,\s*255\s*,\s*255\s*(?:,\s*[\d.]+\s*)?\)|rgba\([^)]*,\s*0(?:\.0+)?\s*\))|"
    r"(?:left|top|text-indent)\s*:\s*-\d{4,}px|(?:height|width)\s*:\s*0(?:px)?\s*(?:;|$|!)[^\"']*overflow\s*:\s*hidden", re.I)
HIDDEN_CLASS = re.compile(r"(?:^|\s)(?:screenreader-only|sr-only|visually-hidden|hidden|hide|invisible)(?:\s|$)", re.I)
A_FILE = re.compile(r"/(?:courses/(\d+)/)?files/(\d+)(?:/|$|\?)")
ROMAN = ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i"))


def _marker(kind: str, n: int) -> str:
    """What a list shows before its item: "3", "c", "iii", as the list's own type says."""
    if n < 1 or n > 3999:
        return str(n)
    if kind in ("a", "A"):
        letters, left = "", n
        while left > 0:
            left, at = divmod(left - 1, 26)
            letters = chr(97 + at) + letters
        return letters if kind == "a" else letters.upper()
    if kind in ("i", "I"):
        said, left = "", n
        for value, mark in ROMAN:
            while left >= value:
                said, left = said + mark, left - value
        return said if kind == "i" else said.upper()
    return str(n)


class _Page(HTMLParser):
    def __init__(self, base: str):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.blocks: list[dict] = []
        self.block: dict | None = None  # the block being filled
        self.open: list[tuple] = []  # every open tag: (name, what it set, whether it hides, the link it carries)
        self.lists: list[dict] = []  # the open lists: whether numbered, their type, the next number
        self.skip = 0  # inside something never shown
        self.pre = 0
        self.quote = 0
        self.table: dict | None = None  # the open table: its rows, and the cell being filled
        self.items = 0  # how deep in list items the text is

    # -- what the text is, from the tags open around it

    def _flags(self) -> dict:
        flags: dict = {}
        for _, sets, hides, link in self.open:
            for name in sets:
                flags[name] = True
            if hides:
                flags["hidden"] = True
            if link:
                flags["href"] = link
        return flags

    # -- blocks

    def _start(self, kind: str, **more) -> dict:
        self._end()
        self.block = {"kind": kind, "runs": [], "level": self.items, **more}
        return self.block

    def _end(self) -> None:
        block, self.block = self.block, None
        if block is None or len(self.blocks) >= MAX_BLOCKS:
            return
        block["runs"] = _tidy(block["runs"], block["kind"] == PRE)
        if block["runs"] or block.get("n"):
            self.blocks.append(block)

    def _runs(self) -> list:
        if self.table is not None and self.table["cell"] is not None:
            return self.table["cell"]
        if self.block is None:
            self.block = {"kind": PRE if self.pre else QUOTE if self.quote else P, "runs": [], "level": self.items}
        return self.block["runs"]

    def _say(self, text: str, **more) -> None:
        if text:
            self._runs().append({"t": text[:MAX_RUN], **self._flags(), **more})

    # -- the reader's own calls

    def handle_starttag(self, tag, attrs):
        told = {name: value or "" for name, value in attrs}
        if tag in NOT_SHOWN:
            self.skip += 1
            return
        if self.skip:
            return
        hides = bool(HIDDEN_STYLE.search(told.get("style", "")) or HIDDEN_CLASS.search(told.get("class", "")) or "hidden" in told)
        if tag == "br":
            self._say("\n")
            return
        if tag == "hr":
            self._end()
            return
        if tag == "img":
            formula = told.get("data-equation-content") or (told.get("alt", "")[6:].strip() if told.get("alt", "").lower().startswith("latex:") else "")
            if formula:  # a formula a site keeps as a picture says itself beside it
                self._say(" ".join(formula.split()), math=True, **({"hidden": True} if hides else {}))
            else:
                self._say(" ".join(told.get("alt", "").split()) or "picture", img=True, **_link(told.get("src", ""), self.base), **({"hidden": True} if hides else {}))
            return
        if tag in ("iframe", "video", "audio"):
            self._say(" ".join(told.get("title", "").split()) or "something to play", img=True, **_link(told.get("src", ""), self.base), **({"hidden": True} if hides else {}))
        if tag in VOID:
            return
        sets: tuple = ()
        link = ""
        if tag in INLINE:
            sets = (INLINE[tag],)
        elif tag == "a":
            link = _link(told.get("href", ""), self.base).get("href", "")
        elif tag == "span" and re.search(r"font-weight\s*:\s*(?:bold|[6-9]00)", told.get("style", ""), re.I):
            sets = ("b",)
        elif tag in ("ul", "ol", "menu"):
            self._end()
            try:
                first = int(told.get("start", "1"))
            except ValueError:
                first = 1
            self.lists.append({"numbered": tag == "ol", "type": told.get("type", "1") if told.get("type", "1") in ("1", "a", "A", "i", "I") else "1", "next": first})
        elif tag == "li":
            inside = self.lists[-1] if self.lists else {"numbered": False, "type": "1", "next": 1}
            if inside["numbered"]:
                try:
                    inside["next"] = int(told["value"]) if "value" in told else inside["next"]
                except ValueError:
                    pass
            self._end()
            self.items = max(1, len(self.lists))
            self._start(ITEM, n=_marker(inside["type"], inside["next"]) if inside["numbered"] else "")
            inside["next"] += 1
        elif tag in HEAD_TAGS:
            self._start(HEAD, size=HEAD_TAGS[tag])
        elif tag == "pre":
            self.pre += 1
            self._start(PRE)
        elif tag == "blockquote":
            self.quote += 1
            self._start(QUOTE)
        elif tag == "table":
            self._end()
            if self.table is None:  # a table inside a table is read as more of the same cell
                self.table = {"rows": [], "row": None, "cell": None, "cells": 0, "level": self.items, "hidden": hides}
        elif tag == "tr" and self.table is not None:
            self._row()
            self.table["row"] = []
        elif tag in ("td", "th") and self.table is not None:
            self._cell()
            if self.table["row"] is None:
                self.table["row"] = []
            self.table["cell"] = []
        elif tag in BLOCK_TAGS and (self.table is None or self.table["cell"] is None):
            self._start(QUOTE if self.quote else P)
        elif tag in BLOCK_TAGS:
            self._say("\n")
        self.open.append((tag, sets, hides, link))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and tag not in NOT_SHOWN:
            self.handle_endtag(tag)
        elif tag in NOT_SHOWN:
            self.skip = max(0, self.skip - 1)

    def handle_endtag(self, tag):
        if tag in NOT_SHOWN:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip or tag in VOID:
            return
        for at in range(len(self.open) - 1, -1, -1):  # a tag closed that was never opened closes nothing
            if self.open[at][0] == tag:
                del self.open[at:]
                break
        else:
            return
        if tag in ("ul", "ol", "menu"):
            self._end()
            if self.lists:
                self.lists.pop()
            self.items = len(self.lists)
        elif tag == "li":
            self._end()
        elif tag in HEAD_TAGS:
            self._end()
        elif tag == "pre":
            self.pre = max(0, self.pre - 1)
            self._end()
        elif tag == "blockquote":
            self.quote = max(0, self.quote - 1)
            self._end()
        elif tag == "table" and self.table is not None and not any(name == "table" for name, *_ in self.open):
            self._row()
            table, self.table = self.table, None
            rows = [row for row in table["rows"] if any(cell for cell in row)]
            if rows and len(self.blocks) < MAX_BLOCKS:
                self.blocks.append({"kind": TABLE, "rows": rows, "level": table["level"], **({"hidden": True} if table["hidden"] else {})})
        elif tag == "tr" and self.table is not None:
            self._row()
        elif tag in ("td", "th") and self.table is not None:
            self._cell()
        elif tag in BLOCK_TAGS and (self.table is None or self.table["cell"] is None):
            self._end()

    def handle_data(self, data):
        if not self.skip:
            self._say(data)

    def _cell(self) -> None:
        table = self.table
        if table["cell"] is not None and table["row"] is not None and table["cells"] < MAX_CELLS:
            table["row"].append(_tidy(table["cell"], False))
            table["cells"] += 1
        table["cell"] = None

    def _row(self) -> None:
        self._cell()
        if self.table["row"]:
            self.table["rows"].append(self.table["row"])
        self.table["row"] = None


def _link(address: str, base: str) -> dict:
    """An address a page names, whole, only when it is a web address: a page's own script or data is none."""
    address = str(address or "").strip()
    if not address or address.startswith("#"):
        return {}
    try:
        whole = urljoin(base, address) if base else address
        parts = urlsplit(whole)
    except ValueError:
        return {}
    return {"href": whole[:2000]} if parts.scheme in ("http", "https") and parts.netloc else {}


def _tidy(runs: list, pre: bool) -> list:
    """Runs with their spaces closed up as a page shows them, runs of one kind joined, and nothing empty at either end."""
    out: list[dict] = []
    for run in runs:
        text = run["t"] if pre or run.get("math") else re.sub(r"[ \t\r\f\v\u00a0]+", " ", run["t"].replace("\n", "\n" if run["t"] == "\n" else " "))
        if not text:
            continue
        kind = {name: value for name, value in run.items() if name != "t"}
        if kind.get("hidden") and SITE_OWN.match(text):
            continue  # the site's own words for a screen reader, after a link that leaves it
        if out and {name: value for name, value in out[-1].items() if name != "t"} == kind and not kind.get("img") and not kind.get("math"):
            joined = out[-1]["t"] + text
            out[-1]["t"] = joined if pre else re.sub(r" {2,}", " ", joined)
        else:
            out.append({"t": text, **kind})
    if not pre:
        while out and not out[0]["t"].strip() and not out[0].get("img"):
            out.pop(0)
        while out and not out[-1]["t"].strip() and not out[-1].get("img"):
            out.pop()
        if out:
            out[0]["t"] = out[0]["t"].lstrip(" ") if out[0]["t"] != "\n" else out[0]["t"]
            out[-1]["t"] = out[-1]["t"].rstrip(" ") if out[-1]["t"] != "\n" else out[-1]["t"]
        out = [run for run in out if run["t"]]
    return out


def blocks_of(markup, base: str = "") -> list[dict]:
    """A page's HTML as blocks. Each is {"kind", "runs", "level"} (a list item also "n", what the list shows
    before it, "" for a bullet; a heading "size"), or {"kind": "table", "rows", "level"}. A run is {"t"} with what
    it is: "b", "i", "u", "sub", "sup", "code", "math" (a formula, as LaTeX), "img" (a picture, by its own words),
    "href" (where a link leads), "hidden" (the page shows it to nobody)."""
    page = _Page(str(base or ""))
    try:
        page.feed(str(markup or "")[:MAX_MARKUP])
        page.close()
    except Exception:
        pass  # whatever was read before the page stopped making sense is what there is
    try:
        if page.table is not None:
            page._row()
            rows = [row for row in page.table["rows"] if any(cell for cell in row)]
            if rows:
                page.blocks.append({"kind": TABLE, "rows": rows, "level": page.table["level"]})
        page._end()
    except Exception:
        pass
    return page.blocks[:MAX_BLOCKS]


def from_text(text) -> list[dict]:
    """Plain words (a file's text, something pasted) as blocks: a paragraph for each run of lines, and a line that
    starts with a number or a letter and a full stop or bracket kept as a line of its own."""
    blocks: list[dict] = []
    lines: list[str] = []

    def flush():
        if lines:
            blocks.append({"kind": P, "runs": [{"t": " ".join(lines)}], "level": 0})
            lines.clear()

    for raw in str(text or "")[:MAX_MARKUP * 3].splitlines():
        line = " ".join(raw.split())
        if not line:
            flush()
        elif re.match(r"^(?:\(?\d{1,2}[.)]|\(?[a-zA-Z][.)]|(?:question|problem|exercise|task|part|q)\s*\.?\s*\d{1,2}\b|[-•*·]\s)", line, re.I):
            flush()
            lines.append(line)
        else:
            lines.append(line)
        if len(blocks) >= MAX_BLOCKS:
            break
    flush()
    return blocks[:MAX_BLOCKS]


def _shown(runs: list, hidden: bool = False) -> str:
    said = []
    for run in runs:
        if bool(run.get("hidden")) != hidden:
            continue
        said.append(f"${run['t']}$" if run.get("math") else f"[picture: {run['t']}]" if run.get("img") else run["t"])
    return re.sub(r"[ \t]+", " ", "".join(said)).strip()


def line_of(block: dict, hidden: bool = False) -> str:
    """One block's words as a page shows them (or, with `hidden`, the words it shows to nobody)."""
    if block.get("kind") == TABLE:
        if bool(block.get("hidden")) and not hidden:
            return ""
        rows = [" | ".join(_shown(cell, hidden and not block.get("hidden")) for cell in row) for row in block.get("rows", [])]
        return "\n".join(row for row in rows if row.replace("|", "").strip())
    return _shown(block.get("runs", []), hidden)


def text_of(blocks: list[dict]) -> str:
    """The words a page shows, for a file or a model: paragraphs apart, a list item behind its own number or a dash.
    What the page hides is left out."""
    said = []
    for block in blocks if isinstance(blocks, list) else []:
        line = line_of(block)
        if not line:
            continue
        if block.get("kind") == ITEM:
            line = "  " * max(0, int(block.get("level", 1)) - 1) + (f"{block['n']}. " if block.get("n") else "- ") + line
        said.append(line)
    return "\n\n".join(said)


def hidden_in(blocks: list[dict]) -> list[str]:
    """What a page holds and shows to nobody, a line for each block it was found in."""
    found = []
    for block in blocks if isinstance(blocks, list) else []:
        line = line_of(block, hidden=True)
        if line:
            found.append(line[:MAX_RUN])
    return found


def without_hidden(blocks: list[dict]) -> list[dict]:
    """The blocks as a page shows them: what it hides taken out, and a block that was only that left out."""
    out = []
    for block in blocks if isinstance(blocks, list) else []:
        if block.get("kind") == TABLE:
            if not block.get("hidden"):
                out.append({**block, "rows": [[[run for run in cell if not run.get("hidden")] for cell in row] for row in block.get("rows", [])]})
            continue
        runs = [run for run in block.get("runs", []) if not run.get("hidden")]
        if any(run["t"].strip() for run in runs):
            out.append({**block, "runs": runs})
    return out


def files_in(blocks: list[dict], site: str = "") -> list[dict]:
    """The site's own files a page links to: [{"course", "file", "name", "href"}], each once, in the page's order.
    Only what the page shows: a link it hides is not followed. With `site` (the address the page was read at), a link
    to another site is no file of this one, however its address looks."""
    found, seen = [], set()
    home = urlsplit(site).netloc.lower() if site else ""

    def look(runs):
        for run in runs:
            where = urlsplit(run.get("href", "")) if run.get("href") and not run.get("hidden") and not run.get("img") else None
            match = A_FILE.search(where.path + "/") if where and (not home or where.netloc.lower() == home) else None
            if match and match.group(2) not in seen:
                seen.add(match.group(2))
                found.append({"course": match.group(1) or "", "file": match.group(2), "name": " ".join(run["t"].split())[:200] or "a file", "href": run["href"]})

    for block in blocks if isinstance(blocks, list) else []:
        if block.get("kind") == TABLE:
            for row in block.get("rows", []):
                for cell in row:
                    look(cell)
        else:
            look(block.get("runs", []))
    return found
