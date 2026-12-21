"""What the user lost when the repair form broke: code's own fact count (orchestration_eval.held, lexical:
a figure near its subject somewhere in the text, NOT that it is the answer's conclusion) on the whole raw
reply kept by trace-repair/raw_replies.json, against the old arm's finished answer. And whether a tolerant
reading of the broken JSON can get the "answer" field's text back. Read-only; imports with LOCALAPPDATA
pointed at the scratch folder (set by the caller)."""
import json
import os
import sys
from pathlib import Path

assert "next-phase" in os.environ.get("LOCALAPPDATA", ""), "set LOCALAPPDATA to the scratch folder first"
sys.path.insert(0, "C:/Users/pados/localProj/Local-AI-Concierge")
from concierge import orchestration_eval as base  # noqa: E402
from concierge import reliability_eval as rel  # noqa: E402

RAW = Path("C:/Users/pados/localProj/Local-AI-Concierge/evals/reliability/apart/trace-repair/raw_replies.json")


def salvage(content: str) -> str:
    """The "answer" string of a JSON object cut off part-way: decoded up to where it stops."""
    start = content.find('"answer"')
    if start < 0:
        return ""
    quote = content.find('"', content.find(":", start) + 1)
    out, i = [], quote + 1
    while i < len(content):
        ch = content[i]
        if ch == "\\" and i + 1 < len(content):
            out.append(content[i:i + 2])
            i += 2
            continue
        if ch == '"':
            break
        out.append(ch)
        i += 1
    text = "".join(out)
    while text:
        try:
            return json.loads('"' + text + '"')
        except ValueError:
            text = text[:-1]  # a cut escape at the very end
    return ""


if __name__ == "__main__":
    trial = rel.trials()["repair"]
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    for name, kept in raw.items():
        text = salvage(kept["content"])
        windows = base._windows(text)
        mains = [f for f in trial.facts if f.main]
        got = [f.key for f in mains if base.held(windows, f)]
        print(name, "done_reason", kept["done_reason"], "valid", kept["valid_json"], "salvaged chars", len(text), "words", len(text.split()))
        print("   main facts code finds somewhere in it:", len(got), "of", len(mains), got)
        first = text.split("\n\n")[1] if "\n\n" in text else text[:200]
        print("   first lines:", text[:330].replace("\n", " | "))
