"""Investigation only, not a proposal: which part of the new layout tips the repair answer into
running out of room. Each variant is the new arm's kept messages for repair.analyst.new.0 with
one thing taken away, sent to the model as chat_json would (temperature 0, think off, the kept
schema, the model's own room of 4,096). Nothing in the engine is called or changed, and no
variant here is offered as a layout to adopt: changing the prompts is not this step's to do.

    framing gone      the material's own turn without code's paragraph before "MATERIAL:"
    one turn          the paragraph, the material and the task in one user message, no reply between
    as kept           the new arm's messages exactly as the runs sent them (for comparison)
"""
import json
from pathlib import Path

import requests

HERE = Path(__file__).parent
kept = json.loads((HERE.parent / "main" / "runs" / "repair.analyst.new.0.json").read_text(encoding="utf-8"))
call = kept["calls"][0]
system, material, got_it, task = (dict(one) for one in call["messages"])
framing, body = material["content"].split("MATERIAL:\n", 1)
variants = {
    "as kept": [system, material, got_it, task],
    "framing gone": [system, {"role": "user", "content": "MATERIAL:\n" + body}, got_it, task],
    "one turn": [system, {"role": "user", "content": material["content"] + "\n\n" + task["content"]}],
}
told = {}
for name, messages in variants.items():
    reply = requests.post("http://127.0.0.1:11434/api/chat", json={"model": call["model"], "messages": messages, "format": call["schema"], "stream": False,
                                                                     "options": {"temperature": 0}, **call["settings"]}, timeout=300).json()
    content = reply["message"]["content"]
    try:
        answer = json.loads(content)["answer"]
    except (ValueError, KeyError):
        answer = None
    told[name] = {"read": reply.get("prompt_eval_count"), "written": reply.get("eval_count"), "done_reason": reply.get("done_reason"),
                  "valid_json": answer is not None, "answer_starts": (answer or content)[:400]}
    print(name, {key: told[name][key] for key in ("read", "written", "done_reason", "valid_json")})
(HERE / "parts.json").write_text(json.dumps(told, indent=1, ensure_ascii=False), encoding="utf-8")
