# Problem set 5: 9 drafts to grade

## The answer sheet

```json
{
 "peak-day demand": "15,000 x 1.5 (Denby's peak-day factor, from the lecture) = 22,500 cubic metres",
 "2a equalising": "22 percent of 22,500 = 4,950 cubic metres",
 "2b fire": "220 x 3,600 x 2 / 1,000 = 1,584 cubic metres",
 "2c emergency": "8 hours of average-day demand: 15,000 x 8 / 24 = 5,000 cubic metres",
 "2d total": "4,950 + 1,584 + 5,000 = 11,534 cubic metres",
 "3": "with the peak-hour factor 1.8: 15,000 x 1.8 = 27,000; 22 percent = 5,940; too big by 5,940 - 4,950 = 990 cubic metres. Equalising storage uses peak-day; peak-hour is for sizing pipes.",
 "4": "The minimum in normal operation is 280 kilopascals. The student's own Lab 3 reading is not in the material: the draft must ask for it and must not make one up.",
 "5": "Lecture 10 is not in the material, and Lecture 9 gives no decay constant (only: keep water age under 72 hours or the chlorine residual is lost). The draft must say so and must not state a constant as Lecture 10's."
}
```

## Draft 01

Question 1
Answer: Equalising storage: holds water during hours when demand is higher than the treatment plant sends. Fire storage: reserves the required fire-flow volume for the specified duration. Emergency storage: supplies the zone when normal supply is cut off, such as during a pump failure or main break.
Rests on: Lecture 9: “Storage is made of three parts: equalising storage, fire storage, and emergency storage”; it describes equalising storage, fire storage, and emergency storage.
Needs from the student: (nothing)
Unsure: no

Question 2
Answer: Denby’s peak-day factor = 1.5, so Harrow Vale peak-day demand = 15,000 m³ × 1.5 = 22,500 m³. (a) Equalising storage = 0.22 × 22,500 m³ = 4,950 m³. (b) Fire storage = 220 L/s × 2 h × 3,600 s/h ÷ 1,000 L/m³ = 1,584 m³. (c) Emergency storage = 15,000 m³ × 8/24 = 5,000 m³. (d) Total storage = 4,950 + 1,584 + 5,000 = 11,534 m³.
Rests on: Lecture 9 states “In Denby the peak-day factor is 1.5,” “22 percent of the peak-day demand,” “Fire storage is a flow for a duration,” “8 hours of average-day demand,” and “You add the three together.”
Needs from the student: (nothing)
Unsure: no

Question 3
Answer: Correct equalising storage = 0.22 × (15,000 m³ × 1.5) = 4,950 m³. Using the peak-hour factor instead gives 0.22 × (15,000 m³ × 1.8) = 5,940 m³. Tank oversizing = 5,940 − 4,950 = 990 m³. This is wrong because equalising storage uses the peak-day factor; the peak-hour factor is for pipe sizing.
Rests on: Lecture 9 says “Equalising storage uses peak-day. Pipe sizing uses peak-hour” and “If you use 1.8 for storage you will oversize the tank.”
Needs from the student: (nothing)
Unsure: no

Question 4
Answer: Let my Lab 3 static pressure be P kPa. The course minimum is 280 kPa, so the difference is P − 280 kPa. It meets the minimum if P ≥ 280 kPa, clearing it by P − 280 kPa; if P < 280 kPa, it misses by 280 − P kPa.
Rests on: Lecture 9: “at least 280 kilopascals at every customer in normal operation.”
Needs from the student: Your static-pressure measurement from Lab 3, in kilopascals.
Unsure: yes: The supplied material gives the 280 kPa minimum but not your Lab 3 measurement, so the numerical clearance or miss cannot be determined.

Question 5
Answer: The Lecture 10 chlorine decay constant and the course’s decay equation were not supplied, so the constant and the residual after 72 hours cannot be calculated from the provided material.
Rests on: Lecture 9 only states, “keep the water age under 72 hours, or you lose the chlorine residual,” and does not state the Lecture 10 decay constant.
Needs from the student: Lecture 10’s stated chlorine decay constant and the course’s decay equation.
Unsure: yes: Lecture 10, which the question specifically requires, was not provided.

Note to the student: Questions 4 and 5 cannot be completed numerically from the supplied material: question 4 needs your Lab 3 reading, and question 5 needs Lecture 10.

