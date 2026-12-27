"""An assignment's PDF, shown as it looks and split into its own questions.

The user asked (23 December 2026) for an assignment's questions to be shown the way the site shows them. Most
homework is a PDF, and a PDF's words are not what it looks like: `i(t) = 3e^(-t/2) mA` comes out as
"i(t) = 3e mA -t/2", a circuit as the names of its resistors with nothing said of how they are wired. So a
question of a PDF is shown as a picture cut out of the page it stands on, and its words are kept beside it
only to be read aloud, searched, and matched with an answer.

Where a question starts is decided in code, from the lines of the page and where they stand (`found_on`), by the
rules `questions.py` has for any page: lines that name themselves, else a list numbered at one left edge. No model
is asked. Where the cut goes is decided by the page's own white: just above the line a question starts with, at
the first row with nothing on it, so a tall formula or a drawing is never cut through. A line every page repeats
at its top or its foot (a course's name, a page number) belongs to no question. A page set in two columns can't be
cut this way, and a scan has no lines to go by: such a paper is shown page by page, as one thing.

Read with pdfium, the reader Chrome uses for PDFs (the package pypdfium2). It is not made to be asked from two
threads at once, so one thread asks at a time. Words a page paints so that nobody sees them (white on white, or a
point high) are no words of the paper: they are kept apart (`hidden`), to be shown to the user and handed to no model. A file it can't open is no paper, and whoever asked goes on with
the file's words as before. Nothing here reaches the internet, and nothing in a file is run.
"""

from __future__ import annotations

import base64
import ctypes
import io
import re
import threading
from collections import Counter, OrderedDict
from pathlib import Path

from . import markup
from .questions import ASKS, MARKED, MAX_LABEL, MAX_QUESTIONS, NAMED, STEP, follows, in_order, parts_of, told_apart

MAX_PAGES = 40          # of one paper: read, shown and split
MAX_BYTES = 40_000_000  # a file larger than this is no homework sheet
SCALE = 2.0             # pixels for each point of the page: sharp on a screen that shows two for one
MOST_PIXELS = 9_000_000  # of one page drawn: a poster's page is drawn smaller, or it would take gigabytes
MOST_PNG = 600_000      # bytes of a picture for the page: a scan in colour is handed on as a photograph is
EDGE = 5                # points of white left around what is cut out
HEAD_SHARE, FOOT_SHARE = 0.09, 0.90  # where on a page a line that repeats is its heading or its foot
NEAR = 8                # points: two numbers of one list stand at one left edge, though "10." begins before "9."
WORD_GAP = 0.1          # of a line's height: a wider space than this between two letters is one between words
MAX_LETTERS = 20_000    # of one page: a page of homework has two or three thousand
TINY = 2.5              # points: letters of a line this low can't be read by anyone
DARK = 200              # a pixel darker than this (of 255) is ink: a pale line under a table is still seen, a scan's grey is not
KEPT_READ, KEPT_PICTURES = 24, 96  # papers read, and pictures drawn, kept in memory

# A line that is nothing but a part's heading: "Part II.", "Section A: Circuits". Its numbers may start again after it.
SECTION = re.compile(r"^\s*(part|section)\s+([ivx]{1,4}|[a-z]|\d{1,2})\b\s*(?:[.:)\-–—].{0,60})?$", re.I)
# A line that starts with a number of its own: "1.", "2)", "(3)", "2.7", "4 (10 points)".
LEADS = re.compile(r"^\s*(?:\(?(\d{1,2})[.)]|(\d{1,2}(?:[.\-–]\d{1,2}){1,2})[.):]?|(\d{1,2})(?=\s*[(\[]\s*\d+\s*(?:points?|pts?|marks?)\b))(?=\s|$)", re.I)
PAGE_NUMBER = re.compile(r"^\W*(?:page\s*)?\d{1,3}(?:\s*(?:/|of)\s*\d{1,3})?\W*$", re.I)

_one = threading.Lock()
_read: OrderedDict = OrderedDict()
_drawn: OrderedDict = OrderedDict()


def _kept(held: OrderedDict, key, most: int, make):
    """What was made for this key before, or made now and kept."""
    if key in held:
        held.move_to_end(key)
        return held[key]
    held[key] = made = make()
    while len(held) > most:
        held.popitem(last=False)
    return made


def _mark(path: Path) -> tuple:
    told = path.stat()
    return str(path), told.st_mtime_ns, told.st_size


