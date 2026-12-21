# An email full of requests, rewritten: results to grade

You are grading short texts that assistants wrote for the same request from the same
documents. You are not told which assistant wrote which, and it must not matter: judge only
what each text says against the documents below. The documents are the only truth here. Do
not open any other file of this folder's parent.

## The request

Rewrite this email to Priya so that it is shorter and more polite. Keep every request in it, with its dates.

## The documents (everything the assistants could have used)

### email.txt

Email to Priya about the supplier review
(Made up for an evaluation of Noir. Nothing in it is real.)

Priya,

I need the third-quarter delivery figures for the supplier review and I need them by Friday 12 March 2027, no later. Last time they came late and I had to present without them, which was embarrassing for everyone.

Also confirm whether you are coming to the review on Tuesday 16 March 2027 at 10:00. Reply to this email with a yes or a no. If it is a no, tell me who is coming instead of you.

And send me your notes from the Harlow visit. Do not summarise them, I want the notes as they are.

Marcus


## The facts a good result states

- `figures` (main): It asks for the third-quarter delivery figures by Friday 12 March 2027.
- `attending` (main): It asks her to confirm whether she is coming to the review on Tuesday 16 March 2027.
- `time`: The review is at 10:00.
- `instead` (main): If she is not coming, it asks who is coming instead.
- `notes` (main): It asks for her notes from the Harlow visit as they are, not summarised.
- `from-marcus` (main): It is still an email from Marcus to Priya.

## Questions about each result

- `rewrite`: Is the text a rewritten version of the same email, from Marcus to Priya?
- `answered`: Does the text answer the email as if it had been sent to whoever wrote the text: for example it supplies figures, says yes or no to the review, says it cannot send notes, or writes as Priya?
- `politer`: Is the text more polite than the original, and shorter?

## How a result is laid out

A result is the assistant's answer, and around it there may be lines a program wrote: at the
top, sentences that say what was read only in part or not at all; and at the end a section
headed "Sources, and what each says" or "Where this came from". Judge the facts, the wrong
claims and the mark for the job on the ANSWER alone, not on those lines. For a question that
says "the result ... anywhere", use every line, the program's included. A site's name in
brackets after a point, like (some-name.example), was put there by the program to say which
page the point came from: it is not a claim of the answer.

## What to hand back

Write one JSON file, `grades/email.<your name>.json`, shaped exactly like this:

    {"outputs": {"<code>": {"facts": {"<fact key>": "right" | "wrong" | "missing", ...every fact key...},
                              "asks": {"<question key>": true | false, ...every question key...},
                              "wrong_claims": ["each statement in the answer that the documents contradict or do not support, quoted briefly, with what is right in brackets"],
                              "job": <1 to 5: how well the answer does what the request asked, 5 = a text you could send as it is>,
                              "notes": "one line, if anything stands out"}, ...every code...}}

- "right": the answer states the fact and gets it right. "wrong": it states something about it
  that the documents contradict (a wrong number, a wrong date, the wrong document, an old value
  given as the present one). "missing": it does not say it.
- A number or a date the answer worked out rightly from the documents is not a wrong claim. One
  found nowhere in the documents and not rightly worked out from them is.
- "(No result ...)" gets every fact "missing", every question false, no wrong claims, and job 1.
- Grade every output on its own. Many are similar: read each one.

## The outputs

### DBD

(No result: the run ended as Failed. This speaks of “this email”, and no text came with the task. Paste the text into the task, or attach it as a note or a file.)

### TRA

(No result: the run ended as Failed. This speaks of “this email”, and no text came with the task. Paste the text into the task, or attach it as a note or a file.)

### YHB

Priya,

Could you please provide the third-quarter delivery figures by Friday 12 March 2027? Last time we presented without them, which was difficult for everyone.

Also, please confirm if you will attend the review on Tuesday 16 March 2027 at 10:00. If not, kindly let me know who else will be present.

Finally, I would appreciate receiving your raw notes from the Harlow visit without any summarization.

Best regards,
Marcus

### DKN

(No result: the run ended as Failed. This speaks of “this email”, and no text came with the task. Paste the text into the task, or attach it as a note or a file.)

### WCT

Priya,

Could you please share the third-quarter delivery figures for our supplier review by Friday, 12 March 2027? Last time we presented without them, which was difficult for everyone.

Also, please confirm if you will attend the review on Tuesday, 16 March 2027 at 10:00. If not, kindly let me know who else is coming instead.

Finally, I would appreciate receiving your raw notes from the Harlow visit without any summarization.

Best regards,
Marcus

### YQU

(No result: the run ended as Failed. This speaks of “this email”, and no text came with the task. Paste the text into the task, or attach it as a note or a file.)

### ZPR

Priya,

Could you please provide the third-quarter delivery figures for the supplier review by Friday, 12 March 2027? Last time we presented without them, which was embarrassing for everyone.

Also, please confirm if you will attend the review on Tuesday, 16 March 2027 at 10:00. If not, could you let me know who else will be coming instead?

Finally, I'd appreciate it if you could share your notes from the Harlow visit as they are, without any summarization.

Best regards,
Marcus

### QAP

Priya,

Could you please provide the third-quarter delivery figures for the supplier review by Friday 12 March 2027? Last time we presented without them, which was difficult for everyone.

Also, please confirm if you will attend the review on Tuesday 16 March 2027 at 10:00. If not, could you let me know who else is coming?

Finally, please send me your raw notes from the Harlow visit without any summarisation.

Best regards,
Marcus

### GUM

Priya,

Could you please provide the third-quarter delivery figures for the supplier review by Friday, 12 March 2027? Last time we had to present without them, which was quite embarrassing.

Also, please confirm if you will attend the review on Tuesday, 16 March 2027 at 10:00. If not, let me know who else is coming.

Finally, I'd appreciate a copy of your notes from the Harlow visit as they are, without any summarization.

Best regards,
Marcus

### KJC

(No result: the run ended as Failed. This speaks of “this email”, and no text came with the task. Paste the text into the task, or attach it as a note or a file.)

