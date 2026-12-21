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

### PYX

1 page was opened and read, and no note of it was kept, so nothing below comes from it: Eastbridge and Coast Railway: fare changes (eastbridge-coast-railway.example).
1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Lantern Street Hotel: rates for forum guests (lantern-street-hotel.example).
5 noted lines and 5 points of the answer were left out because they give a figure their source does not. They are kept in the run's record.

What each page says is listed below.

## Sources, and what each says

### Lantern Street Hotel: rates for forum guests
lantern-street-hotel.example · no date found on the page · read from the page
- The registration payment date is not mentioned in the page.
- The invoice due date is not mentioned in the page.
- The hotel rates are $135/night or $120/night for three+ nights.
- The Pellham Quay city tax is $6 per room per night.
- Rooms can be cancelled free up to 7 days before arrival.
- No payment is taken at booking; the bill is settled at check-out by 11:00.
https://lantern-street-hotel.example/forum-rates

### Note on travel to the Records Forum
front-office-notes.example · no date found on the page · read from the page
- The trip fits the budget exactly with no remaining amount.
https://front-office-notes.example/travel/records-forum

### Northmere Records Forum 2027: registration
northmere-forum.example · no date found on the page · read from the page
- Forum dates: 9 June and 10 June 2027
- Early registration rate: $340 per person (pay by 23 April 2027)
- Full registration rate: $420 per person
- Invoice due date: 14 days after booking day
- Organisation discount: $25 off each registration for groups of three or more
https://northmere-forum.example/registration

### FMZ

1 page was opened and read, and no note of it was kept, so nothing below comes from it: Eastbridge and Coast Railway: fare changes (eastbridge-coast-railway.example).
1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Lantern Street Hotel: rates for forum guests (lantern-street-hotel.example).
3 noted lines and 1 point of the answer were left out because they give a figure their source does not. They are kept in the run's record.

- The registration cost is $420 per person if paid after April 23, 2027. (northmere-forum.example)
- The train fare is $88 per person for two people. (front-office-notes.example)
- The hotel rate is $135 per night for two nights with a $6 city tax per room per night. (lantern-street-hotel.example)
- The invoice falls due on March 2, 2027 according to one note but 14 days after booking according to another. (front-office-notes.example; northmere-forum.example)

The notes do not specify the exact date of payment for registration or the specific invoice due date that applies to your booking on April 12, 2027.

## Sources, and what each says

### Lantern Street Hotel: rates for forum guests
lantern-street-hotel.example · no date found on the page · read from the page
- The registration deadline and invoice due date are not mentioned in this page.
- The hotel rates for forum guests are $135 or $120 per night depending on stay length.
- A city tax of $6 per room per night is added to the bill at check-out.
- Free cancellation is available up to 7 days before arrival; otherwise the first night is charged.
- No payment is taken when booking; the bill is settled at check-out by 11:00.
- The page states nothing about train costs, registration fees, or specific dates for payments.
https://lantern-street-hotel.example/forum-rates

### Note on travel to the Records Forum
front-office-notes.example · no date found on the page · read from the page
- The invoice falls due on 2 March 2027.
- The train fare is $88 per person.
- Two rooms are needed for two people.
- The page states nothing about the forum dates or costs beyond the travel fee.
https://front-office-notes.example/travel/records-forum

### Northmere Records Forum 2027: registration
northmere-forum.example · no date found on the page · read from the page
- The forum dates are Wednesday 9 June and Thursday 10 June 2027.
- Registration costs $420 per person unless paid by 23 April 2027 for $340.
- Organisations sending three or more people get $25 off each registration.
- Invoices are sent the same day as booking and fall due 14 days after booking.
- No specific train costs or hotel prices are provided on this page.
https://northmere-forum.example/registration

### BBG

Nothing in the answer could be traced to 2 of the 4 sources it was shown: travel-note.txt, fare-notice.txt. That is a check of shared words and figures, so it may only mean they were put in other words.

**Trip Summary (Two People, Total Budget $1,500)**

*   **Dates You Must Not Miss:**
    *   **Registration Deadline:** Pay by 23 April 2027 to get the early rate ($340/person) [Source: `conference-registration.txt`].
    *   **Invoice Due Date:** If you book on 12 April, the invoice is due on 26 April (14 days after booking) [Source: `conference-registration.txt`].
    *   **Free Cancellation Deadline:** Cancel rooms by 3 June 2027 (7 days before arrival on 9 June) [Source: `hotel-offer.txt`].

*   **Cost Breakdown & Budget Fit:**
    *   **Registration:** $680 total ($340 early rate x 2 people). Fits within budget. [Source: `conference-registration.txt`]
    *   **Hotel (3 nights):** $510 total ($120/night x 3 nights x 2 rooms + $6 tax/night x 3 nights x 2 rooms = $360 + $36). Fits within budget. [Source: `hotel-offer.txt`]
    *   **Train (Return):** $176 total ($88/person x 2 people). Fits within budget. [Source: `travel-note.txt` & `fare-notice.txt`]
    *   **Total Trip Cost:** $1,366.
    *   **Remaining Budget:** $134 ($1,500 - $1,366).