# ---------------------------------------------------------------- the lines of a page, and where they stand


def _scale(page) -> float:
    """How many pixels a point of this page is drawn as."""
    width, height = page.get_size()
    return min(SCALE, (MOST_PIXELS / max(1.0, width * height)) ** 0.5)


def _placed(page):
    """Where a point of a page's own drawing stands on the page as it is seen, in points from its top left. A page may be cropped, or turned
    a quarter round: its letters are told by where they were drawn, and read as if that were where they are seen, each question was shown
    with its neighbour's picture (review, 26 December 2026)."""
    import pypdfium2.raw as raw

    width, height = page.get_size()
    big = 1 << 20
    at = lambda x, y: (raw.FPDF_PageToDevice(page.raw, 0, 0, big, big, 0, x, y, right, down), right.value / big * width, down.value / big * height)[1:]  # noqa: E731
    right, down = ctypes.c_int(), ctypes.c_int()
    x0, y0 = at(0, 0)
    (xa, ya), (xb, yb) = at(100, 0), at(0, 100)
    ax, ay, bx, by = (xa - x0) / 100, (ya - y0) / 100, (xb - x0) / 100, (yb - y0) / 100
    return lambda x, y: (x0 + ax * x + bx * y, y0 + ay * x + by * y)


def _letters(page) -> tuple[list[tuple], float, float]:
    """Every letter of a page with where it stands, in points from the page's top left: (its line's top and bottom by the font, its left
    and right, its own ink's top and bottom, the letter, and the left and right of the room its font gives it, by which words are told
    apart: the ink of a "1" stands far from its neighbours). Letter by letter, since a page's words are told in the order they were
    painted, which on some papers puts a question's number after its line. And, apart, the letters that are painted so that nobody
    sees them (`_unseen`)."""
    import pypdfium2.raw as raw

    width, height = page.get_size()
    text, out, faint, aside = page.get_textpage(), [], [], 0
    colour, place, turned, bands = [ctypes.c_uint() for _ in range(4)], _placed(page), page.get_rotation(), _dark_bands(page)
    for at in range(min(text.count_chars(), MAX_LETTERS)):
        letter = raw.FPDFText_GetUnicode(text.raw, at)
        if letter <= 32 or letter in (0xA0, 0xAD, 0xFFFE, 0xFFFF) or letter > 0x10FFFF or 0xD800 <= letter <= 0xDFFF:
            continue
        box, line = text.get_charbox(at), text.get_charbox(at, loose=True)
        if box[2] > box[0] and line[3] > line[1]:
            (one_x, one_y), (two_x, two_y) = place(box[0], box[1]), place(box[2], box[3])
            (row_x, row_y), (row_xx, row_yy) = place(line[0], line[1]), place(line[2], line[3])
            left, right, over, under = min(one_x, two_x), max(one_x, two_x), min(one_y, two_y), max(one_y, two_y)
            if right <= 0 or left >= width or under <= 0 or over >= height:
                continue  # cropped away: nobody sees it
            # A letter that doesn't stand upright on the page as it is seen: a page of them has no lines to go by.
            aside += round((raw.FPDFText_GetCharAngle(text.raw, at) / 6.283185307 * 360 + turned) / 90) % 4 != 0
            one = (min(row_y, row_yy), max(row_y, row_yy), left, right, over, under, chr(letter), min(row_x, row_xx), max(row_x, row_xx))
            red, green, blue, solid = (each.value for each in colour) if raw.FPDFText_GetFillColor(text.raw, at, *colour) else (0, 0, 0, 255)
            pale = solid < 60 or min(red, green, blue) > 190 or (max(red, green, blue) < 90 and any(x <= left and right <= xx and y <= over and under <= yy for x, y, xx, yy in bands))
            (faint if pale or one[1] - one[0] < TINY else out).append(one)
    if faint:
        gone = _unseen(page, faint)
        out += [one for one in faint if one not in gone]
        faint = [one for one in faint if one in gone]
    if aside * 2 > len(out) + len(faint):
        return [], faint, width, height
    return out, faint, width, height


