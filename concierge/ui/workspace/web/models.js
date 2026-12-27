"use strict";

// What an agent can run on besides this computer: the plans the user already pays for, each
// through its company's own app (concierge/plans.py). Which plans there are, whether their
// app is installed and signed in, and what each offers is the app's side's to say: this
// script knows no plan by name. Noir never sees a sign-in. "Sign in" opens the company's own
// app, and this page is only ever told whether it is signed in. A plan is off until it is
// switched on here, and an agent runs on one only when its own form says so.
window.noir = window.noir || {};
window.noir.models = (() => {
  const store = window.noir.store;
  const { el, button, icon, toast, confirm } = window.noir.kit;
  const app = () => window.noir.app;
  const api = () => store.api();

  let told = null;      // what the app's side last said of the plans
  let asked = false;    // asked once, when something first needs it
  let looking = false;  // the apps are being asked again
  let opened = false;   // a sign-in or an installer was opened from here: looked at again when the window is come back to
  const waiting = [];   // what to do once the plans are known (a form that was opened before they were)

  let counted = 0;      // how many runs a plan wrote had ended when the plans were last asked about
  const draw = () => { if (app()) app().render(); };
  // What a plan used today is the app's side's count, so it is asked for again once a run a plan wrote has ended.
  const ended = () => store.all("executions").filter((run) => run.plan && run.ended).length;

  function take(listing) {
    if (!listing || !Array.isArray(listing.plans)) return;
    told = listing;
    counted = ended();
    for (const then of waiting.splice(0)) then();
    draw();
  }

  async function ensure() {
    if (asked || !api() || !api().models) return;
    asked = true;
    take(await api().models(false));
  }

  async function look() {
    // Ask the apps again, now: after a sign-in, an install, or because the user asked.
    if (looking || !api() || !api().models) return;
    looking = true;
    draw();
    try { take(await api().models(true)); } finally { looking = false; draw(); }
  }

  function ready(then) {
    if (told) return then();
    waiting.push(then);
    ensure();
  }

  // The sign-in and the installer are windows of their own. Coming back to this one is the sign that they may be done.
  if (window.addEventListener) window.addEventListener("focus", () => { if (opened) { opened = false; look(); } });

  const plans = () => (told ? told.plans : []);
  const planOf = (key) => plans().find((plan) => String(key).startsWith(`${plan.id}:`)) || null;
  const usable = (plan) => Boolean(plan && plan.installed && plan.signed_in && plan.used);
  const tokens = (n) => Number(n || 0).toLocaleString("en-US");
  const fact = (label, value) => el("div", "fact", el("span", "fact-label", label), el("span", "fact-value", value));

  // ------------------------------------------------------------ for an agent's form

  function whyNot(key) {
    // Why an agent set to this can't run on it now, in a sentence; nothing when it can.
    const plan = planOf(key);
    if (!told) return "";
    if (!plan) return "Noir doesn't know this plan any more.";
    if (!plan.installed) return `${plan.app} isn't installed on this computer.`;
    if (!plan.signed_in) return `${plan.app} isn't signed in.`;
    if (!plan.used) return `${plan.name} is switched off under Connections.`;
    if (!plan.models.some((model) => model.key === key)) return `${plan.name} doesn't offer this model any more.`;
    return "";
  }

  function options(existing) {
    // This computer, and each model of a plan that is signed in and switched on. What the agent was set to
    // earlier stays offered when it can't be used now, and says why: saving the form changes nothing unasked.
    const out = [["local", "This computer", store.MODELS.local.about]];
    for (const plan of plans().filter(usable)) for (const model of plan.models) out.push([model.key, model.name, `${plan.name}. Its answers are written at ${plan.company}.`]);
    const now = existing ? store.runsOn(existing) : null;
    if (now && now.plan && !out.some(([key]) => key === now.key)) out.push([now.key, now.name, `Can't be used now. ${whyNot(now.key)}`.trim()]);
    return out;
  }

  function on(key, existing) {
    // Who a plan's model is, in words, to keep with the agent that runs on it.
    if (!store.isPlan(key)) return null;
    const plan = planOf(key);
    const model = plan && plan.models.find((one) => one.key === key);
    if (model) return { name: model.name, plan: plan.plan, company: plan.company };
    return existing && existing.model === key ? existing.on || null : null;
  }

  function says(key, existing) {
    // Under the choice: what it means for what leaves this computer.
    if (!store.isPlan(key)) {
      const some = plans().some(usable);
      const stays = existing && !existing.capabilities.includes("web") ? "Nothing leaves this computer." : "Nothing leaves this computer but the words of a web search, where it makes one.";
      return some || !told || told.practice ? stays : `${stays} To run an agent on a plan you already pay for, switch the plan on under Connections.`;
    }
    const why = whyNot(key);
    if (why) return `${why} Its tasks won't start until that is put right, or until it is set to this computer. Nothing is run on another model instead.`;
    const who = on(key, existing) || {};
    return `Choosing this is your yes for every task of this agent: the task and what goes with it are sent to ${who.company} through ${who.plan}, with no question each time. Searching and reading pages are done on this computer; for a web search, the notes made of those pages go with the task.`;
  }

  function leaves(agent) {
    const now = store.runsOn(agent);
    return now.plan ? `The task and what goes with it${now.company ? `, to ${now.company}` : ""}${now.through ? ` through ${now.through}` : ""}` : agent.capabilities.includes("web") ? "The words of a web search" : "Nothing";
  }

  // ------------------------------------------------------------ on the Connections page

  const names = (test) => store.all("agents").filter(test).map((one) => one.name);

  function here() {
    const runtime = store.runtime();
    const users = names((one) => !store.runsOn(one).plan);
    return el("div", "panel settings conn", el("div", "panel-head", el("h2", "", "This computer"), el("span", `status ${runtime.connected ? "go" : "wait"}`, runtime.connected ? "Ready" : "Not ready")),
      el("p", "part-quiet", "The built-in model. It also makes every search, reads every page and checks every task, whatever an agent runs on."),
      fact("Leaves this computer", "Nothing but the words of a web search"), fact("Used by", users.length ? users.join(", ") : "No agent"),
      runtime.connected ? null : el("p", "part-quiet bad", runtime.why));
  }

  async function act(call, plan, done) {
    const answer = await call;
    if (answer && answer.ok === false) return toast(answer.why || "That didn't work.");
    if (answer && Array.isArray(answer.plans)) take(answer);
    if (done) done();
  }

  function card(plan) {
    const users = names((one) => store.runsOn(one).key.startsWith(`${plan.id}:`));
    const again = button("btn", looking ? "Looking…" : "Look again", look, `Ask ${plan.app} again whether it is signed in`);
    again.disabled = looking;
    const state = !plan.installed ? ["off", `${plan.app} isn't installed`] : !plan.signed_in ? ["off", "Not signed in"] : !plan.used ? ["off", "Signed in · off"] : ["go", "On"];
    const head = el("div", "panel-head", el("h2", "", plan.name), el("span", `status ${state[0]}`, state[1]));
    const basics = [fact("Through", `${plan.app}, ${plan.company}'s own app`), fact("Leaves this computer", plan.leaves)];
    const practice = Boolean(told && told.practice);
    if (!plan.installed) {
      return el("div", "panel settings conn", head, ...basics,
        el("div", "settings-actions", button("btn primary", `Get ${plan.app}`, () => act(api().get_plan(plan.id), plan, () => {
          opened = true;
          toast(`The way to install ${plan.app} has opened. Come back here when it is installed.`);
        })), again));
    }
    if (!plan.signed_in) {
      const signIn = button("btn primary", "Sign in", () => act(api().sign_in_plan(plan.id), plan, () => {
        opened = true;
        toast(`${plan.app}'s own sign-in has opened in a window of its own. Noir sees none of it.`);
      }), `Opens ${plan.app}'s own sign-in. Noir never sees it.`);
      signIn.disabled = practice;
      return el("div", "panel settings conn", head, ...basics,
        el("p", "part-quiet", `Signing in is done in ${plan.app} itself, at ${plan.company}'s own page. Noir never sees your sign-in and keeps none.`),
        el("div", "settings-actions", signIn, again));
    }
    if (!plan.used) {
      return el("div", "panel settings conn", head, ...basics, fact("Offers", plan.models.map((model) => model.name).join(", ") || "No model"),
        el("div", "settings-actions", button("btn primary", "Use it for agents", async () => {
          if (await confirm({ title: `Use ${plan.name} for agents?`, text: `Nothing changes for any agent yet. An agent runs on it only once you choose it under Runs on, on that agent's form. From then on, ${plan.leaves.charAt(0).toLowerCase()}${plan.leaves.slice(1)}`, yes: "Use it" })) act(api().use_plan(plan.id, true), plan);
        }), again));
    }
    const limits = (plan.limits || []).map((one) => `${one.name} ${Math.round(one.used * 100)}% used`).join(" · ");
    return el("div", "panel settings conn", head, ...basics, fact("Offers", plan.models.map((model) => model.name).join(", ") || "No model"),
      fact("Used by", users.length ? users.join(", ") : "No agent yet. Choose it under Runs on, on an agent's form."),
      fact("Used today", plan.today ? `${tokens(plan.today)} tokens, by ${plan.app}'s own count` : "Nothing yet"), limits ? fact("Its limits", limits) : null,
      el("div", "settings-actions", again, button("btn danger-quiet", "Stop using it", async () => {
        const text = users.length === 1 ? `${users[0]} is set to run on it. Its tasks won't start until you set it to something else: nothing is run on another model instead. Nobody is signed out of ${plan.app}.`
          : users.length ? `${users.join(", ")} are set to run on it. Their tasks won't start until you set them to something else: nothing is run on another model instead. Nobody is signed out of ${plan.app}.`
          : `No agent runs on it. Nobody is signed out of ${plan.app}.`;
        if (await confirm({ title: `Stop using ${plan.name}?`, text, yes: "Stop using it", danger: true })) act(api().use_plan(plan.id, false), plan);
      })));
  }

  function cards() {
    // Under Connections: this computer, then each plan as it stands.
    ensure();
    if (!store.inApp()) return [];
    if (told && !looking && ended() !== counted) { counted = ended(); api().models(false).then(take); }
    return [el("div", "conn-group", el("h2", "", "What your agents run on"),
        el("p", "", "Every agent runs on this computer unless its own form says otherwise. A plan you already pay for can write an agent's answers instead: it reads far more at once, and what the agent is given then leaves this computer.")),
      here(), ...(told ? [told.note ? el("p", "notice", icon("warn", 14), told.note) : null, ...told.plans.map(card)] : [el("p", "notice", "Looking for your plans…")])];
  }

  return { cards, options, on, says, leaves, whyNot, ready, ensure, look, heard: take, told: () => told };
})();
