"use strict";

// The introduction: one card, three short steps, each a real task for one starter agent.
// It draws only what is so. What a step shows (ready, working, asking, done, failed) is
// read from the task and its run, which move on what the engine says; the card itself
// starts nothing but the task the user pressed Run on, and a web search still waits for
// its yes. It can be left at any step, and comes back only when asked for in Settings.
window.noir = window.noir || {};
window.noir.guide = (() => {
  const store = window.noir.store;
  const starter = window.noir.starter;
  const { el, button, icon, avatar, resourceIcon, toast } = window.noir.kit;
  const app = () => window.noir.app;

  const say = (result) => { if (result && !result.ok && result.why) toast(result.why); };

  function dots(intro) {
    // Where the user is: a step run through, a step skipped, the one they are on, those to come.
    return el("div", "guide-dots", ...starter.ORDER.map((key, at) => {
      const mark = intro.done.includes(key) ? "done" : intro.skipped.includes(key) ? "skipped" : at === intro.step ? "now" : "";
      const node = el("span", `guide-dot ${mark}`);
      node.title = `${starter.STEPS[key].title}${mark === "done" ? ": done" : mark === "skipped" ? ": skipped" : ""}`;
      return node;
    }));
  }

  function material(key, at) {
    // What goes with the task, and whose it is: sample content says that it is a sample.
    const files = at.task ? store.attached(at.task.id) : [];
    return files.map((file) => {
      if (file.kind === "note") return el("div", "sample", el("span", "tag", file.sample ? "Sample text" : file.name), el("p", "", file.where));
      const words = file.shipped ? "Two made-up studies that come with Noir. Nothing in them is real." : store.placeOf(file);
      return el("div", "sample row-like", resourceIcon(file.kind), el("b", "", file.name), file.sample ? el("span", "tag", "Sample") : null, el("span", "sample-where", words));
    });
  }

  function happening(at) {
    // What the task is doing or did, in the engine's own words.
    if (at.state === "running") {
      return [window.noir.blocks.trail(at.run, "short"), at.run.text ? el("div", "draft", at.run.text) : null];
    }
    if (at.state === "asking") {
      const ask = at.run.approval;
      return [el("div", "approval", el("b", "", ask.text), el("p", "", ask.detail),
        el("div", "row-actions", button("btn small", ask.no, () => store.answerRun(at.run.id, false)), button("btn small primary", ask.yes, () => store.answerRun(at.run.id, true))))];
    }
    if (at.state === "done") {
      const from = (at.result && at.result.sources) || [];
      const how = at.run && at.run.seconds ? `${at.agent.name} did this in ${at.run.seconds} s${at.run.way === "web" ? "" : ", on this computer"}.` : "";
      return [
        at.result ? el("div", "draft", window.noir.reading.lead(at.result.text)) : null,
        ...from.slice(0, 4).map((source) => el("div", "source", el("b", "", source.quote || source.path), source.quote ? el("span", "", `  ${source.path}`) : null)),
        // Sending back needs somebody to write it again: with nobody assigned the card does not offer it.
        el("p", "part-quiet", `${how} ${at.task.status !== "review" ? "You approved it." : store.assignee(at.task.id) ? "It is waiting for your review: open it to approve it or send it back."
          : "It is waiting for your review. Nobody is assigned to it now, so it can be approved but not sent back."}`.trim()),
      ];
    }
    if (at.state === "failed") return [el("p", "part-quiet bad", (at.run && at.run.error) || "It didn't finish.")];
    if (at.state === "incomplete") return [el("p", "part-quiet", (at.run && at.run.why) || "It ran out of room before it was done."), at.can.ok ? null : el("p", "part-quiet", at.can.why)];
    if (at.state === "gone") return [el("p", "part-quiet", at.why)];
    return at.can.ok ? [] : [el("p", "part-quiet", at.can.why)];
  }

  function actions(key, at, last) {
    const onward = last ? "Finish" : `Next: ${starter.STEPS[starter.ORDER[starter.ORDER.indexOf(key) + 1]].title}`;
    const skip = button("btn", last ? "Skip this step and finish" : "Skip this step", () => starter.skip());
    if (at.state === "running") return [button("btn", "Stop", () => store.stopRun(at.run.id))];
    if (at.state === "asking") return [];
    // Its result is the version it waits on or the one approved. With that one deleted there is no review of it to
    // open: a version left over (an earlier one, or one that ran out of room) is not what this step shows.
    if (at.state === "done") return [button("btn primary", onward, () => starter.next()), at.result ? button("btn", "Open the review", () => app().review(at.task.id)) : null];
    if (at.state === "gone") return [button("btn primary", "Put it back", () => starter.restore(key)), skip];
    const own = at.task && store.attached(at.task.id).some((file) => file.kind === "folder" && !file.shipped);
    const run = button("btn primary", [icon("play", 14), at.state === "failed" || at.state === "incomplete" ? "Try again" : own ? "Run this task" : starter.STEPS[key].run], async () => say(await starter.run(key)), at.can.ok ? "" : at.can.why);
    run.disabled = !at.can.ok;
    // What an answer that ran out of room wrote is kept, and read on the review page; it is never approved.
    if (at.state === "incomplete") return [run, at.result ? button("btn", "Read what it wrote", () => app().review(at.task.id, at.result.id)) : null, skip];
    // Its own folder in place of the samples: only where there is a folder to choose, inside the app.
    const folder = key === "analyst" && store.inApp() ? button("btn", own ? "Choose another folder…" : "Choose my own folder…", () => starter.useFolder(key)) : null;
    return [run, folder, skip];
  }

  function stepCard(intro, key) {
    const at = starter.status(key);
    const words = starter.STEPS[key];
    const template = starter.TEMPLATES[key];
    const last = starter.ORDER.indexOf(key) === starter.ORDER.length - 1;
    const fresh = intro.step === 0 && at.state === "ready";  // nothing has happened yet: say hello
    const face = at.agent ? avatar(at.agent, "lg") : el("span", "avatar lg guide-none", icon("agents", 28));
    const leave = button("btn-link", "Skip the introduction", () => { starter.skipAll(); toast("Skipped. You can see the introduction again from Settings."); });
    return el("section", "guide",
      el("div", "guide-head", el("span", "eyebrow", `Getting started · ${intro.step + 1} of ${starter.ORDER.length}`), dots(intro), el("span", "spring"), leave),
      fresh ? el("div", "guide-welcome", el("b", "", starter.WELCOME[0]), el("p", "", starter.WELCOME[1]), el("p", "", starter.WELCOME[2])) : null,
      el("div", "guide-main", face,
        el("div", "guide-words",
          el("div", "guide-title", el("h2", "", words.title), el("span", "tag", template.category)),
          el("p", "guide-about", words.about),
          el("div", "guide-task", el("span", "eyebrow", at.state === "done" ? "Its first task, done" : "Its first task"),
            el("div", "guide-task-title", at.task ? at.task.title : starter.FIRST[key].task), ...material(key, at), ...happening(at)),
          el("div", "guide-actions", ...actions(key, at, last)))));
  }

  function closing(intro) {
    const where = starter.home();
    const ran = intro.done.length;
    return el("section", "guide",
      el("div", "guide-head", el("span", "eyebrow", "Getting started"), dots(intro), el("span", "spring")),
      el("div", "guide-welcome", el("b", "", starter.CLOSING),
        el("p", "", `${ran === starter.ORDER.length ? "You have met all three agents." : ran ? `You ran ${ran} of the three first tasks; the others are still there to try.` : "The three first tasks are still there to try whenever you like."} Give an agent a task of your own with New, or make an agent of your own.`)),
      el("div", "guide-actions",
        where ? button("btn primary", `Open ${where.name}`, () => { starter.close(); app().go(`space/${where.id}`); }) : null,
        button("btn", "Close", () => starter.close())));
  }

  function offer() {
    // For a workspace from before there were starters: nothing is added to it unasked.
    if (store.starter() || store.intro() || store.prefs().starters === "no" || !starter.missing().length) return null;
    return el("div", "banner", el("span", "", "New: three starter agents, a Writer, a Research Analyst and a Web Scout, with a short introduction. Nothing you have is changed."),
      el("div", "banner-actions", button("btn small", "Not now", () => store.setPref("starters", "no")),
        button("btn small primary", "Add them", () => { starter.addMissing(); starter.restart(); })));
  }

  function card() {
    const intro = store.intro();
    if (!intro) return offer();
    const key = starter.step();
    if (key) return stepCard(intro, key);
    return intro.finished && !intro.left && !intro.closed ? closing(intro) : null;
  }

  return { card };
})();
