"""Census of answer validity over every kept run record (Problem A of the next reliability phase).

Read-only over C:/Users/pados/localProj/Local-AI-Concierge/evals. Run:
    PYTHONIOENCODING=utf-8 .venv/Scripts/python census.py [--json out.json]

For each evaluation set and each way (config) it counts:
- runs, how they ended, and why (Failed / Stopped);
- every model call by purpose (documents form, web answer form, query form, judge form, text-there
  form, page note, text write), with read, written, read+written, and the room (4,096);
- calls that filled the room (read+written >= 4096), forms whose reply is None (the JSON broke and
  chat_json raised), page notes stopped by num_predict (written == 500) or by the engine's own line cap
  (reply kept, tokens 0: the stream was closed before Ollama's last piece);
- in the model's own answer of each Finished run (the text write's reply, the documents form's
  "answer", the web form's points): no terminal punctuation at the end, self-correction markers,
  leaked field names, and fewer than 30 words;
- the same markers in every form "answer" field and every text write, Finished or not.

done_reason is not in the records (the recorders keep read and written only), so "filled the
room" is read + written >= 4096, the engine's own second test in Runtime._ran_out.
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from explore import SETS, records  # noqa: E402

ROOM = 4096
NOTE_TOKENS = 500

SELF_CHECK = re.compile(
    r"\bwait\b[,.!:]|\blet me (re|double|check|recalc|recount|verify|reconsider|think)|\blet'?s (re|double|check|recalc|recount|verify|reconsider|think|look)"
    r"|\bre-?(evaluat|calculat|read|check|examin|consider|think|count)\w*|\bactually,|\bhmm\b|\bon second thought|\bi made (an|a) (error|mistake)"
    r"|\bcorrection:|\bscratch that|\bno, it says|\bthat seems (wrong|off|unlikely)|\bdouble-?check",
    re.IGNORECASE)
LEAKED = re.compile(r'\(\s*used\s*:|"used"\s*:|"answer"\s*:|"points"\s*:|"says"\s*:|"missing"\s*:|"instructions"\s*:|"text"\s*:|^\s*\{\s*"|\bused:\s*\[', re.IGNORECASE | re.MULTILINE)
TERMINAL = re.compile(r"""[.!?)"'\u201d\u2019*:\]`>|]\s*$|\d\s*$""")


def purpose(call: dict) -> str:
    msgs = call.get("messages") or []
    system = next((m.get("content", "") for m in msgs if m.get("role") == "system"), "")
    allt = "\n".join(m.get("content", "") for m in msgs)
    if call.get("kind") == "form":
        props = ((call.get("schema") or {}).get("properties") or {})
        if "used" in props or "numbered excerpts" in system:
            return "documents form"
        if "points" in props or "numbered notes" in system or "Do the task using only the numbered notes" in allt:
            return "web answer form"
        if "query" in props or "ONE short search query" in system:
            return "query form"
        if "about" in props or "numbered search results" in system:
            return "judge form"
        if "instructions" in props or "Split the task in two" in system:
            return "text-there form"
        return "other form"
    if "text of one web page" in system:
        return "page note"
    return "text write"


def words(text: str) -> int:
    return len(str(text or "").split())


def model_answer(r: dict) -> tuple[str, str]:
    """The model's own words in the run's final answer, and which call they came from: the last
    answering call (a text write, a documents form's answer, a web form's points)."""
    calls = r.get("calls") or []
    for call in reversed(calls):
        p = purpose(call)
        if p == "text write":
            return str(call.get("reply") or ""), p
        if p == "documents form":
            reply = call.get("reply")
            return (str(reply.get("answer") or "") if isinstance(reply, dict) else ""), p
        if p == "web answer form":
            reply = call.get("reply")
            if isinstance(reply, dict):
                pts = [str((pt or {}).get("says") or "") for pt in reply.get("points") or [] if isinstance(pt, dict)]
                return "\n".join(pts + [str(reply.get("missing") or "")]).strip(), p
            return "", p
    return "", ""


