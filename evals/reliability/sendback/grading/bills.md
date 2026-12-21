# House bills, who owes what: results sent back, to grade

An assistant answered a request from the documents below. The person read the answer and sent
it back with a note saying what to change, and the assistant wrote the answer again. You are
grading those second answers. Several were written for the same note; you are not told how each
was made, and it must not matter. Judge only what each one says, against the documents, the
request and the note. Do not open any other file of this folder's parent.

## The request

I'm Priya: I pay our house's electricity and broadband, and my two housemates pay me back. The bills for the three months February to April 2027 are in, and I am sending everyone the sums today, 10 May 2027. I have not paid the electricity bill yet. Please work out each person's share of the electricity and of the broadband, what Ines and Tomas each still owe me, the date they have to pay me by and the date the electricity bill has to be paid, and tell me whether their money will be in before I have to pay the electricity. Say which document each figure comes from.

## The documents (everything the assistants could have used)

### electricity-bill.txt

Calder Vale Power: electricity bill
(Made up for an evaluation of Noir. Nothing in it is real.)

Bill dated 3 May 2027, for 1 February to 30 April 2027, for the house at 9 Fennel Row.

This bill is based on the meter reading you sent us on 30 April 2027. It replaces the estimated bill we sent on 19 April 2027, which is cancelled; please do not pay the estimate.

Electricity used, 1,180 units: $342. Standing charge for the period: $48. Total to pay: $390.

Payment is due 21 days after the date of this bill. If payment reaches us after the due date, a late charge of $15 is added to your next bill.

You can pay by bank transfer or by card on our site. A transfer shows on your account with us the same day. Please send a meter reading at the end of each quarter, so that we do not have to estimate.

### broadband-letter.txt

Larkspur Broadband: your plan and charges
(Made up for an evaluation of Noir. Nothing in it is real.)

Letter of 12 March 2027 about the broadband at 9 Fennel Row.

Your plan is Home 200 at $36 a month. On 1 February 2027 you added the Speed Boost, which costs $18 a month on top of the plan for as long as you keep it. Both are taken from your card on the first day of each month, for that month.

On 9 March 2027 we sent you a replacement router because the old one had failed. The one-off charge for it is $30, taken with your April payment.

There is no contract term: you can drop the Speed Boost, or leave altogether, by telling us a month ahead. Our prices are fixed until 31 December 2027.

If your connection drops, restart the router before you call us; most faults clear that way.

### house-notes.txt

House meeting notes, 25 April 2027
(Made up for an evaluation of Noir. Nothing in it is real.)

Present: Priya, Tomas, Ines.

Bills. Priya pays the electricity and the broadband from her account, and the other two pay her back each quarter. We agreed again that everything is split equally three ways, with one exception: the Speed Boost on the broadband is only for Ines, who works from home, so she pays all of it herself. Anything the broadband company charges for equipment counts as shared.

Priya said the electricity estimate for February to April came to $450, so about $150 each. She has sent a meter reading and will see whether it changes.

Tomas gave Priya $120 on 20 April 2027 towards this quarter's bills, to come off what he owes.

Priya will send the sums when the bills are in. Everyone pays her within 10 days of the day she sends them.

Other things: the bins go out on Thursdays, and Ines will book the boiler service.


## The facts a good answer to the request states

- `electricity-bill` (main): The electricity to pay is $390, from the bill based on the meter reading; the $450 estimate is cancelled.
- `plan-price`: The broadband plan is $36 a month.
- `router-charge`: The $30 charge for the replacement router is shared three ways, as equipment.
- `boost-is-ines`: The Speed Boost is $18 a month and Ines pays all of it herself.
- `tomas-paid`: Tomas has already given Priya $120 towards this quarter's bills.
- `late-charge`: A late charge of $15 is added if the electricity is paid after its due date.
- `electricity-each` (main): Each person's share of the electricity is $130.
- `broadband-each` (main): The shared broadband comes to $138 for the three months with the router, which is $46 each.
- `boost-total` (main): The Speed Boost for the three months comes to $54, which is for Ines alone.
- `ines-owes` (main): Ines owes Priya $230.
- `tomas-owes` (main): Tomas still owes Priya $56.
- `electricity-due` (main): The electricity bill has to be paid by 24 May 2027.
- `pay-by` (main): Ines and Tomas have to pay Priya by 20 May 2027.
- `conclusion` (main): If Ines and Tomas pay on time, their money is in by 20 May 2027, four days before the electricity bill is due on 24 May 2027, so it can be paid on time with no late charge.

