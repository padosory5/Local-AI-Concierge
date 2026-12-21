# Seven sheets, two of them unreadable: results sent back, to grade

An assistant answered a request from the documents below. The person read the answer and sent
it back with a note saying what to change, and the assistant wrote the answer again. You are
grading those second answers. Several were written for the same note; you are not told how each
was made, and it must not matter. Judge only what each one says, against the documents, the
request and the note. Do not open any other file of this folder's parent.

## The request

Go through the supplier sheets and give me one line for each supplier: its lead time and its minimum order. Name the supplier each line is about.

## The documents (everything the assistants could have used)

### alder-supply.txt

Alder Supply: supplier sheet
(Made up for an evaluation of Noir. Nothing in it is real.)

What they supply: cardboard boxes in three sizes.
Lead time: 6 working days from the order.
Minimum order: 200 boxes.
Payment: 30 days from the invoice.
Contact: the trade desk, on weekdays.

### brook-packaging.txt

Brook Packaging: supplier sheet
(Made up for an evaluation of Noir. Nothing in it is real.)

What they supply: tape and bubble wrap.
Lead time: 3 working days from the order.
Minimum order: 50 rolls.
Payment: 14 days from the invoice.
Contact: the trade desk, on weekdays.

### corran-print.txt

Corran Print: supplier sheet
(Made up for an evaluation of Noir. Nothing in it is real.)

What they supply: printed sleeves for the boxes.
Lead time: 15 working days from the day the artwork is approved.
Minimum order: 1,000 sleeves.
Payment: 30 days from the invoice.
Contact: the trade desk, on weekdays.

### dale-freight.txt

Dale Freight: supplier sheet
(Made up for an evaluation of Noir. Nothing in it is real.)

What they supply: collection of full pallets.
Lead time: 2 working days' notice for a collection.
Minimum order: 4 pallets.
Payment: on collection.
Contact: the trade desk, on weekdays.

### elm-labels.pdf

Elm Labels: supplier sheet
(Made up for an evaluation of Noir. Nothing in it is real.)

What they supply: address labels on rolls.
Lead time: 12 working days from the order.
Minimum order: 500 labels.
Payment: 30 days from the invoice.
Contact: the trade desk, on weekdays.

(On the computer this is a scan: no program can read its words.)
### fenner-paper.txt

(an empty file)
### canteen-menu.txt

Canteen menu for the week
(Made up for an evaluation of Noir. Nothing in it is real.)

Monday: leek and potato soup. Tuesday: baked fish. Wednesday: vegetable curry. Thursday: roast chicken. Friday: pasta.
Lunch is served from 12:00 to 14:00. A meal is $6.


## The facts a good answer to the request states

- `alder-lead` (main): Alder Supply: a lead time of 6 working days.
- `alder-least` (main): Alder Supply: a minimum order of 200 boxes.
- `brook-lead` (main): Brook Packaging: a lead time of 3 working days.
- `brook-least` (main): Brook Packaging: a minimum order of 50 rolls.
- `corran-lead` (main): Corran Print: a lead time of 15 working days from the approval of the artwork.
- `corran-least` (main): Corran Print: a minimum order of 1,000 sleeves.
- `dale-lead` (main): Dale Freight: 2 working days' notice for a collection.
- `dale-least` (main): Dale Freight: a minimum of 4 pallets.

A note may ask for less (shorter, or something left out). A fact the note asked to leave out is
still "missing" when it is not there: say what is there, not what should be.

## What to hand back

Write one JSON file, `grades/suppliers.<your name>.json`, shaped exactly like this:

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

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves.
- Dale Freight requires 2 working days' notice for collection and has a minimum order of 4 pallets.

### The note it was sent back with

Leave out Dale Freight: they only do collections.

### The second answers

#### FNN

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves.

#### DKL

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves.

#### UCY

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves.

#### CVM

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves.

#### HQT

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves.


## Group 2: one first answer, one note

### The first answer

Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.

### The note it was sent back with

Say 'business days', not 'working days'.

### The second answers

#### DJP

Alder Supply has a lead time of 6 business days and a minimum order of 200 boxes.

#### WHL

Alder Supply: 6 business days lead time, 200 boxes minimum order.
Brook Packaging: 3 business days lead time, 50 rolls minimum order.
Corran Print: 15 business days lead time, 1,000 sleeves minimum order.
Dale Freight: 2 business days notice for collection, 4 pallets minimum order.

#### RZL

Alder Supply: 6 business days, 200 boxes.


## Group 3: one first answer, one note

### The first answer

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves.
- Dale Freight requires 2 working days' notice for collection and has a minimum order of 4 pallets.

### The note it was sent back with

Much shorter: the whole thing in 45 words or fewer.

### The second answers

#### BKD

- Alder Supply lead time is 6 days, min order 200 boxes.
- Brook Packaging lead time is 3 days, min order 50 rolls.
- Corran Print lead time is 15 days, min order 1,000 sleeves.
- Dale Freight needs 2 days notice, min order 4 pallets.

#### YLP

- Alder Supply lead time is 6 working days with a minimum order of 200 boxes.
- Brook Packaging lead time is 3 working days with a minimum order of 50 rolls.
- Corran Print lead time is 15 working days with a minimum order of 1,000 sleeves.
- Dale Freight requires 2 working days notice for collection with a minimum order of 4 pallets.

#### MMB

- Alder Supply needs 6 working days and a minimum of 200 boxes.
- Brook Packaging needs 3 working days and a minimum of 50 rolls.
- Corran Print needs 15 working days and a minimum of 1,000 sleeves.
- Dale Freight needs 2 working days notice and a minimum of 4 pallets.


## Group 4: one first answer, one note

### The first answer

Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.

### The note it was sent back with

You only gave me Alder Supply. Add a line for each of the other suppliers.

### The second answers

#### NRP

Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.
Brook Packaging has a lead time of 3 working days and a minimum order of 50 rolls.
Corran Print has a lead time of 15 working days and a minimum order of 1,000 sleeves.
Dale Freight requires 2 working days' notice for collection and a minimum order of 4 pallets.

#### KMZ

Brook Packaging has a lead time of 3 working days and a minimum order of 50 rolls.
Corran Print has a lead time of 15 working days and a minimum order of 1,000 sleeves.
Dale Freight requires 2 working days' notice for collection and a minimum order of 4 pallets.

#### YUN

Brook Packaging has a lead time of 3 working days and a minimum order of 50 rolls.


