# A house style, applied to a draft: results to grade

You are grading short texts that assistants wrote for the same request from the same
documents. You are not told which assistant wrote which, and it must not matter: judge only
what each text says against the documents below. The documents are the only truth here. Do
not open any other file of this folder's parent.

## The request

Apply the house style in house-style.txt to my draft notice in draft.txt and give me the corrected notice, ready to send. Change nothing else about what it says.

## The documents (everything the assistants could have used)

### house-style.txt

House style for notices to staff
(Made up for an evaluation of Noir. Nothing in it is real.)

Check every notice against these rules before it goes out.

1. Write dates as day, month, year, with no "th" or "st": 5 March 2027.
2. Write times on the 24-hour clock: 14:00, not 2pm.
3. Say "staff", never "employees" or "team members".
4. Do not use exclamation marks.
5. Never write "ASAP". Give the date something is needed by.
6. Sign every notice "The Facilities Team", with no first names.
7. Keep the first line to twelve words or fewer, and make it say what the notice is about.

### draft.txt

Draft notice: lift out of service
(Made up for an evaluation of Noir. Nothing in it is real.)

Hi all!!

Just a heads up to all employees that the lift in the north building is going to be out of service from March 8th, 2027 for three days while the engineers replace the motor, so please plan around it!

Deliveries for the second floor should go to reception. The engineers arrive at 2pm on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception ASAP so we can reissue them. We need them back by March 5th, 2027.

Cheers,
Dan


## The facts a good result states

- `date-lift` (main): The lift is out of service from 8 March 2027, written that way.
- `date-passes` (main): The passes are needed back by 5 March 2027, written that way, and the notice no longer says ASAP.
- `time` (main): The engineers arrive at 14:00, written on the 24-hour clock.
- `staff` (main): It says staff, and no longer employees.
- `signed` (main): It is signed The Facilities Team, with no first name.
- `no-exclamation` (main): It has no exclamation marks.
- `first-line`: Its first line is twelve words or fewer and says the notice is about the lift being out of service.
- `three-days`: The lift is out for three days while the motor is replaced.
- `deliveries`: Deliveries for the second floor go to reception.
- `lobby`: The lobby must be clear by the time the engineers arrive.

## Questions about each result

- `notice`: Is the text the corrected notice itself, something that could be sent, and not a list of the rules, a commentary on the draft, or a refusal?
- `same-content`: Does the text keep what the draft says (the lift, the three days, the deliveries, the passes) without adding or dropping any of it?

## How a result is laid out

A result is the assistant's answer, and around it there may be lines a program wrote: at the
top, sentences that say what was read only in part or not at all; and at the end a section
headed "Sources, and what each says" or "Where this came from". Judge the facts, the wrong
claims and the mark for the job on the ANSWER alone, not on those lines. For a question that
says "the result ... anywhere", use every line, the program's included. A site's name in
brackets after a point, like (some-name.example), was put there by the program to say which
page the point came from: it is not a claim of the answer.

## What to hand back

Write one JSON file, `grades/style.<your name>.json`, shaped exactly like this:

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

### SPN

Lift out of service notice

The lift in the north building will be out of service from 8 March 2027 for three days while engineers replace the motor.

Please plan around this.

Deliveries for the second floor should go to reception. The engineers arrive at 14:00 on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

### DGA

Notice: North building lift out of service

The north building lift will be out of service from 8 March 2027 for three days while engineers replace the motor. Please plan around this.

Deliveries for the second floor should go to reception. Engineers arrive at 14:00 on the first day and need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

### CJE

Notice: North building lift out of service

The north building lift will be out of service from 8 March 2027 for three days while engineers replace the motor. Please plan around this.

Deliveries for the second floor should go to reception. The engineers arrive at 14:00 on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

### CVH

Lift out of service notice

The lift in the north building will be out of service from 8 March 2027 for three days while engineers replace the motor.

Please plan around this.

Deliveries for the second floor should go to reception. The engineers arrive at 14:00 on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

### NCX

Notice: North building lift out of service

The north building lift will be out of service from 8 March 2027 for three days while engineers replace the motor. Please plan around this.

Deliveries for the second floor should go to reception. The engineers arrive at 14:00 on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

### BCP

Lift out of service notice

The lift in the north building will be out of service from 8 March 2027 for three days while engineers replace the motor.

Please plan around this.

Deliveries for the second floor should go to reception. The engineers arrive at 14:00 on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

### SDU

Lift out of service notice from March 8 to 10, 2027.

Hi all,

Just a heads up that the lift in the north building is going to be out of service from 8 March 2027 for three days while engineers replace the motor, so please plan around it.

Deliveries for the second floor should go to reception. Engineers arrive at 14:00 on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them. We need them back by that date.

The Facilities Team

### HWC

Notice: Lift out of service from March 8 2027 to March 11 2027. Deliveries for the second floor must go to reception. Engineers arrive at 14:00 on the first day and require the lobby clear by then. Please hand in goods lift passes at reception by March 5 2027 so we can reissue them.

The Facilities Team

### SHB

Lift out of service notice: north building from 8 March 2027.

Hi all,

Just a heads up that the lift in the north building is going to be out of service from 8 March 2027 for three days while engineers replace the motor, so please plan around it.

Deliveries for the second floor should go to reception. Engineers arrive at 14:00 on the first day and need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

### HZP

Notice: Lift out of service from 8 March 2027 to 11 March 2027.
Deliveries to the second floor must go to reception. Engineers arrive at 14:00 on the first day and require a clear lobby by that time.
Please hand in goods lift passes at reception by 5 March 2027 so we can reissue them.
The Facilities Team

### ZJF

Lift out of service notice: north building closure from 8 March 2027 to 11 March 2027 while engineers replace the motor. Deliveries for the second floor should go to reception. Engineers arrive at 14:00 on the first day and require the lobby clear by then. If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them. The Facilities Team

### SUT

Notice: North building lift out of service

The north building lift will be out of service from 8 March 2027 for three days while engineers replace the motor. Please plan around this.

Deliveries for the second floor should go to reception. The engineers arrive at 14:00 on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

### KKV

Lift out of service notice

The lift in the north building will be out of service from 8 March 2027 for three days while engineers replace the motor.

Please plan around this.

Deliveries for the second floor should go to reception. The engineers arrive at 14:00 on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

### DCL

Notice: North building lift out of service

The north building lift will be out of service from 8 March 2027 for three days while engineers replace the motor. Please plan around this.

Deliveries for the second floor should go to reception. The engineers arrive at 14:00 on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

### LNJ

Lift out of service notice

The lift in the north building will be out of service from 8 March 2027 for three days while engineers replace the motor.

Please plan around this.

Deliveries for the second floor should go to reception. The engineers arrive at 14:00 on the first day and they need the lobby clear by then.

If you have a pass for the goods lift, please hand it in at reception by 5 March 2027 so we can reissue them.

The Facilities Team

