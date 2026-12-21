"""Each fix made after the review, taken out again one at a time: a workspace test must fail for every one.

Run as: python mutate.py REPO OUT [ids...]. A copy of concierge/ and tests/ is made per mutation, so the
repository itself is never changed. `reviewed` puts the whole window back as the reviewers read it.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO, OUT = Path(sys.argv[1]), Path(sys.argv[2])
ONLY = sys.argv[3:]
WEB = "concierge/ui/workspace/web/"
BEFORE = Path(__file__).parent / "before-fixes" / "web"

# id: (file, the text as fixed, the text with the fix taken out)
M = {
 "F1_page_holds_sent_back_for_good": (WEB + "review.js",
    """    if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { if (mine.pick === mine.held) mine.pick = ""; mine.held = ""; }""", ""),
 "F2_hold_lets_go_of_a_picked_version": (WEB + "review.js",
    """if (mine.pick === mine.held) mine.pick = ""; mine.held = "";""", """mine.pick = ""; mine.held = "";"""),
 "F3_no_hold_during_rewrite": (WEB + "review.js",
    """      Object.assign(mine, { pick: was, held: was });""", ""),
 "F4_two_try_agains": (WEB + "review.js",
    """[mine.retrying ? null : button("btn", [icon("play", 14), "Try again"], () => retry()),""", """[button("btn", [icon("play", 14), "Try again"], () => retry()),"""),
 "F5_boxs_try_again_needs_no_note": (WEB + "review.js",
    """    const noted = () => (mine.note.trim() ? retry(mine.note) : toast("Say what should be different."));""", """    const noted = () => retry(mine.note);"""),
 "F6_send_back_offered_with_nobody": (WEB + "review.js",
    """    if (!view.can.sendBack) Object.assign(again, { disabled: true, title: store.NOBODY_ASSIGNED });""", ""),
 "F7_banner_says_send_back_with_nobody": (WEB + "review.js",
    """${view.can.sendBack ? "Send it back again (your note is in the box), or approve it."
        : "Nobody is assigned to this task now, so it can be approved but not sent back."}""", """Send it back again (your note is in the box), or approve it."""),
 "S1_late_end_keeps_no_reason": (WEB + "store.js",
    """      if (!run.error && ENDED_AFTER_CANCEL[how]) run.error = ENDED_AFTER_CANCEL[how];""", ""),
 "S2_late_reason_overwrites_the_engines": (WEB + "store.js",
    """      if (!run.error && ENDED_AFTER_CANCEL[how]) run.error = ENDED_AFTER_CANCEL[how];""", """      if (ENDED_AFTER_CANCEL[how]) run.error = ENDED_AFTER_CANCEL[how]; else run.error = "";"""),
 "S3_send_back_says_assign_first": (WEB + "store.js",
    """    if (!assignee(taskId)) return Promise.resolve({ ok: false, why: NOBODY_ASSIGNED });""", ""),
 "S4_older_review_with_nothing_stays": (WEB + "store.js",
    """      else if (!waiting.length && (adrift || one.status === "review")) one.status""", """      else if (!waiting.length && adrift) one.status"""),
 "S5_older_running_with_no_run_stays": (WEB + "store.js",
    """      const adrift = one.status === "running" && !runOf(one.id);""", """      const adrift = false;"""),
 "S6_older_nobodys_task_stays": (WEB + "store.js",
    """      if (letGo(one) && !assignee(one.id)) one.status = "created";
    }
  }""", """    }
  }"""),
 "S7_clear_sample_leaves_review_with_nothing": (WEB + "store.js",
    """    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id)) item.status = assignee(item.id) ? "assigned" : "created";""", ""),
 "S8_adrift_with_a_version_not_in_review": (WEB + "store.js",
    """      else if (waiting.length && (adrift || ["failed", "created", "assigned"].includes(one.status))) one.status = "review";""",
    """      else if (waiting.length && ["failed", "created", "assigned"].includes(one.status)) one.status = "review";"""),
 "R1_deleted_result_reads_approved": (WEB + "reading.js",
    """    else if (!result && run.state !== "done") Object.assign(review, { status: "skipped", line: "Result deleted", gone: true });""", ""),
 "R2_approved_then_deleted_reads_deleted": (WEB + "reading.js",
    """    else if (!result && run.state !== "done") Object.assign(""", """    else if (!result) Object.assign("""),
 "R3_by_number_from_a_later_retry": (WEB + "reading.js",
    """next && typeof next.answer !== "string" && !("from" in next)""", """next && !("from" in next)"""),
 "R4_send_back_offered_with_nobody": (WEB + "reading.js",
    """sendBack: decide && Boolean(store.assignee(taskId)) },""", """sendBack: decide },"""),
 "O1_deleted_result_standing_approved": (WEB + "ops.js",
    """    if (last(view).gone) return { key: "stopped", words: "Result deleted" };""", ""),
 "O2_late_end_named_as_a_stage": (WEB + "ops.js",
    """late ? "Cancelled" : refused""", """refused"""),
 "O3_deleted_result_card_says_nothing": (WEB + "ops.js",
    """      : last(view).gone ? "Its result was deleted." : "");""", """      : "");"""),
 "O4_buttons_in_a_span": (WEB + "ops.js",
    """el("div", "row-actions", button("btn small", "Open\"""", """el("span", "row-actions", button("btn small", "Open\""""),
 "T1_intro_shows_newest_run": (WEB + "starter.js",
    """run: (result && store.runsOf(task.id).find((one) => one.id === result.run)) || (result ? null : last), result };""", """run: last, result };"""),
}


def play(name):
    work = Path(tempfile.mkdtemp(prefix=f"mut-{name[:12]}-", dir=OUT))
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "fonts", "vendor")
    shutil.copytree(REPO / "concierge", work / "concierge", ignore=ignore)
    shutil.copytree(REPO / "tests", work / "tests", ignore=ignore)
    shutil.copy(REPO / "pyproject.toml", work / "pyproject.toml")
    if name == "reviewed":
        for one in BEFORE.glob("*.js"):
            shutil.copy(one, work / WEB / one.name)
    else:
        file, fixed, without = M[name]
        path = work / file
        raw = path.read_bytes().decode("utf-8")
        text = raw.replace("\r\n", "\n")
        if text.count(fixed) != 1:
            return name, f"NOT APPLIED ({text.count(fixed)} places)"
        path.write_bytes(text.replace(fixed, without).replace("\n", "\r\n").encode("utf-8"))
    env = {**os.environ, "LOCALAPPDATA": str(work / "data"), "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
    (work / "data").mkdir()
    done = subprocess.run([str(REPO / ".venv/Scripts/python.exe"), "-m", "pytest", *sorted(str(p.relative_to(work)) for p in (work / "tests").glob("test_workspace*.py")), "-q", "-p", "no:cacheprovider"],
                          cwd=work, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    last = [line for line in done.stdout.strip().splitlines() if line.strip()][-1] if done.stdout.strip() else done.stderr[-200:]
    failed = [line.split("::")[1].split(" ")[0] for line in done.stdout.splitlines() if line.startswith("FAILED")]
    shutil.rmtree(work, ignore_errors=True)
    return name, ("caught" if done.returncode else "MISSED") + f" | {last} | {sorted(set(one.split('[')[0] for one in failed))[:4]}"


OUT.mkdir(parents=True, exist_ok=True)
names = ONLY or ["reviewed", *M]
with ThreadPoolExecutor(4) as pool:
    for name, said in pool.map(play, names):
        print(f"{name}: {said}", flush=True)