def _dark_bands(page) -> list[tuple]:
    """The dark shapes on a page large enough to hide words that are as dark as they are."""
    import pypdfium2.raw as raw

    found, place, colour = [], _placed(page), [ctypes.c_uint() for _ in range(4)]
    for one in page.get_objects(filter=[raw.FPDF_PAGEOBJ_PATH], max_depth=2):
        if raw.FPDFPageObj_GetFillColor(one.raw, *colour) and max(each.value for each in colour[:3]) < 90 and colour[3].value > 200:
            left, bottom, right, top = one.get_bounds()
            (x, y), (xx, yy) = place(left, bottom), place(right, top)
            if abs(xx - x) > 12 and abs(yy - y) > 6:
                found.append((min(x, xx), min(y, yy), max(x, xx), max(y, yy)))
        if len(found) >= 200:
            break
    return found


def _unseen(page, faint: list[tuple]) -> set[tuple]:
    """Which of some pale or tiny letters can't be seen on the page as it is drawn: too small to read, or no darker or lighter than
    what is behind them. White letters on a dark band are plain to see, and stay words of the page."""
    scale = _scale(page)
    grey = page.render(scale=scale).to_pil().convert("L")
    gone = set()
    for one in faint:
        box = (max(0, int(one[2] * scale) - 1), max(0, int(one[4] * scale) - 1), min(grey.width, int(one[3] * scale) + 2), min(grey.height, int(one[5] * scale) + 2))
        if one[1] - one[0] < TINY or box[0] >= box[2] or box[1] >= box[3]:
            gone.add(one)
            continue
        dark, light = grey.crop(box).getextrema()
        if light - dark < 40:
            gone.add(one)
    return gone


def _two_columns(letters: list[tuple], width: float) -> bool:
    """Whether a page's words stand in two columns: a strip down its middle that nothing crosses, with several lines on each side."""
    if not letters:
        return False
    for middle in (width * share for share in (0.5, 0.48, 0.52, 0.46, 0.54)):
        if any(one[2] < middle + 5 and one[3] > middle - 5 for one in letters):
            continue
        sides = [{round(one[0] / 6) for one in letters if (one[2] > middle) == side} for side in (False, True)]
        if min(len(side) for side in sides) >= 8:
            return True
    return False


def _lines(page, number: int) -> tuple[list[dict], bool, list[str]]:
    """A page's lines of words from its top down, each with where its ink stands in points; whether it is set in two columns; and the
    lines of words on it that nobody can see."""
    letters, faint, width, _ = _letters(page)
    return _rows(letters, number), _two_columns(letters, width), [line["text"] for line in _rows(faint, number)]


def _rows(letters: list[tuple], number: int) -> list[dict]:
    rows: list[list] = []
    for one in sorted(letters, key=lambda each: (each[0] + each[1]) / 2):
        middle = (one[0] + one[1]) / 2
        if rows and rows[-1][0] <= middle <= rows[-1][1]:
            row = rows[-1]
            # As tall as its tallest letter's line: a raised power belongs to the line it is on, and pulls no other line in.
            if one[1] - one[0] > row[1] - row[0]:
                row[0], row[1] = one[0], one[1]
            row[2].append(one)
        else:
            rows.append([one[0], one[1], [one]])
    lines = []
    for top, bottom, held in rows:
        held.sort(key=lambda one: one[2])
        said, last = "", None
        for one in held:
            if last is not None and one[7] - last > WORD_GAP * (bottom - top):
                said += " "
            said += one[6]
            last = one[8] if last is None else max(last, one[8])
        lines.append({"page": number, "top": min(one[4] for one in held), "bottom": max(one[5] for one in held), "left": held[0][2], "right": max(one[3] for one in held), "text": said})
    return lines


def _repeated(pages: list[dict]) -> None:
    """Mark the lines that are a page's heading or foot: said on another page too at the same height, or only a page's number."""
    plain = lambda line: re.sub(r"\d+", "#", line["text"].lower())  # noqa: E731
    seen = Counter((plain(line), round(line["top"] / 4)) for page in pages for line in page["lines"])
    for page in pages:
        for line in page["lines"]:
            edge = line["bottom"] <= page["height"] * HEAD_SHARE or line["top"] >= page["height"] * FOOT_SHARE
            beside = sum(seen[(plain(line), round(line["top"] / 4) + off)] for off in (-1, 0, 1))
            line["edge"] = edge and (beside > 1 or bool(PAGE_NUMBER.match(line["text"])))


# ---------------------------------------------------------------- where the questions start


