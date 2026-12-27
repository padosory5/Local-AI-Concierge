"""Whether code can read due dates off a course's own website without getting one wrong (26 December 2026), before anything is designed.

    python evals/school/course-sites/dates.py            # writes dates.json: counts, and what was read is printed to be judged by eye

Ten public pages of courses at ten schools, none of them a course of the user's. Asked for once each, plainly and with an honest name, after robots.txt. The rule is strict
on purpose: a thing is read only where one cell of a table, or one sentence, names a piece of work, and one date alone is there for it."""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe  # noqa: E402
import requests  # noqa: E402

from concierge.connections import markup  # noqa: E402

PAGES = {
    "mathematics, homework page": "https://campus.lakeforest.edu/trevino/Fall2026/Math108/homework.html",
    "mathematics, schedule": "https://math.stonybrook.edu/~scott/mat125.fall26/schedule/",
    "mathematics, homework table": "https://webpages.charlotte.edu/ghetyei/courses/3163/hw.html",
    "mathematics, one long page": "https://euclid.nmu.edu/~darowe/f26_ma161.html",
    "mathematics, course home": "https://f26.middlebury.edu/MATH0121B",
    "humanities, syllabus": "https://www.reed.edu/humanities/hum110/syllabus/index.html",
    "information science, schedule": probe.PAGES["schedule, information science"],
    "computer science, schedule": probe.PAGES["schedule, computer science A"],
    "computer vision, schedule": probe.PAGES["schedule, computer vision"],
    "algorithms, course home": probe.PAGES["home, algorithms"],
}
MONTH = probe.MONTH
DATE = re.compile(rf"(?i)\b(?:{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?|\d{{1,2}}\s+{MONTH}|\d{{1,2}}/\d{{1,2}})(?:,?\s+20\d\d|/\d{{2,4}})?")
WORK = r"(?:homework|hw|assignment|problem set|pset|project|lab(?: report)?|essay|(?:\w+ )?paper|task|worksheet|reading response|discussion(?: post)?|report|proposal|milestone|draft)s?"
DUE = re.compile(rf"(?i)\b((?:[\w'-]+ ){{0,3}}{WORK}\b[^|.;]{{0,30}}?)\s*(?:\(|is |are |will be )?\s*due\b")
SAT = re.compile(r"(?i)^\W*((?:in-class |take-home )?(?:midterm|final|exam|quiz|test)(?: exam)?\s*#?\s*\d*)\b(?!.*\b(?:review|solution|practice|cover|topics|overview|prep|no )\b)")


def read(blocks):
    found, passed = [], 0
    for block in blocks:
        rows = [[markup.text_of([{"kind": "p", "level": 0, "runs": cell}]).strip() for cell in row] for row in block["rows"]] if block["kind"] == "table" else [[markup.text_of([block])]]
        for cells in rows:
            line = " | ".join(cells)
            dates = list(dict.fromkeys(hit.group(0).strip() for hit in DATE.finditer(line)))
            for cell in cells:
                own = list(dict.fromkeys(hit.group(0).strip() for hit in DATE.finditer(cell)))
                due, sat = list(DUE.finditer(cell)), SAT.match(cell) if len(cells) > 1 else None
                if not due and not sat:
                    continue
                when = own if own else dates
                if len(when) != 1 or len(due) > 1:
                    passed += 1
                    continue
                found.append((" ".join((due[0].group(1) if due else sat.group(1)).split())[-60:], when[0], "due" if due else "on", line[:150].replace("\n", " ")))
    return found, passed


def one(pair):
    name, address = pair
    if not probe.may(address):
        return name, None, "robots says no"
    try:
        got = requests.get(address, headers={"User-Agent": probe.AGENT}, timeout=12)
        page = got.content.decode(got.encoding if got.encoding and got.encoding.lower() != "iso-8859-1" else "utf-8", "replace")
    except requests.RequestException as error:
        return name, None, type(error).__name__
    blocks = markup.blocks_of(page, address)
    found, passed = read(blocks)
    return name, (got.status_code, len(markup.text_of(blocks).split()), found, passed), ""


if __name__ == "__main__":
    out = {}
    with ThreadPoolExecutor(6) as pool:  # each at a site of its own
        for name, told, why in pool.map(one, PAGES.items()):
            if not told:
                out[name] = {"trouble": why}
                print("==", name, why)
                continue
            status, words, found, passed = told
            out[name] = {"status": status, "words": words, "read": len(found), "passed over": passed}
            print("==", name, status, words, "words,", len(found), "read,", passed, "passed over")
            for title, when, how, line in found:
                print("   ", how, repr(when), "|", title, "   <<", line)
    Path(__file__).with_name("dates.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