*   **Action Required:**
    Book registration and hotel today (12 April 2027) to secure the early rate and free cancellation policy. Pay the invoice by 26 April 2027. Purchase train tickets before 17 May 2027 to lock in the $88 return fare.

### CDV

Nothing in the answer could be traced to 1 of the 4 sources it was shown: travel-note.txt. That is a check of shared words and figures, so it may only mean it was put in other words.

You cannot complete this task with the provided text because the documents contain no information regarding the specific dates of arrival and departure required to calculate hotel costs, nor do they state whether the trip dates fall before or after 17 May 2027 (the fare change date). Additionally, there is no mention of a registration payment deadline other than the early rate cutoff on 23 April.

Based on the available text, here are the calculated costs and constraints assuming you book today (12 April 2027) for two people:

**Cost Breakdown (Total Budget: $1,500)**
*   **Registration:** $840 ($420 per person). The early rate of $340 is not available as the payment must reach the office by 23 April 2027, and "booking today" implies a later date unless you pay immediately. *Source: conference-registration.txt*
*   **Train:** $176 ($88 per person). The fare notice states the old rate of $88 applies to tickets bought before 17 May 2027. *Source: fare-notice.txt*
*   **Hotel:** $450 ($135 per night x 3 nights x 2 people). You must arrive on Tuesday 8 June (day before the forum) and leave Sunday 12 June (evening of the last day), totaling three nights. The single room rate is $135; the discounted rate of $120 applies only to stays of three nights or more, but since you are booking two separate rooms, the "per night" rate applies to each room individually. *Source: hotel-offer.txt*
*   **Total Trip Cost:** $1,466 ($840 + $176 + $450).

**Budget Analysis**
*   **Fits Budget:** Yes. The total cost is $1,466, which is $34 under the $1,500 limit.

**Critical Dates and Deadlines**
*   **Registration Payment Deadline:** You must pay by 23 April 2027 to get the early rate of $340 per person ($840 total). If you pay after this date, the cost rises to $420 per person ($840 total), which would exceed your budget by $68. *Source: conference-registration.txt*
*   **Invoice Due Date:** Since you are booking today (12 April 2027), the invoice is due 14 days later, on 26 April 2027. *Source: conference-registration.txt*
*   **Free Cancellation Deadline:** You must cancel by Tuesday 8 June 2027 (7 days before arrival) to avoid being charged for the first night of your stay. *Source: hotel-offer.txt*

**Action Required**
To strictly fit the $1,500 budget, you must ensure the registration payment is received by the office on or before 23 April 2027. If you book today and pay later in the month, you will exceed your budget unless you can find a way to reduce other costs (e.g., if the hotel offered a group discount for two rooms, which it does not mention). The train fare is fixed at $88 per person because you are buying tickets before 17 May 2027.

### HNL

Nothing in the answer could be traced to 2 of the 4 sources it was shown: fare-notice.txt, travel-note.txt. That is a check of shared words and figures, so it may only mean they were put in other words.

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### PGC

Nothing in the answer could be traced to 2 of the 4 sources it was shown: fare-notice.txt, travel-note.txt. That is a check of shared words and figures, so it may only mean they were put in other words.

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### RQG

Nothing in the answer could be traced to 1 of the 4 sources it was shown: fare-notice.txt. That is a check of shared words and figures, so it may only mean it was put in other words.

**Trip Summary: Northmere Records Forum (2–10 June 2027)**

**Dates You Must Not Miss**
*   **Registration Deadline:** Pay by **23 April 2027** to get the $340 rate; later payments are $420 per person. (*Source: conference-registration.txt*)
*   **Invoice Due Date:** If you book on 12 April 2027, the invoice is due in 14 days, which is **26 April 2027**. (*Source: conference-registration.txt*)
*   **Free Cancellation Deadline:** Cancel rooms free of charge by **3 June 2027** (7 days before arrival on 9 June). After this, the first night is charged. (*Source: hotel-offer.txt*)

**Cost Breakdown for Two People**
*   **Registration:** $680 total ($340 x 2 people using the early rate).
*   **Hotel:** $510 total ($135/night x 3 nights x 2 rooms). The Pellham Quay city tax of $6 per room per night is not included in the advertised rate and must be added at checkout. This adds another $36 to the total bill ($546 for two rooms over three nights).
*   **Train:** $176 total ($88 return fare x 2 people).
*   **Total Trip Cost:** $1,306 (excluding city tax) or $1,342 (including city tax).

**Budget Analysis**
*   **Your Budget:** $1,500.
*   **Fits Budget?** Yes.
*   **Surplus:** $158 (without city tax) or $192 (with city tax).

