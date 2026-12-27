"""Every fix of the review of 26 December 2026 taken out again, one at a time: the code as it was before, planted where the fix is. A fix whose
going no test notices has no test.

    python evals/school/review-dec-26/planted_faults.py [log] [part/parts]      # from the repository's top; prints what was caught
    python evals/school/review-dec-26/planted_faults.py [log] again=LOG         # only those an earlier play's log says were missed

The fixes are fixes.json (each a file, the lines as they are now, and the lines as they were), kept as they were written: one whose lines were
changed since says so and stops the play. It runs as evals/school/lectures/planted_faults.py does: in copies in a temporary folder, never in the
repository itself. "2/4" plays the second quarter of them, so four can be played one after another."""
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("kinds", HERE.parent / "syllabus-kinds" / "planted_faults.py")
kinds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kinds)
faults = kinds.faults
with_syllabuses = faults.shutil.copytree


def with_the_papers(name, to, *rest, **more):
    """Each copy is given the made-up papers and rules on AI too, which three of the tests read."""
    done = with_syllabuses(name, to, *rest, **more)
    if name == "evals/school/plan-compare":
        (Path(to).parent / "papers").mkdir()
        for one in Path("evals/school/papers").glob("*.pdf"):
            faults.shutil.copy(one, Path(to).parent / "papers" / one.name)
        (Path(to).parent / "ai-rules").mkdir()
        for one in ("cases.json", "heldout.json"):
            faults.shutil.copy(Path("evals/school/ai-rules") / one, Path(to).parent / "ai-rules" / one)
    return done


faults.shutil.copytree = with_the_papers

ENGINE, PAGES, WEB = "concierge/connections/", "concierge/ui/workspace/", "concierge/ui/workspace/web/"
tests = lambda *names: [f"tests/test_{name}.py" for name in names]  # noqa: E731
faults.TESTS = {
    ENGINE + "__init__.py": tests("review_reading", "grades", "terms", "schemes", "lectures", "ai_rules", "due_together", "course_reader", "coursework", "labels", "gradescope_check", "own_browser", "papers", "websites", "hand_in"),
    ENGINE + "dated.py": tests("websites"), ENGINE + "websites.py": tests("websites"), ENGINE + "course_sites.py": tests("websites"), ENGINE + "grading.py": tests("grades", "schemes", "terms", "labels"),
    ENGINE + "markup.py": tests("review_reading", "course_reader", "websites"), ENGINE + "paper.py": tests("papers"), ENGINE + "terms.py": tests("terms", "review_reading", "lectures", "grades"), ENGINE + "finding.py": tests("lectures"),
    ENGINE + "canvas.py": tests("review_reading", "connections", "canvas_instructions", "course_reader", "grades"), ENGINE + "canvas_whole.py": tests("review_reading", "terms", "grades", "schemes", "course_reader", "ai_rules", "hand_in", "labels"),
    ENGINE + "gradescope.py": tests("review_reading", "gradescope_check", "papers"), ENGINE + "questions.py": tests("review_reading", "drafting", "course_reader", "papers", "workspace_reader"), ENGINE + "sorts.py": tests("terms", "coursework", "taken", "grades"),
    ENGINE + "shape.py": tests("review_reading", "connections", "schemes", "terms"), ENGINE + "ai_lines.py": tests("ai_rules"),
    "concierge/browser/own.py": tests("review_reading", "own_browser"), "concierge/browser/host.py": tests("review_reading", "browser_helper"), "concierge/browser/__init__.py": tests("review_reading", "browser_helper", "hand_in"),
    "concierge/browser/extension/background.js": tests("review_reading", "browser_helper", "own_browser"), "concierge/browser/extension/manifest.json": tests("browser_helper"),
    "concierge/ai_rules.py": tests("ai_rules"), "concierge/hand_in.py": tests("hand_in", "workspace_handing"), "concierge/drafting.py": tests("drafting"), "concierge/plans.py": tests("plans", "workspace_models"), "concierge/notices.py": tests("notices"),
    "concierge/execution.py": tests("drafting", "plan_runs"), PAGES + "__init__.py": tests("workspace", "hand_in", "grades", "schemes", "workspace_found", "ai_rules", "notices"), PAGES + "saved.py": tests("workspace"), PAGES + "background.py": tests("notices"),
    WEB + "coursework.js": tests("workspace_found", "workspace_reader", "workspace_handing", "workspace_coursework", "workspace_drafts"), WEB + "store.js": tests("workspace_found", "workspace_rules", "workspace_handing", "workspace_drafts", "workspace_school"), WEB + "handing.js": tests("workspace_handing", "workspace_shell"),
    WEB + "courses.js": tests("workspace_found", "workspace_school"), WEB + "due.js": tests("workspace_found", "workspace_due", "workspace_reader"), WEB + "connections.js": tests("workspace_found", "workspace_reader", "workspace_due", "workspace_coursework"),
    WEB + "models.js": tests("workspace_models"), WEB + "app.js": tests("workspace_found", "workspace_shell"), WEB + "pages.js": tests("workspace_found", "workspace_shell"), WEB + "sites.js": tests("workspace_sites", "workspace_found"), WEB + "reading.js": tests("workspace_handing", "workspace_review"),
    WEB + "review.js": tests("workspace_handing", "workspace_review", "workspace_found"), WEB + "rules.js": tests("workspace_rules"), WEB + "asking.js": tests("workspace_school", "workspace_found"), WEB + "lectures.js": tests("workspace_lectures"),
}


def label(at: int, file: str, now: str) -> str:
    line = next((one.strip() for one in now.splitlines() if one.strip() and not one.strip().startswith(("#", "//", '"""'))), now.strip()[:60])
    return f"{at:03} {file.replace('concierge/', '')}: {line[:70]}"


def fixes() -> list[tuple[str, str, str, str]]:
    kept = json.loads((HERE / "fixes.json").read_text(encoding="utf-8"))["fixes"]
    return [(label(at, one["file"], one["now"]), one["file"], one["now"], one["was"]) for at, one in enumerate(kept, 1)]


if __name__ == "__main__":
    part = next((one for one in sys.argv[1:] if "/" in one and one.replace("/", "").isdigit()), "1/1")
    sys.argv = [one for one in sys.argv if one != part]
    which, of = (int(one) for one in part.split("/"))
    again = next((one[len("again="):] for one in sys.argv[1:] if one.startswith("again=")), "")
    sys.argv = [one for one in sys.argv if not one.startswith("again=")]
    faults.FAULTS = fixes()[which - 1::of]
    if again:
        missed = {int(found) for found in re.findall(r"(?m)^MISSED\s+(\d{3}) ", Path(again).read_text(encoding="utf-8"))}
        faults.FAULTS = [one for at, one in enumerate(fixes(), 1) if at in missed]
    used = {one[1] for one in faults.FAULTS}
    faults.TESTS = {name: these for name, these in faults.TESTS.items() if name in used}
    faults.WORKERS = 12
    faults.main()