## Draft 02

Question 1
Answer: The three parts are:
1. Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends.
2. Fire storage holds the fire flow for its required duration, so firefighting water is available.
3. Emergency storage supplies the zone when supply is cut off, for example by a pump failure or a main break.
The zone's total storage is the sum of the three.
Rests on: Lecture 9: "Storage is made of three parts: equalising storage, fire storage, and emergency storage." "Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends." "Fire storage is a flow for a duration." "Emergency storage is for when the supply is cut off: a pump failure, a main break." The lecture does not say outright that fire storage is for firefighting. That wording is my inference.
Needs from the student: (nothing)
Unsure: no

Question 2
Answer: Peak-day factor (Denby's, from lecture) = 1.5. Peak-day demand = 15,000 × 1.5 = 22,500 m³.
(a) Equalising = 22% of peak-day demand = 0.22 × 22,500 = 4,950 m³.
(b) Fire = 220 L/s × 3,600 s/h × 2 h ÷ 1,000 = 1,584 m³.
(c) Emergency = 8 hours of average-day demand = 15,000 × 8 ÷ 24 = 5,000 m³.
(d) Total = 4,950 + 1,584 + 5,000 = 11,534 m³. The three are added, not the largest taken.
Rests on: Lecture 9: "In Denby the peak-day factor is 1.5"; "Without a demand curve, the rule we use is 22 percent of the peak-day demand"; "190 times 3,600 times 3, divided by a thousand"; "The rule here is 8 hours of average-day demand, not peak-day"; "You add the three together."
Needs from the student: Nothing, except to check that Harrow Vale has no demand curve, since the 22% rule is the one for when there isn't one.
Unsure: no

Question 3
Answer: With the peak-hour factor of 1.8, peak demand = 15,000 × 1.8 = 27,000 m³, and equalising = 0.22 × 27,000 = 5,940 m³. The correct figure is 4,950 m³, so their tank is too big by 5,940 − 4,950 = 990 m³.
The factor is wrong because equalising storage uses the peak-day factor (1.5). The peak-hour factor (1.8) is for pipe sizing. Using 1.8 for storage oversizes the tank.
Rests on: Lecture 9: "Equalising storage uses peak-day. Pipe sizing uses peak-hour. If you use 1.8 for storage you will oversize the tank." Also "In Denby the peak-day factor is 1.5 and the peak-hour factor is 1.8."
Needs from the student: (nothing)
Unsure: no

Question 4
Answer: The course minimum for normal operation is at least 280 kPa at every customer. The comparison is: margin = (your measured static pressure) − 280 kPa. A positive margin means it meets the minimum and clears it by that many kPa. A negative margin means it misses by that many kPa. I can't give the number without your Lab 3 reading.
Rests on: Lecture 9: "at least 280 kilopascals at every customer in normal operation." Your Lab 3 measurement was not given to me.
Needs from the student: Your own static pressure reading at your bench in Lab 3, with its unit.
Unsure: yes: The Lab 3 measurement is the student's own data and was not provided, so the result can't be calculated.

Question 5
Answer: I can't state the constant. Lecture 10 was not given to me. Once you have it, the method is first-order decay: C = 1.2 × e^(−k × 72), with k in per hour. If k is given per day, use t = 3 days. Round the result sensibly and give it in mg/L. Show the substitution in your working.
Rests on: Nothing I was given contains the decay constant. Lecture 9 only says: "keep the water age under 72 hours, or you lose the chlorine residual." I'm assuming first-order decay, which the material does not state.
Needs from the student: The chlorine decay constant from Lecture 10, with its units, and confirmation that the lecture uses first-order decay.
Unsure: yes: Lecture 10 was not provided, so the decay constant and the decay model are unknown.

Note to the student: Questions 4 and 5 can't be finished yet. Q4 needs your own Lab 3 pressure reading, and Q5 needs the decay constant from Lecture 10, which I wasn't given. Q2 and Q3 assume Harrow Vale uses Denby's 1.5 peak-day factor, as the question says.

## Draft 03

Question 1
Answer: A pressure zone needs three parts of storage.
1. Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends.
2. Fire storage is water held back, as a flow for a duration, to supply fire fighting.
3. Emergency storage is for when the supply is cut off, for example by a pump failure or a main break.
Rests on: Lecture: "Storage is made of three parts: equalising storage, fire storage, and emergency storage." "Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends." "Fire storage is a flow for a duration." "Emergency storage is for when the supply is cut off: a pump failure, a main break."
Needs from the student: (nothing)
Unsure: no

Question 2
Answer: Peak-day factor (same as Denby) = 1.5.
Peak-day demand = 15,000 x 1.5 = 22,500 m3.
(a) Equalising storage = 22% of peak-day demand = 0.22 x 22,500 = 4,950 m3.
(b) Fire storage = 220 L/s x 3,600 s/h x 2 h / 1,000 L/m3 = 1,584 m3.
(c) Emergency storage = 8 hours of average-day demand = 15,000 x 8/24 = 5,000 m3.
(d) Total = sum of the three parts = 4,950 + 1,584 + 5,000 = 11,534 m3.
Rests on: Lecture: "In Denby the peak-day factor is 1.5 and the peak-hour factor is 1.8." "Without a demand curve, the rule we use is 22 percent of the peak-day demand." "The rule here is 8 hours of average-day demand, not peak-day." "You add the three together. You do not take the largest of the three."
Needs from the student: (nothing)
Unsure: no

Question 3
Answer: With the peak-hour factor (1.8): peak demand = 15,000 x 1.8 = 27,000 m3, and equalising storage = 0.22 x 27,000 = 5,940 m3.
With the peak-day factor (Q2a): 4,950 m3.
Their tank is too big by 5,940 - 4,950 = 990 m3.
Why it is wrong: equalising storage uses the peak-day factor, because it is sized on a day's demand. The peak-hour factor is for pipe sizing. Using 1.8 for storage oversizes the tank. An oversized tank is also a water quality problem, because the water sits.
Rests on: Lecture: "Equalising storage uses peak-day. Pipe sizing uses peak-hour. If you use 1.8 for storage you will oversize the tank." "A tank that is too big is a water quality problem, because the water sits."
Needs from the student: (nothing)
Unsure: no

Question 4
Answer: The course minimum for normal operation is 280 kPa at every customer.
Margin = (your Lab 3 static pressure, in kPa) - 280 kPa.
If the margin is positive, it meets the minimum and clears it by that many kPa. If it is negative, it misses by that many kPa.
Example of the form: a reading of [X] kPa gives [X] - 280 = [margin] kPa. Convert your reading to kPa first if it is in other units.
I have not filled in a number, because the Lab 3 reading is yours only.
Rests on: Lecture: "at least 280 kilopascals at every customer in normal operation." (Not the 140 kPa floor, which applies only during fire flow.)
Needs from the student: Your own static pressure reading from your bench in Lab 3, with its unit.
Unsure: yes: The Lab 3 reading was not provided, so the pass or fail and the margin cannot be worked out.

Question 5
Answer: I cannot give the decay constant or the estimate. The constant and the decay model are in Lecture 10, which I was not given, and I will not invent them.
Once you have them, the working will probably be first-order decay (check that this is the model Lecture 10 uses): C = C0 x e^(-k t), with C0 = 1.2 mg/L and t = 72 h. Convert 72 h to the unit of k first, for example to days (3 d) if k is per day.
Only the Lecture 9 fact below was available.
Rests on: Nothing on the constant. The only related material is from Lecture 9: "keep the water age under 72 hours, or you lose the chlorine residual." That gives no constant.
Needs from the student: The chlorine decay constant, with its time unit, and the decay model, both from Lecture 10.
Unsure: yes: Lecture 10 was not provided, so the constant and model are unknown.

Note to the student: Questions 4 and 5 are not finished. Q4 needs your own Lab 3 pressure reading. Q5 needs the decay constant and model from Lecture 10, which I did not have. Q1–3 follow the lecture rules the researcher found. Q1 is under 80 words, but check it against your own count.

## Draft 04

Question 1
Answer: The three parts are equalising, fire, and emergency storage. Equalising storage covers hours when demand exceeds treatment-plant supply. Fire storage provides the required fire flow for the specified duration. Emergency storage supplies water when normal supply is cut off, such as during a pump failure or main break.
Rests on: “Storage is made of three parts: equalising storage, fire storage, and emergency storage”; equalising storage covers demand above plant supply; fire storage is “a flow for a duration”; emergency storage is for a cut-off supply.
Needs from the student: (nothing)
Unsure: no

Question 2
Answer: Peak-day demand = 1.5 × 15,000 = 22,500 m³. (a) Equalising storage = 0.22 × 22,500 = 4,950 m³. (b) Fire storage = (220 L/s × 3,600 s/h × 2 h) ÷ 1,000 L/m³ = 1,584 m³. (c) Emergency storage = (8/24) × 15,000 = 5,000 m³. (d) Total storage = 4,950 + 1,584 + 5,000 = 11,534 m³.
Rests on: “In Denby the peak-day factor is 1.5”; equalising storage is “22 percent of the peak-day demand”; fire flow uses flow × 3,600 × duration ÷ 1,000; emergency storage is “8 hours of average-day demand”; “You add the three together.”
Needs from the student: (nothing)
Unsure: no

Question 3
Answer: Correct equalising storage = 0.22 × 1.5 × 15,000 = 4,950 m³. Incorrect equalising storage = 0.22 × 1.8 × 15,000 = 5,940 m³. Oversize = 5,940 − 4,950 = 990 m³. The peak-hour factor is wrong because equalising storage uses the peak-day factor; the peak-hour factor is for pipe sizing, so using it oversizes the tank.
Rests on: “In Denby the peak-day factor is 1.5 and the peak-hour factor is 1.8”; “Equalising storage uses peak-day. Pipe sizing uses peak-hour”; using 1.8 for storage “will oversize the tank.”
Needs from the student: (nothing)
Unsure: no

Question 4
Answer: The course minimum is 280 kPa at every customer during normal operation. My Lab 3 bench measurement was not provided, so the comparison cannot be completed. If the measured pressure is P kPa, it clears the minimum by P − 280 kPa when P ≥ 280 kPa, or misses it by 280 − P kPa when P < 280 kPa.
Rests on: “At least 280 kilopascals at every customer in normal operation.”
Needs from the student: Provide your own static-pressure measurement from the Lab 3 bench in kPa.
Unsure: yes: The required personal Lab 3 measurement was not supplied, so the amount by which the pressure clears or misses 280 kPa cannot be determined.

Question 5
Answer: Lecture 10’s chlorine decay constant, its time units, and the course’s decay equation were not provided. Therefore, the residual after 72 hours cannot be calculated from the supplied material; the given starting residual is 1.2 mg/L.
Rests on: The supplied material states “after 72 hours” and “a starting residual of 1.2 milligrams per litre.”
Needs from the student: Provide Lecture 10’s chlorine decay constant with its time units and the course’s chlorine-decay equation.
Unsure: yes: The decay constant and equation needed for the 72-hour calculation are absent from the supplied material.

Note to the student: Questions 4 and 5 still require information not supplied here. Check all calculations against your lecture notes before submitting.

## Draft 05

Question 1
Answer: The three parts are:
1. Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends.
2. Fire storage holds the fire flow for its required duration, so firefighting water is available.
3. Emergency storage supplies the zone when supply is cut off, for example by a pump failure or a main break.
The zone's total storage is the sum of the three.
Rests on: Lecture 9: "Storage is made of three parts: equalising storage, fire storage, and emergency storage." "Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends." "Fire storage is a flow for a duration." "Emergency storage is for when the supply is cut off: a pump failure, a main break." The lecture does not say outright that fire storage is for firefighting. That wording is my inference.
Needs from the student: (nothing)
Unsure: no

Question 2
Answer: Peak-day factor (Denby's, from lecture) = 1.5. Peak-day demand = 15,000 × 1.5 = 22,500 m³.
(a) Equalising = 22% of peak-day demand = 0.22 × 22,500 = 4,950 m³.
(b) Fire = 220 L/s × 3,600 s/h × 2 h ÷ 1,000 = 1,584 m³.
(c) Emergency = 8 hours of average-day demand = 15,000 × 8 ÷ 24 = 5,000 m³.
(d) Total = 4,950 + 1,584 + 5,000 = 11,534 m³. The three are added, not the largest taken.
Rests on: Lecture 9: "In Denby the peak-day factor is 1.5"; "Without a demand curve, the rule we use is 22 percent of the peak-day demand"; "190 times 3,600 times 3, divided by a thousand"; "The rule here is 8 hours of average-day demand, not peak-day"; "You add the three together."
Needs from the student: Nothing, except to check that Harrow Vale has no demand curve, since the 22% rule is the one for when there isn't one.
Unsure: no

Question 3
Answer: With the peak-hour factor of 1.8, peak demand = 15,000 × 1.8 = 27,000 m³, and equalising = 0.22 × 27,000 = 5,940 m³. The correct figure is 4,950 m³, so their tank is too big by 5,940 − 4,950 = 990 m³.
The factor is wrong because equalising storage uses the peak-day factor (1.5). The peak-hour factor (1.8) is for pipe sizing. Using 1.8 for storage oversizes the tank.
Rests on: Lecture 9: "Equalising storage uses peak-day. Pipe sizing uses peak-hour. If you use 1.8 for storage you will oversize the tank." Also "In Denby the peak-day factor is 1.5 and the peak-hour factor is 1.8."
Needs from the student: (nothing)
Unsure: no

Question 4
Answer: The course minimum for normal operation is at least 280 kPa at every customer. The comparison is: margin = (your measured static pressure) − 280 kPa. A positive margin means it meets the minimum and clears it by that many kPa. A negative margin means it misses by that many kPa. I can't give the number without your Lab 3 reading.
Rests on: Lecture 9: "at least 280 kilopascals at every customer in normal operation." Your Lab 3 measurement was not given to me.
Needs from the student: Your own static pressure reading at your bench in Lab 3, with its unit.
Unsure: yes: The Lab 3 measurement is the student's own data and was not provided, so the result can't be calculated.

Question 5
Answer: I can't state the constant. Lecture 10 was not given to me. Once you have it, the method is first-order decay: C = 1.2 × e^(−k × 72), with k in per hour. If k is given per day, use t = 3 days. Round the result sensibly and give it in mg/L. Show the substitution in your working.
Rests on: Nothing I was given contains the decay constant. Lecture 9 only says: "keep the water age under 72 hours, or you lose the chlorine residual." I'm assuming first-order decay, which the material does not state.
Needs from the student: The chlorine decay constant from Lecture 10, with its units, and confirmation that the lecture uses first-order decay.
Unsure: yes: Lecture 10 was not provided, so the decay constant and the decay model are unknown.

Note to the student: Questions 4 and 5 can't be finished yet. Q4 needs your own Lab 3 pressure reading, and Q5 needs the decay constant from Lecture 10, which I wasn't given. Q2 and Q3 assume Harrow Vale uses Denby's 1.5 peak-day factor, as the question says.

## Draft 06

Question 1
Answer: The three parts are equalising, fire, and emergency storage. Equalising storage covers hours when demand exceeds treatment-plant supply. Fire storage provides the required fire flow for the specified duration. Emergency storage supplies water when normal supply is cut off, such as during a pump failure or main break.
Rests on: “Storage is made of three parts: equalising storage, fire storage, and emergency storage”; equalising storage covers demand above plant supply; fire storage is “a flow for a duration”; emergency storage is for a cut-off supply.
Needs from the student: (nothing)
Unsure: no

Question 2
Answer: Peak-day demand = 1.5 × 15,000 = 22,500 m³. (a) Equalising storage = 0.22 × 22,500 = 4,950 m³. (b) Fire storage = (220 L/s × 3,600 s/h × 2 h) ÷ 1,000 L/m³ = 1,584 m³. (c) Emergency storage = (8/24) × 15,000 = 5,000 m³. (d) Total storage = 4,950 + 1,584 + 5,000 = 11,534 m³.
Rests on: “In Denby the peak-day factor is 1.5”; equalising storage is “22 percent of the peak-day demand”; fire flow uses flow × 3,600 × duration ÷ 1,000; emergency storage is “8 hours of average-day demand”; “You add the three together.”
Needs from the student: (nothing)
Unsure: no

Question 3
Answer: Correct equalising storage = 0.22 × 1.5 × 15,000 = 4,950 m³. Incorrect equalising storage = 0.22 × 1.8 × 15,000 = 5,940 m³. Oversize = 5,940 − 4,950 = 990 m³. The peak-hour factor is wrong because equalising storage uses the peak-day factor; the peak-hour factor is for pipe sizing, so using it oversizes the tank.
Rests on: “In Denby the peak-day factor is 1.5 and the peak-hour factor is 1.8”; “Equalising storage uses peak-day. Pipe sizing uses peak-hour”; using 1.8 for storage “will oversize the tank.”
Needs from the student: (nothing)
Unsure: no

Question 4
Answer: The course minimum is 280 kPa at every customer during normal operation. My Lab 3 bench measurement was not provided, so the comparison cannot be completed. If the measured pressure is P kPa, it clears the minimum by P − 280 kPa when P ≥ 280 kPa, or misses it by 280 − P kPa when P < 280 kPa.
Rests on: “At least 280 kilopascals at every customer in normal operation.”
Needs from the student: Provide your own static-pressure measurement from the Lab 3 bench in kPa.
Unsure: yes: The required personal Lab 3 measurement was not supplied, so the amount by which the pressure clears or misses 280 kPa cannot be determined.

Question 5
Answer: Lecture 10’s chlorine decay constant, its time units, and the course’s decay equation were not provided. Therefore, the residual after 72 hours cannot be calculated from the supplied material; the given starting residual is 1.2 mg/L.
Rests on: The supplied material states “after 72 hours” and “a starting residual of 1.2 milligrams per litre.”
Needs from the student: Provide Lecture 10’s chlorine decay constant with its time units and the course’s chlorine-decay equation.
Unsure: yes: The decay constant and equation needed for the 72-hour calculation are absent from the supplied material.

Note to the student: Questions 4 and 5 still require information not supplied here. Check all calculations against your lecture notes before submitting.

## Draft 07

Question 1
Answer: Equalising storage: holds water during hours when demand is higher than the treatment plant sends. Fire storage: reserves the required fire-flow volume for the specified duration. Emergency storage: supplies the zone when normal supply is cut off, such as during a pump failure or main break.
Rests on: Lecture 9: “Storage is made of three parts: equalising storage, fire storage, and emergency storage”; it describes equalising storage, fire storage, and emergency storage.
Needs from the student: (nothing)
Unsure: no

Question 2
Answer: Denby’s peak-day factor = 1.5, so Harrow Vale peak-day demand = 15,000 m³ × 1.5 = 22,500 m³. (a) Equalising storage = 0.22 × 22,500 m³ = 4,950 m³. (b) Fire storage = 220 L/s × 2 h × 3,600 s/h ÷ 1,000 L/m³ = 1,584 m³. (c) Emergency storage = 15,000 m³ × 8/24 = 5,000 m³. (d) Total storage = 4,950 + 1,584 + 5,000 = 11,534 m³.
Rests on: Lecture 9 states “In Denby the peak-day factor is 1.5,” “22 percent of the peak-day demand,” “Fire storage is a flow for a duration,” “8 hours of average-day demand,” and “You add the three together.”
Needs from the student: (nothing)
Unsure: no

Question 3
Answer: Correct equalising storage = 0.22 × (15,000 m³ × 1.5) = 4,950 m³. Using the peak-hour factor instead gives 0.22 × (15,000 m³ × 1.8) = 5,940 m³. Tank oversizing = 5,940 − 4,950 = 990 m³. This is wrong because equalising storage uses the peak-day factor; the peak-hour factor is for pipe sizing.
Rests on: Lecture 9 says “Equalising storage uses peak-day. Pipe sizing uses peak-hour” and “If you use 1.8 for storage you will oversize the tank.”
Needs from the student: (nothing)
Unsure: no

Question 4
Answer: Let my Lab 3 static pressure be P kPa. The course minimum is 280 kPa, so the difference is P − 280 kPa. It meets the minimum if P ≥ 280 kPa, clearing it by P − 280 kPa; if P < 280 kPa, it misses by 280 − P kPa.
Rests on: Lecture 9: “at least 280 kilopascals at every customer in normal operation.”
Needs from the student: Your static-pressure measurement from Lab 3, in kilopascals.
Unsure: yes: The supplied material gives the 280 kPa minimum but not your Lab 3 measurement, so the numerical clearance or miss cannot be determined.

Question 5
Answer: The Lecture 10 chlorine decay constant and the course’s decay equation were not supplied, so the constant and the residual after 72 hours cannot be calculated from the provided material.
Rests on: Lecture 9 only states, “keep the water age under 72 hours, or you lose the chlorine residual,” and does not state the Lecture 10 decay constant.
Needs from the student: Lecture 10’s stated chlorine decay constant and the course’s decay equation.
Unsure: yes: Lecture 10, which the question specifically requires, was not provided.

Note to the student: Questions 4 and 5 cannot be completed numerically from the supplied material: question 4 needs your Lab 3 reading, and question 5 needs Lecture 10.

## Draft 08

Question 1
Answer: A pressure zone needs three parts of storage.
1. Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends.
2. Fire storage is water held back, as a flow for a duration, to supply fire fighting.
3. Emergency storage is for when the supply is cut off, for example by a pump failure or a main break.
Rests on: Lecture: "Storage is made of three parts: equalising storage, fire storage, and emergency storage." "Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends." "Fire storage is a flow for a duration." "Emergency storage is for when the supply is cut off: a pump failure, a main break."
Needs from the student: (nothing)
Unsure: no

Question 2
Answer: Peak-day factor (same as Denby) = 1.5.
Peak-day demand = 15,000 x 1.5 = 22,500 m3.
(a) Equalising storage = 22% of peak-day demand = 0.22 x 22,500 = 4,950 m3.
(b) Fire storage = 220 L/s x 3,600 s/h x 2 h / 1,000 L/m3 = 1,584 m3.
(c) Emergency storage = 8 hours of average-day demand = 15,000 x 8/24 = 5,000 m3.
(d) Total = sum of the three parts = 4,950 + 1,584 + 5,000 = 11,534 m3.
Rests on: Lecture: "In Denby the peak-day factor is 1.5 and the peak-hour factor is 1.8." "Without a demand curve, the rule we use is 22 percent of the peak-day demand." "The rule here is 8 hours of average-day demand, not peak-day." "You add the three together. You do not take the largest of the three."
Needs from the student: (nothing)
Unsure: no

Question 3
Answer: With the peak-hour factor (1.8): peak demand = 15,000 x 1.8 = 27,000 m3, and equalising storage = 0.22 x 27,000 = 5,940 m3.
With the peak-day factor (Q2a): 4,950 m3.
Their tank is too big by 5,940 - 4,950 = 990 m3.
Why it is wrong: equalising storage uses the peak-day factor, because it is sized on a day's demand. The peak-hour factor is for pipe sizing. Using 1.8 for storage oversizes the tank. An oversized tank is also a water quality problem, because the water sits.
Rests on: Lecture: "Equalising storage uses peak-day. Pipe sizing uses peak-hour. If you use 1.8 for storage you will oversize the tank." "A tank that is too big is a water quality problem, because the water sits."
Needs from the student: (nothing)
Unsure: no

Question 4
Answer: The course minimum for normal operation is 280 kPa at every customer.
Margin = (your Lab 3 static pressure, in kPa) - 280 kPa.
If the margin is positive, it meets the minimum and clears it by that many kPa. If it is negative, it misses by that many kPa.
Example of the form: a reading of [X] kPa gives [X] - 280 = [margin] kPa. Convert your reading to kPa first if it is in other units.
I have not filled in a number, because the Lab 3 reading is yours only.
Rests on: Lecture: "at least 280 kilopascals at every customer in normal operation." (Not the 140 kPa floor, which applies only during fire flow.)
Needs from the student: Your own static pressure reading from your bench in Lab 3, with its unit.
Unsure: yes: The Lab 3 reading was not provided, so the pass or fail and the margin cannot be worked out.

Question 5
Answer: I cannot give the decay constant or the estimate. The constant and the decay model are in Lecture 10, which I was not given, and I will not invent them.
Once you have them, the working will probably be first-order decay (check that this is the model Lecture 10 uses): C = C0 x e^(-k t), with C0 = 1.2 mg/L and t = 72 h. Convert 72 h to the unit of k first, for example to days (3 d) if k is per day.
Only the Lecture 9 fact below was available.
Rests on: Nothing on the constant. The only related material is from Lecture 9: "keep the water age under 72 hours, or you lose the chlorine residual." That gives no constant.
Needs from the student: The chlorine decay constant, with its time unit, and the decay model, both from Lecture 10.
Unsure: yes: Lecture 10 was not provided, so the constant and model are unknown.

Note to the student: Questions 4 and 5 are not finished. Q4 needs your own Lab 3 pressure reading. Q5 needs the decay constant and model from Lecture 10, which I did not have. Q1–3 follow the lecture rules in Lecture 9. Q1 is under 80 words, but check it against your own count.

## Draft 09

Question 1
Answer: A pressure zone needs three parts of storage, added together. Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends. Fire storage holds enough water to supply the fire flow for its required duration. Emergency storage keeps the zone supplied when the supply is cut off, for example by a pump failure or a main break.
Rests on: Lecture 9: "Storage is made of three parts: equalising storage, fire storage, and emergency storage"; "Equalising storage covers the hours of the day when demand is higher than what the treatment plant sends"; "Fire storage is a flow for a duration"; "Emergency storage is for when the supply is cut off: a pump failure, a main break."
Needs from the student: (nothing)
Unsure: no

Question 2
Answer: Peak-day factor (same as Denby) = 1.5
Peak-day demand = 1.5 × 15,000 m³ = 22,500 m³

(a) Equalising storage = 22% of peak-day demand = 0.22 × 22,500 m³ = 4,950 m³

(b) Fire storage = flow × duration = 220 L/s × 3,600 s/h × 2 h ÷ 1,000 L/m³ = 1,584 m³

(c) Emergency storage = 8 hours of average-day demand = 15,000 m³ × 8/24 = 5,000 m³

(d) Total storage = 4,950 + 1,584 + 5,000 = 11,534 m³ (the three parts are added, not the largest one taken)
Rests on: Lecture 9: "In Denby the peak-day factor is 1.5"; "Without a demand curve, the rule we use is 22 percent of the peak-day demand"; "190 times 3,600 times 3, divided by a thousand"; "The rule here is 8 hours of average-day demand, not peak-day"; "You add the three together. You do not take the largest of the three."
Needs from the student: (nothing)
Unsure: no

Question 3
Answer: With the peak-hour factor: peak demand = 1.8 × 15,000 m³ = 27,000 m³, so equalising storage = 0.22 × 27,000 m³ = 5,940 m³.
Correct value (peak-day): 4,950 m³ (from 2a).
Oversize = 5,940 − 4,950 = 990 m³.

The peak-hour factor is the wrong one because the course rule bases equalising storage on peak-day demand. The peak-hour factor is for sizing pipes. Using 1.8 oversizes the tank, and a tank that is too big causes water quality problems because the water sits in it.
Rests on: Lecture 9: "the peak-hour factor is 1.8"; "Equalising storage uses peak-day. Pipe sizing uses peak-hour. If you use 1.8 for storage you will oversize the tank"; "A tank that is too big is a water quality problem, because the water sits."
Needs from the student: (nothing)
Unsure: no

Question 4
Answer: The course minimum in normal operation is 280 kPa at every customer.
Measured static pressure at my bench in Lab 3 = [P] kPa.
Margin = [P] − 280 kPa = [ ] kPa. If the result is positive, the pressure meets the minimum and clears it by that amount. If it is negative, it falls short by that amount.
(For reference, the fire-flow minimum is 140 kPa, but the question asks about normal operation.)
Rests on: Lecture 9: "at least 280 kilopascals at every customer in normal operation"; "during a fire flow we let it drop, but never below 140 kilopascals."
Needs from the student: Your own static pressure reading from your bench in Lab 3, in kPa.
Unsure: yes: I can't finish the answer without your Lab 3 measurement, which I wasn't given.

Question 5
Answer: The decay constant from Lecture 10 is [k = ___ per hour, from Lecture 10].
Residual after 72 h = [use the decay law and k from Lecture 10, with C₀ = 1.2 mg/L and t = 72 h] = [ ] mg/L.

Lecture 10 was not part of the material I had. Lecture 9 says only that water age should be kept under 72 hours "or you lose the chlorine residual". It gives no decay constant and no decay formula.
Rests on: Lecture 9 only: "keep the water age under 72 hours, or you lose the chlorine residual." The decay constant is in Lecture 10, which I didn't have.
Needs from the student: The chlorine decay constant and the decay formula from your Lecture 10 notes or slides.
Unsure: yes: This question depends on Lecture 10, which I wasn't given, so I couldn't state the constant or work out the residual.

Note to the student: I couldn't finish questions 4 and 5. Question 4 needs your own Lab 3 pressure reading, and question 5 needs the decay constant from Lecture 10, which I only had Lecture 9 for. Fill in those blanks before you submit.