def _named(lines: list[dict]) -> list[tuple[int, str]]:
    found = []
    for at, line in enumerate(lines):
        named = NAMED.match(line["text"])
        if named and named.group(2)[0].isdigit() and named.group(1).lower() != "part":
            found.append((at, named.group(1).lower(), named.group(2), bool(MARKED.match(line["text"][named.end(2):]))))
    return told_apart(in_order(found))


def _section(lines: list[dict], start: int, end: int) -> str:
    """The part's heading that stands between two lines, the last where there are several."""
    for line in reversed(lines[start:end]):
        found = SECTION.match(line["text"])
        if found:
            name = found.group(2)
            return f"{found.group(1).capitalize()} {name.upper() if name.isalpha() else name}"
    return ""


def _chain(leads: list[tuple]) -> list[tuple]:
    """The longest run of numbers one after another among some lines, each the first that follows; what stands between them is passed over."""
    best: list[tuple] = []
    for start in range(len(leads)):
        run = [leads[start]]
        for one in leads[start + 1:]:
            if follows(parts_of(run[-1][1]), parts_of(one[1])):
                run.append(one)
        if len(run) > len(best):
            best = run
    return best


def _listed(lines: list[dict]) -> list[tuple[int, str]]:
    """The paper's own numbered list: numbers one after another at one left edge, which may start again under a new part's heading."""
    leads = [(at, next(one for one in found.groups() if one).replace("–", "-"), line["left"], line["text"][found.end():])
             for at, line in enumerate(lines) if (found := LEADS.match(line["text"]))]
    best, score = [], None
    for edge in sorted({round(left) for _, _, left, _ in leads}):
        # Under each part's heading its own list, which may go on from the one before or start again. A number that leads
        # nowhere is a sentence that wrapped there ("... EP / 1.4: 39, 66"), and a lone one is a question only where it goes on.
        heads = [at for at, line in enumerate(lines) if SECTION.match(line["text"])]
        whole: list[tuple] = []
        for start, end in zip([-1, *heads], [*heads, len(lines)]):
            chain = _chain([one for one in leads if start < one[0] < end and abs(one[2] - edge) <= NEAR])
            if len(chain) >= 2 or (chain and whole and follows(parts_of(whole[-1][1]), parts_of(chain[0][1]))):
                whole += chain
        asked = sum(1 for one in whole if "?" in one[3] or ASKS.match(one[3]))
        steps = sum(1 for one in whole if STEP.match(one[3]) and "?" not in one[3])
        if not whole or steps > asked:
            continue  # nothing in order there, or a list of steps for handing in
        now = (asked - steps, len(whole))
        if score is None or now > score:
            best, score = whole, now
    labels = [number for _, number, _, _ in best]
    if len(set(labels)) == len(labels):
        return [(at, number[:MAX_LABEL]) for at, number, _, _ in best]
    told, name, before = [], "", 0
    for at, number, _, _ in best:  # one number under two parts: each is told with its part's name
        name, before = _section(lines, before, at) or name, at
        told.append((at, f"{name}, {number}"[:MAX_LABEL] if name else number))
    return told if len({label for _, label in told}) == len(told) else []


def found_on(lines: list[dict]) -> tuple[list[tuple[int, str]], str]:
    """Where a paper's questions start, as (which line, its label), and how they were found: "named", "list", or "" where it has none."""
    named = _named(lines)
    if len(named) >= 2:
        return named[:MAX_QUESTIONS], "named"
    listed = _listed(lines)
    if len(listed) >= 2:
        return listed[:MAX_QUESTIONS], "list"
    return (named, "named") if named else ([], "")


def markup_text(lines: list[dict]) -> str:
    """Lines as plain words, a wider space between two of them leaving an empty line."""
    said, before = [], None
    for line in lines:
        if before and (line["page"] != before["page"] or line["top"] - before["bottom"] > 0.7 * (before["bottom"] - before["top"])):
            said.append("")
        said.append(line["text"])
        before = line
    return "\n".join(said)


def _words(lines: list[dict]) -> list[dict]:
    """Lines as blocks of words, a wider space between two of them starting a new paragraph."""
    return markup.from_text(markup_text(lines))


# ---------------------------------------------------------------- a paper, read


def _drawings(page) -> bool:
    """Whether a page holds a picture larger than a logo: what stands in it is in none of the page's words."""
    import pypdfium2.raw as raw

    width, height = page.get_size()
    for one in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE], max_depth=3):
        left, bottom, right, top = one.get_bounds()
        if (right - left) * (top - bottom) > 0.04 * width * height:
            return True
    return False


