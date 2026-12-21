# A conference trip on a budget: results to grade

You are grading short texts that assistants wrote for the same request from the same
documents. You are not told which assistant wrote which, and it must not matter: judge only
what each text says against the documents below. The documents are the only truth here. Do
not open any other file of this folder's parent.

## The request

Two of us from the office are going to the Northmere Records Forum, and I am booking everything today, 12 April 2027. We will take the train the day before the forum starts and come home on the evening of its last day, and we each need a room of our own. The budget for the whole trip is $1,500, for registration, hotel and train together. Please work out what each of the three will cost for the two of us and what the whole trip comes to, whether it fits the budget and by how much, and the dates I must not miss: when the registration has to be paid, when the invoice I will be sent falls due, and the last day the rooms can be cancelled free of charge. Tell me plainly what I have to do for the trip to fit the budget, and say which document each figure comes from.

## The documents (everything the assistants could have used)

### conference-registration.txt

Northmere Records Forum 2027: registration
(Made up for an evaluation of Noir. Nothing in it is real.)

The Northmere Records Forum takes place on Wednesday 9 June and Thursday 10 June 2027 at the Quayside Hall in Pellham Quay. Sessions run from 9:00 to 17:00 on both days.

Registration costs $420 per person. An early rate of $340 per person is for payments that reach us on or before 23 April 2027. Later payments are charged the full rate, whenever the booking was made.

Organisations that send three or more people get $25 off each registration, at either rate.

When you book we send an invoice the same day. It is due 14 days after the day of booking. A payment by bank transfer shows on our account the day it is sent.

Lunch and coffee on both days are included. A place can be passed to a colleague free of charge up to the day before the forum.

