W = "concierge/ui/workspace/web/"
LET = """    if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { if (mine.pick === mine.held) mine.pick = ""; mine.held = ""; }"""
M = {
 "D1_lets_go_of_a_version_the_user_picked": [(W + "review.js", LET, """    if (mine.held && !store.runOf(taskId)) { mine.pick = ""; mine.held = ""; }""")],
 "D2_clears_the_users_pick_at_once": [(W + "review.js", LET, """    if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { mine.pick = ""; mine.held = ""; }""")],
 "D3_held_without_the_pick": [(W + "review.js", """Object.assign(mine, { pick: was, held: was });""", """Object.assign(mine, { held: was });""")],
 "D4_deleted_whatever_the_run_state": [(W + "reading.js", """    else if (!result && run.state !== "done") Object.assign(review, { status: "skipped", line: "Result deleted", gone: true });""", """    else if (!result) Object.assign(review, { status: "skipped", line: "Result deleted", gone: true });""")],
 "D5_late_reason_for_any_end": [(W + "store.js", """      if (!run.error && ENDED_AFTER_CANCEL[how]) run.error = ENDED_AFTER_CANCEL[how];""", """      if (!run.error) run.error = ENDED_AFTER_CANCEL[how] || ENDED_AFTER_CANCEL.finished;""")],
 "D6_ops_late_also_for_a_refusal": [(W + "ops.js", """const words = cut ? "Incomplete: ran out of room" : late ? "Cancelled" :""", """const words = cut ? "Incomplete: ran out of room" : (late || refused) ? "Cancelled" :""")],
}
