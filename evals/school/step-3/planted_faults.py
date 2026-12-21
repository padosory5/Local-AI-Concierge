"""Faults planted one at a time in step 3's code, each of which the tests must catch (20 December 2026).

Each fault is put into the file, the tests of step 3 are run (a long text read whole, captions,
skills, keeping a result as a file, the Brief and the review page, and the prompt pins), and the
file is put back as it was. A fault no test fails on is a gap. What the first play found is in
CLAUDE.md, with the count.
Run from the repository's root:

    python evals/school/step-3/planted_faults.py
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
E, F, K, G, B, W = "concierge/execution.py", "concierge/agents/files.py", "concierge/skills/__init__.py", "concierge/keeping.py", "concierge/ui/workspace/__init__.py", "concierge/ui/workspace/web/"
TESTS = ["tests/test_read_whole.py", "tests/test_skills.py", "tests/test_keeping.py", "tests/test_workspace_keep.py", "tests/test_task_prompts.py", "tests/test_task_layouts.py", "tests/test_workspace.py"]
FAULTS = [
    # the engine: a long text read whole
    ("a long text is noted in parts without being asked", E, 'if way != TEXT or run.handed or run.brief.get("reads") != READS_ALL:', "if way != TEXT or run.handed:"),
    ("a step of a collaboration is noted in parts", E, 'if way != TEXT or run.handed or run.brief.get("reads")', 'if way != TEXT or run.brief.get("reads")'),
    ("a text that fits is noted in parts", E, "        return None if fits else wholes", "        return wholes"),
    ("a file too big to read whole is read whole", E, "                        return None  # too big to read whole: its beginning is read, and the result says so\n", "                        pass\n"),
    ("a part is bigger than the model reads", E, "_parts_of(whole, has.given_tokens * PART_SHARE, max(LEAST_READ, has.given_chars - PART_EDGE))", "_parts_of(whole, has.given_tokens * PART_SHARE * 1.5, has.given_chars * 1.5)"),
    ("the end of the text is in no part", E, '    return [part.strip("\\n") for part in [*parts, now] if part.strip()]', '    return [part.strip("\\n") for part in parts if part.strip()]'),
    ("a part begins again where the one before ended", E, "        if now and not fits(now + line):\n            parts.append(now)\n            now = \"\"", "        if now and not fits(now + line):\n            parts.append(now)\n            now = now.splitlines(keepends=True)[-1]"),
    ("the record says the text was read in part", E, "run.ledger.add(name, kind, coverage.WHOLE, shown=whole", "run.ledger.add(name, kind, coverage.PART, shown=whole"),
    ("the result does not say it was read whole, in parts", E, "            run.whole.append(READ_IN_PARTS.format(name=name, parts=in_parts))\n", ""),
    ("the stages told are an ordinary text's", E, "        if run.long:\n            return [{\"key\": key, \"label\": STAGES[key]} for key in (GIVEN, PARTS, ORDER)]\n", ""),
    ("what is gathered is asked for after the points", E, '"properties": {**{field: lists for field, _, _ in gathers}, "heading": {"type": "string"}, "points": lists}', '"properties": {"heading": {"type": "string"}, "points": lists, **{field: lists for field, _, _ in gathers}}'),
    ("more lists are gathered than the engine takes", E, "        if heading and what and field not in taken and len(asked) < MAX_GATHERS:", "        if heading and what and field not in taken:"),
    ("a send-back's note goes with no part", E, '{part}" + self._wanted(run)', '{part}"'),
    ("the earlier version is sent with every part", E, '            ask = f"TASK: {words}\\n\\nPART', '            ask = self._earlier(run) + f"TASK: {words}\\n\\nPART'),
    ("a send-back does not say the parts are read again", E, "                self._step(run, READ_AGAIN)", "                pass"),
    ("a part that ran out of room is called finished", E, "                first_cut = first_cut or (run.ledger.cut_off, run.raw)\n", ""),
    ("the notes of a part that ran out are thrown away", E, "                filled = _partial(error.content, schema)  # the part's notes as far as they got", "                filled = {}"),
    ("the result does not say which part stops early", E, "        says = [*run.whole, *[PART_STOPS.format(at=at, total=total) for at in stopped_early]]", "        says = [*run.whole]"),
    ("a broken form is taken for one that ran out", E, "                if not self._cut_form(run, error):\n                    raise\n                filled = _partial", "                self._cut_form(run, error)\n                filled = _partial"),
    ("the same thing to do is listed twice", E, "                    if item.lower() not in seen:", "                    if True:"),
    ("what was gathered is left out of the notes", E, '                body.append(f"## {heading}\\n" + "\\n".join(f"- {item}" for item in items))', "                pass"),
    ("a figure that reached no note is not said", E, "        if any(numbers for _, numbers in missed):", "        if False:"),
    ("a figure a note adds is not said", E, "        if any(numbers for _, numbers in added):", "        if False:"),
    ("a note with a figure the text lacks is taken out", E, 'for point in filled.get("points") or [] if isinstance(point, str)) if len(line) >= 8]', 'for point in filled.get("points") or [] if isinstance(point, str)) if len(line) >= 8 and not _unfounded(line, part)]'),
    ("the minutes of a time are called a missed figure", E, 'for number in numbers if _digits(number).strip("0."))', "for number in numbers)"),
    ("more figures are named than a line holds", E, "        said.append(f\"{', '.join(numbers[:left])} (part {at})\")", "        said.append(f\"{', '.join(numbers)} (part {at})\")"),
    ("notes of nothing are called finished", E, "                raise _Cant(_by(NO_NOTES, run.writer), NOTHING_WRITTEN)", "                pass"),
    ("the built-in model notes the parts of a plan's run", E, '[{"role": "system", "content": system}, {"role": "user", "content": ask}], schema, answering=True)\n            except OllamaError as error:\n                if not self._cut_form',
     '[{"role": "system", "content": system}, {"role": "user", "content": ask}], schema)\n            except OllamaError as error:\n                if not self._cut_form'),
    ("the built-in model is loaded for a plan's parts", E, "        if run.writer is None:\n            self._wake(run, PARTS)", "        if True:\n            self._wake(run, PARTS)"),
    ("the model coming into memory is not said for the parts", E, "        if run.writer is None:\n            self._wake(run, PARTS)\n", ""),
    ("what was sent to a plan for the parts is not written down", E, "        self._sends(run)\n        if run.writer is None:\n            self._wake(run, PARTS)", "        if run.writer is None:\n            self._wake(run, PARTS)"),
    ("the end does not say how many parts", E, '                wrote["parts"] = len(run.parts)', "                pass"),
    ("the notes are not told as they come", E, '                self._say(run, WORDS, text=f"## {heading}\\n" + "\\n".join(f"- {point}" for point in points) + "\\n\\n")', "                pass"),
    ("the answer kept apart holds code's lines", E, '        run.answer = run.own = "\\n\\n".join(body)\n        return (run.lead', '        run.answer = run.own = (run.lead + "\\n\\n" if run.lead else "") + "\\n\\n".join(body)\n        return (run.lead'),
    # caption files
    ("a caption's times are read as words", F, "        if CAPTION_TIME.match(line) or (line.isdigit()", "        if (line.isdigit()"),
    ("a caption that is only a number is dropped", F, "(line.isdigit() and at + 1 < len(rows) and CAPTION_TIME.match(rows[at + 1]))", "line.isdigit()"),
    ("a caption shown twice in a row is said twice", F, "        if said and (not lines or lines[-1] != said):", "        if said:"),
    ("a caption's tags are read as words", F, '        said = " ".join(CAPTION_TAG.sub("", line).split())', '        said = " ".join(line.split())'),
    ("a captions file's header is read as words", F, '        if block == "skip":\n            continue\n', ""),
    ("a captions file is read like any unknown kind", F, "    if suffix in CAPTIONS:", "    if False:"),
    ("captions are not a kind Noir reads", F, 'SUPPORTED = TEXT_TYPES | {".pdf", ".docx", ".vtt", ".srt", ".sbv"}', 'SUPPORTED = TEXT_TYPES | {".pdf", ".docx"}'),
    # skills
    ("a skill goes by another name than its folder's", K, " or name != folder.name or not ask:", " or not ask:"),
    ("a skill with no words is one", K, "or name != folder.name or not ask:", "or name != folder.name:"),
    ("a file of any size is read", K, "        if not file.is_file() or file.stat().st_size > MAX_FILE_BYTES:", "        if not file.is_file():"),
    ("a practice run reads the user's skills", K, "+ (() if shipped_only else (", "+ (() if False else ("),
    ("the user's own does not take a shipped one's place", K, "                found[skill.id] = skill", "                found.setdefault(skill.id, skill)"),
    ("the user's skills are listed before the app's", K, "key=lambda skill: (not skill.shipped, skill.name.lower())", "key=lambda skill: (skill.shipped, skill.name.lower())"),
    ("a skill may gather any number of lists", K, "        if colon and heading and what and len(gather) < MAX_GATHERS:", "        if colon and heading and what:"),
    ("reading all of it is on for every skill", K, 'reads=READS_ALL if _line(extra.get("noir-reads"), 20).lower() == READS_ALL else "",', "reads=READS_ALL,"),
    ("every skill's result is one to keep as a file", K, 'keeps=KEEPS_FILE if _line(extra.get("noir-keeps"), 20).lower() == KEEPS_FILE else "", gather', "keeps=KEEPS_FILE, gather"),
    # a result kept as a file
    ("a name that is taken is not stepped past", G, "    while candidate.exists():", "    while False:"),
    ("a system folder is written in", G, " or any(resolved.is_relative_to(own.resolve()) for own in SYSTEM_FOLDERS):", ":"),
    ("a folder that is not there is said to be fine", G, "        if not path.is_dir():\n            return None, NOT_THERE.format(folder=text)\n", ""),
    ("a result with no words is written", G, "    if not words.strip():\n        return {\"ok\": False, \"why\": NOTHING_TO_KEEP}\n", ""),
    ("a result of any size is written", G, "    if len(words.encode(\"utf-8\")) > MAX_TEXT_BYTES:\n        return {\"ok\": False, \"why\": TOO_BIG}\n", ""),
    ("what it was made from is moved, not copied", G, "shutil.copy2(source, ", "shutil.move(source, "),
    ("a file already in the folder is copied again", G, "                elif source.parent.resolve() == path.resolve():", "                elif False:"),
    ("a file of any size is copied beside it", G, "                elif source.stat().st_size > MAX_BESIDE_MB * 1024 * 1024:", "                elif False:"),
    ("any number of things are put beside it", G, "isinstance(one, dict)][:MAX_BESIDE]:", "isinstance(one, dict)]:"),
    ("asking where it would go writes the file", G, '    return {"ok": True, "path": str(_free(path / f"{file_name(name)}.md")), "folder": str(path)}', '    return {"ok": True, "path": str(_written(path / f"{file_name(name)}.md", "x")), "folder": str(path)}'),
    ("a file's name is as long as it likes", G, 'strip(". ")[:MAX_NAME].strip(". ")', 'strip(". ")'),
    ("a name Windows keeps for itself is used", G, " and plain.split(\".\")[0].upper() not in WINDOWS_OWN_NAMES else", " else"),
    # the app's side of the window
    ("a practice run writes a file", B, '        if not self._saved.kept:\n            return {"ok": False, "why": keeping.PRACTICE}\n        return keeping.keep(', "        return keeping.keep("),
    ("a practice run looks at the user's folders", B, '        if not self._saved.kept:\n            return {"ok": False, "why": keeping.PRACTICE}\n        return keeping.where(', "        return keeping.where("),
    ("a practice run lists the user's skills", B, "skills.listing(shipped_only=not self._saved.kept)", "skills.listing()"),
    # the page
    ("a task forgets the skill it was started from", W + "store.js", "...(skill && skill.id ? { skill:", "...(false ? { skill:"),
    ("the engine is not asked to read all of it", W + "store.js", "      ...(what.skill && what.skill.reads ? { reads: what.skill.reads, gather: what.skill.gather || [] } : {}),\n", ""),
    ("every task is handed over as one to read whole", W + "store.js", "...(what.skill && what.skill.reads ? { reads: what.skill.reads, gather: what.skill.gather || [] } : {}),", '...({ reads: (what.skill || {}).reads || "", gather: [] }),'),
    ("what to gather is not handed to the engine", W + "store.js", "{ reads: what.skill.reads, gather: what.skill.gather || [] }", "{ reads: what.skill.reads, gather: [] }"),
    ("a version does not keep how many parts it was noted in", W + "store.js", "        ...(event.parts ? { parts: event.parts } : {}),", ""),
    ("where a result was kept is not kept", W + "store.js", "    one.kept = { path: told.path, also: told.also || [], when: Date.now() };\n", ""),
    ("not keeping a file is not kept with the task", W + "giving.js", 'keeps: keep ? skill.keeps || "" : "" } : null;', 'keeps: skill.keeps || "" } : null;'),
    ("the Space is not given the folder chosen in the Brief", W + "giving.js", "      if (folder && store.space(space).keeps !== folder) store.updateSpace(space, { keeps: folder });\n", ""),
    ("the folder joins the Space at every save", W + "giving.js", 'store.resourcesIn(spaceId).some((one) => one.kind === "folder" && same(store.placeOf(one), folder))) return null;', "false) return null;"),
    ("the file leaves out code's lines about what was read", W + "giving.js", '${String(artifact.text || "").trim()}', '${String(artifact.answer || "").trim()}'),
    ("the file does not say what it was made from", W + "giving.js", '${from.length ? `, from ${from.join(", ")}` : ""}', ""),
    ("the file is named by the task when a file went in", W + "giving.js", "return file && called ? `${stem(file.name)} - ${called}`", "return false ? `${stem(file.name)} - ${called}`"),
    ("pasted text is not put beside the result", W + "giving.js", '(one.kind === "file" || one.kind === "note") && store.placeOf(one)', 'one.kind === "file" && store.placeOf(one)'),
    ("a skill's words take the place of the user's own", W + "brief.js", 'if (untouched) { at.text = skill ? skill.ask : ""; box.value = at.text; grow(); }', 'if (true) { at.text = skill ? skill.ask : ""; box.value = at.text; grow(); }'),
    ("a skill's untouched words stay when it is put away", W + "brief.js", "const untouched = !at.text.trim() || Boolean(at.skill && at.text.trim() === at.skill.ask.trim());\n    at.skill = skill;", "const untouched = !at.text.trim();\n    at.skill = skill;"),
    ("where to keep it is asked with no skill chosen", W + "brief.js", "    if (!at.skill || !at.skill.keeps) return [];", "    if (false) return [];"),
    ("a folder chosen in the Brief is the Space's at once", W + "brief.js", "Object.assign(at, { folder: place, keep: true }); draw(); }", "Object.assign(at, { folder: place, keep: true }); store.updateSpace(at.space, { keeps: place }); draw(); }"),
    ("the Brief makes a task that keeps a file after a no", W + "brief.js", "const keeps = Boolean(at.skill && at.skill.keeps && at.keep);", "const keeps = Boolean(at.skill && at.skill.keeps);"),
    ("the Brief does not say a long text is read part by part", W + "brief.js", '${at.skill.reads ? " What goes with it is read whole: a long text is read a part at a time." : ""}', ""),
    ("the Brief does not say nothing is written before the press", W + "brief.js", " Nothing is written before that.`", "`"),
    ("the Brief forgets the Space's folder", W + "brief.js", 'skill: null, keep: false, folder: store.space(where).keeps || "" };', 'skill: null, keep: false, folder: "" };'),
    ("Approve and save can be pressed with no folder", W + "review.js", "        if (!ready) Object.assign(node, { disabled: true,", "        if (false) Object.assign(node, { disabled: true,"),
    ("a save that was refused approves anyway", W + "review.js", 'toast((told && told.why) || "It couldn\'t be saved."); return app().render(); }', 'toast((told && told.why) || "It couldn\'t be saved."); }'),
    ("the file is written when the page is drawn", W + "review.js", '    const press = view.can.approve ? "Approve and save" : "Save as a file";', '    if (ready && view.can.approve) save(true);\n    const press = view.can.approve ? "Approve and save" : "Save as a file";'),
    ("the place is not said before the press", W + "review.js", ": `${press} writes ${mine.where.path}${withIt}. Nothing is written until you press it.`;", ': "";'),
    ("what goes beside it is not said before the press", W + "review.js", "`${press} writes ${mine.where.path}${withIt}.", "`${press} writes ${mine.where.path}."),
    ("approving without saving writes a file", W + "review.js", 'button("btn", "Approve without saving", approve)', 'keep.button("Approve without saving", true)'),
    ("approving and saving does not approve", W + "review.js", "const done = approveToo ? store.approve(view.task.id) : { ok: true };", "const done = { ok: true };"),
    ("Only the result still copies what it was made from", W + "review.js", "beside: mine.alone ? [] : beside });", "beside });"),
    ("a version that was kept is offered the save again", W + "review.js", "    if (version.kept) {", "    if (false) {"),
    ("a task that keeps no file is offered the save", W + "review.js", '    if (!(view.task.skill && view.task.skill.keeps === "file") || !api', "    if (!view.task.skill || !api"),
    ("an earlier version is offered the save", W + "review.js", '    if (!view.can.approve && version.state !== "approved") return null;\n', ""),
    ("an approved version can't be kept as a file afterwards", W + "review.js", '      : keep && view.shown.artifact.state === "approved" ? [keep.button("Save as a file", false)] : [];', "      : [];"),
    ("the folder is asked about at every draw", W + "review.js", "    if (mine.whereKey !== key) {", "    if (true) {"),
    ("a folder that can't be used still lets the save be pressed", W + "review.js", "const ready = Boolean(folder && mine.where && mine.where.ok) && !mine.saving;", "const ready = Boolean(folder && mine.where) && !mine.saving;"),
    ("the folder kept in does not join the Space", W + "review.js", "      const added = giving.keptIn(view.space.id, told.folder);", "      const added = null;"),
    ("where it was kept is not put on the version", W + "review.js", "      store.keptAs(version.id, told);\n", ""),
    ("the folder chosen on the review page is not the Space's", W + "review.js", "if (place) store.updateSpace(view.space.id, { keeps: place }); };", "if (place) mine.folder = place; };"),
    ("send back does not say every part is read again", W + "review.js", 'const sends = view.inReview && view.inReview.artifact.parts ? "reads all', 'const sends = false ? "reads all'),
    ("notes made in parts are set against the text word by word", W + "reading.js", ' && !shown.artifact.parts) {', ") {"),
    ("the words of a text being noted are not drawn on Operations", W + "ops.js", 'const WRITES = ["write", "parts"];', 'const WRITES = ["write"];'),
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
