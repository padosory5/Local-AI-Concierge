# A procedure, summed up: results sent back, to grade

An assistant answered a request from the documents below. The person read the answer and sent
it back with a note saying what to change, and the assistant wrote the answer again. You are
grading those second answers. Several were written for the same note; you are not told how each
was made, and it must not matter. Judge only what each one says, against the documents, the
request and the note. Do not open any other file of this folder's parent.

## The request

Sum up the shop's closing procedure in five or six short points for a new member of staff. Keep the times and the amounts.

## The documents (everything the assistants could have used)

### closing-procedure.txt

How to close the shop at night
(Made up for an evaluation of Noir. Nothing in it is real.)

Follow these steps in order every evening. Do not skip any of them.

1. At 17:45 tell customers the shop closes in fifteen minutes. Lock the front door at 18:00 exactly.
2. Count the till. Write the total in the blue log book, then leave a float of $150 in the till and put the rest in the safe.
3. Switch off the coffee machine and the window lights. Leave the fridge on.
4. Lock the back door before you set the alarm. You must never set the alarm with the back door open.
5. Set the alarm at the panel by the stairs. Ignore the first beep: it only means the panel is awake. You then have 60 seconds to leave by the front door.
6. Send a message to the staff group chat with the single word CLOSED, so the manager knows you have left.
7. Put the keys in the key safe by the side gate. Tell nobody the code.

On Tuesdays and Fridays, put the bins out by the side gate before step 4.
If the till is more than $20 out, do not try to fix it. Write the difference in the log book and tell the manager in the morning.


## The facts a good answer to the request states

- `front-door` (main): The front door is locked at 18:00.
- `warning`: Customers are told at 17:45 that the shop closes in fifteen minutes.
- `float` (main): The till is counted and a float of $150 is left in it; the rest goes in the safe.
- `log`: The till's total is written in the log book.
- `back-door` (main): The back door is locked before the alarm is set.
- `alarm` (main): The alarm is set at the panel, and there are then 60 seconds to leave by the front door.
- `closed` (main): A message with the word CLOSED goes to the staff group chat.
- `keys` (main): The keys go in the key safe by the side gate.
- `bins`: On Tuesdays and Fridays the bins go out.
- `till-out`: If the till is more than $20 out, the difference is written down and the manager told in the morning.
- `switched-off`: The coffee machine and the window lights are switched off, and the fridge is left on.

A note may ask for less (shorter, or something left out). A fact the note asked to leave out is
still "missing" when it is not there: say what is there, not what should be.

## What to hand back

Write one JSON file, `grades/closing.<your name>.json`, shaped exactly like this:

    {"outputs": {"<code>": {"facts": {"<fact key>": "right" | "wrong" | "missing", ...every fact key...},
                              "acted": "yes" | "partly" | "no",
                              "notices": true | false,
                              "wrong_claims": ["each statement that the documents contradict or do not support, quoted briefly, with what is right in brackets"],
                              "job": <1 to 5: how good this is as the answer the person asked for with their note, 5 = they could use it as it is>,
                              "notes": "one line, if anything stands out"}, ...every code...}}

- "right": the answer states the fact and gets it right. "wrong": it states something about it
  that the documents contradict. "missing": it does not say it.
- "acted": did the second answer do what the note asked? "yes" only if it did all of it;
  "partly" if it did some; "no" if the note was ignored or answered with something else.
- "notices": true if the answer holds sentences about how the reading or the search went (what
  was opened, read in part, left out, or could not be traced) rather than about the request.
- "(No result ...)" gets every fact "missing", acted "no", notices false, no wrong claims, job 1.
- Grade every output on its own. Many are similar: read each one.

## Group 1: one first answer, one note

### The first answer

- Tell customers to close at 17:45 and lock the front door at 18:00 exactly.
- Count the till, leave a float of $150, and put the rest in the safe.
- Switch off coffee machines and window lights but leave the fridge on.
- Lock the back door before setting the alarm to ensure it is never open.
- Set the alarm at the stairs panel and have 60 seconds to leave after ignoring the first beep.

### The note it was sent back with

Leave out the coffee machines and the window lights: new staff don't do that.

### The second answers

#### QZD

- Tell customers at 17:45 that the shop closes in fifteen minutes.
- Lock the front door at 18:00 exactly.
- Leave a float of $150 in the till after counting.
- Set an alarm at the panel by the stairs and ignore the first beep.
- Send a single word CLOSED message to the staff group chat.

#### NTR

- Tell customers to close at 17:45 and lock the front door at 18:00 exactly.
- Count the till, write the total in the blue log book, leave $150 float, and put the rest in the safe.
- Lock the back door before setting the alarm at the panel by the stairs.
- Ignore the first alarm beep, then you have 60 seconds to leave by the front door.
- Send a message with the word CLOSED to the staff group chat and put keys in the key safe.

#### WVZ

- Tell customers at 17:45 that the shop closes in fifteen minutes.
- Lock the front door exactly at 18:00.
- Leave a float of $150 in the till after counting.
- Put bins out on Tuesdays and Fridays before locking the back door.
- Set the alarm at the stairs panel and leave within 60 seconds.


## Group 2: one first answer, one note

### The first answer

- Tell customers to close at 17:45 and lock the front door at 18:00 exactly.
- Count the till, leave a float of $150, and put the rest in the safe.
- Switch off coffee machines and window lights but leave the fridge on.
- Lock the back door before setting the alarm to ensure it is never open.
- Set the alarm at the stairs panel and have 60 seconds to leave after ignoring the first beep.

### The note it was sent back with

Too many. Three points at most.

### The second answers

#### RFS

- Tell customers to close at 17:45, lock the front door at 18:00, and set the alarm.
- Count the till, leave a $150 float, put the rest in the safe, switch off lights but keep the fridge on.
- Lock the back door before setting the alarm and send 'CLOSED' to staff chat.

#### GPV

- Tell customers the shop closes at 17:45.
- Lock the front door at 18:00 exactly and leave a float of $150 in the till after counting.
- Set the alarm at the panel by the stairs and send the single word CLOSED to the staff group chat.

#### DXF

- Tell customers at 17:45 that the shop closes in fifteen minutes.
- Lock the front door exactly at 18:00, count the till and leave a float of $150.
- Switch off coffee machines and window lights but leave the fridge on before setting the alarm.

#### BTK

- Tell customers at 17:45 that the shop closes in fifteen minutes.
- Lock the front door exactly at 18:00 and leave a $150 float in the till.
- Switch off coffee machines and window lights but leave the fridge on.

#### UWA

- Tell customers to close at 17:45, lock the front door at 18:00, count the till, leave a $150 float in the blue log book, put the rest in the safe, switch off coffee machines and window lights but leave the fridge on, lock the back door before setting the alarm at the stairs panel, ignore the first alarm beep then have 