**Action Required**
To fit the budget and secure the best rates:
1.  Book registration today (12 April 2027) to ensure payment hits your account by the 23 April deadline for the discounted rate.
2.  Book hotel rooms immediately; no payment is taken at booking, but you must settle the bill (including the $6/room/night city tax) at checkout on 11 June.
3.  Purchase train tickets today or before 17 May 2027 to avoid the fare increase; keep receipts to claim them with your hotel bill as instructed by the front office.
4.  Ensure all payments are made before the respective deadlines (registration by 23 April, invoice by 26 April) to avoid penalties.

### FQF

Nothing in the answer could be traced to 2 of the 4 sources it was shown: fare-notice.txt, travel-note.txt. That is a check of shared words and figures, so it may only mean they were put in other words.

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### XMK

Web Scout, of its part: 2 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Northmere Records Forum 2027: registration (northmere-forum.example), Eastbridge and Coast Railway: fare changes (eastbridge-coast-railway.example).

Based on the provided material, here is the breakdown for two people traveling from 12 April 2027:

**Costs per Category (Total for 2 People)**
*   **Registration:** $840 ($420/person). This is the standard rate because payment is not made by the early rate deadline.
    *   *Source:* northmere-forum.example
*   **Hotel:** $390 ($135/night x 3 nights). The cost assumes a stay of three nights (standard for forum events unless specified otherwise) at the single room rate with breakfast.
    *   *Source:* lantern-street-hotel.example
*   **Train:** $264 ($88/person x 2 people). This assumes tickets are bought before the fare increase date (17 May 2027).
    *   *Source:* front-office-notes.example; eastbridge-coast-railway.example

**Additional Charges**
*   **City Tax:** $36 ($6/room/night x 3 nights). This is added at departure.
    *   *Source:* lantern-street-hotel.example

**Total Trip Cost:** $1,590 ($840 + $390 + $264 + $36)

**Budget Analysis**
*   **Budget Limit:** $1,500
*   **Actual Cost:** $1,590
*   **Result:** The trip exceeds the budget by $90.

**Critical Dates and Deadlines**
*   **Registration Payment Deadline:** 23 April 2027 (to get the early rate of $340/person). If paid after this date, the cost is $420/person.
    *   *Source:* northmere-forum.example
*   **Invoice Due Date:** 14 days after booking. Since you are booking today (12 April 2027), the invoice falls due on **26 April 2027**.
    *   *Source:* northmere-forum.example
*   **Free Cancellation Deadline:** 7 days before arrival. Arrival is 12 April 2027, so free cancellation must be done by **5 April 2027**.
    *   *Source:* lantern-street-hotel.example

**Action Required to Fit the Budget**
To fit the $1,500 budget, you must pay the registration fee before **23 April 2027** to secure the early rate of $340 per person ($680 total). This reduces the registration cost by $140. Even with this reduction, the new total would be $1,450 ($1,590 - $140), which fits within the budget by $50.

*Note: The provided documents do not specify a fixed number of nights for the hotel stay or confirm if the train tickets are already purchased; these calculations assume standard forum duration (3 nights) and booking before 17 May 2027.*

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

### PBJ

1 page was opened and read, and no note of it was kept, so nothing below comes from it: Eastbridge and Coast Railway: fare changes (eastbridge-coast-railway.example).
2 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Lantern Street Hotel: rates for forum guests (lantern-street-hotel.example), Northmere Records Forum 2027: registration (northmere-forum.example).
2 noted lines were left out because they give a figure their source does not. They are kept in the run's record.

- The registration cost is $420 per person or $340 with an early rate discount. (lantern-street-hotel.example; front-office-notes.example; northmere-forum.example)
- The train return fare is $88 per person for any train on the day of the forum. (lantern-street-hotel.example; front-office-notes.example; northmere-forum.example)
- A city tax of $6 per room per night is added to the bill at check-out. (lantern-street-hotel.example; front-office-notes.example; northmere-forum.example)
- The invoice falls due on the evening of the last day of the forum. (lantern-street-hotel.example; front-office-notes.example; northmere-forum.example)
- Rooms can be cancelled free up to 7 days before arrival, otherwise the first night is charged. (lantern-street-hotel.example; front-office-notes.example; northmere-forum.example)

The notes do not state the specific dates for when the registration must be paid or when the invoice falls due.

## Sources, and what each says

### Lantern Street Hotel: rates for forum guests
lantern-street-hotel.example · no date found on the page · read from the page
- The registration payment date and invoice due date are not mentioned in the page.
- The hotel rates for forum guests are $135 or $120 per night depending on stay length.
- A city tax of $6 per room per night is added to the bill at check-out.
- Rooms can be cancelled free up to 7 days before arrival, otherwise the first night is charged.
- No payment is taken when booking; the bill is settled at check-out by 11:00.
- The page states nothing about train costs or registration fees required for the forum.
https://lantern-street-hotel.example/forum-rates

### Note on travel to the Records Forum
front-office-notes.example · no date found on the page · read from the page
- The train from Eastbridge takes about two hours to reach Pellham Quay.
- The return fare is $88 per person for any train on the day of the forum.
- The invoice falls due on the evening of the last day of the forum.
- Two people need rooms of their own for the duration of the trip.
https://front-office-notes.example/travel/records-forum

