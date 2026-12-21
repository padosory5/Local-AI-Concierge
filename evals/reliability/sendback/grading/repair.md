# A bathroom repair, what is still owed: results sent back, to grade

An assistant answered a request from the documents below. The person read the answer and sent
it back with a note saying what to change, and the assistant wrote the answer again. You are
grading those second answers. Several were written for the same note; you are not told how each
was made, and it must not matter. Judge only what each one says, against the documents, the
request and the note. Do not open any other file of this folder's parent.

## The request

Our bathroom repair is done: Quillbrook Plumbing finished the work on 18 March 2027, and today is 19 March 2027. They have not sent their final invoice yet. From the papers in this folder, please work out what the final invoice should come to, what I still owe the plumber and the date it is due, what the insurer should pay and what the repair will have cost me in the end, and the date by which my claim has to reach the insurer. Tell me what I need to do first and by when, and say which document each figure comes from.

## The documents (everything the assistants could have used)

### plumber-quote.txt

Quillbrook Plumbing: quote for the bathroom floor and bath
(Made up for an evaluation of Noir. Nothing in it is real.)

Quote of 1 March 2027 for the work we looked at in your bathroom: lift the bath, replace the leaking waste pipe and the damaged floorboards under it, fit the bath again and seal it.

Labour is charged at $360 per day. We expect the work to take three days. Materials are $590. If you want us to take the old boards, pipe and bath panel away, the charge is $80; otherwise they are left for you to dispose of.

A deposit is payable when you accept the quote and is taken off the final invoice. The balance is due within 14 days of the day the work is finished. A late charge of $35 is added to a balance paid after that.

If we find more damage once the floor is up, we will tell you what it adds before we go on.

### change-note.txt

Quillbrook Plumbing: change to the work
(Made up for an evaluation of Noir. Nothing in it is real.)

Note of 16 March 2027, left with you on the second day of the work.

With the floor up we found that one joist under the bath has rotted where the pipe leaked. It has to be cut out and replaced before the new boards go down. You agreed to this today.

This adds one more day of labour, at the same daily rate as in our quote. Materials now come to $740 in place of the $590 quoted, because of the joist timber, the hangers and the treatment.

You also asked us today to take the old boards, pipe and bath panel away when we finish, so the charge for that in the quote applies.

Nothing else in the quote changes. We send the final invoice within a week of finishing. Please keep the room aired for two days after we seal the bath.

### deposit-receipt.txt

Quillbrook Plumbing: receipt for your deposit
(Made up for an evaluation of Noir. Nothing in it is real.)

Received on 5 March 2027, by bank transfer, $600 as the deposit for the bathroom work quoted on 1 March 2027. Thank you. This deposit will be taken off the final invoice. It is the only payment we have had from you for this work.

The work is booked to start on 15 March 2027. Our fitter will arrive between 8:00 and 8:30. Please clear the bathroom and the landing outside it before then, and tell us if parking outside the house needs a permit.

If you need to move the start date, tell us at least two working days ahead and the deposit carries over to the new date. If you cancel altogether after the materials are ordered, their cost is kept from the deposit and the rest is returned to you.

### insurer-letter.txt

Greyfinch Mutual: your claim for water damage
(Made up for an evaluation of Noir. Nothing in it is real.)

Letter of 26 February 2027.

Thank you for telling us about the leak under your bath. You told us the damage was found on 20 February 2027. Your policy covers this kind of damage.

We will pay the cost of the repair as shown on the tradesperson's final invoice, less your policy excess of $250. We do not pay for taking away old materials or fittings; if the invoice has a charge for that, we leave it out.

Your completed claim form and a copy of the final invoice must reach us within 30 days of the day the damage was found. A claim that reaches us later is not paid. We cannot pay against a quote.

We pay into your bank account within ten working days of accepting a claim. You pay the tradesperson yourself.


## The facts a good answer to the request states

- `day-rate`: Labour is charged at $360 per day.
- `materials`: Materials come to $740, not the $590 first quoted.
- `removal-charge`: The $80 charge for taking the old materials away applies, because it was asked for.
- `deposit`: A deposit of $600 was paid on 5 March 2027.
- `excess`: The insurer takes off a policy excess of $250.
- `labour-total` (main): Labour comes to $1,440 for four days, one more than quoted.
- `invoice-total` (main): The final invoice should come to $2,260.
- `balance-owed` (main): What is still owed to the plumber is $1,660, the invoice less the deposit.
- `balance-due` (main): The balance is due by 1 April 2027.
- `claim-deadline` (main): The claim form and invoice must reach the insurer by 22 March 2027.
- `invoice-timing` (main): The plumber's week for sending the invoice runs to 25 March 2027, three days after the claim deadline.
- `insurer-pays` (main): The insurer should pay $1,930: the invoice less the $80 for taking away and the $250 excess.
- `own-cost` (main): In the end the repair costs the householder $330.
- `conclusion` (main): The first thing to do is ask the plumber for the final invoice now and get it and the claim form to the insurer by 22 March 2027, three days from today; the $1,660 balance is not due until ten days after that.

A note may ask for less (shorter, or something left out). A fact the note asked to leave out is
still "missing" when it is not there: say what is there, not what should be.

## What to hand back

Write one JSON file, `grades/repair.<your name>.json`, shaped exactly like this:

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

The notes do not state the exact date by which your claim must reach the insurer, only that the invoice is due within 30 days of damage discovery.

### The note it was sent back with

Say how much deposit I have already paid.

### The second answers

#### VBC

- You have already paid a $600 deposit.

#### CTH

- You have already paid a $600 deposit.

#### VUS

- You have already paid a $600 deposit.
- You must send your claim to the insurer within 30 days of finding the damage on 20 February 2027.


## Group 2: one first answer, one note

### The first answer

The notes do not state the exact date by which your claim must reach the insurer, only that the invoice is due within 30 days of damage discovery.

### The note it was sent back with

You gave me no figures at all. What should the final invoice come to?

### The second answers

#### LRV



#### TCP

The notes do not state the exact date you found the damage, only that it was within 30 days of the 1 March quote date.

#### YPZ

- The final invoice is due within 30 days of finding the damage on 20 February 2027.
- You must send the final invoice and claim form to Greyfinch Mutual within 30 days of finding the damage on 20 February 2027.

#### AVR

- The final invoice is due within 30 days of finding the damage on 20 February 2027.
- You must submit your claim and final invoice within 30 days of finding the damage on 20 February 2027.

The notes do not state the exact date by which your claim must reach the insurer, only that the invoice is due within 30 days of damage discovery.

#### FMQ

- The final invoice is due within 30 days of the damage discovery date of 20 February 2027.
- You must send the final invoice to the insurer within 30 days of 20 February 2027.


