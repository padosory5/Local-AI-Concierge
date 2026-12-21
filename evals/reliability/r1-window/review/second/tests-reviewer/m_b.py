# Group B: subtly wrong versions of each fix.
W = "concierge/ui/workspace/web/"
M = {
 # 1: the hold
 "B1a_hold_set_only_after_the_engine_answers": [
   (W + "review.js", """      Object.assign(mine, { pick: was, held: was });
      const answer = await store.sendBack(view.task.id, mine.note);
      if (answer.ok) Object.assign(mine, { noting: false, note: "", tab: "result" });""",
    """      const answer = await store.sendBack(view.task.id, mine.note);
      if (answer.ok) Object.assign(mine, { noting: false, note: "", tab: "result", pick: was, held: was });"""),
 ],
 "B1b_let_go_only_when_something_is_in_review": [
   (W + "review.js", """(mine.pick !== mine.held || !store.runOf(taskId))""", """(mine.pick !== mine.held || (!store.runOf(taskId) && store.inReview(taskId)))"""),
 ],
 "B1c_refused_send_back_keeps_the_hold_pick": [
   (W + "review.js", """if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { if (mine.pick === mine.held) mine.pick = ""; mine.held = ""; }""",
    """if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { if (mine.pick === mine.held && store.inReview(taskId) && store.inReview(taskId).id !== mine.held) mine.pick = ""; mine.held = ""; }"""),
 ],
 # 2: Try again
 "B2a_blank_note_counts_as_a_note": [
   (W + "review.js", """const noted = () => (mine.note.trim() ? retry(mine.note)""", """const noted = () => (mine.note ? retry(mine.note)"""),
 ],
 "B2b_plain_try_again_takes_a_note_left_in_the_shut_box": [
   (W + "review.js", """[mine.retrying ? null : button("btn", [icon("play", 14), "Try again"], () => retry()),""", """[mine.retrying ? null : button("btn", [icon("play", 14), "Try again"], () => retry(mine.note)),"""),
 ],
 "B2c_enter_in_an_empty_box_starts_with_no_note": [
   (W + "review.js", """box(noted), button("btn", "Cancel", () => { mine.retrying = false; app().render(); }),""", """box(() => retry(mine.note)), button("btn", "Cancel", () => { mine.retrying = false; app().render(); }),"""),
 ],
 "B2d_cancel_leaves_the_box_open": [
   (W + "review.js", """button("btn", "Cancel", () => { mine.retrying = false; app().render(); }), button("btn primary", "Try again", noted),""", """button("btn", "Cancel", () => { app().render(); }), button("btn primary", "Try again", noted),"""),
 ],
 # 3: late ends
 "B3a_late_read_from_the_tasks_status": [
   (W + "ops.js", """const late = stuck && stuck.label === store.AFTER_CANCEL;""", """const late = stuck && what && what.status === "cancelled";"""),
 ],
 "B3b_late_reason_even_when_the_window_gave_one": [
   (W + "store.js", """      if (!run.error && ENDED_AFTER_CANCEL[how]) run.error = ENDED_AFTER_CANCEL[how];""", """      if (ENDED_AFTER_CANCEL[how]) run.error = ENDED_AFTER_CANCEL[how];"""),
 ],
 # 4: the introduction
 "B4a_falls_back_to_the_newest_run_when_the_results_run_is_gone": [
   (W + "starter.js", """|| (result ? null : last), result };""", """|| last, result };"""),
 ],
 "B4b_only_for_a_task_in_review": [
   (W + "starter.js", """run: (result && store.runsOf(task.id).find((one) => one.id === result.run)) || (result ? null : last), result };""",
    """run: task.status === "review" ? (result && store.runsOf(task.id).find((one) => one.id === result.run)) || (result ? null : last) : last, result };"""),
 ],
 # 6: result deleted
 "B6a_deleted_branch_before_failed_and_stopped": [
   (W + "reading.js", """    else if (run.state === "failed" || run.state === "stopped") Object.assign(review, { status: "skipped" });""",
    """    else if (!result && run.state !== "done") Object.assign(review, { status: "skipped", line: "Result deleted", gone: true });
    else if (run.state === "failed" || run.state === "stopped") Object.assign(review, { status: "skipped" });"""),
 ],
 "B6b_card_says_deleted_before_stopped": [
   (W + "ops.js", """run.state === "stopped" ? "Stopped before it finished."
      : last(view).gone ? "Its result was deleted." : "");""", """last(view).gone ? "Its result was deleted." : run.state === "stopped" ? "Stopped before it finished." : "");"""),
 ],
 # 7: putRight
 "B7a_adrift_with_a_version_in_review_not_put_in_review": [
   (W + "store.js", """      else if (waiting.length && (adrift || ["failed", "created", "assigned"].includes(one.status))) one.status = "review";""",
    """      else if (waiting.length && ["failed", "created", "assigned"].includes(one.status)) one.status = "review";"""),
 ],
 "B7b_nobodys_incomplete_task_left": [
   (W + "store.js", """      if (letGo(one) && !assignee(one.id)) one.status = "created";
    }
  }""", """      if (["assigned", "running", "failed"].includes(one.status) && !assignee(one.id)) one.status = "created";
    }
  }"""),
 ],
 "B7c_given_back_always_created": [
   (W + "store.js", """      else if (!waiting.length && (adrift || one.status === "review")) one.status = assignee(one.id) ? "assigned" : "created";""",
    """      else if (!waiting.length && (adrift || one.status === "review")) one.status = "created";"""),
 ],
 "B7d_nobodys_only_when_failed": [
   (W + "store.js", """      if (letGo(one) && !assignee(one.id)) one.status = "created";
    }
  }""", """      if (one.status === "failed" && !assignee(one.id)) one.status = "created";
    }
  }"""),
 ],
 "B7e_adrift_with_nothing_only_when_nobody": [
   (W + "store.js", """      else if (!waiting.length && (adrift || one.status === "review")) one.status = assignee(one.id) ? "assigned" : "created";""",
    """      else if (!waiting.length && ((adrift && !assignee(one.id)) || one.status === "review")) one.status = assignee(one.id) ? "assigned" : "created";"""),
 ],
 # 8: clearSample
 "B8a_given_back_always_assigned": [
   (W + "store.js", """    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id)) item.status = assignee(item.id) ? "assigned" : "created";""",
    """    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id)) item.status = "assigned";"""),
 ],
 "B8b_only_tasks_in_a_cleared_space": [
   (W + "store.js", """    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id)) item.status = assignee(item.id) ? "assigned" : "created";""",
    """    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id) && assignee(item.id)) item.status = "assigned";"""),
 ],
 # 9: by number
 "B9a_next_with_an_empty_answer_read_by_number": [
   (W + "reading.js", """next && typeof next.answer !== "string" && !("from" in next)""", """next && !next.answer && !("from" in next)"""),
 ],
 "B9b_never_by_number": [
   (W + "reading.js", """next && typeof next.answer !== "string" && !("from" in next)""", """next && typeof next.answer === "string" && !("from" in next)"""),
 ],
 # 10: nobody assigned
 "B10a_nobody_said_before_nothing_in_review": [
   (W + "store.js", """    const back = inReview(taskId);
    if (!back) return Promise.resolve({ ok: false, why: NOTHING_IN_REVIEW });
    // "Assign an agent first" would be untrue here: a task in review can't be given to anyone.
    if (!assignee(taskId)) return Promise.resolve({ ok: false, why: NOBODY_ASSIGNED });""",
    """    const back = inReview(taskId);
    if (!assignee(taskId)) return Promise.resolve({ ok: false, why: NOBODY_ASSIGNED });
    if (!back) return Promise.resolve({ ok: false, why: NOTHING_IN_REVIEW });"""),
 ],
 "B10b_can_send_back_on_any_version": [
   (W + "reading.js", """sendBack: decide && Boolean(store.assignee(taskId)) },""", """sendBack: Boolean(store.assignee(taskId)) },"""),
 ],
 "B10c_box_stays_open_with_nobody": [
   (W + "review.js", """    if (mine.noting && view.can.sendBack) {""", """    if (mine.noting && view.can.approve) {"""),
 ],
 "B10d_title_but_not_disabled": [
   (W + "review.js", """Object.assign(again, { disabled: true, title: store.NOBODY_ASSIGNED });""", """Object.assign(again, { title: store.NOBODY_ASSIGNED });"""),
 ],
 "B10e_banner_reads_assignee_of_the_version": [
   (W + "review.js", """${view.can.sendBack ? "Send it back again (your note is in the box), or approve it.\"""", """${view.agent ? "Send it back again (your note is in the box), or approve it.\""""),
 ],
}
