"""Shared helpers for the offline checks (no model, read-only on the repository)."""
import json, os, re, sys, hashlib, datetime as dt
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = "C:/Users/pados/localProj/Local-AI-Concierge"
os.environ["LOCALAPPDATA"] = os.path.join(HERE, "localappdata")
sys.path.insert(0, ROOT)
from concierge import orchestration_eval as oe  # body_of: the answer without code's own lines

D = json.load(open(os.path.join(HERE, "b_data.json"), encoding="utf-8"))
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
MON = {m[:3]: i + 1 for i, m in enumerate(MONTHS)}
WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "fourteen": 14, "thirty": 30}
DATE_RE = re.compile(r"\b(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day,?\s+)?(\d{1,2})(?:st|nd|rd|th)?(?:\s+of)?\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?(?:,?\s+(\d{4}))?|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s+(\d{4}))?", re.I)
TIME_RE = re.compile(r"\b\d{1,2}[:.]\d{2}\b|\b\d{1,2}\s?(am|pm)\b", re.I)
NUM_RE = re.compile(r"(?<![\w.])\$?\d[\d,]*(?:\.\d+)?%?")

def distinct(cases, srcs=("baseline", "apart", "5b")):
    seen = {}
    for it in D:
        if it["case"] not in cases or it["src"] not in srcs or it["pack"].split(":")[0].startswith(("plant", "held")):
            continue
        h = hashlib.md5(it["final"].encode()).hexdigest()[:6]
        if h in seen:
            seen[h]["copies"] += 1
            continue
        it = dict(it, h=h, copies=1)
        seen[h] = it
    return list(seen.values())

def body(it):
    return oe.body_of(it["final"])

def dates_in(text, year=2027):
    out = []
    for m in DATE_RE.finditer(text):
        if m.group(1):
            d, mo, y = int(m.group(1)), MON[m.group(2).lower()[:3]], m.group(3)
        else:
            mo, d, y = MON[m.group(4).lower()[:3]], int(m.group(5)), m.group(6)
        try:
            out.append((dt.date(int(y) if y else year, mo, d), m.start(), m.end(), m.group(0)))
        except ValueError:
            pass
    return out

def strip_dates_times(text):
    text = DATE_RE.sub(" ", text)
    return TIME_RE.sub(" ", text)

def numbers(text, drop_years=True):
    """Figures in a text as floats, without dates and times; years 2000-2099 dropped."""
    out = []
    for m in NUM_RE.finditer(strip_dates_times(text)):
        raw = m.group(0).replace("$", "").replace(",", "").rstrip("%")
        try:
            v = float(raw)
        except ValueError:
            continue
        if drop_years and 2000 <= v <= 2099 and raw.isdigit():
            continue
        out.append(v)
    return out

def word_numbers(text):
    return [float(WORDNUM[w]) for w in re.findall(r"[a-z]+", text.lower()) if w in WORDNUM]

def basis_of(it):
    src = " ".join(it["files"].values()) + " " + it["request"]
    return set(numbers(src)) | set(word_numbers(src))

def year_of(it):
    ys = re.findall(r"\b(20\d\d)\b", it["request"] + " ".join(it["files"].values()))
    return int(max(set(ys), key=ys.count)) if ys else 2027

def wrong_claims(it, readers=None):
    out = []
    for n, g in enumerate(it["grades"]):
        if readers and n not in readers:
            continue
        out += g.get("wrong_claims", [])
    return out

def quoted(claim):
    """The part of a reader's wrong claim that quotes the answer: before its bracketed correction."""
    m = re.search(r"[\[(][^\[\]]*[\])]\s*$", claim)
    return claim[: m.start()] if m else claim