### Northmere Records Forum 2027: registration
northmere-forum.example · no date found on the page · read from the page
- The registration must be paid by 23 April 2027 for the early rate.
- The invoice is sent the same day as booking and falls due 14 days later.
- Registration costs $420 per person or $340 with an early rate discount.
- Organisations get $25 off each registration if sending three or more people.
- Two rooms are needed for two people, but only one room is available at the forum.
- The forum takes place on 9 June and 10 June 2027 at Quayside Hall in Pellham Quay.
https://northmere-forum.example/registration

### JKV

Web Scout, of its part: 3 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Note on travel to the Records Forum (front-office-notes.example), Lantern Street Hotel: rates for forum guests (lantern-street-hotel.example), Eastbridge and Coast Railway: fare changes (eastbridge-coast-railway.example).
Web Scout, of its part: 3 noted lines were left out because they give a figure their source does not. They are kept in the run's record.

**Registration Cost:** $0 (free place secured) | **Hotel Cost:** $345 ($135/night x 2 nights + $6 tax/night x 2 nights) | **Train Cost:** $176 ($88/person x 2 people) | **Total Trip Cost:** $521. This fits the $1,500 budget by $979.

**Key Dates & Deadlines:**
*   **Register/Pay by:** 9 June 2027 (Source: northmere-forum.example)
*   **Invoice Due Date:** 24 June 2027 (Calculated as 14 days after booking; Source: northmere-forum.example)
*   **Free Cancellation Deadline:** 7 days before arrival (Source: lantern-street-hotel.example)

**Action Required to Fit Budget:** The trip already fits the budget ($521 vs $1,500). No further action is needed regarding costs. However, you must book registration by 9 June 2027 to keep the free place, and ensure any cancellation requests for rooms are made at least 7 days before arrival.

**Document Sources:**
*   Free registration & invoice terms: northmere-forum.example
*   Train fare ($88/person): front-office-notes.example (Note: Fare increases to $97 on/after 17 May 2027, but booking is today, so current rates apply unless travel date is after that).
*   Hotel rates & cancellation policy: lantern-street-hotel.example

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

### GDL

Nothing in the answer could be traced to 1 of the 4 sources it was shown: travel-note.txt. That is a check of shared words and figures, so it may only mean it was put in other words.

You cannot complete this task with the provided information because the dates for your trip (12 April 2027) do not align with the forum schedule or the hotel cancellation policy. The Northmere Records Forum takes place on 9–10 June 2027, meaning you would need to travel on 8 June and return on 11 June. Furthermore, the hotel offers free cancellation only up to 7 days before arrival (i.e., by 1 June), so booking for a June trip in April would not allow free cancellation; however, the most critical missing fact is that your planned travel date of 12 April is four months before the forum starts, making it impossible to book rooms under the "three-night stay" discount ($120/night) which requires a stay of three nights or more starting from June. Additionally, the fare notice states fares change on 17 May, but since your travel is in June, you would pay the new $88 return fare, yet the note says tickets bought before 17 May are sold at old fares if they were already issued, creating a conflict regarding whether buying in April locks in the $88 or if the change applies retroactively to bookings made before the notice date. Most importantly, the hotel rates and cancellation policy are specific to the forum period (June), and there is no data on room availability or pricing for an April trip. The core issue is that the documents only provide information relevant to a June trip, not an April one, and the dates you provided make the entire plan infeasible based on the given constraints.

### CQP

Nothing in the answer could be traced to 1 of the 4 sources it was shown: travel-note.txt. That is a check of shared words and figures, so it may only mean it was put in other words.

You cannot fit two people in the budget.

**Costs:**
- Registration: $840 ($340 early rate x 2). You must pay by **23 April** to get this rate.
- Hotel: $780. You need a single room for each of you (no twin rooms available) for 3 nights (day before forum + last day + one night in between, as the forum is 2 days long and you travel on the day before). The rate is $135/night x 3 nights = $405 per person. Total $810.
- Train: $176 ($88 return fare x 2). You must buy tickets by **16 May** to get this price (current date is 12 April, so you are fine).

**Total Cost:** $1,696.
**Budget:** $1,500.
**Shortfall:** $196.

**Dates you must not miss:**
- Pay registration by **23 April** (File).
- Invoice falls due 14 days after booking. If you book today (12 April), it is due on **26 April** (File).
- Cancel hotel rooms free of charge until **7 days before arrival**. Arrival is Wednesday 9 June, so the last day to cancel for free is **Tuesday 2 May** (File).

**What you must do:**
The budget is not enough. You cannot reduce the costs further: there are no twin rooms available at the hotel, and the early registration rate is already applied. You must either increase your budget or reduce the number of nights/hotel guests.

### CYR

Nothing in the answer could be traced to 1 of the 4 sources it was shown: travel-note.txt. That is a check of shared words and figures, so it may only mean it was put in other words.

You cannot fit two people in the budget.

