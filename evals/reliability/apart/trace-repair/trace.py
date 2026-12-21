"""Investigation only: why the Research Analyst's new layout filled the model's room on the
repair case. The kept messages of one run of each arm are sent again to Ollama exactly as
they were (the same model, schema and settings, temperature 0 as chat_json sends it), and
the whole raw reply is written down, which the engine could not keep once the JSON broke.
Nothing in the engine is called or changed."""
import json
import sys
from pathlib import Path

import requests

HERE = Path(__file__).parent
RUNS = HERE.parent / "main" / "runs"
out = {}
for name in sys.argv[1:] or ["repair.analyst.new.0", "repair.analyst.old.0"]:
    kept = json.loads((RUNS / f"{name}.json").read_text(encoding="utf-8"))
    call = next(one for one in kept["calls"] if one["kind"] == "form" and "used" in one.get("schema", {}).get("properties", {}))
    body = {"model": call["model"], "messages": call["messages"], "format": call["schema"], "stream": False,
            "options": {"temperature": 0}, **call["settings"]}
    reply = requests.post("http://127.0.0.1:11434/api/chat", json=body, timeout=300).json()
    content = reply["message"]["content"]
    try:
        json.loads(content)
        valid = True
    except ValueError:
        valid = False
    out[name] = {"read": reply.get("prompt_eval_count"), "written": reply.get("eval_count"), "done_reason": reply.get("done_reason"),
                 "valid_json": valid, "chars": len(content), "kept_read": call["read"], "kept_written": call["written"], "content": content}
    print(name, {key: out[name][key] for key in out[name] if key != "content"})
(HERE / "raw_replies.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
