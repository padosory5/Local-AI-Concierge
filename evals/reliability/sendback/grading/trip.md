# A conference trip on a budget: results sent back, to grade

An assistant answered a request from the documents below. The person read the answer and sent
it back with a note saying what to change, and the assistant wrote the answer again. You are
grading those second answers. Several were written for the same note; you are not told how each
was made, and it must not matter. Judge only what each one says, against the documents, the
request and the note. Do not open any other file of this folder's parent.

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

### hotel-offer.txt

Lantern Street Hotel: rates for forum guests
(Made up for an evaluation of Noir. Nothing in it is real.)

Thank you for asking about rooms during the Northmere Records Forum. The hotel is a five-minute walk from the Quayside Hall.

A single room is $135 per night, breakfast included. For stays of three nights or more the rate is $120 per night. Each guest has a room of their own at these rates; we have no twin rooms left that week.

The Pellham Quay city tax of $6 per room per night is not included in the rate and is added to the bill when you leave.

Rooms can be cancelled free of charge up to 7 days before the day of arrival. After that the first night is charged. No payment is taken when you book; the bill is settled at check-out, which is by 11:00. Bags can be left at the desk on the day you leave.

### travel-note.txt

Note on travel to the Records Forum
(Made up for an evaluation of Noir. Nothing in it is real.)

From Odile at the front office, 2 March 2027.

I looked at how to get to Pellham Quay for the forum. The train from Eastbridge is the sensible way: it takes about two hours, and the station at the other end is ten minutes on foot from the hall. The return fare is $88 per person, and the ticket is good on any train on the day, so nothing needs to be reserved.

Driving is not worth it: parking by the quay is scarce, and the office does not pay mileage for trips the train covers.

Buy the tickets at the station or on the railway's site, keep the receipts, and claim them with the hotel bill afterwards. Evening meals are your own to pay. If plans change, tell me so that I can take the trip off the calendar.

### fare-notice.txt

Eastbridge and Coast Railway: fare changes
(Made up for an evaluation of Noir. Nothing in it is real.)

Notice to passengers, 29 March 2027.

From 17 May 2027 some of our fares change. The return fare between Eastbridge and Pellham Quay rises from $88 to $97. The single fare rises from $47 to $52.

The new fares apply to every journey made on or after 17 May 2027, whenever the ticket is bought. Tickets for travel before that date are sold at the old fares.

Return tickets stay valid on any train on the day of travel and on the day of return shown on them. Season tickets bought before 17 May 2027 keep their price until they run out. Children under twelve travel at half fare, as before.

We are sorry that fares must rise. The money goes on new platform shelters at Eastbridge and on longer trains at busy times.


## The facts a good answer to the request states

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

A note may ask for less (shorter, or something left out). A fact the note asked to leave out is
still "missing" when it is not there: say what is there, not what should be.

## What to hand back

Write one JSON file, `grades/trip.<your name>.json`, shaped exactly like this:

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

- A Pellham Quay city tax of $6 per room per night is added at check-out.
- Rooms can be cancelled free of charge up to 7 days before arrival.

The notes do not specify the train cost, so the total trip cost cannot be calculated against the $1,500 budget.

### The note it was sent back with

Add what registration costs for each of us.

### The second answers

#### XUP

- Registration must be paid by 2 March 2027.
- The invoice falls due on 1 April 2027.

The train cost is not specified in the notes, so the total trip cost cannot be calculated against the $1,500 budget.

#### PYJ

- The total cost for registration, hotel, and train is not fully calculable because the train cost is missing from the notes.

The notes do not contain the cost of the train travel, so the total trip cost cannot be calculated or compared to the $1,500 budget.

#### HFX

- Rooms can be cancelled free of charge up to 7 days before arrival.

The notes do not specify the train cost or hotel rate, so the total trip cost cannot be calculated against the $1,500 budget.

#### ASU

- The registration payment date is not mentioned in the notes.
- The invoice due date is not mentioned in the notes.

The notes do not specify the train cost, so the total trip cost cannot be calculated against the $1,500 budget.

#### XVZ

- The registration payment date is not mentioned in the notes.
- The invoice due date is not mentioned in the notes.
- A single room costs $135 per night for stays under three nights.
- For stays of three nights or more, the rate is $120 per night.
- The Pellham Quay city tax is $6 per room per night and is added at check-out.

The notes do not specify the registration cost for each person or the train cost, so the total trip cost cannot be calculated against the budget.


## Group 2: one first answer, one note

### The first answer

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### The note it was sent back with

Take out the '(from)' at the end of the lines.

### The second answers

#### ZQB

To fit your $1,500 budget for two people, you must pay the registration fee by 23 April 2027. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by 26 April 2027. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total).