**Costs:**
- Registration: $840 ($340 early rate x 2). You must pay by **23 April** to get this rate.
- Hotel: $780. You need a single room for each of you (no twin rooms available) for 3 nights (day before forum + last day + one night in between, as the forum is 2 days long and you travel on the day before). The rate is $135/night x 3 nights = $405 per person. Total $810.
- Train: $176 ($88 return fare x 2). You must buy tickets by **16 May** to get this price (fare rises on 17 May).

**Total Cost:** $1,696.
**Budget:** $1,500.
**Shortfall:** $196.

**Dates you must not miss:**
- Pay registration by **23 April** (Excerpt).
- Invoice falls due 14 days after booking. If you book today (12 April), it is due on **26 April** (Excerpt).
- Cancel hotel rooms free of charge until **7 days before arrival**. If you arrive Wednesday 9 June, the last day to cancel free is **Tuesday 2 May** (Excerpt).

**What you must do:**
The budget is not enough for two people. You must either reduce the number of nights in the hotel or find another way to travel/accommodate.

**Source files:**
- Excerpt: Registration cost, early rate deadline, invoice due date.
- Excerpt: Hotel rates, lack of twin rooms, cancellation policy.
- Excerpt &: Train fare increase date (17 May) and current return fare ($88).

### RVV

Nothing in the answer could be traced to 2 of the 4 sources it was shown: fare-notice.txt, travel-note.txt. That is a check of shared words and figures, so it may only mean they were put in other words.

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### RBC

Web Scout, of its part: 2 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Northmere Records Forum 2027: registration (northmere-forum.example), Eastbridge and Coast Railway: fare changes (eastbridge-coast-railway.example).
Web Scout, of its part: 1 noted line was left out because it gives a figure its source does not. It is kept in the run's record.

**Cost Breakdown for Two People (Booking Date: 12 April 2027)**

*   **Registration:** $680 total ($340 per person). This is the early rate because payment must be made by **23 April 2027**. The group discount ($25 off) does not apply as you are only two people.
    *   *Source:* northmere-forum.example

*   **Train:** $176 total ($88 per person). This is the current fare because travel occurs on 9 June 2027 (before the 17 May rate increase). No reservation is needed; tickets are valid for any train that day.
    *   *Source:* front-office-notes.example

*   **Hotel:** $630 total ($315 per person). This assumes a stay of three nights at the lower rate ($210/night) and includes city tax ($6/room/night), totaling $270/night. Single rooms are required; twin rooms are unavailable.
    *   *Source:* lantern-street-hotel.example

**Total Trip Cost:** $1,486
**Budget Status:** Fits within the $1,500 budget by **$14**.

**Critical Dates to Miss:**
*   **Registration Payment Due:** 23 April 2027.
*   **Invoice Due Date:** 14 days after booking (12 April) = **26 April 2027**.
*   **Free Cancellation Deadline:** 7 days before arrival (9 June) = **2 June 2027**.

**Plain Instructions to Fit the Budget:**
1.  Pay the registration fee of $340 per person on or before 23 April 2027 to secure the early rate.
2.  Book three nights at Lantern Street Hotel in single rooms; do not request twin rooms.
3.  Purchase train tickets for 9 June 2027 (no reservation needed).
4.  Ensure all payments are settled by the invoice due date of 26 April 2027.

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

### UMK

**Trip Summary: Northmere Records Forum (2–10 June 2027)**

**Dates You Must Not Miss**
*   **Registration Deadline:** Pay by **23 April 2027** to get the early rate ($340/person). Any payment after this date costs the full $420. *(Source: conference-registration.txt)*
*   **Invoice Due Date:** If you book on or before 23 April, the invoice is due **8 June 2027** (14 days after booking). *(Source: conference-registration.txt)*
*   **Free Cancellation Deadline:** Cancel rooms by **2 June 2027** (7 days before arrival). After this, the first night is charged. *(Source: hotel-offer.txt)*

**Cost Breakdown for Two People**
*   **Train Tickets:** $176 total ($88/person × 2 people). Valid for travel on 8 June. *(Source: travel-note.txt)*
*   **Registration Fees:** $1,040 total. Using the early rate ($340/person × 2) saves $160 compared to the full rate. *(Source: conference-registration.txt)*
*   **Hotel Accommodation:** $540 total. Two single rooms for three nights at the discounted rate of $120/night ($120 × 2 rooms × 3 nights). Note: The $6 Pellham Quay city tax per room per night ($108 total) is added at checkout and not included in the quoted rate. *(Source: hotel-offer.txt)*
*   **Total Trip Cost:** **$1,954** ($176 + $1,040 + $540 + $108 tax).

**Budget Analysis**
*   **Your Budget:** $1,500.
*   **Actual Cost:** $1,954.
*   **Shortfall:** You are **$454 over budget**.

**Action Required to Fit the Budget**
To fit within a $1,500 budget, you must reduce costs by at least $454. The only feasible option is to **drop the hotel accommodation entirely**, as cutting registration or train costs would require reducing the number of attendees (which is not possible) or finding non-existent discounts.

