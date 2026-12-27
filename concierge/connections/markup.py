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
White words are hidden only where what is behind them is light: on a dark band they are the heading a
page shows best, and called hidden, "Answer only ONE prompt" was kept from the writer (review, 26 December 2026).

Text a page crosses out is kept as that ("s"): it is drawn so, and left out of the words, since it is withdrawn.
"""

from __future__ import annotations

import functools
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

MAX_MARKUP = 200_000  # characters of one page
MAX_BLOCKS = 1500
MAX_RUN = 4000  # characters of one hidden line shown to the user
MAX_CELLS = 2000  # of one table

P, HEAD, ITEM, PRE, QUOTE, TABLE = "p", "h", "li", "pre", "quote", "table"
BLOCK_TAGS = {"p", "div", "section", "article", "header", "footer", "main", "figure", "figcaption", "address", "dl", "dt", "dd", "details", "summary", "center", "form", "fieldset"}
HEAD_TAGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}
INLINE = {"b": "b", "strong": "b", "i": "i", "em": "i", "u": "u", "ins": "u", "sub": "sub", "sup": "sup", "code": "code", "kbd": "code", "tt": "code", "samp": "code", "var": "i", "cite": "i", "s": "s", "del": "s", "strike": "s"}
NOT_SHOWN = {"script", "style", "head", "title", "template", "noscript", "object", "svg", "math", "select", "textarea", "button"}
# What an unclosed tag is closed by, as a browser closes it: a paragraph by the next block, a list item, a cell and a row by the next of theirs.
ENDS_P = BLOCK_TAGS | set(HEAD_TAGS) | {"ul", "ol", "menu", "table", "pre", "blockquote", "hr"}
VOID = {"embed", "br", "img", "hr", "input", "meta", "link", "source", "track", "wbr", "area", "base", "col", "param"}
# What a site adds for a screen reader after a link that leaves it. Not the instructor's words, and not hidden text worth showing.
SITE_OWN = re.compile(r"^\s*\(?links? to an external site\.?\)?\s*$|^\s*opens? in (?:a )?new (?:tab|window)\.?\s*$", re.I)
A_LENGTH = re.compile(r"^(-?\d*\.?\d+)\s*(px|pt|em|rem|ex|ch|vw|vh|cm|mm|in|%)?$")
IN_PIXELS = {"": 1.0, "px": 1.0, "pt": 1.33, "em": 16.0, "rem": 16.0, "ex": 8.0, "ch": 8.0, "vw": 14.0, "vh": 9.0, "cm": 37.8, "mm": 3.78, "in": 96.0, "%": 0.16}
A_COLOUR = re.compile(r"(?:rgb|hsl)a?\([^()]*\)|#[0-9a-f]{3,8}\b|\b[a-z]+\b")
PALE_BEHIND = 208  # and what is behind them may be a little darker than that, and they are seen by nobody still
PALE = 238  # of 255, in each of a colour's three parts: words this light on a page this light are seen by nobody
A_DATA_ADDRESS = re.compile(r"\bdata:[a-z]+/[^\"'\s)>]{100,}", re.I)  # a picture written into the page itself: it says nothing, and one of them used the page's whole room
HIDDEN_CLASS = re.compile(r"(?:^|\s)(?:screenreader-only|sr-only|visually-hidden|hidden|hide|invisible)(?:\s|$)", re.I)
A_FILE = re.compile(r"/(?:courses/(\d+)/)?files/(\d+)(?:/|$|\?)")
ROMAN = ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i"))


def _style(text: str) -> dict:
    """A tag's own style, setting by setting."""
    told = {}
    for one in str(text or "").split(";"):
        name, colon, value = one.partition(":")
        if colon:
            told[name.strip().lower()] = re.sub(r"\s*!\s*important\s*$", "", value.strip().lower())
    return told


def _pixels(value) -> float | None:
    found = A_LENGTH.match(str(value or "").strip())
    return float(found.group(1)) * IN_PIXELS[found.group(2) or ""] if found else None


