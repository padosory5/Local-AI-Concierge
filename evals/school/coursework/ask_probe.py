"""Whether a question about an assignment is answered from its instructions when they come as a note beside a folder of
lecture captions (the documents way). The real engine and built-in model, made-up material; nothing leaves the computer."""
import json, os, sys, tempfile, time
from pathlib import Path

os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-ask-probe-")
sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO))
from concierge.execution import Runtime  # noqa: E402

folder = Path(tempfile.mkdtemp(prefix="noir-ask-probe-lectures-"))
lines = (REPO / "evals" / "school" / "step-3" / "lecture.txt").read_text(encoding="utf-8").splitlines()
(folder / "Lecture 9 Storage and pressure zones.txt").write_text("\n".join(lines), encoding="utf-8")
(folder / "Lecture 8 Pipes and head loss.txt").write_text("Head loss in a pipe grows with the square of the flow. We use the Hazen-Williams formula for water mains in this course.", encoding="utf-8")
NOTE = ("Problem set 5. For Zone B, size the three parts of storage (equalising, fire and emergency) for a maximum day demand of 18,000 cubic metres. "
        "Show each step of the sum. Hand in one PDF on Gradescope before the deadline.")
QUESTIONS = [("What do I have to hand in for this, and where?", ["pdf", "gradescope"]), ("Which zone is the problem set about?", ["zone b"]),
             ("What are the three parts of storage?", ["equalising", "fire", "emergency"]), ("What maximum day demand does the problem set give?", ["18,000"])]
out = []
for with_title in (False, True):
    for question, needs in QUESTIONS:
        for n in range(3):
            heard = []
            runtime = Runtime(heard.append)
            ask = f"About Problem set 5: {question}" if with_title else question
            brief = {"run": f"r{len(out)}", "agent": {"name": "Research Analyst", "role": "Reads documents.", "instructions": "", "capabilities": ["documents"], "execution": "auto", "model": "local"},
                     "task": {"title": ask, "description": ""},
                     "resources": [{"name": "Lectures", "kind": "folder", "where": str(folder), "allowed": True}, {"name": "Problem set 5 · instructions", "kind": "note", "where": NOTE, "allowed": True}]}
            began = time.time()
            done = runtime.work(brief)
            answer = done.get("text", "") or done.get("why", "")
            out.append({"titled": with_title, "q": question, "answer": answer, "right": all(word in answer.lower() for word in needs), "seconds": round(time.time() - began, 1),
                        "sources": [one.get("path") for one in done.get("sources", [])]})
            print(with_title, "|", question, "|", out[-1]["right"], "|", answer[:200].replace("\n", " "), flush=True)
Path(sys.argv[2]).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(sum(1 for one in out if one["right"]), "of", len(out))