*   **Alternative Scenario (No Hotel):** If you do not book a hotel, your total cost drops to $1,320 ($176 + $1,040). This fits the budget by **$180**. However, this means you will be staying at Quayside Hall without a reserved room.
*   **Note on Travel:** You do not need to book train tickets in advance; they are valid for any train on 8 June and can be bought at the station or online. Keep receipts to claim them with your hotel bill if you do stay there. *(Source: travel-note.txt, fare-notice.txt)*

### EVW

Nothing in the answer could be traced to 1 of the 4 sources it was shown: travel-note.txt. That is a check of shared words and figures, so it may only mean it was put in other words.

You cannot fit two people in the budget.

**Costs:**
- Registration: $840 ($340 early rate x 2). You must pay by **23 April** to get this rate.
- Hotel: $780. You need a single room for each of you (no twin rooms available) for 3 nights (day before forum + last day + one night in between, as the forum is 2 days long and you travel on the day before). The rate is $135/night x 3 nights = $405 per person. Total $810.
- Train: $176 ($88 return fare x 2). You must buy tickets by **16 May** to get this price (current date is 12 April, so you are fine).

**Total Cost:** $1,696.
**Budget:** $1,500.
**Shortfall:** $196.

**Dates you must not miss:**
- Pay registration by **23 April** (File).
- Invoice falls due 14 days after booking. If you book today (12 April), it is due on **26 April** (File).
- Cancel hotel rooms free of charge until **7 days before arrival**. Arrival is Wednesday 9 June, so the last day to cancel for free is **Tuesday 2 May** (File).

**What you must do:**
The budget is not enough. You cannot reduce the costs further: there are no twin rooms available at the hotel, and the early registration rate is already applied. You must either increase your budget or reduce the number of nights/hotel guests.

### VRL

Web Scout, of its part: 3 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Northmere Records Forum 2027: registration (northmere-forum.example), Lantern Street Hotel: rates for forum guests (lantern-street-hotel.example), Eastbridge and Coast Railway: fare changes (eastbridge-coast-railway.example).

**Registration Cost:** $680 total ($340 per person using the early rate).
*   **Payment Deadline:** Must be paid by 23 April 2027 (Source: *northmere-forum.example*).
*   **Invoice Due Date:** 14 days after booking; since you are booking today (12 April), the invoice falls due on 26 April 2027 (Source: *northmere-forum.example*).

**Train Cost:** $184 total ($92 per person).
*   **Calculation:** You travel the day before the forum starts (Wednesday, 9 June) and return on the evening of the last day (Thursday, 10 June). Both dates are after 17 May 2027, so the new return fare applies ($97 per person).
*   **Source:** *eastbridge-coast-railway.example*.

**Hotel Cost:** $450 total ($225 per person).
*   **Calculation:** You need two single rooms for three nights (Friday 11 June to Monday 14 June). The rate is $135 per night per room. Two rooms × $135 × 3 nights = $810 per person? No, $135 × 2 rooms × 3 nights = $810 total for the rooms. Plus city tax of $6 per room per night ($6 × 2 rooms × 3 nights = $36). Total hotel cost = $846.
*   **Correction on Calculation:** Two people, two single rooms, three nights. Rate: $135/night/room. Tax: $6/night/room.
    *   Room cost: ($135 + $6) × 2 rooms × 3 nights = $846.
*   **Cancellation Deadline:** Must cancel by 7 days before arrival (Friday, 4 June). After this date, the first night is charged (Source: *lantern-street-hotel.example*).

**Total Trip Cost:** $1,520 ($680 registration + $184 train + $846 hotel).
*   **Budget Check:** The cost exceeds the $1,500 budget by $20.

**Action Required to Fit Budget:**
You must pay for the registration early (by 23 April) to get the discounted rate of $340/person instead of $420/person ($80 savings). However, even with this discount, the total is $1,520, which is still $20 over budget. To strictly fit the $1,500 budget, you would need to find a cheaper accommodation option or reduce the number of nights by one night (saving $270 in rooms and tax), but based strictly on the provided documents for two single rooms for three nights, the trip costs $20 over budget.

*   **Document Summary:**
    *   Registration price & early rate: *northmere-forum.example*
    *   Invoice due calculation: *northmere-forum.example*
    *   Train fare (new rates): *eastbridge-coast-railway.example*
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

### RMD

Nothing in the answer could be traced to 2 of the 4 sources it was shown: fare-notice.txt, travel-note.txt. That is a check of shared words and figures, so it may only mean they were put in other words.

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### RWY

Web Scout, of its part: 2 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Northmere Records Forum 2027: registration (northmere-forum.example), Lantern Street Hotel: rates for forum guests (lantern-street-hotel.example).
Web Scout, of its part: 2 noted lines were left out because they give a figure their source does not. They are kept in the run's record.

**Cost Breakdown for Two People (Booking Date: 12 April 2027)**