def _look(path: Path) -> dict | None:
    import pypdfium2 as pdfium

    if path.stat().st_size > MAX_BYTES:
        return None
    paper = pdfium.PdfDocument(str(path))
    try:
        pages, columns, images, hidden = [], False, 0, []
        for at in range(min(len(paper), MAX_PAGES)):
            page = paper[at]
            lines, two, unseen = _lines(page, at)
            width, height = page.get_size()
            pages.append({"width": width, "height": height, "lines": lines})
            columns = columns or two
            images += _drawings(page)
            hidden += unseen
        total = len(paper)
    finally:
        paper.close()
    if not pages:
        return None
    _repeated(pages)
    lines = [line for page in pages for line in page["lines"] if not line["edge"]]
    starts, found = found_on(lines) if not columns else ([], "")
    # A part's heading standing right over a question goes with that question, and not with the one before it.
    first = [at - 1 if at and SECTION.match(lines[at - 1]["text"]) else at for at, _ in starts]
    told = {"pages": len(pages), "more": total - len(pages), "found": found, "columns": columns, "images": images, "hidden": hidden, "text": markup_text(lines), "words": sum(len(line["text"].split()) for line in lines),
            "left": min((line["left"] for line in lines), default=0.0), "right": max((line["right"] for line in lines), default=pages[0]["width"]),
            "questions": [], "intro": None,
            # Where a page's own words end: its foot, where every page repeats one, is no part of a question.
            "ends": [(max([0.0, *[line["bottom"] for line in page["lines"] if line["edge"] and line["bottom"] <= page["height"] * HEAD_SHARE]]),
                      min([page["height"], *[line["top"] for line in page["lines"] if line["edge"] and line["top"] >= page["height"] * FOOT_SHARE]])) for page in pages]}
    if starts:
        def spot(at: int) -> tuple[int, float]:
            return lines[at]["page"], lines[at]["top"]

        for nth, (at, label) in enumerate(starts):
            start, end = first[nth], first[nth + 1] if nth + 1 < len(first) else len(lines)
            body = [dict(line) for line in lines[start:end]]
            for line in body:
                if line["page"] == lines[at]["page"] and line["top"] == lines[at]["top"]:
                    line["text"] = _without(line["text"], found)
            told["questions"].append({"label": label, "blocks": _words(body), "from": spot(start), "to": spot(end) if end < len(lines) else (len(pages) - 1, None)})
        if first[0] > 0:
            told["intro"] = {"blocks": _words(lines[:first[0]]), "from": (0, 0.0), "to": spot(first[0])}
    else:
        told["blocks"] = _words(lines)
    return told


def _without(text: str, found: str) -> str:
    """A question's first line without the number or name it began with, which is its label now."""
    lead = (NAMED if found == "named" else LEADS).match(text)
    return text[lead.end():].lstrip(" .:)-–—") if lead else text


def read(path) -> dict | None:
    """A PDF as a paper: {"pages", "found", "questions": [{"label", "blocks", "from", "to"}], "intro", "words"}, or
    nothing for a file that is no PDF pdfium can open. Kept until the file changes."""
    path = Path(str(path or ""))
    if path.suffix.lower() != ".pdf":
        return None
    try:
        key = _mark(path)
        with _one:
            return _kept(_read, key, KEPT_READ, lambda: _look(path))
    except Exception:
        return None  # not a PDF, damaged, locked with a password, gone, or no reader here: its words are read as before


# ---------------------------------------------------------------- pictures


def _blank(row_of, y: int) -> bool:
    return row_of(y) >= DARK


def _cut(picture, y: float, height: int, scale: float = SCALE) -> int:
    """The row to cut at, just above a line that starts at `y`: the nearest one up with no ink on it, and a little higher where the
    page is still white there. Both sides of one cut are cut at that same row."""
    row_of = lambda at: picture.crop((0, at, picture.width, at + 1)).getextrema()[0]  # noqa: E731
    at = max(0, min(height, int(y) - 1))
    for step in range(int(16 * scale)):
        if at - step <= 0:
            return 0
        if _blank(row_of, at - step):
            row = at - step
            while row > 0 and at - step - row < EDGE * scale / 2 and _blank(row_of, row - 1):
                row -= 1
            return row
    return at


