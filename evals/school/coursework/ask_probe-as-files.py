"""The same questions, with the instructions kept as files in a folder the agent reads (so they are among the excerpts),
with and without the assignment named in the task's words. The real engine and built-in model, made-up material."""
import json, os, sys, tempfile, time
from pathlib import Path

os.environ["LOCALAPPDATA"] = tempfile.mkdtemp(prefix="noir-ask-probe-")
sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(sys.argv[1])
sys.path.insert(0, str(REPO))
from concierge.execution import Runtime  # noqa: E402

lectures = Path(tempfile.mkdtemp(prefix="noir-ask-probe-lectures-"))
added = Path(tempfile.mkdtemp(prefix="noir-ask-probe-added-"))
lines = (REPO / "evals" / "school" / "step-3" / "lecture.txt").read_text(encoding="utf-8").splitlines()
(lectures / "Lecture 9 Storage and pressure zones.txt").write_text("\n".join(lines), encoding="utf-8")
(lectures / "Lecture 8 Pipes and head loss.txt").write_text("Head loss in a pipe grows with the square of the flow. We use the Hazen-Williams formula for water mains in this course.", encoding="utf-8")
(added / "Problem set 5 - instructions.txt").write_text("Problem set 5 (CIVE 310)\n\nProblem set 5. For Zone B, size the three parts of storage (equalising, fire and emergency) for a maximum day demand of 18,000 cubic metres. "
                                                        "Show each step of the sum. Hand in one PDF on Gradescope before the deadline.", encoding="utf-8")
(added / "Problem set 4 - instructions.txt").write_text("Problem set 4 (CIVE 310)\n\nProblem set 4. For Zone A, work out the head loss in the two mains for a peak hour demand of 9,500 cubic metres. "
                                                        "Hand in your working on paper in class.", encoding="utf-8")
(added / "Lab report 2 - instructions.txt").write_text("Lab report 2 (CIVE 310)\n\nLab report 2. Write up the pump test: a table of flow against head, and a short discussion. Hand in a Word file on Canvas.", encoding="utf-8")
QUESTIONS = [("What do I have to hand in for this, and where?", ["pdf", "gradescope"], ["paper", "word file"]), ("Which zone is it about?", ["zone b"], ["zone a"]),
             ("What are the three parts of storage?", ["equalising", "fire", "emergency"], []), ("What maximum day demand does it give?", ["18,000"], ["9,500"]),
             ("How did the lecture work out equalising storage?", ["3,960"], []), ("When are office hours?", [], [])]
WAYS = {"plain": "{q}", "about": "About Problem set 5: {q}", "for": "{q} (This is about Problem set 5, in CIVE 310.)"}
out = []
for way, shape in WAYS.items():
    for question, needs, never in QUESTIONS:
        heard = []
        runtime = Runtime(heard.append)
        brief = {"run": f"r{len(out)}", "agent": {"name": "Research Analyst", "role": "Reads documents.", "instructions": "", "capabilities": ["documents"], "execution": "auto", "model": "local"},
                 "task": {"title": shape.format(q=question), "description": ""},
                 "resources": [{"name": "Lectures", "kind": "folder", "where": str(lectures), "allowed": True}, {"name": "Added for CIVE 310", "kind": "folder", "where": str(added), "allowed": True}]}
        began = time.time()
        done = runtime.work(brief)
        answer = done.get("text", "") or done.get("why", "")
        low = answer.lower()
        out.append({"way": way, "q": question, "answer": answer, "right": all(word in low for word in needs) and not any(word in low for word in never) and "do not contain" not in low and "couldn't find" not in low,
                    "seconds": round(time.time() - began, 1), "sources": [one.get("path") for one in done.get("sources", [])]})
        print(way, "|", question, "|", out[-1]["right"], "|", answer[-230:].replace("\n", " "), "|", out[-1]["sources"], flush=True)
Path(sys.argv[2]).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
for way in WAYS:
    print(way, sum(1 for one in out if one["way"] == way and one["right"]), "of", len(QUESTIONS))