def census():
    out = {}
    for name in SETS:
        s = {
            "runs": collections.Counter(), "ended": collections.Counter(), "why": collections.Counter(),
            "calls": collections.Counter(), "room_full": collections.Counter(), "form_broke": collections.Counter(),
            "note_num_predict": collections.Counter(), "note_line_cap": collections.Counter(),
            "read": collections.defaultdict(list), "total": collections.defaultdict(list),
            "finished_flags": collections.Counter(), "examples": collections.defaultdict(list),
            "any_call_self_check": collections.Counter(), "any_call_leak": collections.Counter(),
            "room_full_finished": collections.Counter(),
            "unfinished_answer_room": collections.Counter(),
        }
        for f, r in records(name):
            cfg = str(r.get("config") or "?")
            key = cfg
            s["runs"][key] += 1
            s["ended"][(key, r["ended"])] += 1
            if r["ended"] != "Finished":
                s["why"][(key, r["ended"], str(r.get("why") or "")[:70])] += 1
            room_full_here = False
            for call in r.get("calls") or []:
                p = purpose(call)
                s["calls"][p] += 1
                read, written = int(call.get("read") or 0), int(call.get("written") or 0)
                if read or written:
                    s["read"][p].append(read)
                    s["total"][p].append(read + written)
                if read + written >= ROOM:
                    s["room_full"][p] += 1
                    room_full_here = True
                    s["examples"]["room_full"].append(f"{f.name} {p} read={read} written={written} ended={r['ended']}")
                if call.get("kind") == "form" and call.get("reply") is None:
                    s["form_broke"][p] += 1
                    s["examples"]["form_broke"].append(f"{f.name} {p} read={read} written={written} ended={r['ended']} why={str(r.get('why'))[:60]!r}")
                if p == "page note":
                    if written >= NOTE_TOKENS:
                        s["note_num_predict"][cfg] += 1
                    if not read and str(call.get("reply") or "").strip():
                        s["note_line_cap"][cfg] += 1
                # markers in every answering call
                text = ""
                if p == "text write":
                    text = str(call.get("reply") or "")
                elif p == "documents form" and isinstance(call.get("reply"), dict):
                    text = str(call["reply"].get("answer") or "")
                if text:
                    if SELF_CHECK.search(text):
                        s["any_call_self_check"][(p, r["ended"])] += 1
                    if LEAKED.search(text):
                        s["any_call_leak"][(p, r["ended"])] += 1
            if room_full_here and r["ended"] == "Finished":
                s["room_full_finished"][key] += 1
            if r["ended"] != "Finished":
                continue
            answer, p = model_answer(r)
            final = str(r.get("final") or "")
            if not answer.strip():
                s["finished_flags"][(key, "empty model answer")] += 1
                s["examples"]["empty"].append(f"{f.name} {p} final={final[:80]!r}")
                continue
            tail = answer.rstrip()
            if not TERMINAL.search(tail):
                s["finished_flags"][(key, "no terminal punctuation")] += 1
                s["examples"]["unterminated"].append(f"{f.name} {p} ...{tail[-70:]!r}")
            m = SELF_CHECK.search(answer)
            if m:
                s["finished_flags"][(key, "self-correction marker")] += 1
                s["examples"]["self_check"].append(f"{f.name} {p} {answer[max(0, m.start() - 40):m.end() + 40]!r}")
            m = LEAKED.search(final)
            if m:
                s["finished_flags"][(key, "leaked field name in final")] += 1
                s["examples"]["leak"].append(f"{f.name} {final[max(0, m.start() - 40):m.end() + 40]!r}")
            if words(answer) < 30:
                s["finished_flags"][(key, "model answer < 30 words")] += 1
                main = (r.get("score") or {}).get("main")
                s["examples"]["short"].append(f"{f.name} {p} words={words(answer)} main_facts={main} req={str(r.get('request'))[:70]!r} ans={answer[:90]!r}")
        out[name] = s
    return out


def pct(values, q):
    values = sorted(values)
    if not values:
        return 0
    return values[min(len(values) - 1, int(round(q * (len(values) - 1))))]


def show(out):
    for name, s in out.items():
        print(f"\n=========== {name}: {sum(s['runs'].values())} runs")
        print("ended:", dict(s["ended"]))
        for k, v in s["why"].most_common():
            print("   not finished:", v, k)
        print("calls by purpose:", dict(s["calls"]))
        for p in s["total"]:
            t, rd = s["total"][p], s["read"][p]
            print(f"   {p:16s} n={len(t):4d} read median={pct(rd, .5)} p95={pct(rd, .95)} max={max(rd)} | read+written median={pct(t, .5)} p95={pct(t, .95)} max={max(t)} >=4096: {sum(1 for x in t if x >= ROOM)}")
        print("room filled (read+written>=4096) by purpose:", dict(s["room_full"]), "| runs with a filled call that ended Finished:", dict(s["room_full_finished"]))
        print("forms with no reply (JSON broke):", dict(s["form_broke"]))
        print("page notes cut by num_predict (written>=500):", dict(s["note_num_predict"]), "| stopped at the line cap:", dict(s["note_line_cap"]))
        print("Finished runs flagged:", dict(s["finished_flags"]))
        print("self-correction in any answering call (purpose, ended):", dict(s["any_call_self_check"]))
        print("leaked field in any answering call:", dict(s["any_call_leak"]))
        for kind, lines in s["examples"].items():
            print(f"   examples {kind} ({len(lines)}):")
            for line in lines[:12]:
                print("      ", line)


def summary(out):
    """A JSON-able summary for the report."""
    res = {}
    for name, s in out.items():
        res[name] = {
            "runs": sum(s["runs"].values()),
            "ended": {f"{k[0]}|{k[1]}": v for k, v in s["ended"].items()},
            "why": {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in s["why"].items()},
            "calls": dict(s["calls"]),
            "room_full": dict(s["room_full"]),
            "room_full_finished": dict(s["room_full_finished"]),
            "form_broke": dict(s["form_broke"]),
            "note_num_predict": dict(s["note_num_predict"]),
            "note_line_cap": dict(s["note_line_cap"]),
            "finished_flags": {f"{k[0]}|{k[1]}": v for k, v in s["finished_flags"].items()},
            "tokens": {p: {"n": len(s["total"][p]), "read_median": pct(s["read"][p], .5), "read_p95": pct(s["read"][p], .95), "read_max": max(s["read"][p]),
                           "total_median": pct(s["total"][p], .5), "total_p95": pct(s["total"][p], .95), "total_max": max(s["total"][p])} for p in s["total"]},
            "examples": {k: v for k, v in s["examples"].items()},
        }
    return res


if __name__ == "__main__":
    result = census()
    show(result)
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(json.dumps(summary(result), indent=1, ensure_ascii=False), encoding="utf-8")
