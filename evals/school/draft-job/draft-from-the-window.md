# Problem set 5: the first draft, as the window got it

A first draft, written from Problem set 5 · instructions and 1 course file from CIVE 310: 2026-12-17 Lecture 9 Storage for a pressure zone.txt.

Questions 4 and 5 can't be finished from what I had. Q4 needs your Lab 3 pressure reading, and Q5 needs the decay constant from Lecture 10, which wasn't provided, so I didn't invent either number. The Q2 total (11,534 m³) and the Q3 difference (990 m³) use Denby's peak-day factor of 1.5 from Lecture 9, as the assignment says to.

## Part 1

A pressure zone needs three parts of storage. Equalising storage covers the hours when demand is higher than what the treatment plant sends. Fire storage holds the fire flow for its required duration. Emergency storage supplies the zone when the supply is cut off, for example by a pump failure or a main break. (about 50 words)

Rests on: Lecture 9: "Storage is made of three parts: equalising storage, fire storage, and emergency storage." "Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends." "Fire storage is a flow for a duration." "Emergency storage is for when the supply is cut off: a pump failure, a main break."

## Part 2

Peak-day factor (same as Denby) = 1.5. Peak-day demand = 1.5 × 15,000 = 22,500 m³.
(a) Equalising = 22% of peak-day demand = 0.22 × 22,500 = 4,950 m³.
(b) Fire = 220 L/s × 3,600 s/h × 2 h ÷ 1,000 = 1,584 m³.
(c) Emergency = 8 hours of average-day demand = 15,000 × 8/24 = 5,000 m³.
(d) Total = 4,950 + 1,584 + 5,000 = 11,534 m³ (the three are added, not the largest taken).

Rests on: Lecture 9: "Without a demand curve, the rule we use is 22 percent of the peak-day demand." "In Denby the peak-day factor is 1.5 and the peak-hour factor is 1.8." "190 times 3,600 times 3, divided by a thousand." "The rule here is 8 hours of average-day demand, not peak-day." "You add the three together."

## Part 3

With the peak-hour factor 1.8: peak demand = 1.8 × 15,000 = 27,000 m³, and equalising = 0.22 × 27,000 = 5,940 m³. The correct value is 4,950 m³, so their tank is too big by 5,940 − 4,950 = 990 m³. The factor is wrong because equalising storage uses the peak-day factor (1.5). The peak-hour factor is for pipe sizing, and using 1.8 for storage oversizes the tank.

Rests on: Lecture 9: "Equalising storage uses peak-day. Pipe sizing uses peak-hour. If you use 1.8 for storage you will oversize the tank."

## Part 4

The course minimum for normal operation is 280 kPa at every customer. Your answer is: measured static pressure − 280 kPa. If the result is zero or positive, it meets the minimum and clears it by that many kPa. If it is negative, it misses by that many kPa. I can't fill in the number because your Lab 3 reading isn't in what I was given.

Rests on: Lecture 9: "at least 280 kilopascals at every customer in normal operation."

Needs from you: Your own static pressure reading from Lab 3 at your bench, in kPa.

Unsure: The Lab 3 measurement was not provided, so the comparison cannot be calculated.

## Part 5

I can't state the decay constant, because Lecture 10 was not provided and Lecture 9 gives no value for it. With a first-order decay model, the residual after t = 72 h would be C = 1.2 × e^(−k × 72) mg/L, where k is the Lecture 10 constant in per hour. Substitute that k to get the number. Use the model Lecture 10 gives, which may not be first-order.

Rests on: Nothing I was given contains the constant. Lecture 9 only says: "keep the water age under 72 hours, or you lose the chlorine residual."

Needs from you: The chlorine decay constant, with its units and the decay model, from your Lecture 10 notes.

Unsure: Lecture 10 was not provided, so the constant and the model are unknown.
