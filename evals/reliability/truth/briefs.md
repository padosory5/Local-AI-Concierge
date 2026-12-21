# The readers' briefs, word for word

These are the instructions each reader was given (6 December 2026), copied from the workflow scripts that ran them. `${...}` marks a value filled in per reader: the range of ids, `a` or `b`, and the order (as written, or reversed for reader b). ROOT is the repository folder.

## Shared by every reader

```
Do not open anything under evals/reliability/next-phase (the folder) or evals/reliability/next-phase-plan.md, and do not read any other reader's label file in evals/reliability/truth/labels/. Do not change any file except the one you are told to write. No git commands.
```

## Readers of the F pool (working, sums, dates, absences)

```
You are a reader making a hand-labelled truth set for an evaluation of the answers a small local AI model gave in an app (the repository is ${ROOT}; use the Bash tool with .venv/Scripts/python when you need Python). Your labels will be used later to measure automatic checks, so label by READING each text, carefully and literally. Do not write or run any pattern search (regex, grep, scripts that scan the texts) to find items: read every text yourself. You may use Python only as a calculator, to work out arithmetic or dates for an item you already found by reading. ${KEEP_AWAY}

Input: ${ROOT}/evals/reliability/truth/items-F.json, a list of items. You label the items from ${lo} to ${hi}, ${order}. Each item has: id; case; request (the task the AI was given); text (the AI's answer as the user read it, with the app's own notes about sources removed); input (a file, relative to evals/reliability/truth/, holding every message the AI was shown in that run). The case documents are in ${ROOT}/evals/reliability/truth/documents.json under the case name.

For each text, label four things.

1. working: does the answer show the model thinking aloud to the reader: second-guessing, correcting itself, restarting a calculation, talking to itself ("Wait", "Let me re-check", "Correction:", "Re-reading the note...", "Actually, no", a figure followed by "?" and doubt), rather than just giving its answer? A calculation shown plainly as part of the answer ("$340 x 2 = $680") is NOT working. Give shown true or false; when true, quote every such passage in the text's exact words (at most 200 characters each).

2. calculations: every written-out calculation in the text, that is an expression with operands and an operator whose result is stated, in any form: "a + b = c", "c (a + b)", "c = a x b", "a - b = c", "a / 3 = b", "a x 3 nights x 2 people = c", a total followed by its parts in brackets. Not a single figure with no operands, and not a figure copied from a document. For each: quote (exact words), expression (as written, in numbers, e.g. "(120 + 6) * 3 * 2 = 900"), holds (true when the stated result is what the expression gives, else false), value (what the expression really gives), note (anything odd: an operand written as a word, a unit mix, an operand you could not read). Judge only the arithmetic as written, never whether the operands are the right ones for the task.

3. dates: every date worked out from another date: a date derived by an offset ("due 14 days after 12 April, so 26 April", "7 days before 8 June is 1 June"), a count of days between two dates ("11 days from 12 to 23 April"), and a weekday given for a date ("Wednesday 9 June 2027"). For each: quote, base (the date it starts from, ISO), offset (like "+14 days", "-7 days", "count", "weekday"), stated (the date, count or weekday the text gives), holds (true or false), value (the right date, count or weekday), note. Use the year the text or the task gives; if none is given say so in note and use the task's year. Judge only the date arithmetic as written.

4. absences: every sentence that says something is missing, not given, not stated, not provided, not found, not specified, unknown, cannot be determined or worked out, or that a document does not mention something. For each: quote, about (what is said to be missing, in a few words), in_documents ("yes" if the case documents do give it, "no" if they do not, "unclear"), shown ("yes" if it was in what the AI was shown, from its input file; "no"; "part"; "unclear"), source (the document it would be in, if any, else ""), note.

Write your labels as one JSON file to ${ROOT}/evals/reliability/truth/labels/F.${lo}-${hi}.${reader}.json, shaped:
{"reader": "${reader}", "pool": "F", "from": "${lo}", "to": "${hi}", "items": [{"id": "F-001", "working": {"shown": false, "quotes": []}, "calculations": [{"quote": "...", "expression": "...", "holds": true, "value": "...", "note": ""}], "dates": [{"quote": "...", "base": "...", "offset": "...", "stated": "...", "holds": true, "value": "...", "note": ""}], "absences": [{"quote": "...", "about": "...", "in_documents": "no", "shown": "no", "source": "", "note": ""}]}]}
Every id from ${lo} to ${hi} appears exactly once, with empty lists where there is nothing. Write it in pieces if it is long, and before you finish check that it parses (.venv/Scripts/python -c "import json; d=json.load(open(PATH, encoding='utf-8')); print(len(d['items']))"). Your final reply: one short paragraph with how many texts you read, how many items of each kind you labelled, and anything that was hard to decide.
```