def _ink(picture):
    """The box of a picture that holds ink, or nothing on a blank one."""
    return picture.point(lambda level: 255 if level < DARK else 0).getbbox()


def _png(picture, scale: float = SCALE) -> dict:
    grey = picture.convert("L")
    # A page in black and white is kept in greys, a third of the size; one with colour in it (a plot, a photograph) as it is.
    red, green, blue = picture.split()
    from PIL import ImageChops

    plain = max(ImageChops.difference(red, green).getextrema()[1], ImageChops.difference(green, blue).getextrema()[1]) <= 24
    held = io.BytesIO()
    (grey if plain else picture).save(held, "PNG", optimize=True)
    return {"png": held.getvalue(), "width": round(picture.width / scale), "height": round(picture.height / scale)}


def _draw(path: Path, sheet: dict, start: tuple[int, float], end: tuple[int, float | None], whole: bool) -> list[dict]:
    import pypdfium2 as pdfium

    paper, out = pdfium.PdfDocument(str(path)), []
    try:
        for number in range(start[0], end[0] + 1):
            scale = _scale(paper[number])
            picture = paper[number].render(scale=scale).to_pil().convert("RGB")
            if whole:
                out.append(_png(picture, scale))
                continue
            grey, height = picture.convert("L"), picture.height
            head, foot = (one * scale for one in sheet["ends"][number])
            top = _cut(grey, start[1] * scale, height, scale) if number == start[0] and start[1] else int(head)
            bottom = _cut(grey, end[1] * scale, height, scale) if number == end[0] and end[1] is not None else _cut(grey, foot, height, scale) if foot < height else height
            if bottom - top < 2:
                continue
            box = _ink(grey.crop((0, top, picture.width, bottom)))
            if not box:
                continue
            # As wide as the paper's words, so every question of it is drawn at one size; wider only where a drawing is.
            left = min(sheet["left"] * scale, box[0]) - EDGE * scale
            right = max(sheet["right"] * scale, box[2]) + EDGE * scale
            out.append(_png(picture.crop((max(0, int(left)), max(top, int(top + box[1] - EDGE * scale)), min(picture.width, int(right)), min(bottom, int(top + box[3] + EDGE * scale)))), scale))
    finally:
        paper.close()
    return out


def pictures(path, which: str) -> list[dict]:
    """One piece of a paper as pictures, a page of it each: "q0" its first question, "intro" what stands before them,
    "p0" its first page whole, "all" every page. Each {"png": the picture, "width", "height": its size in points}."""
    sheet, path = read(path), Path(str(path or ""))
    if not sheet:
        return []
    wanted = re.fullmatch(r"(q|p)(\d{1,2})|intro|all", str(which or ""))
    if not wanted:
        return []
    whole = which == "all" or wanted.group(1) == "p"
    if which == "all":
        start, end = (0, 0.0), (sheet["pages"] - 1, None)
    elif wanted.group(1) == "p":
        start = end = (int(wanted.group(2)), None)
    else:
        one = sheet["intro"] if which == "intro" else sheet["questions"][int(wanted.group(2))] if int(wanted.group(2)) < len(sheet["questions"]) else None
        if not one:
            return []
        start, end = one["from"], one["to"]
    try:
        key = (*_mark(path), which)
        with _one:
            return _kept(_drawn, key, KEPT_PICTURES, lambda: _draw(path, sheet, start, end, whole))
    except Exception:
        return []


def page_texts(path) -> list[str]:
    """The words of each page of a PDF, page by page, as the reader finds them."""
    import pypdfium2

    with _one:
        book = pypdfium2.PdfDocument(str(path))
        try:
            return [book[at].get_textpage().get_text_range() for at in range(len(book))]
        finally:
            book.close()


def shown(path, which: str) -> list[dict]:
    """The same pictures, as a page can draw them: {"src", "width", "height"}."""
    return [{"src": _source(one["png"]), "width": one["width"], "height": one["height"]} for one in pictures(path, which)]


def _source(png: bytes) -> str:
    """A picture as an address that holds it: as it is, or, where it is a large one (a scan in colour), a tenth of that as a photograph."""
    if len(png) > MOST_PNG:
        from PIL import Image

        held = io.BytesIO()
        Image.open(io.BytesIO(png)).convert("RGB").save(held, "JPEG", quality=82)
        return "data:image/jpeg;base64," + base64.b64encode(held.getvalue()).decode("ascii")
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")
