W = "concierge/ui/workspace/web/"
M = {
 "C1_let_go_one_draw_late": [
   (W + "review.js", """    if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { if (mine.pick === mine.held) mine.pick = ""; mine.held = ""; }
    const view = reading.of(taskId, mine.pick);""",
    """    const view = reading.of(taskId, mine.pick);
    if (mine.held && (mine.pick !== mine.held || !store.runOf(taskId))) { if (mine.pick === mine.held) mine.pick = ""; mine.held = ""; }"""),
 ],
 "C2_deleted_card_keeps_the_done_glyph": [
   (W + "ops.js", """    if (last(view).gone) return { key: "stopped", words: "Result deleted" };""", """    if (last(view).gone) return { key: "done", words: "Result deleted" };"""),
 ],
 "C3_intro_skips_only_incomplete_runs": [
   (W + "starter.js", """run: (result && store.runsOf(task.id).find((one) => one.id === result.run)) || (result ? null : last), result };""",
    """run: store.runsOf(task.id).find((one) => one.state !== "incomplete") || null, result };"""),
 ],
}
