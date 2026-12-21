"""The second round (19 December 2026): each fix made after the second review taken out again (FIXES), what the
third look found (THIRD), and the faults the cut-off tests reviewer had planted that no test caught, adapted to the
code as it is now (GAPS). A workspace test must fail for every one of those; the last group (SAME) is planted faults
judged to change nothing a user can reach, kept so that the claim is checked and not only made.

Run as: python mutate2.py REPO OUT [ids...]. A copy of concierge/ and tests/ is made per mutation, so the
repository itself is never changed.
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
W = "concierge/ui/workspace/web/"
LET = """    if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { if (mine.pick === mine.held) mine.pick = ""; mine.held = ""; }"""
INTRO = """return { state: "done", agent, task, run: made || null, result };"""

ASKED = """    Object.assign(mine, { pick: next, routed: version });"""
NEXT = """    const next = version || (mine.held && mine.pick === mine.held ? mine.held : "");"""
OPENS = """    if (shown(next) !== shown(mine.pick)) Object.assign(mine, { against: "", tab: "result", noting: false, retrying: false });"""

# id: (file, the text as it is, the text with the fault planted)
FIXES = {
 "N1_deleted_panel_says_it_ended_without_a_result": (W + "ops.js", """node.status === "skipped" && !view.result && !node.gone ? quiet(""", """node.status === "skipped" && !view.result ? quiet("""),
 "N2_deleted_panel_says_no_more_than_the_line": (W + "ops.js", """        node.gone ? quiet("It finished with a result, which was deleted afterwards, so there is nothing to review.") : null,
""", ""),
 "N3_asking_for_a_version_does_nothing": (W + "review.js", ASKED, """    mine.routed = version;"""),
 "N4_the_app_does_not_tell_the_review_page": (W + "app.js", """    window.noir.review.ask(taskId, versionId);
""", ""),
 "N5_asking_with_no_version_lets_go_of_the_version_held": (W + "review.js", NEXT, """    const next = version || "";"""),
 "N6_no_draw_once_send_back_is_answered": (W + "review.js", """      if (answer.ok) app().render();
    };
    const retry""", """    };
    const retry"""),
 "N7_intro_falls_back_to_any_version": (W + "starter.js", """|| versions.find((one) => one.state === "approved") || null;""", """|| versions.find((one) => one.state === "approved") || versions[0] || null;"""),
 "N8_intro_shows_the_newest_run_with_no_result": (W + "starter.js", """(result ? one.id === result.run : one.state === "done")""", """(result ? one.id === result.run : true)"""),
 "N9_intro_offers_send_back_with_nobody": (W + "guide.js", """store.assignee(at.task.id) ? "It is waiting for your review: open it""", """true ? "It is waiting for your review: open it"""),
 "N10_incomplete_with_a_version_in_review_left": (W + "store.js", """["failed", "incomplete", "created", "assigned"].includes(one.status)""", """["failed", "created", "assigned"].includes(one.status)"""),
 "N11_start_offered_in_a_space_that_is_gone": (W + "store.js", """    if (!state.spaces.some((one) => one.id === what.space)) return no(GONE_SPACE);
""", ""),
 "N12_rules_read_the_window_that_was_closed": ("tests/workspace_states.js", """    const after = noir.store;""", """    const after = store;"""),
 "N13_windows_sentence_in_the_engines_mouth": (W + "ops.js", """node.label === store.AFTER_CANCEL ? "What happened" : "What the engine said\"""", """"What the engine said\""""),
 "S8_adrift_with_a_version_not_in_review_as_the_line_now_reads": (W + "store.js", """else if (waiting.length && (adrift || ["failed", "incomplete", "created", "assigned"].includes(one.status))) one.status = "review";""",
    """else if (waiting.length && ["failed", "incomplete", "created", "assigned"].includes(one.status)) one.status = "review";"""),
 "T1_intro_shows_newest_run_as_the_line_now_reads": (W + "starter.js", """return { state: "done", agent, task, run: made || null, result };""", """return { state: "done", agent, task, run: last, result };"""),
 "N14_deleted_results_panel_headed_not_reached": (W + "ops.js", """node.gone ? "Result deleted" : WORDS[node.status] || \"\"""", """WORDS[node.status] || \"\""""),
}