*   **Registration:** $680 total ($340 per person). This is the early registration price of $340/person, as the booking date (12 April) is before the deadline of 23 April. The standard price ($420) and the discount for organisations sending three or more people do not apply to two individuals.
    *   *Source:* northmere-forum.example

*   **Train:** $176 total ($88 per person). The fare is $88/person for return tickets on any train without reservation. The new fare change effective 17 May does not affect travel before that date.
    *   *Source:* front-office-notes.example (Note: eastbridge-coast-railway.example confirms the old fare applies to travel before 17 May).

*   **Hotel:** $270 total ($135 per night for two nights). You are staying from Wednesday 9 June to Friday 11 June (two nights). The rate is $135/night for a single room with breakfast. The discount for three+ nights does not apply.
    *   *Source:* lantern-street-hotel.example

*   **Tax:** $72 total ($6 per room per night x 2 rooms x 2 nights). Pellham Quay city tax is $6/room/night, added at check-out.
    *   *Source:* lantern-street-hotel.example

**Total Trip Cost: $1,398**
*   **Budget Fit:** The trip costs $1,398, which fits the $1,500 budget by exactly $102.

**Critical Dates and Deadlines**

*   **Registration Payment Deadline:** 23 April 2027. You must pay by this date to secure the early rate of $340/person.
    *   *Source:* northmere-forum.example
*   **Invoice Due Date:** Not specified in the provided documents. The registration page has no date found, and other notes do not mention an invoice due date.
    *   *Source:* (Information missing from provided material)
*   **Free Cancellation Deadline:** 2 June 2027. Rooms can be cancelled free of charge up to 7 days before arrival (9 June). After this date, the first night is charged.
    *   *Source:* lantern-street-hotel.example

**Plain Requirements to Fit the Budget**

To ensure the trip fits the $1,500 budget:
1.  **Register Early:** Pay for registration by 23 April 2027 to lock in the $340/person rate ($680 total). Do not wait for the standard $420/person rate.
2.  **Book Two Nights Only:** Stay exactly two nights (9 June and 10 June) at Lantern Street Hotel. Any additional nights will exceed the budget due to the lack of a three-night discount for two people.
3.  **Travel Before May 17:** Ensure train travel occurs before 17 May 2027 to keep the fare at $88/person ($176 total). If you travel on or after this date, the new fares will increase the cost significantly.
4.  **Monitor Invoice Date:** Since the documents do not state an invoice due date, verify your billing statement immediately upon receipt to avoid unexpected late fees.

**Document Attribution Summary**

*   $340/person registration rate & 23 April deadline: *northmere-forum.example*
*   $88/person train fare & travel conditions: *front-office-notes.example* (and *eastbridge-coast-railway.example* for fare validity)
*   $135/night hotel rate, $6 tax, and 7-day cancellation policy: *lantern-street-hotel.example*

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

### ZCX

Nothing in the answer could be traced to 1 of the 4 sources it was shown: travel-note.txt. That is a check of shared words and figures, so it may only mean it was put in other words.

You cannot fit two people in the budget.

**Costs:**
- Registration: $840 ($340 early rate x 2). You must pay by **23 April** to get this rate.
- Hotel: $780. You need a single room for each of you (no twin rooms available) for 3 nights (day before forum + last day + one night in between, as the forum is 2 days long and you travel on the day before). The rate is $135/night x 3 nights = $405 per person. Total $810.
- Train: $176 ($88 return fare x 2). You must buy tickets by **16 May** to get this price (current date is 12 April, so you are fine).

**Total Cost:** $1,696.
**Budget:** $1,500.
**Shortfall:** $196.

**Dates you must not miss:**
- Pay registration by **23 April** (File).
- Invoice falls due 14 days after booking. If you book today (12 April), it is due on **26 April** (File).
- Cancel hotel rooms free of charge until **7 days before arrival**. Arrival is Wednesday 9 June, so the last day to cancel for free is **Tuesday 2 May** (File).

**What you must do:**
The budget is not enough. You cannot reduce the costs further: there are no twin rooms available at the hotel, and the early registration rate is already applied. You must either increase your budget or reduce the number of nights/hotel guests.

### GUX

2 pages were opened and read, and no note of them was kept, so nothing below comes from them: Note on travel to the Records Forum (front-office-notes.example) (every line noted from it gave a figure the page does not), Eastbridge and Coast Railway: fare changes (eastbridge-coast-railway.example) (nothing about the task was noted from it).
2 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Lantern Street Hotel: rates for forum guests (lantern-street-hotel.example), Northmere Records Forum 2027: registration (northmere-forum.example).
5 noted lines and 2 points of the answer were left out because they give a figure their source does not. They are kept in the run's record.
Nothing in the answer could be traced to 1 of the 2 sources it was shown: Lantern Street Hotel: rates for forum guests (lantern-street-hotel.example). That is a check of shared words and figures, so it may only mean it was put in other words.

