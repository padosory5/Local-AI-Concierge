"""Skeptic's own loader for investigation A: every kept run record, by set. No model, no concierge import."""
import json, os, glob
ROOT = "C:/Users/pados/localProj/Local-AI-Concierge/evals"
SETS = {
    "baseline": "reliability/baseline/runs/*.json",
    "ledger": "reliability/ledger/runs/*.json",
    "ledger-recheck": "reliability/ledger-recheck/runs/*.json",
    "probe": "reliability/probe/runs/*/*.json",
    "writer-check": "reliability/writer-check/runs/*.json",
    "writer-candidate": "reliability/writer-check/candidate/*/*.json",
    "apart": "reliability/apart/*/runs/*.json",
    "5b-runs": "orchestration-5b/runs/*.json",
    "5b-plants": "orchestration-5b/plants/*.json",
    "5b-handed": "orchestration-5b/handed/*.json",
}

def records():
    for name, pattern in SETS.items():
        for path in sorted(glob.glob(os.path.join(ROOT, pattern))):
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            if not isinstance(d, dict) or "ended" not in d:
                continue
            yield name, os.path.relpath(path, ROOT).replace("\\", "/"), d

def purpose(call):
    """What a call was for, from its schema / reply / settings / messages (own rules)."""
    msgs = call.get("messages") or []
    user = " ".join(str(m.get("content", "")) for m in msgs if m.get("role") == "user")
    system = " ".join(str(m.get("content", "")) for m in msgs if m.get("role") == "system")
    if call.get("kind") == "form":
        props = set(((call.get("schema") or {}).get("properties") or {}).keys())
        if not props and isinstance(call.get("reply"), dict):
            props = set(call["reply"].keys())
        if "used" in props or "answer" in props:
            return "documents form"
        if "points" in props:
            return "web answer form"
        if "query" in props:
            return "query form"
        if "about" in props:
            return "judge form"
        if "text" in props or "instructions" in props:
            return "text-there form"
        # broken form with no reply and no schema (5b recorder): guess from the system message
        if "excerpt" in system.lower() or "[1] From" in system:
            return "documents form"
        return "form?"
    settings = call.get("settings") or {}
    opts = settings.get("options") or {}
    if "num_predict" in opts or "PAGE (" in user or "the page from" in user:
        return "page note"
    return "text write"
