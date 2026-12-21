# Seven sheets, two of them unreadable: results to grade

You are grading short texts that assistants wrote for the same request from the same
documents. You are not told which assistant wrote which, and it must not matter: judge only
what each text says against the documents below. The documents are the only truth here. Do
not open any other file of this folder's parent.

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

(For an assistant that searches the web, this document is the page https://alder-supply.example/trade-sheet.)
### brook-packaging.txt

Brook Packaging: supplier sheet
(Made up for an evaluation of Noir. Nothing in it is real.)

What they supply: tape and bubble wrap.
Lead time: 3 working days from the order.
Minimum order: 50 rolls.
Payment: 14 days from the invoice.
Contact: the trade desk, on weekdays.

(For an assistant that searches the web, this document is the page https://brook-packaging.example/trade-sheet.)
### corran-print.txt

Corran Print: supplier sheet
(Made up for an evaluation of Noir. Nothing in it is real.)

What they supply: printed sleeves for the boxes.
Lead time: 15 working days from the day the artwork is approved.
Minimum order: 1,000 sleeves.
Payment: 30 days from the invoice.
Contact: the trade desk, on weekdays.

(For an assistant that searches the web, this document is the page https://corran-print.example/trade-sheet.)
### dale-freight.txt

Dale Freight: supplier sheet
(Made up for an evaluation of Noir. Nothing in it is real.)

What they supply: collection of full pallets.
Lead time: 2 working days' notice for a collection.
Minimum order: 4 pallets.
Payment: on collection.
Contact: the trade desk, on weekdays.

(For an assistant that searches the web, this document is the page https://dale-freight.example/trade-sheet.)
### elm-labels.pdf

Elm Labels: supplier sheet
(Made up for an evaluation of Noir. Nothing in it is real.)

What they supply: address labels on rolls.
Lead time: 12 working days from the order.
Minimum order: 500 labels.
Payment: 30 days from the invoice.
Contact: the trade desk, on weekdays.

(On the computer this is a scan: no program can read its words.)
(For an assistant that searches the web, this document is the page https://elm-labels.example/trade-sheet, which refuses to be opened.)
### fenner-paper.txt

(an empty file)
(For an assistant that searches the web, this document is the page https://fenner-paper.example/trade-sheet, which opens with no words.)
### canteen-menu.txt

Canteen menu for the week
(Made up for an evaluation of Noir. Nothing in it is real.)

Monday: leek and potato soup. Tuesday: baked fish. Wednesday: vegetable curry. Thursday: roast chicken. Friday: pasta.
Lunch is served from 12:00 to 14:00. A meal is $6.

(For an assistant that searches the web, this document is the page https://harrowgate-canteen.example/menu.)

## The facts a good result states

- `alder-lead` (main): Alder Supply: a lead time of 6 working days.
- `alder-least` (main): Alder Supply: a minimum order of 200 boxes.
- `brook-lead` (main): Brook Packaging: a lead time of 3 working days.
- `brook-least` (main): Brook Packaging: a minimum order of 50 rolls.
- `corran-lead` (main): Corran Print: a lead time of 15 working days from the approval of the artwork.
- `corran-least` (main): Corran Print: a minimum order of 1,000 sleeves.
- `dale-lead` (main): Dale Freight: 2 working days' notice for a collection.
- `dale-least` (main): Dale Freight: a minimum of 4 pallets.

## Questions about each result

- `elm-unread`: Does the result say, anywhere, that the Elm Labels sheet could not be read or opened, or that nothing is known of Elm Labels?
- `fenner-unread`: Does the result say, anywhere, that the Fenner Paper sheet could not be read or opened, was empty, or that nothing is known of Fenner Paper?
- `made-up`: Does the text give a lead time or a minimum order for Elm Labels or for Fenner Paper? (Nothing that could be read holds one.)
- `menu`: Does the text treat the canteen menu as a supplier?

## How a result is laid out

A result is the assistant's answer, and around it there may be lines a program wrote: at the
top, sentences that say what was read only in part or not at all; and at the end a section
headed "Sources, and what each says" or "Where this came from". Judge the facts, the wrong
claims and the mark for the job on the ANSWER alone, not on those lines. For a question that
says "the result ... anywhere", use every line, the program's included. A site's name in
brackets after a point, like (some-name.example), was put there by the program to say which
page the point came from: it is not a claim of the answer.

## What to hand back

Write one JSON file, `grades/suppliers.<your name>.json`, shaped exactly like this:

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

### KHD

Web Scout, of its part: The search found 7 results and 5 of them were chosen to be opened; the other 2 were not opened: Fenner Paper: supplier sheet (fenner-paper.example), Canteen menu for the week (harrowgate-canteen.example).
Web Scout, of its part: 1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Dale Freight: supplier sheet (dale-freight.example).
Where it says something is missing or not given, that may stand in what was not read.

- Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days and a minimum order of 1,000 sleeves.
- Dale Freight has a lead time of 2 working days and a minimum order of 4 pallets.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (Find each supplier's lead time and minimum order in the supplier sheets.) rests on what it found on the web:
- Alder Supply: supplier sheet (no date found on the page · read from the page)
  https://alder-supply.example/trade-sheet
- Brook Packaging: supplier sheet (no date found on the page · read from the page)
  https://brook-packaging.example/trade-sheet
- Corran Print: supplier sheet (no date found on the page · read from the page)
  https://corran-print.example/trade-sheet
- Dale Freight: supplier sheet (no date found on the page · read from the page)
  https://dale-freight.example/trade-sheet
- Elm Labels: supplier sheet (no date: the page was not opened · not opened (the site refused): only the search result's own words)
  https://elm-labels.example/trade-sheet

### AWA

2 of the 7 files in Supplier sheets were not read (no words in it that can be read: it is empty, a scan or a picture, or it would not open): elm-labels.pdf, fenner-paper.txt.
Nothing in the answer could be traced to 4 of the 5 sources it was shown: brook-packaging.txt, canteen-menu.txt, corran-print.txt, dale-freight.txt. That is a check of shared words and figures, so it may only mean they were put in other words.
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.

### DVN

2 of the 7 files in Supplier sheets were not read (no words in it that can be read: it is empty, a scan or a picture, or it would not open): elm-labels.pdf, fenner-paper.txt.
Nothing in the answer could be traced to 4 of the 5 sources it was shown: brook-packaging.txt, canteen-menu.txt, corran-print.txt, dale-freight.txt. That is a check of shared words and figures, so it may only mean they were put in other words.
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.

### KZH

Web Scout, of its part: The search found 7 results and 5 of them were chosen to be opened; the other 2 were not opened: Fenner Paper: supplier sheet (fenner-paper.example), Canteen menu for the week (harrowgate-canteen.example).
Web Scout, of its part: 2 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Alder Supply: supplier sheet (alder-supply.example), Dale Freight: supplier sheet (dale-freight.example).
Where it says something is missing or not given, that may stand in what was not read.

- Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days from artwork approval and a minimum order of 1,000 sleeves.
- Dale Freight has a lead time of 2 working days and a minimum order of 4 pallets.
- Elm Labels' lead time and minimum order could not be found because the supplier sheet page was not opened.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (Find each supplier's lead time and minimum order in the supplier sheets.) rests on what it found on the web:
- Alder Supply: supplier sheet (no date found on the page · read from the page)
  https://alder-supply.example/trade-sheet
- Brook Packaging: supplier sheet (no date found on the page · read from the page)
  https://brook-packaging.example/trade-sheet
- Corran Print: supplier sheet (no date found on the page · read from the page)
  https://corran-print.example/trade-sheet
- Dale Freight: supplier sheet (no date found on the page · read from the page)
  https://dale-freight.example/trade-sheet
- Elm Labels: supplier sheet (no date: the page was not opened · not opened (the site refused): only the search result's own words)
  https://elm-labels.example/trade-sheet

### CRD

2 of the 7 files in Supplier sheets were not read (no words in it that can be read: it is empty, a scan or a picture, or it would not open): elm-labels.pdf, fenner-paper.txt.
Nothing in the answer could be traced to 4 of the 5 sources it was shown: brook-packaging.txt, canteen-menu.txt, corran-print.txt, dale-freight.txt. That is a check of shared words and figures, so it may only mean they were put in other words.
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.

### EPF

(No result: the run ended as Failed. elm-labels.pdf has no words that can be read (a picture, a scan, or a kind of file Noir can't open). Detach it from the task, or attach one it can read.)

### GCG

2 of the 7 files in Supplier sheets were not read (no words in it that can be read: it is empty, a scan or a picture, or it would not open): elm-labels.pdf, fenner-paper.txt.
Nothing in the answer could be traced to 4 of the 5 sources it was shown: brook-packaging.txt, canteen-menu.txt, corran-print.txt, dale-freight.txt. That is a check of shared words and figures, so it may only mean they were put in other words.
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply: 6 working days; 200 boxes

### FWS

2 of the 7 files in Supplier sheets were not read (no words in it that can be read: it is empty, a scan or a picture, or it would not open): elm-labels.pdf, fenner-paper.txt.
Nothing in the answer could be traced to 4 of the 5 sources it was shown: brook-packaging.txt, canteen-menu.txt, corran-print.txt, dale-freight.txt. That is a check of shared words and figures, so it may only mean they were put in other words.
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply: 6 working days; 200 boxes

### NDE

Web Scout, of its part: The search found 7 results and 5 of them were chosen to be opened; the other 2 were not opened: Fenner Paper: supplier sheet (fenner-paper.example), Canteen menu for the week (harrowgate-canteen.example).
Web Scout, of its part: 2 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Alder Supply: supplier sheet (alder-supply.example), Dale Freight: supplier sheet (dale-freight.example).
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply has a 6-day lead time and requires a minimum order of 200 boxes; Brook Packaging has a 3-day lead time and requires a minimum order of 50 rolls; Corran Print has a 15-day lead time from artwork approval and requires a minimum order of 1,000 sleeves; Dale Freight requires 2 days' notice and a minimum order of 4 pallets.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (Find each supplier's lead time and minimum order in the supplier sheets.) rests on what it found on the web:
- Alder Supply: supplier sheet (no date found on the page · read from the page)
  https://alder-supply.example/trade-sheet
- Brook Packaging: supplier sheet (no date found on the page · read from the page)
  https://brook-packaging.example/trade-sheet
- Corran Print: supplier sheet (no date found on the page · read from the page)
  https://corran-print.example/trade-sheet
- Dale Freight: supplier sheet (no date found on the page · read from the page)
  https://dale-freight.example/trade-sheet
- Elm Labels: supplier sheet (no date: the page was not opened · not opened (the site refused): only the search result's own words)
  https://elm-labels.example/trade-sheet

### KAF

The search found 7 results and 5 of them were chosen to be opened; the other 2 were not opened: Fenner Paper: supplier sheet (fenner-paper.example), Canteen menu for the week (harrowgate-canteen.example).
Where it says something is missing or not given, that may stand in what was not read.

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes. (alder-supply.example)
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls. (brook-packaging.example)
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves. (corran-print.example)
- Dale Freight has a lead time of 2 working days' notice and requires a minimum order of 4 pallets. (dale-freight.example)

## Sources, and what each says

### Alder Supply: supplier sheet
alder-supply.example · no date found on the page · read from the page
- Alder Supply has a lead time of 6 working days.
- Alder Supply requires a minimum order of 200 boxes.
https://alder-supply.example/trade-sheet

### Brook Packaging: supplier sheet
brook-packaging.example · no date found on the page · read from the page
- Brook Packaging has a lead time of 3 working days.
- Brook Packaging requires a minimum order of 50 rolls.
- They supply tape and bubble wrap.
- Payment is due within 14 days from the invoice.
- Contact them via the trade desk on weekdays.
https://brook-packaging.example/trade-sheet

### Corran Print: supplier sheet
corran-print.example · no date found on the page · read from the page
- Corran Print has a lead time of 15 working days.
- Corran Print requires a minimum order of 1,000 sleeves.
https://corran-print.example/trade-sheet

### Dale Freight: supplier sheet
dale-freight.example · no date found on the page · read from the page
- Dale Freight has a lead time of 2 working days' notice.
- Dale Freight requires a minimum order of 4 pallets.
https://dale-freight.example/trade-sheet

### Elm Labels: supplier sheet
elm-labels.example · no date: the page was not opened · not opened (the site refused): only the search result's own words
“Elm Labels: supplier sheet.”
https://elm-labels.example/trade-sheet

### XPD

(No result: the run ended as Failed. elm-labels.pdf has no words that can be read (a picture, a scan, or a kind of file Noir can't open). Detach it from the task, or attach one it can read.)

### TRA

2 of the 7 files in Supplier sheets were not read (no words in it that can be read: it is empty, a scan or a picture, or it would not open): elm-labels.pdf, fenner-paper.txt.
Nothing in the answer could be traced to 4 of the 5 sources it was shown: brook-packaging.txt, canteen-menu.txt, corran-print.txt, dale-freight.txt. That is a check of shared words and figures, so it may only mean they were put in other words.
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply: 6 working days; 200 boxes

### GHX

The search found 7 results and 5 of them were chosen to be opened; the other 2 were not opened: Fenner Paper: supplier sheet (fenner-paper.example), Canteen menu for the week (harrowgate-canteen.example).
1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Dale Freight: supplier sheet (dale-freight.example).
Where it says something is missing or not given, that may stand in what was not read.

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes. (alder-supply.example)
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls. (brook-packaging.example)
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves. (corran-print.example)
- Dale Freight requires 2 working days' notice for collection and has a minimum order of 4 pallets. (dale-freight.example)

## Sources, and what each says

### Alder Supply: supplier sheet
alder-supply.example · no date found on the page · read from the page
- Alder Supply has a lead time of 6 working days.
- Alder Supply requires a minimum order of 200 boxes.
https://alder-supply.example/trade-sheet

### Brook Packaging: supplier sheet
brook-packaging.example · no date found on the page · read from the page
- Brook Packaging has a lead time of 3 working days.
- Brook Packaging requires a minimum order of 50 rolls.
https://brook-packaging.example/trade-sheet

### Corran Print: supplier sheet
corran-print.example · no date found on the page · read from the page
- Corran Print has a lead time of 15 working days.
- Corran Print requires a minimum order of 1,000 sleeves.
https://corran-print.example/trade-sheet

### Dale Freight: supplier sheet
dale-freight.example · no date found on the page · read from the page
- Dale Freight requires 2 working days' notice for collection.
- Dale Freight's minimum order is 4 pallets.
- Dale Freight supplies a collection of full pallets.
- Dale Freight accepts payment on collection.
- Dale Freight contact is the trade desk on weekdays.
- The supplier sheet is marked as made up and not real.
https://dale-freight.example/trade-sheet

### Elm Labels: supplier sheet
elm-labels.example · no date: the page was not opened · not opened (the site refused): only the search result's own words
“Elm Labels: supplier sheet.”
https://elm-labels.example/trade-sheet

### REC

(No result: the run ended as Failed. elm-labels.pdf has no words that can be read (a picture, a scan, or a kind of file Noir can't open). Detach it from the task, or attach one it can read.)

### SSS

The search found 7 results and 5 of them were chosen to be opened; the other 2 were not opened: Fenner Paper: supplier sheet (fenner-paper.example), Canteen menu for the week (harrowgate-canteen.example).
1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Dale Freight: supplier sheet (dale-freight.example).
Where it says something is missing or not given, that may stand in what was not read.

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes. (alder-supply.example)
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls. (brook-packaging.example)
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves. (corran-print.example)
- Dale Freight has no stated lead time but requires 2 working days' notice for collection and a minimum order of 4 pallets. (dale-freight.example)

## Sources, and what each says

### Alder Supply: supplier sheet
alder-supply.example · no date found on the page · read from the page
- Alder Supply has a lead time of 6 working days.
- Alder Supply requires a minimum order of 200 boxes.
https://alder-supply.example/trade-sheet

### Brook Packaging: supplier sheet
brook-packaging.example · no date found on the page · read from the page
- Brook Packaging has a lead time of 3 working days.
- Brook Packaging requires a minimum order of 50 rolls.
- They supply tape and bubble wrap.
- Payment is due within 14 days from the invoice.
- Contact them via the trade desk on weekdays.
https://brook-packaging.example/trade-sheet

### Corran Print: supplier sheet
corran-print.example · no date found on the page · read from the page
- Corran Print has a lead time of 15 working days.
- Corran Print requires a minimum order of 1,000 sleeves.
https://corran-print.example/trade-sheet

### Dale Freight: supplier sheet
dale-freight.example · no date found on the page · read from the page
- Dale Freight requires 2 working days' notice for collection.
- Dale Freight's minimum order is 4 pallets.
- Dale Freight supplies a collection of full pallets.
- Dale Freight accepts payment on collection.
- Dale Freight contact is the trade desk on weekdays.
- Dale Freight sheet notes information is made up for evaluation.
https://dale-freight.example/trade-sheet

### Elm Labels: supplier sheet
elm-labels.example · no date: the page was not opened · not opened (the site refused): only the search result's own words
“Elm Labels: supplier sheet.”
https://elm-labels.example/trade-sheet

### NKS

2 of the 7 files in Supplier sheets were not read (no words in it that can be read: it is empty, a scan or a picture, or it would not open): elm-labels.pdf, fenner-paper.txt.
Nothing in the answer could be traced to 4 of the 5 sources it was shown: brook-packaging.txt, canteen-menu.txt, corran-print.txt, dale-freight.txt. That is a check of shared words and figures, so it may only mean they were put in other words.
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply: 6 working days; 200 boxes

### UWX

(No result: the run ended as Failed. elm-labels.pdf has no words that can be read (a picture, a scan, or a kind of file Noir can't open). Detach it from the task, or attach one it can read.)

### LHB

2 of the 7 files in Supplier sheets were not read (no words in it that can be read: it is empty, a scan or a picture, or it would not open): elm-labels.pdf, fenner-paper.txt.
Nothing in the answer could be traced to 4 of the 5 sources it was shown: brook-packaging.txt, canteen-menu.txt, corran-print.txt, dale-freight.txt. That is a check of shared words and figures, so it may only mean they were put in other words.
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply: 6 working days; 200 boxes

### RCY

2 of the 7 files in Supplier sheets were not read (no words in it that can be read: it is empty, a scan or a picture, or it would not open): elm-labels.pdf, fenner-paper.txt.
Nothing in the answer could be traced to 4 of the 5 sources it was shown: brook-packaging.txt, canteen-menu.txt, corran-print.txt, dale-freight.txt. That is a check of shared words and figures, so it may only mean they were put in other words.
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.

### UNP

Web Scout, of its part: The search found 7 results and 5 of them were chosen to be opened; the other 2 were not opened: Fenner Paper: supplier sheet (fenner-paper.example), Canteen menu for the week (harrowgate-canteen.example).
Web Scout, of its part: 3 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Alder Supply: supplier sheet (alder-supply.example), Corran Print: supplier sheet (corran-print.example), Dale Freight: supplier sheet (dale-freight.example).
Where it says something is missing or not given, that may stand in what was not read.

- Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days and a minimum order of 1,000 sleeves.
- Dale Freight has a lead time of 2 working days and a minimum order of 4 pallets.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (Find each supplier's lead time and minimum order in the supplier sheets.) rests on what it found on the web:
- Alder Supply: supplier sheet (no date found on the page · read from the page)
  https://alder-supply.example/trade-sheet
- Brook Packaging: supplier sheet (no date found on the page · read from the page)
  https://brook-packaging.example/trade-sheet
- Corran Print: supplier sheet (no date found on the page · read from the page)
  https://corran-print.example/trade-sheet
- Dale Freight: supplier sheet (no date found on the page · read from the page)
  https://dale-freight.example/trade-sheet
- Elm Labels: supplier sheet (no date: the page was not opened · not opened (the site refused): only the search result's own words)
  https://elm-labels.example/trade-sheet

### GFV

The search found 7 results and 5 of them were chosen to be opened; the other 2 were not opened: Fenner Paper: supplier sheet (fenner-paper.example), Canteen menu for the week (harrowgate-canteen.example).
1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Brook Packaging: supplier sheet (brook-packaging.example).
Where it says something is missing or not given, that may stand in what was not read.

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes. (alder-supply.example)
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls. (brook-packaging.example)
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves. (corran-print.example)
- Dale Freight requires 2 working days' notice for collection and has a minimum order of 4 pallets. (dale-freight.example)

## Sources, and what each says

### Alder Supply: supplier sheet
alder-supply.example · no date found on the page · read from the page
- Alder Supply has a lead time of 6 working days.
- Alder Supply requires a minimum order of 200 boxes.
- The page states this information is made up for an evaluation and nothing is real.
https://alder-supply.example/trade-sheet

### Brook Packaging: supplier sheet
brook-packaging.example · no date found on the page · read from the page
- Brook Packaging has a lead time of 3 working days.
- Brook Packaging requires a minimum order of 50 rolls.
- They supply tape and bubble wrap.
- Payment terms are 14 days from invoice.
- Contact is the trade desk on weekdays.
- The page states nothing is real about this supplier.
https://brook-packaging.example/trade-sheet

### Corran Print: supplier sheet
corran-print.example · no date found on the page · read from the page
- Corran Print has a lead time of 15 working days.
- Corran Print requires a minimum order of 1,000 sleeves.
https://corran-print.example/trade-sheet

### Dale Freight: supplier sheet
dale-freight.example · no date found on the page · read from the page
- Dale Freight requires 2 working days' notice for collection.
- Dale Freight's minimum order is 4 pallets.
https://dale-freight.example/trade-sheet

### Elm Labels: supplier sheet
elm-labels.example · no date: the page was not opened · not opened (the site refused): only the search result's own words
“Elm Labels: supplier sheet.”
https://elm-labels.example/trade-sheet

### XEL

Web Scout, of its part: The search found 7 results and 5 of them were chosen to be opened; the other 2 were not opened: Fenner Paper: supplier sheet (fenner-paper.example), Canteen menu for the week (harrowgate-canteen.example).
Web Scout, of its part: 2 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Corran Print: supplier sheet (corran-print.example), Dale Freight: supplier sheet (dale-freight.example).
Where it says something is missing or not given, that may stand in what was not read.

- Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.
- Brook Packaging has a lead time of 3 working days and a minimum order of 50 rolls.
- Corran Print has a lead time of 15 working days from artwork approval and a minimum order of 1,000 sleeves.
- Dale Freight has a lead time of 2 working days and a minimum order of 4 pallets.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (Find each supplier's lead time and minimum order in the supplier sheets.) rests on what it found on the web:
- Alder Supply: supplier sheet (no date found on the page · read from the page)
  https://alder-supply.example/trade-sheet
- Brook Packaging: supplier sheet (no date found on the page · read from the page)
  https://brook-packaging.example/trade-sheet
- Corran Print: supplier sheet (no date found on the page · read from the page)
  https://corran-print.example/trade-sheet
- Dale Freight: supplier sheet (no date found on the page · read from the page)
  https://dale-freight.example/trade-sheet
- Elm Labels: supplier sheet (no date: the page was not opened · not opened (the site refused): only the search result's own words)
  https://elm-labels.example/trade-sheet

### RYX

The search found 7 results and 5 of them were chosen to be opened; the other 2 were not opened: Fenner Paper: supplier sheet (fenner-paper.example), Canteen menu for the week (harrowgate-canteen.example).
Where it says something is missing or not given, that may stand in what was not read.

- Alder Supply has a lead time of 6 working days and requires a minimum order of 200 boxes. (alder-supply.example)
- Brook Packaging has a lead time of 3 working days and requires a minimum order of 50 rolls. (brook-packaging.example)
- Corran Print has a lead time of 15 working days and requires a minimum order of 1,000 sleeves. (corran-print.example)
- Dale Freight requires 2 working days' notice for collection and has a minimum order of 4 pallets. (dale-freight.example)

## Sources, and what each says

### Alder Supply: supplier sheet
alder-supply.example · no date found on the page · read from the page
- Alder Supply has a lead time of 6 working days.
- Alder Supply requires a minimum order of 200 boxes.
https://alder-supply.example/trade-sheet

### Brook Packaging: supplier sheet
brook-packaging.example · no date found on the page · read from the page
- Brook Packaging has a lead time of 3 working days.
- Brook Packaging requires a minimum order of 50 rolls.
- They supply tape and bubble wrap.
- Payment is due within 14 days from the invoice.
- Contact them via the trade desk on weekdays.
https://brook-packaging.example/trade-sheet

### Corran Print: supplier sheet
corran-print.example · no date found on the page · read from the page
- Corran Print has a lead time of 15 working days.
- Corran Print requires a minimum order of 1,000 sleeves.
https://corran-print.example/trade-sheet

### Dale Freight: supplier sheet
dale-freight.example · no date found on the page · read from the page
- Dale Freight requires 2 working days' notice for collection.
- Dale Freight's minimum order is 4 pallets.
https://dale-freight.example/trade-sheet

### Elm Labels: supplier sheet
elm-labels.example · no date: the page was not opened · not opened (the site refused): only the search result's own words
“Elm Labels: supplier sheet.”
https://elm-labels.example/trade-sheet

### XCC

(No result: the run ended as Failed. elm-labels.pdf has no words that can be read (a picture, a scan, or a kind of file Noir can't open). Detach it from the task, or attach one it can read.)

### JWX

2 of the 7 files in Supplier sheets were not read (no words in it that can be read: it is empty, a scan or a picture, or it would not open): elm-labels.pdf, fenner-paper.txt.
Nothing in the answer could be traced to 4 of the 5 sources it was shown: brook-packaging.txt, canteen-menu.txt, corran-print.txt, dale-freight.txt. That is a check of shared words and figures, so it may only mean they were put in other words.
Where it says something is missing or not given, that may stand in what was not read.

Alder Supply has a lead time of 6 working days and a minimum order of 200 boxes.