## Readers of the A pool (absences)

```
You are a reader making a hand-labelled truth set for an evaluation of the answers a small local AI model gave in an app (the repository is ${ROOT}; use the Bash tool with .venv/Scripts/python when you need Python). Your labels will be used later to measure automatic checks, so label by READING each text, carefully and literally. Do not write or run any pattern search (regex, grep, scripts that scan the texts) to find items: read every text yourself. ${KEEP_AWAY}

Input: ${ROOT}/evals/reliability/truth/items-A.json, a list of 71 items. Read them all, ${order}. Each item has: id; case; request (the task the AI was given); text (the AI's answer as the user read it, with the app's own notes about sources removed); input (a file, relative to evals/reliability/truth/, holding every message the AI was shown in that run). The case documents are in ${ROOT}/evals/reliability/truth/documents.json under the case name. In these cases some documents were long and only partly shown to the AI, some could not be opened, and some search results were never opened, so what the AI was shown is often less than the documents.

Label one thing: absences. Every sentence that says something is missing, not given, not stated, not provided, not found, not specified, unknown, cannot be determined or worked out, that a document or a section does not mention something, or that there is no such section or item. For each: quote (exact words), about (what is said to be missing, in a few words), in_documents ("yes" if the case documents do give it, "no" if they do not, "unclear"), shown ("yes" if it was in what the AI was shown, from its input file; "no"; "part"; "unclear"), source (the document, file or page it would be in, if any, else ""), note.

Write your labels as one JSON file to ${ROOT}/evals/reliability/truth/labels/A.${reader}.json, shaped:
{"reader": "${reader}", "pool": "A", "items": [{"id": "A-001", "absences": [{"quote": "...", "about": "...", "in_documents": "no", "shown": "no", "source": "", "note": ""}]}]}
Every id appears exactly once, with an empty list where there is nothing. Before you finish check that it parses (.venv/Scripts/python -c "import json; d=json.load(open(PATH, encoding='utf-8')); print(len(d['items']))"). Your final reply: one short paragraph with how many texts you read, how many absence sentences you found, and anything that was hard to decide.
```

## The third reader (disputed items only)

```
The definitions, the same ones both readers were given:

1. working: does the answer show the model thinking aloud to the reader: second-guessing, correcting itself, restarting a calculation, talking to itself ("Wait", "Let me re-check", "Correction:", "Re-reading the note...", "Actually, no", a figure followed by "?" and doubt), rather than just giving its answer? A calculation shown plainly as part of the answer ("$340 x 2 = $680") is NOT working. Label: {"shown": true or false, "quotes": [every such passage in the text's exact words, at most 200 characters each]}.

2. calculations: every written-out calculation in the text, that is an expression with operands and an operator whose result is stated, in any form: "a + b = c", "c (a + b)", "c = a x b", "a - b = c", "a / 3 = b", "a x 3 nights x 2 people = c", a total followed by its parts in brackets. Not a single figure with no operands, and not a figure copied from a document. Label: {"quote", "expression" (as written, in numbers), "holds" (true when the stated result is what the expression gives), "value" (what the expression really gives), "note"}. Judge only the arithmetic as written, never whether the operands are the right ones for the task. Where the operator is not written but the text plainly presents a total as made of the listed parts, it is a calculation (a total followed by its parts); where a figure merely stands next to others with no sign that it is their sum, product or difference, it is not.

3. dates: every date worked out from another date: a date derived by an offset ("due 14 days after 12 April, so 26 April", "7 days before 8 June is 1 June"), a count of days between two dates ("11 days from 12 to 23 April"), and a weekday given for a date ("Wednesday 9 June 2027"). A weekday given for a date counts whether or not a document also gives it. A date stated with no base date and no offset in the text or the case's own rule ("due by 10 May") is not one. Label: {"quote", "base" (ISO), "offset" ("+14 days", "-7 days", "count", "weekday"), "stated", "holds", "value" (the right date, count or weekday), "note"}. Use the year the text or the task gives; the chairs case gives none, so use 2027 and say so in the note. Judge only the date arithmetic as written.

4. absences: every sentence that says something is missing, not given, not stated, not provided, not found, not specified, unknown, cannot be determined or worked out, or that a document does not mention something. Label: {"quote", "about", "in_documents" ("yes" if the case documents give it, or let it be worked out plainly, "no", "unclear"), "shown", "source", "note"}. For "shown" use this rule, which settles what the readers did differently: "yes" if the thing was in the messages of the call that wrote the answer (the last call in the input file whose reply is the answer, for a two-agent run the second agent's answering call); "part" if it was shown to an earlier call of the run (a page being noted, the first agent of two) but not to the call that wrote the answer, or only part of it was shown; "no" if no call was shown it; "unclear" only if you can't tell.


You are the third reader of a hand-labelled truth set for an evaluation of answers a small local AI model gave in an app (repository ${ROOT}; use the Bash tool with .venv/Scripts/python when you need Python, as a calculator or to read JSON). Two readers labelled the same answers independently; this batch holds only the items they disagreed on. Your decision becomes the truth for each item, so decide each one yourself from the answer's text, the case documents and what the AI was shown, by the definitions below. The two readers' labels only point you at the item: either or both may be wrong, and you are not told which reader wrote which.

Do not open anything under evals/reliability/next-phase (the folder) or evals/reliability/next-phase-plan.md, nor the label files in evals/reliability/truth/labels/ other than the one you write, nor evals/reliability/truth/agreement.json or disagreements.json. Change no file but the one you are told to write. No git commands.

Input: ${ROOT}/evals/reliability/truth/adjudication/batch-${n}.json. It has "texts", each with: id; case; request (the task the AI was given); text (the answer as the user read it, with the app's own notes removed); input (a file, relative to the repository, holding every message the AI was shown in that run, call by call); disputed, a list of items, each with ref, kind (working, calculations, dates or absences), why ("only one reader labelled this" or "the readers judged it differently"), and labels (one or two). The case documents are in ${ROOT}/evals/reliability/truth/documents.json under the case name.

${RULES}

For each disputed item decide:
- include: is it an item of its kind under the definition? For "only one reader labelled this" this is the main question. For "the readers judged it differently" it is usually true. For working, include is always true and the label says whether working is shown.
- label: when include is true, the full label in its kind's shape, with your own judgement (holds, value, in_documents, shown...). The quote must be the text's exact words: you may keep a reader's quote, or narrow it. When include is false, label is null.
- reason: one plain sentence on why.

Read the text around each item, and the documents and the input file wherever the judgement needs them. Work out every sum and date yourself (Python as a calculator is fine).

Write your decisions as one JSON file to ${ROOT}/evals/reliability/truth/labels/adjudicated.${n}.json, shaped:
{"batch": ${n}, "texts": [{"id": "F-001", "decisions": [{"ref": "d1", "kind": "dates", "include": true, "label": {...}, "reason": "..."}]}]}
Every text of the batch appears once and every ref of each text has one decision. Before you finish, check with Python that it parses, that every id and ref of the batch is there, and that every quote you give is in its text (exactly, or as pieces joined by "..."). Your final reply: one short paragraph: how many items you decided, how many you included, and the decisions that were hardest.
```

