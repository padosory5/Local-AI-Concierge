"""The two ways, each alone, as the page now asks them: the instructions as a note to an agent that works on text, and the
lecture folder to the agent that reads documents. The real engine and built-in model, made-up material."""
import json, os, sys, tempfile, time
from pathlib import Path

os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-ask-probe-")
sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO))
from concierge.execution import Runtime  # noqa: E402

lectures = Path(tempfile.mkdtemp(prefix="noir-ask-probe-lectures-"))
lines = (REPO / "evals" / "school" / "step-3" / "lecture.txt").read_text(encoding="utf-8").splitlines()
(lectures / "Lecture 9 Storage and pressure zones.txt").write_text("\n".join(lines), encoding="utf-8")
(lectures / "Lecture 8 Pipes and head loss.txt").write_text("Head loss in a pipe grows with the square of the flow. We use the Hazen-Williams formula for water mains in this course.", encoding="utf-8")
NOTE = ("Problem set 5. For Zone B, size the three parts of storage (equalising, fire and emergency) for a maximum day demand of 18,000 cubic metres. "
        "Show each step of the sum. Hand in one PDF on Gradescope before the deadline.")
WRITER = {"name": "Writer", "role": "Drafts, rewrites and tightens text.", "instructions": "", "capabilities": ["text"], "execution": "auto", "model": "local"}
ANALYST = {"name": "Research Analyst", "role": "Reads documents.", "instructions": "", "capabilities": ["documents"], "execution": "auto", "model": "local"}
ADDED = [("What do I have to hand in for this, and where?", ["pdf", "gradescope"]), ("Which zone is it about?", ["zone b"]), ("What maximum day demand does it give?", ["18,000"]),
         ("What are the three parts of storage it asks me to size?", ["equalising", "fire", "emergency"]), ("Does it say how many pages?", [])]
FOLDERS = [("What are the three parts of storage?", ["equalising", "fire", "emergency"]), ("How did the lecture work out equalising storage?", ["3,960"]),
           ("When are office hours?", ["wednesday"]), ("What formula do we use for head loss in water mains?", ["hazen"])]
out = []
for way, agent, resources, questions in (("added", WRITER, [{"name": "Problem set 5 · instructions", "kind": "note", "where": NOTE, "allowed": True}], ADDED),
                                         ("folders", ANALYST, [{"name": "Lectures · Panopto", "kind": "folder", "where": str(lectures), "allowed": True}], FOLDERS)):
    for question, needs in questions:
        for n in range(2):
            heard = []
            runtime = Runtime(heard.append)
            began = time.time()
            done = runtime.work({"run": f"r{len(out)}", "agent": agent, "task": {"title": question, "description": ""}, "resources": resources})
            answer = done.get("text", "") or done.get("why", "")
            out.append({"way": way, "q": question, "answer": answer, "how": done.get("how"), "right": all(word in answer.lower() for word in needs), "seconds": round(time.time() - began, 1),
                        "sources": [one.get("path") for one in done.get("sources", [])]})
            print(way, "|", question, "|", out[-1]["right"], "|", out[-1]["seconds"], "|", answer[-260:].replace("\n", " "), flush=True)
Path(sys.argv[2]).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
for way in ("added", "folders"):
    print(way, sum(1 for one in out if one["way"] == way and one["right"]), "of", sum(1 for one in out if one["way"] == way))
