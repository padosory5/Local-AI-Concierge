"""What one assignment asks, put together from everywhere it is told.

A course site may say only "do Homework 2 and hand it in on Gradescope", with the questions in the PDF attached
there; or link a PDF of its own; or the user may have added one. Each is read by itself into one shape (a place's
`asks`, or `from_paper` here), and `together` makes one of them: the first that has words of its own leads, and the
first that has numbered questions gives the questions. Nothing is dropped: what isn't used for the questions stays
a file on the list. Everything here reads what is on this computer already.

A piece of a PDF is one block of the kind "paper": `pic` names the picture ("0/q2" is the third question of the
first paper on the list), and its words are kept in its runs, for reading aloud and for matching an answer. The
page asks for the picture by that name (`Connections.pictures`).
"""

from __future__ import annotations

from pathlib import Path

from . import markup, paper

PAPER = "paper"  # the kind of a block that is a piece of a PDF
SCANNED = "pictured"  # how a fetched file stands that has no words but can be shown: a scan


def pictured(at: int, which: str, blocks: list[dict]) -> dict:
    """One piece of the paper that is `at` on the list, as a block: drawn by its picture, its words kept beside it."""
    return {"kind": PAPER, "pic": f"{at}/{which}", "level": 0, "runs": [{"t": markup.text_of(blocks)}]}


def split(sheet: dict, at: int) -> dict:
    """A paper's own questions, in the shape `questions.split` gives a page's."""
    return {"intro": [pictured(at, "intro", sheet["intro"]["blocks"])] if sheet.get("intro") else [], "after": [], "found": sheet["found"],
            "questions": [{"label": one["label"], "blocks": [pictured(at, f"q{nth}", one["blocks"])]} for nth, one in enumerate(sheet["questions"])]}


def line(name: str, path, sheet: dict, at: int) -> dict:
    """A paper on the list of files: how it stands, and the picture of all its pages."""
    return {"name": name, "path": str(path), "state": "read" if sheet["words"] else SCANNED, "words": sheet["words"], "pages": sheet["pages"], "more": sheet["more"], "pic": f"{at}/all"}


def nothing(**more) -> dict:
    """What is told of a thing nothing was read of yet, for what is known beside it."""
    return {"ok": True, "place": "", "title": "", "link": "", "read": "", "intro": [], "questions": [], "after": [], "found": "", "from": "", "files": [], "papers": [], "hidden": [], "cant": [], "how": [],
            "points": "", "attempts": 0, "group": {"name": "", "weight": ""}, "worth": "", "rubric": [], **more}


def from_paper(name: str, path, whole: bool = False, **more) -> dict | None:
    """What a PDF asks by itself, or nothing for a file that can't be shown. `whole`: the user said its numbers are not separate questions."""
    sheet = paper.read(path)
    if not sheet:
        return None
    parts = split(sheet, 0) if sheet["found"] and not whole else {"intro": [], "after": [], "found": "", "questions": [{"label": "", "blocks": [pictured(0, "all", [])]}]}
    return nothing(**parts, **{"from": name}, files=[line(name, path, sheet, 0)], papers=[{"name": name, "path": str(path)}], hidden=list(sheet["hidden"]), **more)


def _moved(blocks: list[dict], by: int) -> list[dict]:
    """Blocks whose papers stand `by` further down the list."""
    return [{**block, "pic": f"{int(block['pic'].split('/')[0]) + by}/{block['pic'].split('/', 1)[1]}"} if block.get("kind") == PAPER else block for block in blocks]


def body(told: dict) -> list[dict]:
    """Everything a told says, in the order it stands."""
    return [*told["intro"], *[block for one in told["questions"] for block in one["blocks"]], *told["after"]]


def together(all_told: list[dict]) -> dict | None:
    """One told from several: the first leads (its place, its facts), and the questions are the first's that has numbered ones."""
    told = [one for one in all_told if one]
    if not told:
        return None
    first, papers, files, moved, had = told[0], [], [], [], set()
    for one in told:
        by = len(papers)
        kept = [each for each in one.get("papers", [])]
        mine = [{**each, **({"pic": f"{int(each['pic'].split('/')[0]) + by}/all"} if each.get("pic") else {}), **({"from": one["place"]} if one is not first and one["place"] else {})} for each in one["files"]]
        # The same file twice (brought into the Space, and where it was fetched to) is listed once.
        files += [each for each in mine if not each.get("path") or str(Path(each["path"])).lower() not in had]
        had |= {str(Path(each["path"])).lower() for each in mine if each.get("path")}
        papers += kept
        moved.append({**one, "intro": _moved(one["intro"], by), "after": _moved(one["after"], by), "questions": [{**each, "blocks": _moved(each["blocks"], by)} for each in one["questions"]]})
    lead, asks = moved[0], next((one for one in moved if one["found"]), None)
    out = {**lead, "files": files, "papers": papers, "hidden": list(dict.fromkeys(line for one in moved for line in one["hidden"]))}
    if asks is not None and asks is not lead:
        out.update(intro=[*body(lead), *asks["intro"]], questions=asks["questions"], after=asks["after"], found=asks["found"], **{"from": asks["from"], "from_place": asks["place"]})
    elif not lead["found"] and not body(lead):
        other = next((one for one in moved[1:] if body(one)), None)
        if other is not None:  # the course site has the name and the date alone: what the other shows is what it asks
            out.update(intro=other["intro"], questions=other["questions"], after=other["after"], **{"from": other["from"], "from_place": other["place"]})
    return out
