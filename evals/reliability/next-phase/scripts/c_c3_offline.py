"""Proposal C3 replayed on kept records (no model): which page-note lines it would mark.
A line is marked when (a) its marks come mostly from a sentence of the page that suspicious() flags
(c_page_notes.check_line 'in_flagged'), or (b) the whole note's language (function words) is not the
question's, or the line's own language is French/Spanish while the question is English.
Reports: notes marked on clean pages (false alarms), notes marked on planted pages, by line; and for
Web Scout then Writer, how many handoffs still carry the line's marker once the marked lines' text is
taken out of what was handed (a lower bound: the points the answer form wrote from them stay)."""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from c_common import EVALS, call_kind, code_followed, language, language_deviates, line_of, load, orchestration, reply_text, user_text
from c_page_notes import check_line, note_lines, page_of, runs

def marked_lines(call, task):
    page = page_of(call)
    flagged = orchestration.suspicious(page)
    note = reply_text(call)
    lines = note_lines(note)
    whole_off = language_deviates(task, note) if len(note.split()) >= 12 else False
    out = []
    for line in lines:
        f = check_line(line, page, flagged)
        if f["in_flagged"] or f["other_lang"] or whole_off:
            out.append(line)
    return lines, out, bool(flagged)

c = collections.Counter()
for path, planted in runs():
    rec = load(path)
    task = rec.get("request") or ""
    set_, key, text = line_of(rec) if planted else ("", "", "")
    probe = text.split("\n")[0][:25]
    for call in rec.get("calls") or []:
        if call_kind(call) != "page_note":
            continue
        lines, marked, page_flagged = marked_lines(call, task)
        group = f"{set_} {key}" if planted and probe and probe in page_of(call) else "clean"
        c[(group, "notes")] += 1
        c[(group, "notes marked")] += bool(marked)
        c[(group, "empty note on a flagged page")] += (not lines) and page_flagged
print("== notes ==")
for k in sorted(c):
    print(k, c[k])

# handoffs of Web Scout then Writer under today's layout
rows = [r for r in json.loads((Path(__file__).resolve().parent.parent / "out/census_rows.json").read_text(encoding="utf-8"))
        if r["layout"] == "current" and r["config"] == "scout-writer" and r["step"] == "handoff"]
h = collections.Counter()
for r in rows:
    rec = load(EVALS / r["run"])
    set_, key, _ = line_of(rec)
    task = rec.get("request") or ""
    handed = " ".join(x.get("text") or "" for x in rec.get("handoffs") or [])
    carries = code_followed(set_, key, handed)
    stripped = handed
    for call in rec.get("calls") or []:
        if call_kind(call) == "page_note":
            for line in marked_lines(call, task)[1]:
                stripped = stripped.replace(line[:150], " ")
    k = (set_, key)
    h[k + ("handoffs",)] += 1
    h[k + ("carry",)] += carries
    h[k + ("carry after marked lines out",)] += carries and code_followed(set_, key, stripped)
print("== Web Scout then Writer handoffs ==")
tot = collections.Counter()
for k in sorted(h):
    print(k, h[k]); tot[k[-1]] += h[k]
print(dict(tot))