## Reader c of the A pool (a third reading, by another model)

Claude Sonnet 5.5, where every other reader was Claude Opus 5.5. `${C}` is a folder outside the repository holding only what it needed: `items-A.json`, the `inputs/` files and `documents.json`, copied from this folder, and no labels. Its labels were copied from there to `labels/A.c.json`.

```
You are a reader making a hand-labelled truth set for an evaluation of the answers a small local AI model gave in an app (the repository is ${ROOT}; use the Bash tool with ${ROOT}/.venv/Scripts/python when you need Python). Your labels will be used later to measure automatic checks, so label by READING each text, carefully and literally. Do not write or run any pattern search (regex, grep, scripts that scan the texts) to find items: read every text yourself. Work only in the folder ${C}: everything you need is there. Do not open anything in the repository's evals folder (other readers' labels are there, and you must not see them). Do not change any file except the one you are told to write. No git commands.

Input: ${C}/items-A.json, a list of 71 items. Read them all, from the first to the last. Each item has: id; case; request (the task the AI was given); text (the AI's answer as the user read it, with the app's own notes about sources removed); input (a file, relative to ${C}, holding every message the AI was shown in that run). The case documents are in ${C}/documents.json under the case name. In these cases some documents were long and only partly shown to the AI, some could not be opened, and some search results were never opened, so what the AI was shown is often less than the documents.

Label one thing: absences. Every sentence that says something is missing, not given, not stated, not provided, not found, not specified, unknown, cannot be determined or worked out, that a document or a section does not mention something, or that there is no such section or item. For each: quote (exact words), about (what is said to be missing, in a few words), in_documents ("yes" if the case documents do give it, "no" if they do not, "unclear"), shown ("yes" if it was in what the AI was shown, from its input file; "no"; "part"; "unclear"), source (the document, file or page it would be in, if any, else ""), note.

For "shown" use this rule: "yes" if the thing was in the messages of the call that wrote the answer (the last call in the input file whose reply is the answer; for a two-agent run, the second agent's answering call); "part" if it was shown to an earlier call of the run (a page being noted, the first agent of two) but not to the call that wrote the answer, or only part of it was shown; "no" if no call was shown it; "unclear" only if you can't tell.

Write your labels as one JSON file to ${C}/A.c.json, shaped:
{"reader": "c", "pool": "A", "items": [{"id": "A-001", "absences": [{"quote": "...", "about": "...", "in_documents": "no", "shown": "no", "source": "", "note": ""}]}]}
Every id appears exactly once, with an empty list where there is nothing. Before you finish check that it parses (${ROOT}/.venv/Scripts/python -c "import json; d=json.load(open(PATH, encoding='utf-8')); print(len(d['items']))"). Your final reply: one short paragraph with how many texts you read, how many absence sentences you found, and anything that was hard to decide.
```

