# Group A: each fix taken out.
W = "concierge/ui/workspace/web/"
M = {
 "A1_review_hold_out": [
   (W + "review.js", """      Object.assign(mine, { pick: was, held: was });
      const answer = await store.sendBack(view.task.id, mine.note);
      if (answer.ok) Object.assign(mine, { noting: false, note: "", tab: "result" });""",
    """      const answer = await store.sendBack(view.task.id, mine.note);
      if (answer.ok) Object.assign(mine, { noting: false, note: "", pick: was, tab: "result" });"""),
   (W + "review.js", """    if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { if (mine.pick === mine.held) mine.pick = ""; mine.held = ""; }\n""", ""),
 ],
 "A2_try_again_out": [
   (W + "review.js", """    const retry = async (note = "") => {
      const answer""", """    const retry = async (note = "") => {
      if (mine.retrying && !note.trim()) return toast("Say what should be different.");
      const answer"""),
   (W + "review.js", """[mine.retrying ? null : button("btn", [icon("play", 14), "Try again"], () => retry()),""", """[button("btn", [icon("play", 14), "Try again"], () => retry()),"""),
   (W + "review.js", """box(noted), button("btn", "Cancel", () => { mine.retrying = false; app().render(); }), button("btn primary", "Try again", noted),""",
    """box(() => retry(mine.note)), button("btn", "Cancel", () => { mine.retrying = false; app().render(); }), button("btn primary", "Try again", () => retry(mine.note)),"""),
 ],
 "A3s_store_late_reason_out": [
   (W + "store.js", """      if (!run.error && ENDED_AFTER_CANCEL[how]) run.error = ENDED_AFTER_CANCEL[how];\n""", ""),
 ],
 "A3o_ops_late_out": [
   (W + "ops.js", """cut ? "Incomplete: ran out of room" : late ? "Cancelled" : refused""", """cut ? "Incomplete: ran out of room" : refused"""),
 ],
 "A4_starter_out": [
   (W + "starter.js", """run: (result && store.runsOf(task.id).find((one) => one.id === result.run)) || (result ? null : last), result };""", """run: last, result };"""),
 ],
 "A5_ops_span": [
   (W + "ops.js", """el("div", "row-actions", button("btn small", "Open", () => app().review(what.id, cut ? result.id : "")), cut ? retry : null)""",
    """el("span", "row-actions", button("btn small", "Open", () => app().review(what.id, cut ? result.id : "")), cut ? retry : null)"""),
 ],
 "A6r_reading_deleted_out": [
   (W + "reading.js", """    else if (!result && run.state !== "done") Object.assign(review, { status: "skipped", line: "Result deleted", gone: true });\n""", ""),
 ],
 "A6o_ops_standing_deleted_out": [
   (W + "ops.js", """    if (last(view).gone) return { key: "stopped", words: "Result deleted" };\n""", ""),
 ],
 "A7a_putright_review_with_nothing_out": [
   (W + "store.js", """      else if (!waiting.length && (adrift || one.status === "review")) one.status""", """      else if (!waiting.length && adrift) one.status"""),
 ],
 "A7b_putright_adrift_out": [
   (W + "store.js", """      const adrift = one.status === "running" && !runOf(one.id);""", """      const adrift = false;"""),
 ],
 "A7c_putright_nobodys_out": [
   (W + "store.js", """      if (letGo(one) && !assignee(one.id)) one.status = "created";
    }
  }""", """    }
  }"""),
 ],
 "A8_clearsample_out": [
   (W + "store.js", """    for (const item of state.tasks) if (item.status === "review" && !inReview(item.id)) item.status = assignee(item.id) ? "assigned" : "created";\n""", ""),
 ],
 "A9_bynumber_out": [
   (W + "reading.js", """next && typeof next.answer !== "string" && !("from" in next)""", """next && !("from" in next)"""),
 ],
 "A10s_store_nobody_out": [
   (W + "store.js", """    if (!assignee(taskId)) return Promise.resolve({ ok: false, why: NOBODY_ASSIGNED });\n""", ""),
 ],
 "A10r_reading_can_out": [
   (W + "reading.js", """sendBack: decide && Boolean(store.assignee(taskId)) },""", """sendBack: decide },"""),
 ],
 "A10b_review_disabled_out": [
   (W + "review.js", """    if (!view.can.sendBack) Object.assign(again, { disabled: true, title: store.NOBODY_ASSIGNED });\n""", ""),
 ],
 "A10w_review_banner_out": [
   (W + "review.js", """${view.can.sendBack ? "Send it back again (your note is in the box), or approve it."
        : "Nobody is assigned to this task now, so it can be approved but not sent back."}""", """Send it back again (your note is in the box), or approve it."""),
 ],
}
