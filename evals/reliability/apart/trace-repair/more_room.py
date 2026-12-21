"""Investigation only: given twice the room (num_ctx 8192, which the engine never sends), does
the new layout's repair answer end by itself, and how long is it? It tells a reply that
keeps going for good apart from one that only needed more room. Nothing in the engine is
called or changed."""
import json
from pathlib import Path

import requests

HERE = Path(__file__).parent
kept = json.loads((HERE.parent / "main" / "runs" / "repair.analyst.new.0.json").read_text(encoding="utf-8"))
call = kept["calls"][0]
body = {"model": call["model"], "messages": call["messages"], "format": call["schema"], "stream": False,
        "options": {"temperature": 0, "num_ctx": 8192}, **call["settings"]}
reply = requests.post("http://127.0.0.1:11434/api/chat", json=body, timeout=600).json()
content = reply["message"]["content"]
try:
    answer = json.loads(content)
except ValueError:
    answer = None
result = {"num_ctx": 8192, "read": reply.get("prompt_eval_count"), "written": reply.get("eval_count"), "done_reason": reply.get("done_reason"),
          "valid_json": answer is not None, "content": content}
(HERE / "more_room.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
print({key: result[key] for key in result if key != "content"})
print(content[-2500:])