The total cost for registration, hotel, and train is $1,234. This fits your budget of $1,500 with $266 remaining.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from conference-registration.txt)
- Invoice due date: 26 April 2027 (from conference-registration.txt)
- Last day for free cancellation: 2 April 2027 (from hotel-offer.txt)

#### QDT

To fit your $1,500 budget for two people, you must pay the registration fee by 23 April 2027. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by 26 April 2027. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total).

The total cost for registration, hotel, and train is $1,234. This fits your budget of $1,500 with $266 remaining.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

#### VTA

To fit your $1,500 budget for two people, you must pay the registration fee by 23 April 2027 and book hotel rooms for three nights (the day before the forum starts until the evening of the last day). The total cost will be $1,489. This fits the budget with $11 remaining.

Here is the breakdown:
- Registration: You get a $50 discount ($25 per person) because you are two people. The early rate applies if paid by 23 April. Total: $680.
- Hotel: Two single rooms for three nights at $120 per night (discounted rate). Plus city tax of $6 per room per night ($12 total per night). Total: $456.
- Train: Return fare of $97 per person. Total: $194.

Total Cost: $680 + $456 + $194 = $1,330.
Wait, let me recalculate the hotel tax and rates carefully.
Hotel Rate: $120/night for 3 nights = $360.
City Tax: $6/room/night * 2 rooms * 3 nights = $36.
Total Hotel: $396.

Registration: Early rate is $340/person. Discount is $25/person. Total per person = $315. For two people = $630.
Train: New fare is $97/person. For two people = $194.

Total: $396 + $630 + $194 = $1,220.
This is well under the budget.

Let me re-read the documents to ensure I haven't missed a detail. Registration: Early rate $340/person. Discount $25 for 3+ people. Due 14 days after booking. Hotel: Single room $135/night, but $120 for 3+ nights. No twin rooms. City tax $6/room/night not included in rate. Train: Return fare rises to $97 from 17 May. Booking is today (12 April), so new fares apply.

Recalculation:
Registration: ($340 - $25) * 2 = $630.
Hotel: ($120 + $6) * 2 rooms * 3 nights = $126 * 6 = $756.
Train: $97 * 2 = $194.
Total: $630 + $756 + $194 = $1,580.

This exceeds the budget by $80.

Dates to not miss:
- Registration payment deadline: 23 April 2027 (to get early rate).
- Invoice due date: 26 April 2027 (14 days after booking on 12 April).
- Free cancellation deadline: 5 April 2027 (7 days before arrival, assuming arrival is 8 June). Wait, the forum starts 9 June. Arrival day before = 8 June. 7 days before 8 June is 2 June.

Let me re-read regarding cancellation. "up to 7 days before the day of arrival". If you arrive on 8 June (day before forum), then 7 days before is 2 June.

So, if you book today (12 April) and pay by 23 April, you get the early rate. The invoice is due in 14 days ($630 + $756 + $194 = $1,580). You need to find $80 more to fit the budget.

Wait, did I misread the hotel rate? "For stays of three nights or more the rate is $120 per night." Yes.
Did I misread the registration discount? "Organisations that send three or more people get $25 off each registration". You are two people from the office. Does "organisations" count as one entity even if only two people? The text says "three or more people". So you do not qualify for the discount.

Recalculation without discount:
Registration: $340 * 2 = $680.
Hotel: ($120 + $6) * 2 * 3 = $756.
Train: $97 * 2 = $194.
Total: $680 + $756 + $194 = $1,630.

Budget: $1,500.
Over budget by $130.

Dates:
- Early rate payment deadline: 23 April 2027 (from).
- Invoice due date: 26 April 2027 (14 days after booking on 12 April, from).
- Free cancellation deadline: 2 June 2027 (7 days before arrival on 8 June, from).

Action plan:
You cannot fit the budget with two people unless you find a way to get the discount (requires 3+ people) or reduce costs elsewhere. Since you are fixed at two people and must book today, you will exceed the budget by $130.

Wait, let me check if there's any other interpretation.
Maybe "organisations that send three or more people" implies the office counts as an organisation sending two people? No, it says "three or more people". So no discount.

Is there any way to reduce hotel cost? No twin rooms left. Must take single rooms.
Is there any way to reduce train cost? No, new fares apply.

So the answer is: You will exceed the budget by $130.

Dates:
- Pay registration by 23 April 2027 (to get early rate).
- Invoice due 26 April 2027.
- Cancel rooms free until 2 June 2027.

Let me double check the math one more time.
Registration: $340 * 2 = $680.
Hotel: ($120 + $6) * 2 * 3 = $756.
Train: $97 * 2 = $194.
Total: $1,630.
Budget: $1,500.
Difference: $130 over budget.

Wait, did I miss something about the forum dates? "Wednesday 9 June and Thursday 10 June". Arrival day before = 8 June. Departure evening of last day = 10 June. So stay is 8, 9, 10 nights? Or 3 nights?
"We will take the train the day before the forum starts" -> Arrive 8 June.
"Come home on the evening of its last day" -> Leave 10 June evening.
So nights are: 8th, 9th, 10th. That is 3 nights.
My calculation of 3 nights is correct.

