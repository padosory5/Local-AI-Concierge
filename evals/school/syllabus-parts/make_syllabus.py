"""Makes the practice run's made-up PDF syllabus (concierge/ui/workspace/samples/papers/chem-238-syllabus.pdf). Every word of it is invented."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tests.test_papers import pdf  # noqa: E402

LILAC = "0.93 0.91 0.98"
page = lambda *lines: [(72, 72 + 20 * at, text) if isinstance(text, str) else (72, 72 + 20 * at, *text) for at, text in enumerate(lines) if text]  # noqa: E731
INK, HEAD = (0, 0, 0), 15

FIRST = page(("CHEM 238: Organic Chemistry", INK, 20), None, "Made up for Noir's practice run. No such course exists.", None,
             ("What this course is", INK, HEAD), "We follow carbon from the simplest chains to the molecules that carry a smell.",
             "By the end you should be able to look at a structure and say how it will react.", None,
             ("When we meet", INK, HEAD), "Lectures: Tuesday and Thursday, 11:00 to 12:20. Lab: Friday afternoon.", "Help room: every weekday from 4 pm, in the chemistry library.", None,
             ("How your grade is made up", INK, HEAD),
             "Problem sets      40%  (the lowest one is dropped)", "Lab notebooks     15%  (3 of them, 5% each)", "Midterms          25%  (2 of them, 12.5% each)", "Final exam        20%", "Total             100%")
SECOND = page(("Problem sets", INK, HEAD), "One each week, due on Wednesday night. Work with whoever you like, and write up your own answers.", None,
              ("Lab notebooks", INK, HEAD), "Kept by hand in the lab and handed in at the end of every third week.", None,
              ("Exams", INK, HEAD), "Both midterms and the final are written in the lecture room, with one page of your own notes.", None,
              ("Late work", INK, HEAD), "A problem set may be up to two days late, twice in the term, with no reason given.")

if __name__ == "__main__":
    out = ROOT / "concierge" / "ui" / "workspace" / "samples" / "papers" / "chem-238-syllabus.pdf"
    out.write_bytes(pdf(FIRST, SECOND))
    print(out, out.stat().st_size)