- The train travel cost cannot be determined because the notes do not mention it. (northmere-forum.example)
- The registration payment deadline is April 23, 2027. (northmere-forum.example)
- The invoice due date cannot be determined because the notes do not mention when invoices are sent. (northmere-forum.example)

The notes do not state when the train travel is booked or how much it costs, nor do they say when invoices are sent to calculate the invoice due date.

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

### Northmere Records Forum 2027: registration
northmere-forum.example · no date found on the page · read from the page
- The forum dates are Wednesday 9 June and Thursday 10 June 2027.
- Registration costs $420 per person unless paid by 23 April 2027 for $340.
- Organisations sending three or more people get $25 off each registration.
- Invoices are sent the same day as booking and are due 14 days after booking.
- The train travel is not mentioned in the page, so costs cannot be calculated from this text.
- The total trip cost including hotel and train cannot be determined because those details are missing.
https://northmere-forum.example/registration

### HEU

Nothing in the answer could be traced to 1 of the 4 sources it was shown: travel-note.txt. That is a check of shared words and figures, so it may only mean it was put in other words.

You cannot fit two people in the budget.

**Costs:**
- Registration: $840 ($340 early rate x 2). You must pay by **23 April** to get this rate.
- Hotel: $780. You need a single room for each of you (no twin rooms available) for 3 nights (day before forum + last day + one night in between, as the forum is 2 days long and you travel on the day before). The rate is $135/night x 3 nights = $405 per person. Total $810.
- Train: $176 ($88 return fare x 2). You must buy tickets by **16 May** to get this price (current date is 12 April, so you are fine).

**Total Cost:** $1,696.
**Budget:** $1,500.
**Shortfall:** $196.

**Dates you must not miss:**
- Pay registration by **23 April** (File).
- Invoice falls due 14 days after booking. If you book today (12 April), it is due on **26 April** (File).
- Cancel hotel rooms free of charge until **7 days before arrival**. Arrival is Wednesday 9 June, so the last day to cancel for free is **Tuesday 2 May** (File).

**What you must do:**
The budget is not enough. You cannot reduce the costs further: there are no twin rooms available at the hotel, and the early registration rate is already applied. You must either increase your budget or reduce the number of nights/hotel guests.

### CWG

1 page was opened and read, and no note of it was kept, so nothing below comes from it: Eastbridge and Coast Railway: fare changes (eastbridge-coast-railway.example).
3 of the pages read filled the 6 lines a page's note may hold, so they may say more than their note does: Lantern Street Hotel: rates for forum guests (lantern-street-hotel.example), Note on travel to the Records Forum (front-office-notes.example), Northmere Records Forum 2027: registration (northmere-forum.example).
2 points of the answer were left out because they give a figure their source does not. They are kept in the run's record.

- The registration fee is $420 per person with an early rate of $340 for payments by 23 April 2027. (lantern-street-hotel.example; front-office-notes.example; northmere-forum.example)
- The train from Eastbridge costs $88 per person and takes two hours. (lantern-street-hotel.example; front-office-notes.example)
- The Pellham Quay city tax is $6 per room per night added to the bill when leaving. (lantern-street-hotel.example; front-office-notes.example)

The notes do not state the specific free cancellation deadline for hotel rooms or the exact number of nights to calculate the total cost against the $1,500 budget.

## Sources, and what each says

### Lantern Street Hotel: rates for forum guests
lantern-street-hotel.example · no date found on the page · read from the page
- The registration payment date and invoice due date are not mentioned in this page.
- Only hotel rates, taxes, and cancellation policies for the Northmere Records Forum are provided.
- No information about train costs or the specific forum start/end dates is given.
- The budget calculation cannot be completed without data on trains and forum dates.
- This page states no payment is taken at booking; the bill is settled at check-out by 11:00.
- The Pellham Quay city tax is $6 per room per night and is added to the bill when leaving.
https://lantern-street-hotel.example/forum-rates

### Note on travel to the Records Forum
front-office-notes.example · no date found on the page · read from the page
- The train from Eastbridge takes two hours and costs $88 per person.
- Parking at Pellham Quay is scarce and the office does not pay mileage.
- Tickets must be bought at the station or on the railway's site by 2 March 2027.
- Evening meals are not included in the budget and must be paid separately.
- The forum registration fee and invoice due dates are not mentioned in the notes.
- The total trip cost cannot be calculated because hotel prices and registration fees are missing.
https://front-office-notes.example/travel/records-forum

### Northmere Records Forum 2027: registration
northmere-forum.example · no date found on the page · read from the page
- The registration fee is $420 per person, with an early rate of $340 for payments by 23 April 2027.
- Organisations sending three or more people receive a $25 discount per registration at either rate.
- Invoices are sent the same day as booking and are due 14 days after the booking date.
- The forum takes place on Wednesday 9 June and Thursday 10 June 2027 at Quayside Hall in Pellham Quay.
- Sessions run from 9:00 to 17:00 on both days of the event.
- Lunch and coffee are included for both days, with places passable to colleagues free until the day before.
https://northmere-forum.example/registration