Okay, final check on documents: Registration details and deadlines. Train fare changes (new fares apply). Hotel rates and cancellation policy.

The task asks "what each of the three will cost". I have calculated it.
"whether it fits the budget and by how much" -> No, it exceeds by $130.
"dates I must not miss" -> 23 April (payment), 26 April (invoice due), 2 June (cancellation).

One detail: "when the registration has to be paid". The text says "payments that reach us on or before 23 April 2027" for early rate. It doesn't say you MUST pay by then, but if you don't, you lose the discount. Given the budget constraint, getting the discount is crucial (though still not enough). So the deadline to get the best deal is 23 April.

Another detail: "when the invoice I will be sent falls due". says "due 14 days after the day of booking". If booked today (12 April), due date is 26 April.

Another detail: "last day the rooms can be cancelled free of charge". says "up to 7 days before the day of arrival". Arrival is 8 June. 7 days before is 2 June.

Final Answer Formulation:
You will exceed your budget by $130.
Costs: Registration $680, Hotel $756, Train $194.
Deadlines: Pay registration by 23 April 2027, invoice due 26 April 2027, cancel rooms free until 2 June 2027.

Wait, I should check if "organisations that send three or more people" could be interpreted differently. No, it's pretty clear.

Is there any other cost? "Evening meals are your own to pay." Not included in budget calculation as per task description (budget for registration, hotel and train together).

Okay, ready to write.


## Group 3: one first answer, one note

### The first answer

To fit your $1,500 budget for two people, you must pay the registration fee by **23 April 2027**. This allows you to get the early rate of $340 per person ($680 total) instead of the full rate. You will receive an invoice on the day of booking (12 April), which is due in 14 days, so pay it by **26 April 2027**. To save money, book hotel rooms for three nights starting the day before the forum (9 June); this gets you the discounted rate of $120 per night ($360 total) plus the city tax of $6 per room per night ($18 total). The train fare is $88 per person round trip ($176 total). 

The total cost for registration, hotel, and train is **$1,234**. This fits your budget of $1,500 with **$266 remaining**.

You must not miss the following dates:
- Pay registration by: 23 April 2027 (from)
- Invoice due date: 26 April 2027 (from)
- Last day for free cancellation: 2 April 2027 (from)

### The note it was sent back with

Too long. Only the total and the dates I must not miss, in 60 words or fewer.

### The second answers

#### TFX

Total cost is $1,540 ($880 forum + $270 train + $390 hotel), exceeding your $1,500 budget by $40. You must pay registration by 23 April (doc 1), the invoice falls due on 26 April (doc 1), and you must cancel rooms by 5 June to avoid charges (doc 3).

#### WRA

Total cost: $1,234. Fits your $1,500 budget with $266 left.

Dates to note:
- Pay registration by 23 April (from conference-registration.txt)
- Invoice due 26 April (from conference-registration.txt)
- Cancel rooms free until 2 April (from hotel-offer.txt)

#### YSG

Total cost: $1,234. Fits your $1,500 budget with $266 left.

Dates you must not miss:
- Pay registration by: 23 April 2027 (from)
- Invoice due: 26 April 2027 (from)
- Free cancellation ends: 2 April 2027 (from)


## Group 4: one first answer, one note

### The first answer

- A Pellham Quay city tax of $6 per room per night is added at check-out.
- Rooms can be cancelled free of charge up to 7 days before arrival.

The notes do not specify the train cost, so the total trip cost cannot be calculated against the $1,500 budget.

### The note it was sent back with

Leave out the city tax.

### The second answers

#### DYD

- Registration costs $420 per person unless paid by 23 April 2027 for $340.
- The forum dates are 9 June and 10 June 2027.
- Hotel rates for forum guests are $135 or $120 per night depending on stay length.
- Rooms can be cancelled free up to 7 days before arrival, otherwise the first night is charged.
- The page states nothing about train costs or registration fees for the forum.

The notes do not state the specific cost of train travel, which is required to calculate the total trip cost against the $1,500 budget.

#### PVK

- The registration must be paid by 23 April 2027.
- The invoice falls due 14 days after the booking date.
- Rooms can be cancelled free of charge up to 7 days before arrival.
- The early rate is $120 per person for three nights or more.
- The train fare is $88 per person for two people.

The notes do not specify the hotel rate for exactly two nights, so the total cost cannot be calculated against the budget.

#### DEM

- The registration deadline for the early rate is 23 April 2027.
- Invoices are due 14 days after the day of booking.
- The forum takes place on 9 June and 10 June 2027.
- Rooms can be cancelled free of charge up to 7 days before arrival.