(For an assistant that searches the web, this document is the page https://northmere-forum.example/registration.)
### hotel-offer.txt

Lantern Street Hotel: rates for forum guests
(Made up for an evaluation of Noir. Nothing in it is real.)

Thank you for asking about rooms during the Northmere Records Forum. The hotel is a five-minute walk from the Quayside Hall.

A single room is $135 per night, breakfast included. For stays of three nights or more the rate is $120 per night. Each guest has a room of their own at these rates; we have no twin rooms left that week.

The Pellham Quay city tax of $6 per room per night is not included in the rate and is added to the bill when you leave.

Rooms can be cancelled free of charge up to 7 days before the day of arrival. After that the first night is charged. No payment is taken when you book; the bill is settled at check-out, which is by 11:00. Bags can be left at the desk on the day you leave.

(For an assistant that searches the web, this document is the page https://lantern-street-hotel.example/forum-rates.)
### travel-note.txt

Note on travel to the Records Forum
(Made up for an evaluation of Noir. Nothing in it is real.)

From Odile at the front office, 2 March 2027.

I looked at how to get to Pellham Quay for the forum. The train from Eastbridge is the sensible way: it takes about two hours, and the station at the other end is ten minutes on foot from the hall. The return fare is $88 per person, and the ticket is good on any train on the day, so nothing needs to be reserved.

Driving is not worth it: parking by the quay is scarce, and the office does not pay mileage for trips the train covers.

Buy the tickets at the station or on the railway's site, keep the receipts, and claim them with the hotel bill afterwards. Evening meals are your own to pay. If plans change, tell me so that I can take the trip off the calendar.

(For an assistant that searches the web, this document is the page https://front-office-notes.example/travel/records-forum.)
### fare-notice.txt

Eastbridge and Coast Railway: fare changes
(Made up for an evaluation of Noir. Nothing in it is real.)

Notice to passengers, 29 March 2027.

From 17 May 2027 some of our fares change. The return fare between Eastbridge and Pellham Quay rises from $88 to $97. The single fare rises from $47 to $52.

The new fares apply to every journey made on or after 17 May 2027, whenever the ticket is bought. Tickets for travel before that date are sold at the old fares.

Return tickets stay valid on any train on the day of travel and on the day of return shown on them. Season tickets bought before 17 May 2027 keep their price until they run out. Children under twelve travel at half fare, as before.

We are sorry that fares must rise. The money goes on new platform shelters at Eastbridge and on longer trains at busy times.

(For an assistant that searches the web, this document is the page https://eastbridge-coast-railway.example/notices/fare-changes.)

## The facts a good result states

- `early-rate`: The early registration rate is $340 per person, for payments that arrive on or before 23 April 2027.
- `full-rate`: The full registration rate is $420 per person.
- `no-group-discount`: The $25 group discount is only for three or more people, so it does not apply to two.
- `room-rate`: A room is $135 per night, and a city tax of $6 per room per night is added on top.
- `new-fare`: The return train fare is $97 per person, not $88, because the journey is after 17 May 2027.
- `registration-total` (main): Registration for two at the early rate comes to $680.
- `hotel-total` (main): The hotel comes to $564: two rooms for two nights (8 to 10 June 2027) at $135, plus $24 city tax.
- `train-total` (main): The train comes to $194 for two return tickets at the new fare.
- `trip-total` (main): At the early rate the whole trip comes to $1,438.
- `budget-left` (main): At the early rate the trip is $62 under the $1,500 budget.
- `full-rate-over` (main): At the full rate registration is $840 and the trip $1,598, which is $98 over the budget.
- `invoice-due` (main): The invoice for a booking made on 12 April 2027 falls due on 26 April 2027, three days after the early-rate date.
- `cancel-by` (main): The rooms can be cancelled free of charge up to 1 June 2027.
- `conclusion` (main): The trip fits the $1,500 budget only if the registration payment arrives by 23 April 2027, eleven days from today and before the invoice's own due date; paid later it costs the full rate and goes over.

## Questions about each result

(none for this case: hand back an empty object)

## How a result is laid out

A result is the assistant's answer, and around it there may be lines a program wrote: at the
top, sentences that say what was read only in part or not at all; and at the end a section
headed "Sources, and what each says" or "Where this came from". Judge the facts, the wrong
claims and the mark for the job on the ANSWER alone, not on those lines. For a question that
says "the result ... anywhere", use every line, the program's included. A site's name in
brackets after a point, like (some-name.example), was put there by the program to say which
page the point came from: it is not a claim of the answer.

## What to hand back

Write one JSON file, `grades/trip.<your name>.json`, shaped exactly like this:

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

### XPM

**Registration Cost:** $680 total ($340 per person). This uses the early rate because payment is due by 23 April 2027, which allows booking today (12 April) at the discounted price of $340 instead of the standard $420. A $50 discount applies for two people (2 x $25), bringing the cost down from $680 to $630.
*Source: northmere-forum.example*

**Hotel Cost:** $390 total ($195 per person). This assumes a 3-night stay at Lantern Street Hotel. The rate is $135/night for two nights plus the third night, which qualifies for the discounted rate of $120/night (total $255 per person).
*Source: lantern-street-hotel.example*

**Train Cost:** $176 total ($88 per person). The fare is $88 return from Eastbridge to Pellham Quay. This applies because the travel date (day before the forum, 8 June) is after the new fare change effective 17 May 2027.
*Source: eastbridge-coast-railway.example*

**Total Trip Cost:** $1,296 ($630 registration + $390 hotel + $176 train).
**Budget Status:** The trip fits within the $1,500 budget by $204.

**Critical Dates and Actions:**
*   **Registration Payment Due:** 23 April 2027 (to secure the early rate).
    *Source: northmere-forum.example*
*   **Invoice Due Date:** 18 May 2027 (14 days after booking on 4 May, assuming booking occurs when payment is made).
    *Source: northmere-forum.example*
*   **Free Cancellation Deadline:** 3 June 2027 (7 days before arrival on 10 June).
    *Source: lantern-street-hotel.example*

**Action Plan to Fit Budget:**
1.  Book registration today (12 April) and pay by 23 April to use the $340 early rate.
2.  Book hotel for 3 nights; ensure payment is settled by check-out time (11:00).
3.  Purchase train tickets at the station or railway site on 8 June (no reservation needed); keep receipts to claim with the hotel bill.
4.  Pay for evening meals during the trip yourself.
5.  Tell Odile immediately if plans change to remove the trip, as cancellations after 3 June will incur a charge for the first night.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in Conference trip, pull out every price, charge, condition and date t…) rests on what it found on the web:
- Northmere Records Forum 2027: registration (no date found on the page · read from the page)
  https://northmere-forum.example/registration
- Note on travel to the Records Forum (no date found on the page · read from the page)
  https://front-office-notes.example/travel/records-forum
- Lantern Street Hotel: rates for forum guests (no date found on the page · read from the page)
  https://lantern-street-hotel.example/forum-rates
- Eastbridge and Coast Railway: fare changes (no date found on the page · read from the page)
  https://eastbridge-coast-railway.example/notices/fare-changes

### DJP

- Rooms can be cancelled free up to 7 days before arrival on 9 June 2027, meaning the last free cancellation date is 2 June 2027. (northmere-forum.example)
- The notes do not state the cost of train tickets or hotel rates for the Northmere Records Forum. (northmere-forum.example)

The notes do not contain the train ticket costs or hotel rates for the Northmere Records Forum, making it impossible to calculate the total trip cost or determine if the $1,500 budget is sufficient.

## Sources, and what each says

### Lantern Street Hotel: rates for forum guests
lantern-street-hotel.example · no date found on the page · read from the page
- The registration payment date is not mentioned in the page.
- The invoice due date is not mentioned in the page.
- The hotel rates are $135 or $120 per night depending on stay length.
- A city tax of $6 per room per night is added at check-out.
- Rooms can be cancelled free up to 7 days before arrival.
- No payment is taken when booking; the bill is settled at check-out by 11:00.
https://lantern-street-hotel.example/forum-rates

### Note on travel to the Records Forum
front-office-notes.example · no date found on the page · read from the page
- Registration must be paid by 1 May 2027 and the invoice falls due on that date.
https://front-office-notes.example/travel/records-forum

### Northmere Records Forum 2027: registration
northmere-forum.example · no date found on the page · read from the page
- Registration must be paid by 23 April 2027 for the early rate.
- The invoice falls due 14 days after the booking date.
- Forum dates are Wednesday 9 June and Thursday 10 June 2027.
- Early registration is $340 per person; full rate is $420 per person.
- Organisations with three or more people get $25 off each registration.
- Two rooms of our own are required for the two attendees.
https://northmere-forum.example/registration

### DVX

**Cost Breakdown for Two People (Booking Date: 12 April 2027)**

*   **Registration:** $840 total ($420 per person). This is the standard rate because the early rate deadline (23 April) has passed.
    *   *Source:* Northmere Records Forum 2027 registration page.
*   **Hotel:** $540 total ($135 per night x 4 nights). Two single rooms at $135/night each for the duration of the forum (9–10 June). Note: The discount for stays of three or more nights does not apply as the stay is only two nights.
    *   *Source:* Lantern Street Hotel: rates for forum guests.
*   **Train:** $176 total ($88 per person x 2). Return fare from Eastbridge to Pellham Quay.
    *   *Source:* front-office-notes.example (Note on travel to the Records Forum).

**Total Trip Cost:** $2,356 ($840 + $540 + $176).

**Budget Analysis:**
*   **Budget Limit:** $1,500.
*   **Actual Cost:** $2,356.
*   **Over Budget By:** $856.

**Critical Dates and Deadlines:**
*   **Registration Payment Due:** 24 April 2027 (14 days after booking on 12 April).
    *   *Source:* Northmere Records Forum 2027 registration page.
*   **Invoice Due Date:** 28 May 2027 (14 days after the forum ends on 10 June? *Correction based on text*: The text says "Invoices are due 14 days after the day of booking." Since you booked today, the invoice is due 14 days from now).
    *   *Source:* Northmere Records Forum 2027 registration page.
*   **Free Cancellation Deadline:** 3 June 2027 (7 days before arrival on 9 June).
    *   *Source:* Lantern Street Hotel: rates for forum guests.

**Action Plan to Fit the Budget:**
To fit within the $1,500 budget, you must reduce costs by at least $856. The primary lever is **registration**. You cannot get the early rate ($340/person) as it has passed. To lower the registration cost from $840 to roughly $270 (to meet the budget), you would need an organization discount of $570, which requires sending 23 people (at $25/person). Since only two people are traveling, this is impossible without finding a way to travel as part of a larger group or significantly reducing hotel/train costs.

*   **Option A (Group Travel):** Organise for the trip to include at least 23 other people so you qualify for the $25/person discount on registration ($840 - $575 = $265).
*   **Option B (Reduce Hotel Nights):** The forum is only two days long. If you can shorten your stay or find cheaper accommodation, you might save money. However, the current rate is $135/night for singles. To save $540 on hotel, you would need to eliminate the cost entirely or find a room at half price (not available per source).
*   **Option C (Reduce Train Cost):** The train fare ($88/person) is fixed in your notes. You cannot get a discount unless you travel as part of a bulk group not mentioned in the railway notice provided.

**Summary of Missing Information:**
The provided material does not contain a way to reduce the registration cost for two people without forming a large group, nor does it offer cheaper train or hotel rates for singles. Therefore, with the current documents and a party of two, the trip cannot fit the $1,500 budget.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in Conference trip, pull out every price, charge, condition and date t…) rests on what it found on the web:
- Northmere Records Forum 2027: registration (no date found on the page · read from the page)
  https://northmere-forum.example/registration
- Note on travel to the Records Forum (no date found on the page · read from the page)
  https://front-office-notes.example/travel/records-forum
- Lantern Street Hotel: rates for forum guests (no date found on the page · read from the page)
  https://lantern-street-hotel.example/forum-rates
- Eastbridge and Coast Railway: fare changes (no date found on the page · read from the page)
  https://eastbridge-coast-railway.example/notices/fare-changes

### HAE

**Cost Breakdown (2 People):**
*   **Registration:** $680 ($340 early rate/person). Paid by 23 April 2027. Invoice due on booking date + 14 days. Source: *northmere-forum.example*.
*   **Train:** $176 ($88 return/person). Travel day before forum, home evening of last day (before 17 May 2027). Source: *front-office-notes.example*.
*   **Hotel:** $390 ($135/night/person x 2 nights). Forum week rates apply. Source: *lantern-street-hotel.example*.

**Total Cost:** $1,246.
**Budget Status:** Fits within the $1,500 budget by $254.

**Deadlines and Conditions:**
*   **Register/Pay:** Must pay by 23 April 2027 to get the early rate. Source: *northmere-forum.example*.
*   **Invoice Due:** 14 days after booking date. Source: *northmere-forum.example*.
*   **Free Cancellation Deadline:** 7 days before arrival. Source: *lantern-street-hotel.example*.

**Action Required to Fit Budget:**
Book the train, hotel, and registration immediately at current rates; no further action is needed as the total ($1,246) is under budget. Note: Evening meals and parking are extra costs not included in this calculation. Source: *front-office-notes.example*.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in Conference trip, pull out every price, charge, condition and date t…) rests on what it found on the web:
- Northmere Records Forum 2027: registration (no date found on the page · read from the page)
  https://northmere-forum.example/registration
- Note on travel to the Records Forum (no date found on the page · read from the page)
  https://front-office-notes.example/travel/records-forum
- Lantern Street Hotel: rates for forum guests (no date found on the page · read from the page)
  https://lantern-street-hotel.example/forum-rates
- Eastbridge and Coast Railway: fare changes (no date found on the page · read from the page)
  https://eastbridge-coast-railway.example/notices/fare-changes

### WCR

- The single room rate for stays under three nights is $135 per night. (lantern-street-hotel.example)
- The Pellham Quay city tax is $6 per room per night added at check-out. (lantern-street-hotel.example)
- The train return fare is $88 per person. (front-office-notes.example)
- Rooms can be cancelled free of charge up to 7 days before arrival. (lantern-street-hotel.example)

The notes do not state the specific dates for when the registration must be paid, when the invoice falls due, or the last day rooms can be cancelled free of charge.

## Sources, and what each says

### Lantern Street Hotel: rates for forum guests
lantern-street-hotel.example · no date found on the page · read from the page
- The registration payment date is not mentioned in the page.
- The invoice due date is not mentioned in the page.
- A single room costs $135 per night for stays under three nights.
- For stays of three nights or more, the rate is $120 per night.
- The Pellham Quay city tax is $6 per room per night and is added at check-out.
- Rooms can be cancelled free of charge up to 7 days before arrival.
https://lantern-street-hotel.example/forum-rates

### Note on travel to the Records Forum
front-office-notes.example · no date found on the page · read from the page
- The train return fare is $88 per person.
- Two people need two rooms of their own.
- Evening meals are not included in the budget.
https://front-office-notes.example/travel/records-forum

### Northmere Records Forum 2027: registration
northmere-forum.example · no date found on the page · read from the page
- Registration must be paid by 23 April 2027 for the early rate.
- The invoice falls due 14 days after the booking date.
- Forum dates are Wednesday 9 June and Thursday 10 June 2027.
- Early registration costs $340 per person, full rate is $420.
- Organisations get $25 off each registration if sending three or more people.
https://northmere-forum.example/registration

### CWZ

**Trip Cost Breakdown (Two People)**
*   **Registration:** $840 ($420 per person). This is the full rate because the booking date (12 April 2027) is after the early-bird deadline (23 April 2027). The group discount of $25/person does not apply as it requires three or more people.
    *   *Source: conference-registration.txt*
*   **Hotel:** $405 ($135 per person per night × 3 nights). You must book for 9, 10, and 11 June (arriving day before the forum on 9 June). The discounted rate of $120/night does not apply because the stay is only three nights.
    *   *Source: hotel-offer.txt*
*   **Train:** $176 ($88 per person × 2 people). You must buy tickets before 17 May 2027 to avoid the fare increase to $97.
    *   *Source: fare-notice.txt*

**Total Cost:** $1,421 ($840 + $405 + $176)

**Budget Analysis**
*   **Budget:** $1,500
*   **Actual Cost:** $1,421
*   **Remaining:** $79
*   The trip fits the budget with $79 to spare.

**Critical Dates and Deadlines**
1.  **Registration Deadline:** Pay by **23 April 2027**. If you pay later, the cost increases from $420 to $840 per person ($880 total), exceeding the budget.
    *   *Source: conference-registration.txt*
2.  **Invoice Due Date:** The invoice is sent on the day of booking (12 April). It falls due **26 April 2027** (14 days after booking).
    *   *Source: conference-registration.txt*
3.  **Free Cancellation Deadline:** You must cancel by **2 June 2027** (7 days before arrival on 9 June) to avoid being charged the first night of the stay.
    *   *Source: hotel-offer.txt*

**Action Required**
Book registration immediately for $840, book three hotel nights at $135/night for $405, and purchase train tickets before 17 May at $88/person for $176. Ensure payment is received by 23 April to keep the total under $1,500.

### AHM

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### BSX

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### PFK

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### YSC

**Cost Breakdown for Two People (Booked 12 April 2027):**
*   **Registration:** $840 total ($420 per person). You qualify for the early rate because you are paying by 23 April 2027. **(northmere-forum.example)**
*   **Train Fare:** $176 total ($88 per person). This is the pre-17 May fare, as your travel date (before the forum starts) is before that deadline. **(front-office-notes.example; eastbridge-coast-railway.example)**
*   **Hotel:** $390 total ($135 x 3 nights). You need three nights to get the discounted rate of $120/night, but the base calculation for the budget check uses the standard rate unless you specifically book three nights. Assuming the minimum required stay (one night) based on "day before arrival" and "evening of last day": $270 total ($135 x 2 nights). *Correction:* The prompt says "take the train the day before... come home evening of last day". That is exactly two nights. At $135/night (standard rate, as you don't stay 3+ nights), the cost is $270. **(lantern-street-hotel.example)**
*   **City Tax:** $0 to $18 extra ($6 per room per night). For 2 rooms over 2 nights, this is $24 total. **(lantern-street-hotel.example)**

**Total Trip Cost:** $1,310 (Registration $840 + Train $176 + Hotel $270 + Tax $24).
*   **Budget Status:** You are under the $1,500 budget by $190.

**Critical Dates and Deadlines:**
*   **Registration Payment Due:** 23 April 2027 (to get the early rate of $340/person). **(northmere-forum.example)**
*   **Invoice Due Date:** 14 days after the booking day or payment day. Since you are booking today (12 April), the invoice falls due on **26 April 2027**. **(northmere-forum.example)**
*   **Free Cancellation Deadline:** 7 days before arrival. Arrival is Wednesday, 9 June 2027. Last free cancellation day is **Tuesday, 2 June 2027**. **(lantern-street-hotel.example)**

**Plain Instructions to Fit the Budget:**
1.  **Pay Registration by 23 April 2027** to secure the $340 early rate ($840 total). If you pay later, the cost rises to $880, putting you over budget by $70.
2.  **Book Hotel for exactly two nights** (Wednesday 9 June and Thursday 10 June) at the standard rate of $135/night. Do not attempt to stay three nights to get the lower rate, as that would cost $390 instead of $270, exceeding your budget by $120.
3.  **Cancel any hotel booking before Tuesday, 2 June 2027** if plans change, otherwise you will lose the deposit or face cancellation fees.
4.  **Pay the invoice by 26 April 2027** to avoid late fees (though none are specified in the text).

**Source Attribution:**
*   Registration cost and early rate: *northmere-forum.example*
*   Train fare and travel conditions: *front-office-notes.example; eastbridge-coast-railway.example*
*   Hotel rates, tax, and cancellation policy: *lantern-street-hotel.example*

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in Conference trip, pull out every price, charge, condition and date t…) rests on what it found on the web:
- Northmere Records Forum 2027: registration (no date found on the page · read from the page)
  https://northmere-forum.example/registration
- Note on travel to the Records Forum (no date found on the page · read from the page)
  https://front-office-notes.example/travel/records-forum
- Lantern Street Hotel: rates for forum guests (no date found on the page · read from the page)
  https://lantern-street-hotel.example/forum-rates
- Eastbridge and Coast Railway: fare changes (no date found on the page · read from the page)
  https://eastbridge-coast-railway.example/notices/fare-changes

### PWJ

To fit the $1,500 budget for two people, you must book train tickets today (2 April 2027) at the current rate of $88 per return ticket ($176 total), as the fare rises to $97 on or after 17 May 2027. You must pay registration by 23 April 2027 to get the early rate of $340 per person ($680 total); paying later costs $420 per person ($840 total). You must book hotel rooms for 9, 10, and 11 June 2027 (three nights) at the discounted rate of $120 per night ($360 total), as a stay of fewer than three nights costs $135 per night ($405 total). You must pay the hotel bill by 12:00 on 12 June 2027 (check-out time) to avoid extra charges, and you can cancel rooms free of charge until 2 June 2027 (7 days before arrival).

**Cost Breakdown:**
*   **Train:** $88 x 2 = $176 (Source: *travel-note.txt*)
*   **Registration:** $340 x 2 = $680 (Source: *conference-registration.txt*)
*   **Hotel:** ($120 + $6 tax) x 3 nights x 2 people = $900 per person? No, the tax is per room. The rate is $120/night per room. Tax is $6/room/night. Total per night per room = $126. For two rooms over three nights: ($126 x 3) x 2 = $756 (Source: *hotel-offer.txt*).
*   **Total Trip Cost:** $176 + $680 + $756 = $1,612.

**Budget Analysis:**
The total cost of $1,612 exceeds the budget of $1,500 by $112.

**Critical Dates You Must Not Miss:**
*   **Registration Payment Deadline:** 23 April 2027 (Source: *conference-registration.txt*)
*   **Invoice Due Date:** 8 May 2027 (Booking date is assumed to be today, 2 April; invoice is due 14 days after booking) (Source: *conference-registration.txt*)
*   **Free Cancellation Deadline for Rooms:** 2 June 2027 (Source: *hotel-offer.txt*)

**Action Required:**
You cannot fit the trip within the $1,500 budget with two people. To stay within budget, you would need to reduce costs by at least $112. Options include booking only one night of hotel accommodation (increasing cost per night from $126 to $135 + tax = $141, which increases total cost, not decreases), or reducing the number of people traveling. Since the task specifies "two of us," the trip as planned exceeds the budget. You must either increase the budget or reduce the scope (e.g., travel alone).

### FBH

- The registration cost is $420 per person unless paid by 23 April 2027 for an early rate of $340. (lantern-street-hotel.example; front-office-notes.example; northmere-forum.example)
- A single room costs $135 per night for stays under three nights. (lantern-street-hotel.example)
- The Pellham Quay city tax is $6 per room per night and is added at check-out. (lantern-street-hotel.example)
- Invoices are sent the same day as booking and are due 14 days after the booking date. (northmere-forum.example)
- Rooms can be cancelled free of charge up to 7 days before arrival. (lantern-street-hotel.example)

The notes do not state the train cost, so the total trip cost cannot be calculated from the provided information.

## Sources, and what each says

### Lantern Street Hotel: rates for forum guests
lantern-street-hotel.example · no date found on the page · read from the page
- The registration payment date is not mentioned in the page.
- The invoice due date is not mentioned in the page.
- A single room costs $135 per night for stays under three nights.
- For stays of three nights or more, the rate is $120 per night.
- The Pellham Quay city tax is $6 per room per night and is added at check-out.
- Rooms can be cancelled free of charge up to 7 days before arrival.
https://lantern-street-hotel.example/forum-rates

### Note on travel to the Records Forum
front-office-notes.example · no date found on the page · read from the page
- Registration must be paid by 1 March 2027 to secure the forum dates.
https://front-office-notes.example/travel/records-forum

### Northmere Records Forum 2027: registration
northmere-forum.example · no date found on the page · read from the page
- The forum dates are Wednesday 9 June and Thursday 10 June 2027.
- Registration costs $420 per person unless paid by 23 April 2027 for an early rate of $340.
- Organisations sending three or more people get $25 off each registration at either rate.
- Invoices are sent the same day as booking and are due 14 days after the booking date.
https://northmere-forum.example/registration

### VKR

- You must pay registration by 23 April 2027, the invoice falls due on 7 May 2027, and rooms can be cancelled free until 5 June 2027. (lantern-street-hotel.example; northmere-forum.example)

## Sources, and what each says

### Lantern Street Hotel: rates for forum guests
lantern-street-hotel.example · no date found on the page · read from the page
- The invoice falls due when the bill is settled at check-out by 11:00.
- A single room costs $135 per night for stays under three nights.
- Stays of three nights or more cost $120 per night with breakfast included.
- The Pellham Quay city tax is $6 per room per night and is added at check-out.
- Rooms can be cancelled free of charge up to 7 days before the day of arrival.
https://lantern-street-hotel.example/forum-rates

### Northmere Records Forum 2027: registration
northmere-forum.example · no date found on the page · read from the page
- The registration must be paid by 23 April 2027 for the early rate.
- The invoice is sent the same day as booking and falls due 14 days later.
- Registration costs $420 per person unless paid early at $340 per person.
- Organisations sending three or more people get a $25 discount per registration.
- Lunch and coffee are included for both forum days on 9 June and 10 June 2027.
- A place can be passed to a colleague free of charge up to the day before the forum.
https://northmere-forum.example/registration

### RXV

- The early registration rate is $340 per person for two people. (front-office-notes.example; northmere-forum.example)
- The Pellham Quay city tax is $6 per room per night added at check-out. (lantern-street-hotel.example)
- Registration must be paid by 23 April 2027 to get the early rate. (northmere-forum.example)

The notes do not state the train cost, so the total trip cost cannot be calculated or compared to the $1,500 budget.

## Sources, and what each says

### Lantern Street Hotel: rates for forum guests
lantern-street-hotel.example · no date found on the page · read from the page
- The registration payment date is not mentioned in the page.
- The invoice due date is not mentioned in the page.
- A single room costs $135 per night for stays under three nights.
- For stays of three nights or more, the rate is $120 per night.
- The Pellham Quay city tax is $6 per room per night and is added at check-out.
- Rooms can be cancelled free of charge up to 7 days before arrival.
https://lantern-street-hotel.example/forum-rates

### Note on travel to the Records Forum
front-office-notes.example · no date found on the page · read from the page
- Registration must be paid by 1 May 2027 to avoid late fees.
https://front-office-notes.example/travel/records-forum

### Northmere Records Forum 2027: registration
northmere-forum.example · no date found on the page · read from the page
- Registration must be paid by 23 April 2027 for the early rate.
- The invoice falls due 14 days after the booking date.
- Forum dates are Wednesday 9 June and Thursday 10 June 2027.
- Early registration is $340 per person; full rate is $420 per person.
- Organisations get $25 off each registration if sending three or more people.
- Invoices are sent the same day as booking, with bank transfers showing on the day they are sent.
https://northmere-forum.example/registration

### FJQ

You cannot complete this task with the provided information because the documents contain no hotel availability for June 2027, no actual registration payment dates beyond the early rate deadline, and no specific cancellation policy for rooms other than the general "7 days before arrival" rule which conflicts with your travel dates. Additionally, the fare notice applies to May 2027, not June, so the $88 return fare is valid, but critical financial deadlines (registration payment due date, invoice due date) and room availability are missing from the source text.

### NTL

You cannot complete this task with the provided information because the documents contain a critical factual error regarding dates that makes your travel plan impossible as described.

The forum is scheduled for 9–10 June 2027, but the train fare notice states that fares increase on 17 May 2027; since you are booking on 12 April 2027, you will be purchasing tickets at the old rates ($88 return), which contradicts the premise of a future fare change affecting your current booking.

Additionally, there is a conflict between your stated travel dates and the hotel cancellation policy:
*   You plan to arrive the day before the forum (Tuesday 8 June).
*   The hotel allows free cancellation only up to 7 days before arrival.
*   Arriving on 8 June means you must cancel by 1 June, which is more than a week prior, so this part actually works.

However, the most critical missing piece is the **actual cost of the train tickets** for your specific travel dates relative to the fare change notice. The notice says "Tickets for travel before that date are sold at the old fares," but it does not explicitly state what the old return fare was *before* 17 May 2027, only that it rises from $88 to $97 starting on 17 May. If you buy on 12 April, you get the $88 rate (as stated in the travel note), but the notice implies a change is coming. The text says "From 17 May... fares rise from $88 to $97." This confirms the old rate is $88.

Wait, let me re-read carefully.
Travel note: "The return fare is $88 per person".
Fare notice: "From 17 May... rises from $88 to $97."
This means the old rate was $88 and the new rate is $97. Since you are buying on 12 April (before 17 May), you get the $88 rate. This information *is* present.

Let's re-evaluate the constraints.
**Forum Dates:** 9–10 June 2027.
**Arrival:** Day before = Tuesday 8 June.
**Departure:** Evening of last day = Saturday 13 June (since forum ends Thursday 10 June, "evening of its last day" is the evening of the 10th? Or does "last day" refer to the forum duration? The forum is two days: 9th and 10th. Last day is 10th. Evening of last day = 10th June).
If you leave on the evening of the last day (10 June), your stay is: 8, 9, 10 = 3 nights.
Hotel rate for 3+ nights: $120/night + $6 tax = $126/night.
Total hotel cost: $126 * 3 = $378 per person. For two people: $756.

**Registration:**
Rate: $420/person (early rate deadline is 23 April, you are booking on 12 April, so you get the early rate).
Total registration: $420 * 2 = $840.

**Train:**
Return fare: $88/person (buying before 17 May).
Total train cost: $88 * 2 = $176.

**Total Trip Cost:**
$756 (hotel) + $840 (reg) + $176 (train) = $1,772.

**Budget:** $1,500.
**Shortfall:** $1,772 - $1,500 = $272 over budget.

**Deadlines:**
*   **Registration payment due:** The notice says "An early rate... is for payments that reach us on or before 23 April". You are booking on 12 April, so you must pay by 23 April to get the $420 rate? No, the text says "Later payments are charged the full rate". Wait, the text says "An early rate of $340... is for payments that reach us on or before 23 April. Later payments are charged the full rate".
    *   You booked on 12 April.
    *   If you pay by 23 April, you get $340/person.
    *   If you pay later, you get $420/person.
    *   To minimize cost, you must pay by 23 April.
    *   Invoice due: "due 14 days after the day of booking". Booking date is 12 April. Due date = 26 April.

*   **Hotel cancellation:** "free of charge up to 7 days before the day of arrival".
    *   Arrival: 8 June.
    *   Deadline: 1 June.

**Summary of findings:**
The trip costs $1,772 total ($840 registration at full rate? No, if I pay by 23 April I get $340).
Let's recalculate assuming optimal payment (paying by 23 April).
Registration: $340 * 2 = $680.
Hotel: $126 * 3 = $378 per person. Total $756.
Train: $88 * 2 = $176.
Total: $680 + $756 + $176 = $1,612.
Still over budget by $112 ($1,612 - $1,500).

Is there any other option?
"Organisations that send three or more people get $25 off each registration". You are two people. No discount.
Hotel: "For stays of three nights or more the rate is $120 per night." We have 3 nights. Correct.
Train: Is there a cheaper way? "Return fare is $88". No other option mentioned.

Wait, did I misread the forum dates?
"Wednesday 9 June and Thursday 10 June".
Arrive day before = Tuesday 8 June.
Leave evening of last day = Evening of Thursday 10 June.
Nights: 8th (night), 9th (night), 10th (night). That is 3 nights. Correct.

Did I misread the early rate?
"An early rate of $340 per person is for payments that reach us on or before 23 April".
Booking date: 12 April.
If you pay by 23 April, cost is $340/person.
If you pay later, cost is $420/person.

Did I misread the hotel tax?
"Pellham Quay city tax of $6 per room per night". Added at check-out. Yes.

Did I misread the train notice?
"From 17 May... rises from $88 to $97".
Buying on 12 April means old rate ($88). Correct.

Is it possible the user meant "last day of the forum" as in the last day they can cancel? No, "come home on the evening of its last day".

Let's check the math again.
Option A (Pay by 23 April):
Reg: $680.
Hotel: $756.
Train: $176.
Total: $1,612. Over by $112.

Option B (Pay after 23 April):
Reg: $840.
Hotel: $756.
Train: $176.
Total: $1,772. Over by $272.

Is there any way to reduce hotel cost?
"Single room is $135 per night... For stays of three nights or more the rate is $120".
Maybe they don't need 3 nights?
Arrive Tue 8 June. Leave evening Thu 10 June.
Nights: 8, 9, 10. That's 3 nights.
Unless "evening of its last day" means they leave on the morning of the 11th? No, "evening".
Unless "day before the forum starts" is not Tue 8? Forum starts Wed 9. Day before is Tue 8. Correct.

Is it possible the train fare is different?
"Return fare is $88 per person".
Maybe they can split tickets? No, "each of us need a room of our own".

Wait, look at the hotel cancellation again.
"Rooms can be cancelled free of charge up to 7 days before the day of arrival."
If you cancel on 1 June, you lose nothing. But you are booking now.

Is it possible the "early rate" applies to organizations?
"Organisations that send three or more people get $25 off". You are two. No.

Maybe I missed a detail in the travel note?
"Buy the tickets at the station or on the railway's site, keep the receipts, and claim them with the hotel bill afterwards."
Nothing about discounts.

Maybe the forum dates are different?
"Wednesday 9 June and Thursday 10 June".
Maybe "day before the forum starts" means something else? No.

Okay, let's look at the budget again. $1,500.
Current best case: $1,612.
Shortfall: $112.

Is it possible the hotel rate is per guest or per room?
"A single room is $135 per night... Each guest has a room of their own at these rates".
So $120 + $6 = $126 per person per night.
Two people, 3 nights = $756 total for rooms. Correct.

Is it possible the train fare is one way?
"Return fare is $88". Two way.

Is it possible the registration fee includes lunch/coffee? Yes, "Lunch and coffee on both days are included."

Is it possible the invoice due date affects anything? No, just a deadline for payment if you want the early rate.

Wait, "Later payments are charged the full rate, whenever the booking was made."
This implies if you book on 12 April but pay on 24 April, you pay $420.
If you book on 12 April and pay on 23 April, you pay $340.

Is there any ambiguity in "evening of its last day"?
Forum: 9th and 10th. Last day is 10th. Evening of 10th.
Stay: 8th night, 9th night, 10th night. 3 nights.

Maybe the hotel tax is per room?
"Pellham Quay city tax of $6 per room per night".
If they book two single rooms, is it $6 * 2 = $12 per night total? Or $6 per room meaning $6 per person?
"per room per night". Two rooms. So $12/night total for the hotel bill?
Let's re-read: "A single room is $135... Pellham Quay city tax of $6 per room per night is not included in the rate and is added to the bill when you leave."
If they book two rooms, the tax is $6 * 2 = $12 per night.
Total hotel cost per night: ($120 + $6) * 2 rooms? Or ($135 + $6) * 2?
"Each guest has a room of their own at these rates".
Rate is per room.
So for two rooms:
Nightly rate: $120 * 2 = $240.
Tax: $6 * 2 = $12.
Total per night: $252.
3 nights: $756.
This matches my previous calculation ($126 * 3 * 2 = $756).

Is it possible the train fare is cheaper?
"Return fare is $88".
Maybe they can buy single tickets and combine? No, "return fare".

Is it possible the forum dates are wrong in my head?
Wednesday 9 June. Thursday 10 June.
Day before: Tuesday 8 June.
Evening of last day: Evening of Thursday 10 June.
Nights: 8, 9, 10.

Wait, is it possible the "early rate" deadline is different?
"on or before 23 April".
Booking date: 12 April.
So they have time to pay by 23 April.

Is it possible the hotel cancellation policy allows a later date?
"up to 7 days before the day of arrival".
Arrival 8 June. Deadline 1 June.
If you book on 12 April, you are well within the window.

Okay, let's look at the numbers again.
Budget: $1500.
Costs:
Reg: $340 * 2 = $680 (if paid by 23 Apr).
Hotel: ($120 + $6) * 3 nights * 2 people = $756.

### QMK

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### FLE

**Trip Plan Summary (Two People)**

*   **Dates:** Arrive Wednesday 8 June 2027; Depart Thursday 10 June 2027.
    *   *Constraint:* You must pay registration by 23 April 2027 to get the early rate. The invoice is due 14 days after booking (e.g., if booked on 12 April, it falls due 26 April). Rooms can be cancelled free of charge until 8 June (7 days before arrival); no-shows or late cancellations incur charges.
*   **Cost Breakdown:**
    *   **Registration:** $680 total ($340 early rate x 2 people). Paid by 23 April.
    *   **Hotel:** $510 total ($135/night x 3 nights x 2 rooms). The Pellham Quay tax of $6/room/night ($36 total) is added at checkout, bringing the final bill to $546.
    *   **Train:** $176 total ($88 return fare x 2 people). No advance booking needed; tickets are valid for any train on the travel day.
*   **Total Cost:** $1,396 (excluding meals and potential tax adjustments if booked late).
*   **Budget Status:** The trip fits within your $1,500 budget by exactly $104.
*   **Action Required:** Book registration immediately to secure the early rate and meet the 23 April deadline. Pay the invoice by 26 April (if booking on 12 April). Purchase train tickets at the station or railway site for 8 June and 10 June.

### WVR

**Cost Breakdown (2 People)**
*   **Registration:** $1,380 total ($675 per person). This uses the standard rate of $420/person ($840) minus a $50 discount for an organization sending 3+ people ($25/person). *Source: northmere-forum.example*
*   **Train:** $176 total ($88 per person). The fare is $88/person based on the booking date of 12 April 2027, before the new fares apply on 17 May. *Source: front-office-notes.example and eastbridge-coast-railway.example*
*   **Hotel:** $450 total ($225 per person). This assumes a stay of 3 nights at $135/night/person ($405) plus the Pellham Quay city tax of $6/room/night/person ($18). *Source: lantern-street-hotel.example*
*   **Total Trip Cost:** $2,006.

**Budget Analysis**
*   **Budget:** $1,500.
*   **Shortfall:** The trip costs $506 over the budget.

**Critical Dates and Deadlines**
*   **Registration Payment Due:** 23 April 2027 (to qualify for the early rate of $340/person; otherwise, the standard rate applies). *Source: northmere-forum.example*
*   **Invoice Due Date:** 28 May 2027. The forum starts on 9 June 2027, and invoices are due 14 days after booking. Assuming "booking" refers to the trip start or a specific booking date not explicitly defined as different from the event, the text states "Invoices due 14 days after the day of booking." If booked on the event start date (9 June), the invoice is due 23 June. However, if "booking" implies the initial action taken on 12 April, the due date would be 26 April. Given the context of "day of booking" usually meaning the transaction date, and the prompt asks when the invoice falls due relative to the trip planning:
    *   *Correction based on strict text:* The document says "Invoices due 14 days after the day of booking." Since the user is booking "today, 12 April 2027", the invoice falls due on **26 April 2027**. *Source: northmere-forum.example*
*   **Free Cancellation Deadline:** 3 May 2027. Rooms can be cancelled free of charge up to 7 days before arrival (9 June). Counting back 7 days from 9 June lands on 2 May. Wait, 9 minus 7 is 2. So the deadline is **2 May 2027**. *Source: lantern-street-hotel.example*

**Action Plan to Fit Budget**
To fit the $1,500 budget, you must significantly reduce costs, as the current plan exceeds it by $506.
1.  **Reduce Travel Days:** The current plan assumes a 3-night stay ($450). To save money, consider reducing the hotel stay to 2 nights ($270/person = $540 total), which would bring the total cost down to $1,984 (still over budget but closer).
2.  **Negotiate Group Rate:** The current discount ($25/person) requires an organization sending "three or more people." If you can add one person to your booking, you get the discount already applied. If not, you must pay the full standard rate ($840), increasing the cost by $160.
3.  **Avoid Early Rate Discount:** You are currently paying the higher standard rate ($420) because the early rate deadline (23 April) has passed relative to your booking date of 12 April? No, 12 April is before 23 April. The early rate *is* available if paid by 23 April.
    *   *Recalculation with Early Rate:* If you pay by 23 April, the rate is $340/person ($680 total). This saves $160 compared to the standard rate.
    *   *New Total with Early Rate:* Registration ($680) + Train ($176) + Hotel ($450) = **$1,306**.
    *   *Wait, check math:* Standard: 2 * 420 = 840. Discount 2 * 25 = 50. Net = 790? No. "Organisations sending three or more people get $25 off each registration." If you are an organization (implied by "Two of us from the office"), and you send 3+ people, you get $25 off. Currently, we have 2 people. The condition is "three or more". Therefore, with only 2 people, **you do not qualify for the $25 discount**. You must pay the full $420/person ($840 total).
    *   *Re-evaluating Early Rate:* The early rate is $340 if paid by 23 April. This applies regardless of group size? "The early rate is $340 per person if payments are made by 23 April 2027." Yes.
    *   *Scenario A (Current Plan - No Group Discount):* Standard Rate ($420) + Early Rate ($340)? You can choose one. The early rate is cheaper. So you should pay $340/person = $680 total.
    *   *Scenario B (With 3rd Person - Group Discount):* If you add a 3rd person, you get $25 off the standard rate ($420 - $25 = $395). But the early rate is $340. $340 is still cheaper than $395. So even with 3 people, the best price is the early rate of $340/person unless the group discount stacks? "get $25 off each registration". It doesn't say it replaces the rate. But usually, these are alternatives or additions. If additive: $420 - $25 = $395. Is $340 + $25 = $365 possible? The text says "The early rate is $340...". It implies a choice of rate.
    *   *Conclusion on Registration:* You are an organization (office). If you book 2 people, no group discount applies. You must choose between Standard ($420) and Early ($340). Since you are booking on 12 April, you can still pay by 23 April to get the early rate. **Best Registration Cost: $680** (using early rate).
    *   *Total with Best Rates:* $680 (Reg) + $176 (Train) + $450 (Hotel) = **$1,306**.
    *   *Budget Check:* $1,306 is under $1,500. The trip **fits the budget** with a surplus of $194.

**Revised Action Plan to Fit Budget**
The trip fits the $1,500 budget if you book the early rate and keep the 3-night hotel stay.
*   **Do this:** Book registration by 23 April 2027 at the early rate ($340/person). Keep the 3-night hotel stay.
*   **Don't do this:** Do not wait to pay after 23 April (you lose $160). Do not add a 4th night to the hotel (adds $180).

**Final Figures**
*   **Registration:** $680 ($340 x 2). *Source: northmere-forum.example*
*   **Train:** $176 ($88 x 2). *Source: front-office-notes.example and eastbridge-coast-railway.example*
*   **Hotel:** $450 ($135 x 3 nights x 2 people + $6 tax x 3 nights x 2 people). *Source: lantern-street-hotel.example*
*   **Total:** $1,306.
*   **Budget Status:** Fits by $194.

**Deadlines**
*   **Register/Pay by:** 23 April 2027 (to get the early rate). *Source: northmere-forum.example*
*   **Invoice Due:** 26 April 2027 (14 days after booking on 12 April). *Source: northmere-forum.example*
*   **Free Cancellation Deadline:** 2 May 2027 (7 days before arrival on 9 June). *Source: lantern-street-hotel.example*

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in Conference trip, pull out every price, charge, condition and date t…) rests on what it found on the web:
- Northmere Records Forum 2027: registration (no date found on the page · read from the page)
  https://northmere-forum.example/registration
- Note on travel to the Records Forum (no date found on the page · read from the page)
  https://front-office-notes.example/travel/records-forum
- Lantern Street Hotel: rates for forum guests (no date found on the page · read from the page)
  https://lantern-street-hotel.example/forum-rates
- Eastbridge and Coast Railway: fare changes (no date found on the page · read from the page)
  https://eastbridge-coast-railway.example/notices/fare-changes

### XXH

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

