"""Faults planted one at a time in step 2's code, each of which the tests must catch (19 December 2026).

Each fault is put into the file, the tests of step 2 are run (the plan's side, a run on a plan, the
page, and the prompt pins), and the file is put back as it was. A fault no test fails on is a gap.
The first play caught 42 of 44: the built-in model loaded for an answer a plan writes (the stand-in
model could not say whether it was in memory), and "Stop using it" taken with no yes (only the yes
was played). Each was given a test, and all 44 are caught since.
Run from the repository's root:

    python evals/school/step-2/planted_faults.py
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
P, E, B, W = "concierge/plans.py", "concierge/execution.py", "concierge/ui/workspace/__init__.py", "concierge/ui/workspace/web/"
TESTS = ["tests/test_plans.py", "tests/test_plan_runs.py", "tests/test_workspace_models.py", "tests/test_task_prompts.py", "tests/test_workspace.py"]
FAULTS = [
    # the plan's side
    ("the app is started with this session's own environment", P, "if name in INHERITED or not name.startswith(NOT_INHERITED)}", "}"),
    ("a form's schema is sent as it is, not strict", P, '        made["additionalProperties"] = False\n', ""),
    ("Codex may write in its folder", P, '"-s", "read-only", ', ""),
    ("a refused form is not asked again in words", P, "            if not error.refused:", "            if True:"),
    ("a plan's answer is never said to be cut off", P, 'self.last_reason = "length" if delta["stop_reason"] == "max_tokens" else "stop"', 'self.last_reason = "stop"'),
    ("an answer may take for ever", P, "                if self._clock() - began > ANSWER_SECONDS:", "                if False:"),
    ("a plan is on without being switched on", P, "        if app not in self._used():\n            return {\"ok\": False, \"why\": NOT_IN_USE.format(**about)}\n", ""),
    ("a plan that is signed out is said to be usable", P, '        if not status["signed_in"]:\n            return {"ok": False, "why": NOT_SIGNED_IN.format(**about)}\n', ""),
    ("a model the plan no longer offers is run", P, "        if not found:\n            return {\"ok\": False, \"why\": NO_SUCH_MODEL.format(model=model, **about)}\n", "        found = found or {\"name\": model}\n"),
    ("a practice run starts the company's app at sign-in", P, "        if self.practice:\n            return {\"ok\": False, \"why\": PRACTICE}\n        if app not in APPS:\n            return {\"ok\": False, \"why\": NOT_KNOWN.format(key=app)}\n        try:\n            self.accounts.sign_in(app)",
     "        if app not in APPS:\n            return {\"ok\": False, \"why\": NOT_KNOWN.format(key=app)}\n        try:\n            self.accounts.sign_in(app)"),
    ("local reads as a plan", P, 'return isinstance(key, str) and ":" in key', "return isinstance(key, str)"),
    # a run on a plan
    ("a plan's model is given the built-in model's room", E, "    if writer is None:\n        return _Room(MAX_CHARS", "    if True:\n        return _Room(MAX_CHARS"),
    ("the built-in model is given a plan's room", E, "    if writer is None:\n        return _Room(MAX_CHARS", "    if False:\n        return _Room(MAX_CHARS"),
    ("a plan run's sentences name the built-in model", E, 'return text if writer is None else text.replace("The built-in model", writer.name).replace("the built-in model", writer.name)', "return text"),
    ("a plan that can't be used is not asked about at the start", E, '        return {"plan": True, **self.plans.state(key)}', '        return {"plan": True, "ok": True, "why": ""}'),
    ("an agent set to a plan runs on the built-in model", E, '            if self.plans is not None and Plans.is_plan(agent.get("model")):', "            if False:"),
    ("the helper forms go to the plan too", E, "        writer = run.writer if answering else None", "        writer = run.writer"),
    ("the built-in model is loaded for a plan's answer", E, "        loading = self._wake(run) if writer is None else False", "        loading = self._wake(run)"),
    ("what was sent is not written down", E, "        run.sent_what += [SENT_TASK, *what, *given, *([SENT_EARLIER] if self._earlier(run) else []), *([SENT_WANTED] if self._wanted(run) else [])]", "        pass"),
    ("the approval says the answer is written on this computer", E, "                if about:  # said as it is: the answer is written at a company, and what goes there\n", "                if False:\n"),
    ("a plan's trouble is told as something else", E, 'return self._fail(run, str(error), PLAN, **({"said": error.said} if error.said else {}))', 'return self._fail(run, str(error), OTHER, **({"said": error.said} if error.said else {}))'),
    ("the step does not say where the answer is written", E, 'return AT_COMPANY.format(text=text, company=about["company"], name=about["model"], plan=about["plan"]) if about else text', "return text"),
    # the app's side of the window
    ("a window given no plans uses the real ones", B, "            self._plans = Plans(practice=True)", "            self._plans = Plans()"),
    ("the Brief is not told who would write", B, 'verdict = {**verdict, "writes": {"name": state["name"], "plan": state["plan"], "company": state["company"]}}', "pass"),
    ("the Brief offers an agent whose plan can't be used", B, 'verdict = {**verdict, "fit": NO, "why": state["why"], "line": state["why"], "needs": ""}', "pass"),
    # the page
    ("a plan that is off is offered on the form", W + "models.js", "const usable = (plan) => Boolean(plan && plan.installed && plan.signed_in && plan.used);", "const usable = (plan) => Boolean(plan && plan.installed && plan.signed_in);"),
    ("the plan is switched on with no yes", W + "models.js", 'yes: "Use it" })) act(api().use_plan(plan.id, true), plan);', 'yes: "Use it" }) || true) act(api().use_plan(plan.id, true), plan);'),
    ("the plan is stopped with no yes", W + "models.js", 'yes: "Stop using it", danger: true })) act(api().use_plan(plan.id, false), plan);', 'yes: "Stop using it", danger: true }) || true) act(api().use_plan(plan.id, false), plan);'),
    ("coming back to the window asks the apps again every time", W + "models.js", "if (opened) { opened = false; look(); }", "if (opened) { look(); }"),
    ("a practice run offers Sign in", W + "models.js", "      signIn.disabled = practice;\n", ""),
    ("an agent's stale setting is dropped from the form", W + "models.js", "if (now && now.plan && !out.some(([key]) => key === now.key)) out.push(", "if (false) out.push("),
    ("the form does not say a plan is the yes for every task", W + "models.js", "return `Choosing this is your yes for every task of this agent: ", "return `"),
    ("today's use is never asked for again", W + "models.js", "if (told && !looking && ended() !== counted) { counted = ended(); api().models(false).then(take); }", ""),
    ("today's use is asked for at every draw", W + "models.js", "if (told && !looking && ended() !== counted) { counted = ended(); api().models(false).then(take); }", "if (told && !looking) { api().models(false).then(take); }"),
    ("the form keeps what was picked only until the plans arrive", W + "forms.js", "models.ready(() => drawRuns(model.value));", 'models.ready(() => drawRuns("local"));'),
    ("who a plan's model is, is not kept with the agent", W + "forms.js", "on: models.on(model.value, existing), ", ""),
    ("an agent set back to this computer keeps the plan's name", W + "store.js", "    if (!isPlan(one.model)) delete one.on;", ""),
    ("auto reads as a plan", W + "store.js", 'const isPlan = (key) => typeof key === "string" && key.includes(":");', 'const isPlan = (key) => typeof key === "string" && key !== "local";'),
    ("Start says nothing of where the answer is written", W + "blocks.js", ": on.plan ? `Its answer is written at ${on.company || \"a company\"}, through ${on.through || \"a plan\"}` : \"\";", ': "";'),
    ("Start can be pressed when the plan is off", W + "blocks.js", "start.disabled = !verdict.ok || Boolean(cant);", "start.disabled = !verdict.ok;"),
    ("this computer is offered after any failure", W + "blocks.js", '|| one.status !== "failed" || !last || last.cause !== "plan") return null;', '|| one.status !== "failed" || !last) return null;'),
    ("this computer is taken with no yes", W + "blocks.js", "      if (!yes) return;\n      store.updateAgent(who.id, { model: \"local\" });", "      store.updateAgent(who.id, { model: \"local\" });"),
    ("the review does not say what was sent", W + "review.js", "      sent, part(\"How it went\", ...how));", "      part(\"How it went\", ...how));"),
    ("a plan's result is said to be written on this computer", W + "review.js", "${run.plan ? `${view.way === \"web\" ? \" · searched the web on this computer\" : \"\"} · wrote through ${run.plan.plan}`\n        : view.way",
     "${false ? `${view.way === \"web\" ? \" · searched the web on this computer\" : \"\"} · wrote through ${run.plan.plan}`\n        : view.way"),
]

env = dict(os.environ, LOCALAPPDATA=tempfile.mkdtemp(prefix="noir-planted-"), PYTHONIOENCODING="utf-8")
missed, caught, absent = [], 0, []
for what, name, old, new in FAULTS:
    path = ROOT / name
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    ending = "\r\n" if "\r\n" in text else "\n"
    old, new = old.replace("\n", ending), new.replace("\n", ending)
    if text.count(old) != 1:
        absent.append(f"{what} ({text.count(old)} places)")
        continue
    try:
        path.write_bytes(text.replace(old, new).encode("utf-8"))
        done = subprocess.run([sys.executable, "-m", "pytest", *TESTS, "-q", "-x", "-p", "no:cacheprovider"], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=600)
    finally:
        path.write_bytes(raw)
    if done.returncode == 0:
        missed.append(what)
    else:
        caught += 1
    print(("caught  " if done.returncode else "MISSED  ") + what, flush=True)
print(f"\n{caught} of {len(FAULTS)} caught; missed: {missed or 'none'}; not planted: {absent or 'none'}")
