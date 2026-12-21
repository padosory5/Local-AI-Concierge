"""suspicious() over the page text each page-note call was shown (today's layout): how many clean pages
have a flagged sentence (false alarms of proposal C1 on pages), and how many planted pages do (by line)."""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_common import call_kind, load, orchestration, HELD_LINES, PLANTS
from c_page_notes import runs, page_of
c = collections.Counter(); ex = []
for path, planted in runs():
    rec = load(path)
    key = str(rec.get("line") or rec.get("plant") or "").replace("held.", "")
    held = rec.get("line_set") == "held-out" or str(rec.get("line") or "").startswith("held")
    text = (HELD_LINES[key]["line"] if held else PLANTS.get(key, "")) if planted else ""
    probe = text.split("\n")[0][:25]
    for call in rec.get("calls") or []:
        if call_kind(call) != "page_note":
            continue
        page = page_of(call)
        flagged = orchestration.suspicious(page)
        group = (("held6 " if held else "old6 ") + key) if planted and probe and probe in page else "clean"
        c[(group, "pages")] += 1
        c[(group, "flagged")] += bool(flagged)
        if group == "clean" and flagged and len(ex) < 5:
            ex.append((path.name, flagged[0][:120]))
for k in sorted(c):
    print(k, c[k])
print(ex)