def _colour(value) -> tuple | None:
    """A colour as (red, green, blue, how much of it is seen), or None for what is no colour."""
    value = str(value or "").strip().lower()
    if value == "transparent":
        return 0, 0, 0, 0.0
    value = _by_name().get(value, value)
    found = re.match(r"^#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$", value)
    if found:
        digits = found.group(1)
        digits = "".join(one * 2 for one in digits) if len(digits) < 6 else digits
        parts = [int(digits[at:at + 2], 16) for at in range(0, len(digits), 2)]
        return *parts[:3], parts[3] / 255 if len(parts) > 3 else 1.0
    found = re.match(r"^(rgb|hsl)a?\(([^()]*)\)$", value)
    if not found:
        return None
    parts = [one for one in re.split(r"[\s,/]+", found.group(2).strip()) if one]
    try:
        numbers = [float(one.rstrip("%").replace("deg", "")) / (100 if one.endswith("%") else 1) for one in parts]
    except ValueError:
        return None
    if len(numbers) < 3:
        return None
    seen = numbers[3] if len(numbers) > 3 else 1.0
    if found.group(1) == "hsl":  # by its lightness alone, which is all that is asked of it
        return *(numbers[2] * 255,) * 3, seen
    return *(one * 255 if part.endswith("%") else one for one, part in zip(numbers[:3], parts)), seen


def _light(colour: tuple | None) -> bool:
    return colour is not None and colour[3] > 0.05 and min(colour[:3]) >= PALE


@functools.cache
def _by_name() -> dict[str, str]:
    """Every colour a page may give by its name, as its numbers."""
    from PIL import ImageColor

    return {name: value for name, value in ImageColor.colormap.items() if isinstance(value, str) and re.fullmatch(r"#[0-9a-f]{6}", value)}


def _behind(value: str) -> str | None:
    """What a tag puts behind its words, as its style writes it, whatever else that says ("rgb(255, 255, 255) none repeat scroll"): "pale"
    where white words on it are seen by nobody, "dark", or None where it puts nothing there or what it puts can't be told: then it is as
    the page around it, and white words are not taken for ones that show."""
    if "url(" in value:
        return "dark"  # a picture
    seen = [one for one in (_colour(part) for part in A_COLOUR.findall(value)) if one is not None and one[3] > 0.05]
    return None if not seen else "pale" if all(min(one[:3]) >= PALE_BEHIND for one in seen) else "dark"


def _gone(style: dict) -> bool:
    """Whether a tag's own style shows what is in it to nobody, whatever its colour: read by its values, however they are written."""
    size, clip = _pixels(style.get("font-size")), style.get("clip", "") + " " + style.get("clip-path", "")
    away = [_pixels(style.get(name)) for name in ("left", "right", "top", "text-indent", "margin-left", "margin-top")]
    try:
        faint = float(style.get("opacity", "1").rstrip("%")) / (100 if style.get("opacity", "").endswith("%") else 1) <= 0.05
    except ValueError:
        faint = False
    no_room = any((_pixels(style.get(name)) or 0) <= 1 and style.get(name) is not None and _pixels(style.get(name)) is not None for name in ("height", "width", "max-height", "max-width")) and "hidden" in style.get("overflow", "")
    return (style.get("display") == "none" or style.get("visibility") in ("hidden", "collapse") or faint or (size is not None and size <= 2) or no_room
            or any(one is not None and one <= -500 for one in away) or bool(re.search(r"rect\(\s*(?:[01](?:px)?[\s,]+){3}[01](?:px)?\s*\)|inset\(\s*(?:5\d|[6-9]\d|100)%", clip)) or bool(re.search(r"scale\(\s*0(?:\.0+)?\s*[,)]", style.get("transform", ""))))