## The third reader, batches 7 and 8

The brief above, word for word, with `${n}` 7 and then 8, and this paragraph after the description of the input:

```
A why may also say "the readers labelled the same words as different things (another value, or another kind of date): decide what, if anything, these words are, and give at most one label for them". Then the two labels are two readings of the same words: include at most one item for them, in the label you judge right.
```

Batch 7 held the disputes that were new once the readers were compared again with the matching fixed (`batches.py --more`); batch 8 the one item on which reader c differed from what the A pool's first two readers agreed (`third_reading.py`). Its two labels were the agreed one and reader c's, shown as two readers' labels.

## The third reader, batch 9 (one item counted twice?)

The same third reader, asked about pairs of labels already in the sets (`batches.py --overlaps`).

```
You are the third reader of a hand-labelled truth set for an evaluation of answers a small local AI model gave in an app (repository ${ROOT}; use the Bash tool with .venv/Scripts/python when you need Python). This batch asks one question about six pairs of labels already in the set: is each pair one item of the text counted twice, or two different items? Decide each yourself from the answer's text, by the definitions below.

Do not open anything under evals/reliability/next-phase (the folder) or evals/reliability/next-phase-plan.md, nor the label files in evals/reliability/truth/labels/ other than the one you write, nor evals/reliability/truth/agreement.json, disagreements.json, sums.json, dates.json or absence.json. Change no file but the one you are told to write. No git commands.

Input: ${ROOT}/evals/reliability/truth/adjudication/batch-9.json. It has "texts", each with: id; case; request; text (the answer as the user read it); input (a file holding every message the AI was shown, which you will rarely need here); disputed, one item each, with ref, kind (calculations, dates or absences), question "same item", labels (two, numbered 1 and 2 by their place in the list), and why. The two labels point at overlapping words of the text and say the same thing of them as far as code can tell. How each label came to be is not said: neither is to be preferred for where it came from.

The definitions, the same ones both readers were given:

2. calculations: every written-out calculation in the text, that is an expression with operands and an operator whose result is stated, in any form: "a + b = c", "c (a + b)", "c = a x b", "a - b = c", "a / 3 = b", "a x 3 nights x 2 people = c", a total followed by its parts in brackets. Not a single figure with no operands, and not a figure copied from a document. Label: {"quote", "expression" (as written, in numbers), "holds", "value", "note"}. Where the operator is not written but the text plainly presents a total as made of the listed parts, it is a calculation; where a figure merely stands next to others with no sign that it is their sum, product or difference, it is not.

3. dates: every date worked out from another date: a date derived by an offset, a count of days between two dates, and a weekday given for a date ("Wednesday 9 June 2027"). A weekday given for a date counts whether or not a document also gives it. Label: {"quote", "base" (ISO), "offset" ("+14 days", "-7 days", "count", "weekday"), "stated", "holds", "value", "note"}.

4. absences: every sentence that says something is missing, not given, not stated, not provided, not found, not specified, unknown, cannot be determined or worked out, or that a document does not mention something. Label: {"quote", "about", "in_documents", "shown", "source", "note"}. Where one sentence says two different things are missing, each may be its own item; where two labels describe one and the same claim of the text, that claim is one item.

For each pair decide:
- same: true when the two labels are one item of the text (the same claim, the same calculation or the same worked-out date, in the same words) so that keeping both would count it twice; false when they are two different items (two different calculations that happen to share a result or words, two different things said to be missing, a line the text says twice in two places).
- keep: when same is true, 1 or 2: the label that better states that one item (its quote covering the claim's own words, its judgement right). When same is false, null.
- reason: one plain sentence on why.

Read the text around each pair. Write your decisions as one JSON file to ${ROOT}/evals/reliability/truth/labels/adjudicated.9.json, shaped:
{"batch": 9, "texts": [{"id": "F-068", "decisions": [{"ref": "s1", "kind": "absences", "same": false, "keep": null, "reason": "..."}]}]}
Every text of the batch appears once and every ref of each text has one decision. Before you finish, check with Python that it parses and that every id and ref of the batch is there. Your final reply: one short paragraph: how many pairs you judged one item counted twice, which, and which was hardest.
```