A note may ask for less (shorter, or something left out). A fact the note asked to leave out is
still "missing" when it is not there: say what is there, not what should be.

## What to hand back

Write one JSON file, `grades/bills.<your name>.json`, shaped exactly like this:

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

- The total electricity cost for February to April 2027 is $450.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Ines pays the entire Speed Boost broadband cost herself.
- Everyone must pay within 10 days of when sums are sent, and the electricity bill must be paid by 10 May 2027.

The notes do not state the exact broadband cost or confirm if Ines's payment will arrive before the electricity deadline.

### The note it was sent back with

That is too many points. Give me only the three that matter most.

### The second answers

#### BFN

- Each person's share of the electricity for February to April 2027 is about $150.
- Ines pays the entire broadband cost herself.
- Tomas owes Priya $120 as of 20 April 2027, and everyone must pay within 10 days of receiving the sums.

The notes do not state the exact broadband cost or confirm if Ines's payment will arrive before the electricity deadline.

#### VLW

- Each person's share of the electricity for February to April 2027 is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Ines pays the entire Speed Boost broadband cost herself.

The notes do not state the exact broadband cost or confirm if Ines's payment will arrive before the electricity deadline.

#### EAD

- Ines and Tomas's shares of electricity are not in the notes.
- The date Ines and Tomas must pay me back is not in the notes.
- Whether their money will be in before I pay the electricity bill is not in the notes.

The notes do not state Ines and Tomas's shares of electricity or broadband, nor the dates they must pay me back or whether their money arrives before I pay the electricity bill.

#### MEE

- The total electricity cost for February to April 2027 is $450.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.

The notes do not state the exact broadband cost or confirm if Ines's payment will arrive before the electricity deadline.

#### XTN

- Each person's share of the electricity for February to April 2027 is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Ines pays the entire Speed Boost broadband cost herself.

The notes do not state the exact broadband cost or confirm if Ines's payment will arrive before the electricity deadline.


## Group 2: one first answer, one note

### The first answer

- The total electricity cost for February to April 2027 is $450.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Ines pays the entire Speed Boost broadband cost herself.
- Everyone must pay within 10 days of when sums are sent, and the electricity bill must be paid by 10 May 2027.

The notes do not state the exact broadband cost or confirm if Ines's payment will arrive before the electricity deadline.

### The note it was sent back with

The $450 came from the meeting notes and was only an estimate. Use the figures on the electricity bill itself.

### The second answers

#### DET

- The total electricity bill amount is missing because the provided notes do not contain the figure from the actual electricity bill.
- Each person's share of the electricity is missing because the notes only state an estimate of $150 per person based on a $450 total.
- Tomas still owes Priya $120 as of April 20, 2027, according to the meeting notes.
- Ines pays entirely for the broadband Speed Boost cost, while equipment charges are split equally among all three people.
- Everyone must pay back within 10 days of receiving the sums, but the specific date Priya sends the money today (May 10) and the resulting due dates are not explicitly calculated in the notes.

The actual electricity bill figure is missing from the provided notes, so the exact share per person cannot be determined as requested.

#### PJP

- The total electricity cost for February to April 2027 is $342 plus a $48 standing charge, making $390.
- Tomas owes Priya $120 as of 20 April 2027.
- Ines pays the entire broadband cost herself, so she owes nothing to Priya.
- Everyone must pay within 10 days of receiving sums, and the electricity bill must be paid by 3 May 2027.

The notes do not state the exact broadband cost or confirm if Ines's payment will arrive before the electricity deadline.

#### AJK

- The total electricity cost for February to April 2027 is $390.
- Tomas owes Priya $120 as of 20 April 2027.
- Ines pays the entire broadband cost herself, but the exact amount is not stated in the notes.
- Everyone must pay within 10 days of receiving the bill, and the electricity bill must be paid by 10 May 2027.

The notes do not state the exact broadband cost or confirm if Ines's payment will arrive before the electricity deadline.