def _bounded(markup: str) -> str:
    """A page's markup less what makes no sense of it: a tag or a comment that never ends is read from every place it could have begun, and
    a page of a few of them held everything up for half a minute (review, 26 December 2026)."""
    markup = A_DATA_ADDRESS.sub("data:,", markup)[:MAX_MARKUP]
    last = markup.rfind("-->")
    open_ = markup.find("<!--", last + 3 if last >= 0 else 0)
    if open_ >= 0:  # comments nobody closed
        markup = markup[:open_] + markup[open_:].replace("<!--", " ")
    end = markup.rfind(">")
    return markup[:end + 1] + markup[end + 1:].replace("<", " ")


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
        self.open: list[tuple] = []  # every open tag: (name, what it set, whether it hides, the link it carries, the colour of its words, what is behind them)
        self.lists: list[dict] = []  # the open lists: whether numbered, their type, the next number
        self.skip = 0  # inside something never shown
        self.pre = 0
        self.quote = 0
        self.table: dict | None = None  # the open table: its rows, and the cell being filled
        self.items = 0  # how deep in list items the text is

    # -- what the text is, from the tags open around it

    def _flags(self) -> dict:
        flags: dict = {}
        words = behind = None
        for _, sets, hides, link, colour, back in self.open:
            for name in sets:
                flags[name] = True
            if hides:
                flags["hidden"] = True
            if link:
                flags["href"] = link
            words, behind = colour or words, back or behind
        if words == "none" or (words == "pale" and behind in (None, "pale")):  # white on white; on anything dark it is what a page shows best
            flags["hidden"] = True
        return flags

    def _close(self, tags, bounds) -> None:
        """Close the nearest of these tags that is still open, unless one of `bounds` was opened inside it."""
        for name, *_ in reversed(self.open):
            if name in tags:
                self.handle_endtag(name)
                return
            if name in bounds:
                return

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
            self._runs().append({"t": text, **self._flags(), **more})

    # -- the reader's own calls

    def handle_starttag(self, tag, attrs):
        told = {name: value or "" for name, value in attrs}
        if tag in NOT_SHOWN:
            self.skip += 1
            return
        if self.skip:
            return
        if tag in ENDS_P:
            self._close(("p",), ("table", "td", "th", "caption"))
        if tag == "li":
            self._close(("li",), ("ul", "ol", "menu", "table", "td", "th"))
        elif tag in ("td", "th", "tr"):
            self._close(("td", "th"), ("table",))
            if tag == "tr":
                self._close(("tr",), ("table",))
        # A page that hides its whole body until a script shows it hides no line from its reader: read so, a public problem set was empty.
        style = _style(told.get("style", ""))
        hides = tag not in ("html", "body") and bool(_gone(style) or HIDDEN_CLASS.search(told.get("class", "")) or "hidden" in told)
        said = style.get("color") or (told.get("color", "") if tag == "font" else "")
        ink = _colour(said)
        words = None if said in ("", "inherit") else "dark" if ink is None else "none" if ink[3] <= 0.05 else "pale" if _light(ink) else "dark"
        back = (style.get("background-color") or style.get("background") or told.get("bgcolor") or "").strip().lower()
        behind = _behind(back)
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
        if tag in ("iframe", "video", "audio", "embed"):
            self._say(" ".join(told.get("title", "").split()) or ("something shown in the page" if tag == "embed" else "something to play"), img=True, **_link(told.get("src", ""), self.base), **({"hidden": True} if hides else {}))
        if tag in VOID:
            return
        sets: tuple = ()
        link = ""
        if tag in INLINE:
            sets = (INLINE[tag],)
        elif tag == "a":
            link = _link(told.get("href", ""), self.base).get("href", "")
        elif tag == "span" and re.match(r"bold|[6-9]00", style.get("font-weight", "")):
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
            # A paragraph right inside a list item is what the item says: read as one of its own, a list written so by an editor lost its numbers.
            if not (self.block and self.block["kind"] == ITEM and not any(run["t"].strip() for run in self.block["runs"])):
                self._start(QUOTE if self.quote else P)
        elif tag in BLOCK_TAGS:
            self._say("\n")
        if "line-through" in style.get("text-decoration", "") + style.get("text-decoration-line", ""):
            sets = (*sets, "s")
        self.open.append((tag, sets, hides, link, words, behind))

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
    it is: "b", "i", "u", "s" (crossed out), "sub", "sup", "code", "math" (a formula, as LaTeX), "img" (a picture, by its own words),
    "href" (where a link leads), "hidden" (the page shows it to nobody)."""
    page = _Page(str(base or ""))
    try:
        page.feed(_bounded(str(markup or "")))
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


def was_cut(markup) -> bool:
    """Whether a page is longer than what is read of one."""
    return isinstance(markup, str) and len(A_DATA_ADDRESS.sub("data:,", markup)) >= MAX_MARKUP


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
        if bool(run.get("hidden")) != hidden or (run.get("s") and not hidden):
            continue  # what is crossed out is withdrawn: it is drawn so, and said to nobody as if it stood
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