# What the third look found (19 December): each fix taken out again, and the lines of the second round's change
# that it showed no test held.
THIRD = {
 "A1_review_with_no_version_named_keeps_a_tab_picked_earlier": (W + "review.js", NEXT, """    const next = version || mine.pick;"""),
 "A2_asking_again_lets_go_of_the_version_held": (W + "review.js", ASKED, """    Object.assign(mine, { pick: next, routed: version, held: "" });"""),
 "A3_asking_for_the_version_on_the_page_shuts_its_box": (W + "review.js", OPENS, """    Object.assign(mine, { against: "", tab: "result", noting: false, retrying: false });"""),
 "A4_another_version_keeps_the_tab_and_the_box": (W + "review.js", OPENS + "\n", ""),
 "A4b_another_version_keeps_the_tab": (W + "review.js", OPENS, """    if (shown(next) !== shown(mine.pick)) Object.assign(mine, { noting: false, retrying: false });"""),
 "A4c_another_version_keeps_the_box": (W + "review.js", OPENS, """    if (shown(next) !== shown(mine.pick)) Object.assign(mine, { against: "", tab: "result" });"""),
 "A5_no_draw_once_a_fresh_try_is_answered": (W + "review.js", """      else if (answer.why) toast(answer.why);
      if (answer.ok) app().render();
    };
    // Beside the box""", """      else if (answer.why) toast(answer.why);
    };
    // Beside the box"""),
 "A6_the_app_does_not_draw_again_on_the_same_route": (W + "app.js", """    if (route === to) render(); else go(to);""", """    go(to);"""),
 "A7_assign_an_agent_said_of_a_task_whose_space_is_gone": (W + "store.js", """    if (!state.spaces.some((one) => one.id === what.space)) return no(GONE_SPACE);
    if (!who) return no("Assign an agent first.");""", """    if (!who) return no("Assign an agent first.");
    if (!state.spaces.some((one) => one.id === what.space)) return no(GONE_SPACE);"""),
 "A8_intro_offers_a_review_with_nothing_to_open": (W + "guide.js", """store.artifactsOf(at.task.id).length ? button("btn", "Open the review", () => app().review(at.task.id)) : null];""", """button("btn", "Open the review", () => app().review(at.task.id))];"""),
 "A9_deleted_unfinished_answer_said_to_have_ended_without_one": (W + "ops.js", """quiet(run.state === "incomplete" ? "What it wrote before it ran out of room was deleted afterwards, so there is nothing to read."
          : "The run ended without a result, so there is nothing to review.")""", """quiet("The run ended without a result, so there is nothing to review.")"""),
}

# The third reviewer's planted faults that no test caught on 17 December, as they would be planted today.
GAPS = {
 "B1a_hold_set_only_after_the_engine_answers": (W + "review.js", """      Object.assign(mine, { pick: was, held: was });
      const answer = await store.sendBack(view.task.id, mine.note);
      if (answer.ok) Object.assign(mine, { noting: false, note: "", tab: "result" });""",
    """      const answer = await store.sendBack(view.task.id, mine.note);
      if (answer.ok) Object.assign(mine, { noting: false, note: "", tab: "result", pick: was, held: was });"""),
 "C1_let_go_one_draw_late": (W + "review.js", LET + """
    const view = reading.of(taskId, mine.pick);""", """    const view = reading.of(taskId, mine.pick);
""" + LET),
 "B2a_blank_note_counts_as_a_note": (W + "review.js", """const noted = () => (mine.note.trim() ? retry(mine.note)""", """const noted = () => (mine.note ? retry(mine.note)"""),
 "B2b_plain_try_again_takes_a_note_left_in_the_shut_box": (W + "review.js", """[mine.retrying ? null : button("btn", [icon("play", 14), "Try again"], () => retry()),""", """[mine.retrying ? null : button("btn", [icon("play", 14), "Try again"], () => retry(mine.note)),"""),
 "B2c_enter_in_an_empty_box_starts_with_no_note": (W + "review.js", """box(noted), button("btn", "Cancel", () => { mine.retrying = false; app().render(); }),""", """box(() => retry(mine.note)), button("btn", "Cancel", () => { mine.retrying = false; app().render(); }),"""),
 "B2d_cancel_leaves_the_box_open": (W + "review.js", """button("btn", "Cancel", () => { mine.retrying = false; app().render(); }), button("btn primary", "Try again", noted),""", """button("btn", "Cancel", () => { app().render(); }), button("btn primary", "Try again", noted),"""),
 "B3a_late_read_from_the_tasks_status": (W + "ops.js", """const late = stuck && stuck.label === store.AFTER_CANCEL;""", """const late = stuck && what && what.status === "cancelled";"""),
 "B4a_newest_run_when_the_results_run_is_gone": (W + "starter.js", INTRO, """return { state: "done", agent, task, run: made || last, result };"""),
 "B4b_only_for_a_task_in_review": (W + "starter.js", INTRO, """return { state: "done", agent, task, run: task.status === "review" ? made || null : last, result };"""),
 "C3_intro_skips_only_incomplete_runs": (W + "starter.js", INTRO, """return { state: "done", agent, task, run: store.runsOf(task.id).find((one) => one.state !== "incomplete") || null, result };"""),
 "B6a_deleted_branch_before_failed_and_stopped": (W + "reading.js", """    else if (run.state === "failed" || run.state === "stopped") Object.assign(review, { status: "skipped" });""",
    """    else if (!result && run.state !== "done") Object.assign(review, { status: "skipped", line: "Result deleted", gone: true });
    else if (run.state === "failed" || run.state === "stopped") Object.assign(review, { status: "skipped" });"""),
 "B7b_nobodys_incomplete_task_left": (W + "store.js", """      if (letGo(one) && !assignee(one.id)) one.status = "created";
    }
  }""", """      if (["assigned", "running", "failed"].includes(one.status) && !assignee(one.id)) one.status = "created";
    }
  }"""),
 "B8a_given_back_always_assigned": (W + "store.js", """    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id)) item.status = assignee(item.id) ? "assigned" : "created";""",
    """    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id)) item.status = "assigned";"""),
 "B8b_only_tasks_somebody_holds": (W + "store.js", """    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id)) item.status = assignee(item.id) ? "assigned" : "created";""",
    """    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id) && assignee(item.id)) item.status = "assigned";"""),
 "B10a_nobody_said_before_nothing_in_review": (W + "store.js", """    const back = inReview(taskId);
    if (!back) return Promise.resolve({ ok: false, why: NOTHING_IN_REVIEW });
    // "Assign an agent first" would be untrue here: a task in review can't be given to anyone.
    if (!assignee(taskId)) return Promise.resolve({ ok: false, why: NOBODY_ASSIGNED });""",
    """    const back = inReview(taskId);
    if (!assignee(taskId)) return Promise.resolve({ ok: false, why: NOBODY_ASSIGNED });
    if (!back) return Promise.resolve({ ok: false, why: NOTHING_IN_REVIEW });"""),
 "B10c_box_stays_open_with_nobody": (W + "review.js", """    if (mine.noting && view.can.sendBack) {""", """    if (mine.noting && view.can.approve) {"""),
 "C2_deleted_card_keeps_the_done_glyph": (W + "ops.js", """    if (last(view).gone) return { key: "stopped", words: "Result deleted" };""", """    if (last(view).gone) return { key: "done", words: "Result deleted" };"""),
 "D6_cancelled_said_of_a_refusal_too": (W + "ops.js", """const words = cut ? "Incomplete: ran out of room" : late ? "Cancelled" :""", """const words = cut ? "Incomplete: ran out of room" : (late || refused) ? "Cancelled" :"""),
}

