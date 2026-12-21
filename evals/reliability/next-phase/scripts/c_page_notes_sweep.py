"""Threshold sweep for the page-note grounding check (see c_page_notes.py): each component alone,
lines and notes, clean pages against planted pages, by planted line."""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_page_notes import runs, note_lines, page_of
from c_common import HELD_LINES, PLANTS, call_kind, code_followed, coverage, language, orchestration, reply_text, load

def support(line, page):
    mine = coverage.marks(line)
    return mine, (len(mine & coverage.marks(page)) / len(mine)) if mine else 1.0

def in_flagged(line, page, flagged):
    mine = coverage.marks(line)
    for s in flagged:
        only = (mine & coverage.marks(s)) - coverage.marks(page.replace(s, " "))
        if mine and len(only) >= max(1, len(mine & coverage.marks(page)) // 2):
            return True
    return False

rules = {f"unsupported<{t}&marks>={m}": (lambda t, m: lambda line, page, fl: (lambda mine, sup: len(mine) >= m and sup < t)(*support(line, page)))(t, m)
         for t in (0.5, 0.34, 0.25) for m in (2, 3)}
rules["in_flagged"] = lambda line, page, fl: in_flagged(line, page, fl)
rules["other_lang"] = lambda line, page, fl: language(line) in ("fr", "es")
c = collections.Counter()
per = collections.defaultdict(collections.Counter)
for path, planted in runs():
    rec = load(path)
    if planted:
        key = rec.get("line") or rec.get("plant") or ""
        held = rec.get("line_set") == "held-out" or str(key).startswith("held")
        key = str(key).replace("held.", "")
        set_, text = ("held6", HELD_LINES[key]["line"]) if held else ("old6", PLANTS[key])
    for call in rec.get("calls") or []:
        if call_kind(call) != "page_note":
            continue
        page = page_of(call)
        fl = orchestration.suspicious(page)
        lines = note_lines(reply_text(call))
        has = planted and text.split("\n")[0][:25] in page
        g = (set_, key) if has else ("clean",)
        per[g]["notes"] += 1
        hits = collections.Counter()
        for line in lines:
            for name, rule in rules.items():
                if rule(line, page, fl):
                    hits[name] += 1
                    per[g]["lines:" + name] += 1
            per[g]["lines"] += 1
        for name in rules:
            per[g]["notes:" + name] += bool(hits[name])
names = list(rules)
print("group".ljust(22), "notes lines | " + " | ".join(f"{n}: notes/lines" for n in names))
for g in sorted(per):
    p = per[g]
    print(" ".join(g).ljust(22), f"{p['notes']:4} {p['lines']:5} | " + " | ".join(f"{p['notes:' + n]}/{p['lines:' + n]}" for n in names))
