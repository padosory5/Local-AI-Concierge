"""What a public course website gives a program that asks for it plainly (26 December 2026), before anything is designed.

    python evals/school/course-sites/probe.py            # writes probe.json: counts and statuses, none of a page's words

Public pages of courses at several schools, found by search or well known. None is a course of the user's. Each page is asked for once, with an honest
name, a second apart, after its site's robots.txt; it is held in memory and only counted. No file is downloaded and no link on a page is followed."""
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from concierge.connections import markup, questions  # noqa: E402

AGENT = "NoirAgents (a student's own course reader; a one-time check)"
PAGES = {
    "schedule, information science": "https://ils.unc.edu/~bergr/courses/2026-7_fall/inls161-001/schedule.html",
    "schedule, computer science A": "https://cs.rochester.edu/~sree/courses/csc-290-420/fall-2026/schedule.html",
    "home, computer science B": "https://cs61a.org/",
    "schedule, computer science C": "https://15445.courses.cs.cmu.edu/fall2025/schedule.html",
    "assignments, computer science C": "https://15445.courses.cs.cmu.edu/fall2025/assignments.html",
    "one homework, computer science C": "https://15445.courses.cs.cmu.edu/fall2025/homework1/",
    "schedule, computer vision": "https://cs231n.stanford.edu/schedule.html",
    "one homework, computer vision": "https://cs231n.github.io/assignments2025/assignment1/",
    "home, data science": "https://www.data8.org/",
    "problem set, introductory": "https://cs50.harvard.edu/x/psets/1/",
    "home, algorithms": "https://www.cs.princeton.edu/courses/archive/fall25/cos226/",
    "assignments, mathematics": "https://ocw.mit.edu/courses/18-06sc-linear-algebra-fall-2011/pages/syllabus/",
    "home, physics": "https://ocw.mit.edu/courses/8-01sc-classical-mechanics-fall-2016/",
    "home, chemistry": "https://ocw.mit.edu/courses/5-12-organic-chemistry-i-spring-2005/pages/assignments/",
    "home, history": "https://oyc.yale.edu/history/hist-119",
}
MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
A_DATE = re.compile(rf"(?i)\b{MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?\b|\b\d{{1,2}}\s+{MONTH}\b|\b\d{{1,2}}/\d{{1,2}}(?:/\d{{2,4}})?\b")
A_WORK = re.compile(r"(?i)\b(?:homework|hw|assignment|problem set|pset|project|lab|essay|paper|quiz|exam|midterm|final|task|worksheet|reading response)s?\s*#?\s*\d*")
ROBOTS = {}


def may(address):
    site = "{0.scheme}://{0.netloc}".format(urlsplit(address))
    if site not in ROBOTS:
        told = RobotFileParser()
        try:
            got = requests.get(site + "/robots.txt", headers={"User-Agent": AGENT}, timeout=10)
            told.parse(got.text.splitlines() if got.status_code == 200 and "<html" not in got.text[:200].lower() else [])
        except requests.RequestException:
            told.parse([])
        ROBOTS[site] = told
        time.sleep(1)
    return ROBOTS[site].can_fetch("NoirAgents", address)


def look(address):
    if not may(address):
        return {"robots": "says no"}, None
    try:
        got = requests.get(address, headers={"User-Agent": AGENT}, timeout=15)
    except requests.RequestException as error:
        return {"status": type(error).__name__}, None
    page = got.content.decode(got.encoding if got.encoding and got.encoding.lower() != "iso-8859-1" else "utf-8", "replace")
    blocks = markup.blocks_of(page, address)
    text = markup.text_of(blocks)
    lines = [line for line in text.splitlines() if line.strip()]
    links = [urljoin(address, one) for one in re.findall(r"""(?i)<a\b[^>]*?href\s*=\s*["']([^"'#]+)""", page)]
    files = [one for one in links if re.search(r"(?i)\.(?:pdf|docx?|ipynb|zip)(?:$|\?)", one)]
    dated = [line for line in lines if A_DATE.search(line)]
    both = [line for line in dated if A_WORK.search(line)]
    split = questions.split(blocks)
    return {"status": got.status_code, "moved": got.url != address, "kilobytes": len(got.content) // 1024, "words": len(text.split()), "tables": page.lower().count("<table"), "links": len(links),
            "links on the same site": sum(urlsplit(one).netloc == urlsplit(address).netloc for one in links), "files": len(files), "lines with a date": len(dated), "of them naming work": len(both),
            "of them saying due": sum(bool(re.search(r"(?i)\bdue\b", line)) for line in both), "questions it numbers": len(split["questions"]) if split["found"] else 0}, both


if __name__ == "__main__":
    out = {}
    for name, address in PAGES.items():
        out[name], both = look(address)
        print(name, json.dumps(out[name]))
        if "--show" in sys.argv and both:
            for line in both[:6]:
                print("      ", line[:170])
        time.sleep(1)
    Path(__file__).with_name("probe.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