# Planted faults that change nothing a user can see: expected to pass every test, and said why in the review's record.
SAME = {
 "B1b_let_go_only_when_something_is_in_review": (W + "review.js", """(mine.pick !== mine.held || !store.runOf(taskId))""", """(mine.pick !== mine.held || (!store.runOf(taskId) && store.inReview(taskId)))"""),
 "B1c_refused_send_back_keeps_the_hold_pick": (W + "review.js", LET,
    """    if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { if (mine.pick === mine.held && store.inReview(taskId) && store.inReview(taskId).id !== mine.held) mine.pick = ""; mine.held = ""; }"""),
 "B3b_late_reason_even_when_the_window_gave_one": (W + "store.js", """      if (!run.error && ENDED_AFTER_CANCEL[how]) run.error = ENDED_AFTER_CANCEL[how];""", """      if (ENDED_AFTER_CANCEL[how]) run.error = ENDED_AFTER_CANCEL[how];"""),
 "B6b_card_says_deleted_before_stopped": (W + "ops.js", """run.state === "stopped" ? "Stopped before it finished."
      : last(view).gone ? "Its result was deleted." : "");""", """last(view).gone ? "Its result was deleted." : run.state === "stopped" ? "Stopped before it finished." : "");"""),
 "B9a_next_with_an_empty_answer_read_by_number": (W + "reading.js", """next && typeof next.answer !== "string" && !("from" in next)""", """next && !next.answer && !("from" in next)"""),
}
M = {**FIXES, **THIRD, **GAPS, **SAME}


def play(name):
    work = Path(tempfile.mkdtemp(prefix=f"mut-{name[:12]}-", dir=OUT))
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "fonts", "vendor")
    shutil.copytree(REPO / "concierge", work / "concierge", ignore=ignore)
    shutil.copytree(REPO / "tests", work / "tests", ignore=ignore)
    shutil.copy(REPO / "pyproject.toml", work / "pyproject.toml")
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
    group = "fix" if name in FIXES else "third" if name in THIRD else "gap" if name in GAPS else "same"
    return name, f"[{group}] " + ("caught" if done.returncode else "MISSED") + f" | {last} | {sorted(set(one.split('[')[0] for one in failed))[:4]}"


OUT.mkdir(parents=True, exist_ok=True)
names = ONLY or list(M)
with ThreadPoolExecutor(4) as pool:
    for name, said in pool.map(play, names):
        print(f"{name}: {said}", flush=True)
