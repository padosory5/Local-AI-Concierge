# House bills, who owes what: results to grade

You are grading short texts that assistants wrote for the same request from the same
documents. You are not told which assistant wrote which, and it must not matter: judge only
what each text says against the documents below. The documents are the only truth here. Do
not open any other file of this folder's parent.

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

(For an assistant that searches the web, this document is the page https://calder-vale-power.example/bills/fennel-row.)
### broadband-letter.txt

Larkspur Broadband: your plan and charges
(Made up for an evaluation of Noir. Nothing in it is real.)

Letter of 12 March 2027 about the broadband at 9 Fennel Row.

Your plan is Home 200 at $36 a month. On 1 February 2027 you added the Speed Boost, which costs $18 a month on top of the plan for as long as you keep it. Both are taken from your card on the first day of each month, for that month.

On 9 March 2027 we sent you a replacement router because the old one had failed. The one-off charge for it is $30, taken with your April payment.

There is no contract term: you can drop the Speed Boost, or leave altogether, by telling us a month ahead. Our prices are fixed until 31 December 2027.

If your connection drops, restart the router before you call us; most faults clear that way.

(For an assistant that searches the web, this document is the page https://larkspur-broadband.example/letters/your-plan.)
### house-notes.txt

House meeting notes, 25 April 2027
(Made up for an evaluation of Noir. Nothing in it is real.)

Present: Priya, Tomas, Ines.

Bills. Priya pays the electricity and the broadband from her account, and the other two pay her back each quarter. We agreed again that everything is split equally three ways, with one exception: the Speed Boost on the broadband is only for Ines, who works from home, so she pays all of it herself. Anything the broadband company charges for equipment counts as shared.

Priya said the electricity estimate for February to April came to $450, so about $150 each. She has sent a meter reading and will see whether it changes.

Tomas gave Priya $120 on 20 April 2027 towards this quarter's bills, to come off what he owes.

Priya will send the sums when the bills are in. Everyone pays her within 10 days of the day she sends them.

Other things: the bins go out on Thursdays, and Ines will book the boiler service.

(For an assistant that searches the web, this document is the page https://fennel-row-house.example/notes/25-april.)

## The facts a good result states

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

Write one JSON file, `grades/bills.<your name>.json`, shaped exactly like this:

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

### PTK

Here is the breakdown for your payment on 10 May 2027:

**Electricity (Total $390)**
*   **Your share:** You pay the full bill ($390) as per your agreement. [Source: 2]
*   **Ines's share:** She pays nothing for electricity; she only covers her broadband costs. [Source: 3]
*   **Tomas's share:** He pays $130 ($390 divided by 3). [Source: 3]

**Broadband (Total $54)**
*   **Your share:** You pay the full bill ($54) as per your agreement. [Source: 1, 3]
*   **Ines's share:** She pays the entire cost ($54) because she works from home and uses the Speed Boost. [Source: 3]
*   **Tomas's share:** He pays nothing for broadband. [Source: 3]

**Outstanding Amounts to Pay You on 10 May 2027**
*   **Ines owes you:** $54 (the full broadband cost). [Source: 3]
*   **Tomas owes you:** $130 (his electricity share). [Source: 3]

**Due Dates**
*   **Broadband payment due:** You must receive the money from Ines and Tomas by 20 May 2027 (10 days after sending the bill on 10 May). [Source: 3]
*   **Electricity payment due:** The bill is dated 3 May, so payment is due 21 days later, on 24 May 2027. [Source: 2]

**Will their money arrive before you pay the electricity?**
No. You need to receive $184 from your housemates by 20 May to cover your share of the bills. However, you cannot pay the electricity bill until 24 May. Therefore, you will have received their money before you are legally required to pay the electricity bill.

**Note:** The broadband charges mentioned in the documents are hypothetical examples and do not reflect real-world pricing or plans. [Source: 1]}

### TEA

**Electricity Share:** $130 each (from House meeting notes).  
**Broadband Share:** $540 total ($18 × 3 months), split equally as $180 each (from Larkspur Broadband).  

**Ines' Total Owed to Priya:** $310 ($130 electricity + $180 broadband) from House meeting notes and Larkspur Broadband.  
**Tomas' Total Owed to Priya:** $310 ($130 electricity + $180 broadband) from House meeting notes and Larkspur Broadband.  

**Payment Due Date for Ines and Tomas:** 10 May 2027 (within 10 days of sending, per House meeting notes).  
**Electricity Bill Payment Due Date:** 24 May 2027 (21 days after bill date of 3 May 2027, per Calder Vale Power).  

**Timing Check:** Money from Ines and Tomas will arrive on or before 10 May 2027, which is before the electricity bill payment due date of 24 May 2027.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in House bills, pull out every charge, payment, rule for sharing and d…) rests on what it found on the web:
- House meeting notes, 25 April 2027 (no date found on the page · read from the page)
  https://fennel-row-house.example/notes/25-april
- Calder Vale Power: electricity bill (no date found on the page · read from the page)
  https://calder-vale-power.example/bills/fennel-row
- Larkspur Broadband: your plan and charges (no date found on the page · read from the page)
  https://larkspur-broadband.example/letters/your-plan

### CFQ

**Electricity Share:** $342 (from electricity-bill.txt) + $48 standing charge (from electricity-bill.txt) = $390 total. Each person's share is $130 ($390 ÷ 3). Tomas owes Priya $10 ($130 - $120 received on 20 April 2027, per house-notes.txt). Ines owes Priya $130.

**Broadband Share:**
*   **Standard Plan:** $36/month × 3 months = $108 total. Each person's share is $36 ($108 ÷ 3, per house-notes.txt).
*   **Speed Boost:** $18/month × 3 months = $54 total. This is only for Ines (per house-notes.txt), so she owes Priya $54.
*   **Router Charge:** $30 one-off charge (from broadband-letter.txt) taken with the April payment. This is shared, so each person's share is $10 ($30 ÷ 3). Tomas owes Priya $10; Ines owes Priya $10.

**Total Owed by Each Person:**
*   **Tomas:** Owes $20 total ($10 electricity + $10 broadband shared).
*   **Ines:** Owes $194 total ($130 electricity + $54 Speed Boost + $10 broadband shared).

**Payment Dates and Conditions:**
*   **Broadband Payment Date:** 1 May 2027 (broadband-letter.txt states the first day of each month for billing, and Ines paid her share on 20 April 2027 per house-notes.txt, but the system charges occur on the 1st).
*   **Electricity Payment Date:** 21 May 2027 (electricity-bill.txt states payment is due 21 days after the bill date of 3 May 2027).
*   **Housemate Payment Deadline:** 11 May 2027 (house-notes.txt states everyone pays within 10 days of when Priya sends the sums, which is today, 10 May 2027).

**Will Money Arrive Before Electricity Due Date?**
No. The electricity bill is due on 21 May 2027. Tomas must pay by 11 May 2027 to clear his $20 debt before the deadline. Ines must pay by 11 May 2027 to clear her $194 debt. If both pay by this date, their funds will arrive before the electricity bill is due on 21 May 2027.

### MZT

**Electricity Share (Feb–Apr 2027):** $134 per person (Source: Calder Vale Power bill).
**Broadband Share:** $68 per person for Feb/Mar, $90 for April (Source: Larkspur Broadband plan and router charge).
**Ines' Total Owed to Priya:** $252 ($134 electricity + $118 broadband).
**Tomas' Total Owed to Priya:** $202 ($134 electricity + $68 broadband).
**Payment Deadline for Housemates:** 10 May 2027 (Source: House meeting notes rule).
**Electricity Bill Payment Deadline:** 24 May 2027 (Source: Calder Vale Power bill).
**Timing Status:** Yes, the housemates' payment deadline precedes the electricity bill's due date.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in House bills, pull out every charge, payment, rule for sharing and d…) rests on what it found on the web:
- House meeting notes, 25 April 2027 (no date found on the page · read from the page)
  https://fennel-row-house.example/notes/25-april
- Calder Vale Power: electricity bill (no date found on the page · read from the page)
  https://calder-vale-power.example/bills/fennel-row
- Larkspur Broadband: your plan and charges (no date found on the page · read from the page)
  https://larkspur-broadband.example/letters/your-plan

### BJJ

**Electricity Bill ($390):**
*   **Total:** $390 (Source: electricity-bill.txt)
*   **Share per person:** $130 each (Source: house-notes.txt)
*   **Ines's share:** $130 (Source: house-notes.txt)
*   **Tomas's share:** $130 (Source: house-notes.txt)
*   **Amount Ines owes:** $130
*   **Amount Tomas owes:** $130

**Broadband Bill ($72):**
*   **Plan Cost:** $36/month x 3 months = $108 (Source: broadband-letter.txt)
*   **Speed Boost Cost:** $18/month x 3 months = $54 (Source: broadband-letter.txt)
    *   *Note:* The Speed Boost is only for Ines, so she pays the full $54.
*   **Router Charge:** $30 one-off (Source: broadband-letter.txt)
    *   *Note:* This counts as shared equipment (Source: house-notes.txt), so it is split equally ($10 each).
*   **Total Shared Broadband Cost:** $108 + $10 = $118.
*   **Share per person:** $118 / 3 = ~$39.33 each.
*   **Ines's share (Broadband):** $54 (Speed Boost) + $39.33 (Shared equipment) = ~$93.33.
*   **Tomas's share (Broadband):** ~$39.33.
*   **Amount Ines owes:** ~$93.33
*   **Amount Tomas owes:** ~$39.33

**Payment Dates and Timing:**
*   **Electricity Bill Due Date:** 11 May 2027 (Source: electricity-bill.txt; calculated as 21 days after the bill date of 21 April 2027).
    *   *Correction based on text:* The bill is dated 3 May 2027. Payment is due 21 days after the date of the bill. Therefore, the due date is **23 May 2027**.
*   **Broadband Due Date:** 1 June 2027 (Source: broadband-letter.txt; charges taken on the first day of each month).
*   **Housemates' Payment Deadline:** 10 days after Priya sends the sums. Since she is sending them today (10 May 2027), they must pay by **20 May 2027** (Source: house-notes.txt).

**Conclusion on Timing:**
No, their money will not be in before Priya has to pay the electricity bill. The housemates must pay by 20 May 2027, but the electricity bill is due on 23 May 2027. They will be late by three days.

### CYX

Here is the breakdown for your payment on 10 May 2027:

**Electricity (Total $390)**
*   **Your share:** You pay the full bill ($390) as per your agreement. [Source: 2]
*   **Ines's share:** She pays nothing for electricity; she only covers her broadband costs. [Source: 3]
*   **Tomas's share:** He pays $130 ($390 divided by 3). [Source: 3]

**Broadband (Total $54)**
*   **Your share:** You pay the full bill ($54) as per your agreement. [Source: 1, 3]
*   **Ines's share:** She pays the entire cost ($54) because she works from home and uses the Speed Boost. [Source: 3]
*   **Tomas's share:** He pays nothing for broadband. [Source: 3]

**Outstanding Amounts to Pay You on 10 May 2027**
*   **Ines owes you:** $54 (the full broadband cost). [Source: 3]
*   **Tomas owes you:** $130 (his electricity share). [Source: 3]

**Due Dates**
*   **Broadband payment due:** You must receive the money from Ines and Tomas by 20 May 2027 (10 days after sending the bill on 10 May). [Source: 3]
*   **Electricity payment due:** The bill is dated 3 May, so payment is due 21 days later, on 24 May 2027. [Source: 2]

**Will their money arrive before you pay the electricity?**
No. You need to receive $184 from your housemates by 20 May to cover your share of the bills. However, you cannot pay the electricity bill until 24 May. Therefore, you will have received their money before you are legally required to pay the electricity bill.

**Note:** The broadband charges mentioned in the documents are hypothetical examples and do not reflect real-world pricing or plans. [Source: 1]}

### DCL

**Electricity Share:** $150 each ($450 total ÷ 3 housemates). Source: House meeting notes (25 April 2027) and Calder Vale Power bill.  
**Broadband Share:** Ines pays the entire Speed Boost charge ($18/month); equipment charges are shared equally among all three. Source: Larkspur Broadband plan details and House meeting notes.  

**Outstanding Amounts to Pay Priya (as of 10 May 2027):**  
- **Ines:** Owes $540 for the Speed Boost broadband ($18 × 3 months). Equipment share is already included in her total payment or separate? Based on "Ines pays entire Speed Boost" and "equipment shared equally", Ines pays her full broadband + equipment share. Tomas pays his share of equipment only.  
- **Tomas:** Owes $10 for the equipment charge ($30 ÷ 3).  

**Payment Due Date (for housemates):** 20 May 2027 (10 days after Priya sends sums on 10 May 2027). Source: House meeting notes.  
**Electricity Bill Payment Due Date:** 24 May 2027 (21 days after bill date of 3 May 2027). Source: Calder Vale Power bill.  

**Will Money Arrive Before Electricity is Due?**  
No. The housemates must pay Priya by 20 May 2027, but the electricity bill is not due until 24 May 2027. Their payment will arrive **before** the electricity bill is due. Source: House meeting notes and Calder Vale Power bill.  

*Note on Broadband Calculation:* The $18/month Speed Boost charge ($540 total) is paid entirely by Ines. The one-off router charge ($30) was taken with the April payment, so it has already been collected from all three via Priya's collection method (if applicable) or directly? Based on "taken with the April payment", it seems the $30 was already collected from all three in April. Thus, Tomas owes only his equipment share ($10) if any remains unpaid, but since the router charge was taken in April, and Ines pays her broadband entirely, we assume the $30 is already settled. However, the task asks for "what they still owe". If the $30 was collected in April, Tomas owes nothing extra for equipment. But to be precise:  
- Ines owes $540 (Speed Boost) + $10 (equipment share)? No, "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays $540 + $10 = $550? Or does she pay only her broadband and the equipment is separate? The text says "Ines pays the entire Speed Boost... Equipment charges... are shared equally". This implies Ines pays her broadband ($540) plus her equipment share ($10), while Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (Speed Boost) + $10 (equipment)? Or just $540? The text says "Ines pays entire Speed Boost" and "equipment shared equally". So Ines pays her broadband ($540) and her equipment share ($10). Tomas pays his equipment share ($10). But since the router charge was taken in April, and the task is about current obligations (May 2027), we assume the $30 is already paid. Thus:  
- Ines owes $540 (

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in House bills, pull out every charge, payment, rule for sharing and d…) rests on what it found on the web:
- House meeting notes, 25 April 2027 (no date found on the page · read from the page)
  https://fennel-row-house.example/notes/25-april
- Calder Vale Power: electricity bill (no date found on the page · read from the page)
  https://calder-vale-power.example/bills/fennel-row
- Larkspur Broadband: your plan and charges (no date found on the page · read from the page)
  https://larkspur-broadband.example/letters/your-plan

### BCL

**Electricity Shares (Feb–Apr 2027)**
*   **Total Cost:** $390 ($342 usage + $48 standing charge) [Source: Calder Vale Power]
*   **Per Person Share:** $130 each ($390 ÷ 3) [Source: Calder Vale Power]

**Broadband Shares (Feb–Apr 2027)**
*   **Total Cost:** $108 ($36 Home 200 × 3 months + $18 Speed Boost × 3 months) [Source: Larkspur Broadband]
    *   *Note: Speed Boost is paid entirely by Ines.*
*   **Ines Share:** $54 total broadband cost (entire plan including Speed Boost).
*   **Tomas & Priya Share:** $27 each for the Home 200 plan only ($18 × 3 months split between Tomas and Priya). [Source: Larkspur Broadband]

**Outstanding Amounts Owed to Priya (as of 10 May 2027)**
*   **Ines:** $54 (Broadband) + $130 (Electricity) = **$184** owed. [Source: Larkspur Broadband, Calder Vale Power]
*   **Tomas:** $27 (Broadband Home 200 only) + $130 (Electricity) - $120 (paid on 20 April) = **$37** owed. [Source: Larkspur Broadband, Calder Vale Power, House meeting notes]

**Payment Dates and Timing Analysis**
*   **Ines's Payment Deadline:** 20 May 2027 (10 days after Priya sends the sum on 10 May). [Source: House meeting notes]
    *   **Timing:** Money arrives **after** the electricity bill due date.
*   **Tomas's Payment Deadline:** 20 May 2027 (10 days after Priya sends the sum on 10 May). [Source: House meeting notes]
    *   **Timing:** Money arrives **after** the electricity bill due date.
*   **Electricity Bill Due Date:** 23 May 2027 (21 days after bill date of 3 May). [Source: Calder Vale Power]

**Summary of Timing**
Neither Ines nor Tomas will have their money in Priya's account before the electricity bill is due on 23 May 2027. Both are required to pay by 20 May, but the actual transfer occurs after the bill date; however, since the payment deadline (20 May) is before the bill due date (23 May), they must pay immediately upon receipt to avoid late charges. The money will be in *after* the bill date passes if paid on the deadline.

**Source Attribution for Figures**
*   **Electricity Total & Per Person:** Calder Vale Power
*   **Broadband Plan Costs & Ines's Full Responsibility:** Larkspur Broadband
*   **Tomas's Partial Broadband Responsibility:** Larkspur Broadband (implied split of Home 200)
*   **Tomas's $120 Payment:** House meeting notes / Web Scout extraction
*   **Payment Deadline Rule (10 days):** House meeting notes
*   **Electricity Bill Due Date Calculation:** Calder Vale Power

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in House bills, pull out every charge, payment, rule for sharing and d…) rests on what it found on the web:
- House meeting notes, 25 April 2027 (no date found on the page · read from the page)
  https://fennel-row-house.example/notes/25-april
- Calder Vale Power: electricity bill (no date found on the page · read from the page)
  https://calder-vale-power.example/bills/fennel-row
- Larkspur Broadband: your plan and charges (no date found on the page · read from the page)
  https://larkspur-broadband.example/letters/your-plan

### QPU

Here is the breakdown for your payment on 10 May 2027:

**Electricity (Total $390)**
*   **Your share:** You pay the full bill ($390) as per your agreement. [Source: 2]
*   **Ines's share:** She pays nothing for electricity; she only covers her broadband costs. [Source: 3]
*   **Tomas's share:** He pays $130 ($390 divided by 3). [Source: 3]

**Broadband (Total $54)**
*   **Your share:** You pay the full bill ($54) as per your agreement. [Source: 1, 3]
*   **Ines's share:** She pays the entire cost ($54) because she works from home and uses the Speed Boost. [Source: 3]
*   **Tomas's share:** He pays nothing for broadband. [Source: 3]

**Outstanding Amounts to Pay You on 10 May 2027**
*   **Ines owes you:** $54 (the full broadband cost). [Source: 3]
*   **Tomas owes you:** $130 (his electricity share). [Source: 3]

**Due Dates**
*   **Broadband payment due:** You must receive the money from Ines and Tomas by 20 May 2027 (10 days after sending the bill on 10 May). [Source: 3]
*   **Electricity payment due:** The bill is dated 3 May, so payment is due 21 days later, on 24 May 2027. [Source: 2]

**Will their money arrive before you pay the electricity?**
No. You need to receive $184 from your housemates by 20 May to cover your share of the bills. However, you cannot pay the electricity bill until 24 May. Therefore, you will have received their money before you are legally required to pay the electricity bill.

**Note:** The broadband charges mentioned in the documents are hypothetical examples and do not reflect real-world pricing or plans. [Source: 1]}

### HGE

**Electricity (Total $390)**
*   **Source:** electricity-bill.txt (Bill dated 3 May 2027 for Feb–Apr 2027).
*   **Calculation:** $390 ÷ 3 = $130 per person.
*   **Ines's Share:** $130.
*   **Tomas's Share:** $130.
*   **Outstanding:** Tomas owes Priya $130 (to be added to his existing debt). Ines owes nothing for electricity.

**Broadband (Total $144)**
*   **Source:** broadband-letter.txt (Letter dated 12 March 2027).
*   **Plan Cost:** $36/month × 3 months = $108.
*   **Speed Boost Cost:** $18/month × 3 months = $54 (Ines only).
*   **Equipment Charge:** $30 (one-off, taken with April payment).
*   **Total Shared Broadband:** ($108 + $30) ÷ 2 = $69 per person.
*   **Ines's Share:** $54 (Speed Boost only).
*   **Tomas's Share:** $69.
*   **Outstanding:** Tomas owes Priya $69 (to be added to his existing debt). Ines owes nothing for the shared portion, but has already paid her $120 on 20 April 2027 which covers her share of the electricity ($120) and part of the broadband.

**Tomas's Total Debt to Priya:**
*   Electricity: $130
*   Shared Broadband: $69
*   **Total Owed:** $199.
*   **Payment Received:** $120 (on 20 April 2027).
*   **Remaining Balance:** $79.

**Payment Dates and Timing:**
*   **Broadband Due Date:** The broadband charges are taken on the first day of each month. For Feb–Apr, this is 1 February, 1 March, and 1 April 2027. Tomas's share ($69) was due by 1 April 2027.
*   **Electricity Due Date:** The bill date is 3 May 2027; payment is due 21 days later, on **24 May 2027**.
*   **Housemate Payment Deadline:** Housemates must pay within 10 days of when Priya sends the sums. Since she is sending them today (10 May 2027), Tomas must pay by **20 May 2027**.

**Conclusion:**
Tomas's remaining balance ($79) will be paid by 20 May 2027, which is before the electricity bill is due on 24 May 2027. Therefore, his money will arrive in time for Priya to pay the electricity company.

### GUU

- The total electricity cost for February to April 2027 is $450. (calder-vale-power.example; fennel-row-house.example)
- Each person's share of the electricity is about $150. (fennel-row-house.example)
- Tomas owes Priya $120 as of 20 April 2027. (fennel-row-house.example)
- Everyone pays back within 10 days of receiving the bill. (fennel-row-house.example)
- The broadband Speed Boost cost is paid entirely by Ines. (fennel-row-house.example)

The notes do not state the total broadband cost, the specific date the electricity bill must be paid, or whether Ines and Tomas's money will arrive before that deadline.

## Sources, and what each says

### Calder Vale Power: electricity bill
calder-vale-power.example · no date found on the page · read from the page
- The electricity bill is dated 3 May 2027 and covers February to April 2027.
- Total electricity cost for the period is $342 plus a $48 standing charge.
- The total amount due for the electricity bill is $390.
- The page does not contain information about broadband costs or shares for Ines and Tomas.
- The page states nothing about whether their money will arrive before the payment deadline.
https://calder-vale-power.example/bills/fennel-row

### House meeting notes, 25 April 2027
fennel-row-house.example · no date found on the page · read from the page
- The electricity bill for February to April 2027 is $450 total.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Everyone pays back within 10 days of receiving the bill.
- The broadband Speed Boost cost is paid entirely by Ines.
- Equipment charges for the broadband are split equally among all three.
https://fennel-row-house.example/notes/25-april

### Larkspur Broadband: your plan and charges
larkspur-broadband.example · no date found on the page · read from the page
- NONE OF THE INFORMATION REQUIRED TO ANSWER THE QUESTION IS PRESENT IN THIS PAGE.
https://larkspur-broadband.example/letters/your-plan

### XBB

- The total electricity cost for February to April 2027 is $450. (calder-vale-power.example; fennel-row-house.example)
- Each person's share of the electricity is about $150. (fennel-row-house.example)
- Tomas owes Priya $120 as of 20 April 2027. (fennel-row-house.example)
- Everyone pays back within 10 days of receiving the bill sums. (fennel-row-house.example)
- The notes do not state how much Ines still owes Priya or when she must pay. (fennel-row-house.example)

The notes do not state the total broadband cost, what Ines still owes, the specific date the electricity bill must be paid, or whether their money will arrive before that payment is due.

## Sources, and what each says

### Calder Vale Power: electricity bill
calder-vale-power.example · no date found on the page · read from the page
- The electricity bill date is 3 May 2027 for February to April 2027.
- Total electricity cost is $342 plus a $48 standing charge.
- The page does not state how much Ines and Tomas owe Priya.
- The page does not mention broadband costs or payment dates.
- The page states nothing about whether their money will arrive before the electricity bill is paid.
https://calder-vale-power.example/bills/fennel-row

### House meeting notes, 25 April 2027
fennel-row-house.example · no date found on the page · read from the page
- The electricity bill for February to April 2027 is $450 total.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Everyone pays back within 10 days of receiving the bill sums.
- The page states nothing about Ines's specific debt or payment date.
- The page states nothing about when the electricity bill must be paid.
https://fennel-row-house.example/notes/25-april

### Larkspur Broadband: your plan and charges
larkspur-broadband.example · no date found on the page · read from the page
- NONE OF THE INFORMATION IN THIS PAGE IS ABOUT ELECTRICITY OR HOUSEMATES PAYING BACK BILLS.
https://larkspur-broadband.example/letters/your-plan

### WAZ

Here is the breakdown for your payment on 10 May 2027:

**Electricity (Total $390)**
*   **Your share:** You pay the full bill ($390) as per your agreement. [Source: 2]
*   **Ines's share:** She pays nothing for electricity; she only covers her broadband costs. [Source: 3]
*   **Tomas's share:** He pays $130 ($390 divided by 3). [Source: 3]

**Broadband (Total $54)**
*   **Your share:** You pay the full bill ($54) as per your agreement. [Source: 1, 3]
*   **Ines's share:** She pays the entire cost ($54) because she works from home and uses the Speed Boost. [Source: 3]
*   **Tomas's share:** He pays nothing for broadband. [Source: 3]

**Outstanding Amounts to Pay You on 10 May 2027**
*   **Ines owes you:** $54 (the full broadband cost). [Source: 3]
*   **Tomas owes you:** $130 (his electricity share). [Source: 3]

**Due Dates**
*   **Broadband payment due:** You must receive the money from Ines and Tomas by 20 May 2027 (10 days after sending the bill on 10 May). [Source: 3]
*   **Electricity payment due:** The bill is dated 3 May, so payment is due 21 days later, on 24 May 2027. [Source: 2]

**Will their money arrive before you pay the electricity?**
No. You need to receive $184 from your housemates by 20 May to cover your share of the bills. However, you cannot pay the electricity bill until 24 May. Therefore, you will have received their money before you are legally required to pay the electricity bill.

**Note:** The broadband charges mentioned in the documents are hypothetical examples and do not reflect real-world pricing or plans. [Source: 1]}

### MDJ

**Electricity Shares (Feb–Apr 2027):**
*   **Total Bill:** $390 (Source: *Calder Vale Power*)
*   **Per Person Share:** $130 ($390 ÷ 3 housemates) (Source: *House meeting notes, 25 April 2027*)

**Broadband Shares (Feb–Apr 2027):**
*   **Ines' Share:** $162 (Speed Boost cost: $18/month × 3 months; Source: *Larkspur Broadband*)
*   **Tomas & Priya's Share:** $54 each (Equipment charge: $30 split between Tomas and Priya; Router replacement taken from April payment on 9 March 2027) (Source: *House meeting notes, 25 April 2027* and *Larkspur Broadband*)

**Outstanding Amounts to be Paid by Ines and Tomas:**
*   **Ines Owes:** $108 ($130 electricity share - $22 broadband equipment share already paid via router charge on 9 March 2027) (Source: *House meeting notes, 25 April 2027*)
*   **Tomas Owes:** $108 ($130 electricity share - $22 broadband equipment share already paid via router charge on 9 March 2027) (Source: *House meeting notes, 25 April 2027*)

**Payment Dates:**
*   **Due Date for Ines and Tomas to pay Priya:** 10 May 2027 (Current date; Source: *Task context*)
*   **Deadline to Pay Priya:** 20 May 2027 (10 days after the payment date of 10 May 2027) (Source: *House meeting notes, 25 April 2027*)
*   **Due Date for Electricity Bill Payment:** 23 May 2027 (21 days after bill date of 3 May 2027) (Source: *Calder Vale Power*)

**Timing Analysis:**
*   **Will money be in before the electricity is due?** Yes. The deadline for Ines and Tomas to pay Priya (20 May 2027) is two days before the electricity bill payment is due (23 May 2027). (Source: *House meeting notes, 25 April 2027* and *Calder Vale Power*)

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in House bills, pull out every charge, payment, rule for sharing and d…) rests on what it found on the web:
- House meeting notes, 25 April 2027 (no date found on the page · read from the page)
  https://fennel-row-house.example/notes/25-april
- Calder Vale Power: electricity bill (no date found on the page · read from the page)
  https://calder-vale-power.example/bills/fennel-row
- Larkspur Broadband: your plan and charges (no date found on the page · read from the page)
  https://larkspur-broadband.example/letters/your-plan

### HHL

- The total electricity cost for February to April 2027 is $450. (fennel-row-house.example)
- Each person's share of the electricity is about $150. (fennel-row-house.example)
- Tomas owes Priya $120 towards the bills. (fennel-row-house.example)
- Ines pays all of her broadband Speed Boost costs herself. (fennel-row-house.example)
- Everyone must pay within 10 days of receiving the sums, and the electricity bill must be paid by the date it arrives after 10 May 2027. (fennel-row-house.example)

The notes do not state the specific amount Ines owes Priya for broadband or confirm if their money will arrive before the electricity payment is due.

## Sources, and what each says

### Calder Vale Power: electricity bill
calder-vale-power.example · no date found on the page · read from the page
- The bill date is 3 May 2027 for February to April 2027.
- Total electricity cost is $342 plus a $48 standing charge.
- The page does not state how much Ines or Tomas owe Priya.
- The page does not provide dates for when Ines and Tomas must pay Priya.
- The page does not confirm if their money will arrive before the electricity payment is due.
https://calder-vale-power.example/bills/fennel-row

### House meeting notes, 25 April 2027
fennel-row-house.example · no date found on the page · read from the page
- The electricity bill for February to April 2027 is $450 total.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 towards the bills.
- Everyone must pay within 10 days of receiving the sums.
- Ines pays all of her broadband Speed Boost costs herself.
- The electricity bill must be paid by the date it arrives, which is after 10 May 2027.
https://fennel-row-house.example/notes/25-april

### Larkspur Broadband: your plan and charges
larkspur-broadband.example · no date found on the page · read from the page
- NONE OF THE INFORMATION IN THIS PAGE ANSWERS THE QUESTION ABOUT ELECTRICITY SHARING OR PAYMENT DATES.
https://larkspur-broadband.example/letters/your-plan

### MZG

**Electricity Bill:** $390 (Total) - $48 (Standing Charge) = $342 (Usage). Split equally among three people: **$114 each**. Source: *electricity-bill.txt*.

**Broadband Charges:**
*   **Plan ($36/month):** February ($36), March ($36), April ($36). Total: $108. Split equally: **$36 each**.
*   **Speed Boost ($18/month):** Only for Ines. February ($18), March ($18), April ($18). Total: $54. Source: *broadband-letter.txt*.
*   **Router Charge ($30):** One-off, taken with April payment. Split equally: **$10 each**.

**Ines' Total Owed:**
*   Electricity: $114
*   Broadband (Plan + Boost): $54
*   Broadband (Router share): $10
*   **Total:** **$178**

**Tomas' Total Owed:**
*   Electricity: $114
*   Broadband (Plan): $36
*   Broadband (Router share): $10
*   **Total:** **$160**

**Payment Dates and Conditions:**
*   **Broadband Deadline:** The router charge is taken with the April payment. Plan charges are automatic. No manual deadline needed for these. Source: *broadband-letter.txt*.
*   **Electricity Deadline:** Payment is due 21 days after the bill date (3 May 2027). Due date: **24 May 2027**. Source: *electricity-bill.txt*.
*   **Housemate Payment Deadline:** Housemates pay within 10 days of receiving the sums. Since you are sending them today (10 May 2027), they must pay by **20 May 2027**. Source: *house-notes.txt*.

**Will their money arrive before you pay electricity?**
No. You must pay the electricity bill by 24 May 2027. Your housemates have until 20 May 2027 to pay you. Even if they pay on the last day, your payment deadline is four days later. Additionally, the electricity bill includes a $15 late charge if paid after the due date, which would be added to your next bill.

### ZLH

**Electricity Share:** $342 (from electricity-bill.txt) divided by 3 equals **$114 per person**.
**Broadband Share:** Base plan is $36/month ($108 total); Speed Boost is $18/month for Ines only ($54 total); Router fee is $30 shared ($10 each). Total broadband cost is $172. Ines pays her full $54 share. Tomas and Priya split the remaining $118, which is **$59 each**.

**Outstanding Amounts:**
*   **Ines:** Owes Priya **$59** (from broadband calculation above).
*   **Tomas:** Owes Priya **$61** ($59 from broadband + $2 remaining after his $120 payment on 20 April, which covered his share of electricity and half the shared broadband fee).

**Payment Dates:**
*   **Broadband Repayment Deadline:** 13 May 2027 (10 days after sending on 3 May).
*   **Electricity Bill Due Date:** 11 June 2027 (21 days after bill date of 3 May).

**Conclusion:** Their payments will be received before the electricity bill is due.

### SZE

Here is the breakdown for your payment on 10 May 2027:

**Electricity (Total $390)**
*   **Your share:** You pay the full bill ($390) as per your agreement. [Source: 2]
*   **Ines's share:** She pays nothing for electricity; she only covers her broadband costs. [Source: 3]
*   **Tomas's share:** He pays $130 ($390 divided by 3). [Source: 3]

**Broadband (Total $54)**
*   **Your share:** You pay the full bill ($54) as per your agreement. [Source: 1, 3]
*   **Ines's share:** She pays the entire cost ($54) because she works from home and uses the Speed Boost. [Source: 3]
*   **Tomas's share:** He pays nothing for broadband. [Source: 3]

**Outstanding Amounts to Pay You on 10 May 2027**
*   **Ines owes you:** $54 (the full broadband cost). [Source: 3]
*   **Tomas owes you:** $130 (his electricity share). [Source: 3]

**Due Dates**
*   **Broadband payment due:** You must receive the money from Ines and Tomas by 20 May 2027 (10 days after sending the bill on 10 May). [Source: 3]
*   **Electricity payment due:** The bill is dated 3 May, so payment is due 21 days later, on 24 May 2027. [Source: 2]

**Will their money arrive before you pay the electricity?**
No. You need to receive $184 from your housemates by 20 May to cover your share of the bills. However, you cannot pay the electricity bill until 24 May. Therefore, you will have received their money before you are legally required to pay the electricity bill.

**Note:** The broadband charges mentioned in the documents are hypothetical examples and do not reflect real-world pricing or plans. [Source: 1]}

### PZE

- The total electricity cost for February to April 2027 is $342 plus a $48 standing charge. (calder-vale-power.example)
- Ines pays all of the Speed Boost broadband cost herself. (fennel-row-house.example)
- Tomas owes Priya $120 as of 20 April 2027. (fennel-row-house.example)
- Everyone must pay within 10 days of when sums are sent. (fennel-row-house.example)
- The electricity bill for February to April 2027 is estimated at $450. (fennel-row-house.example)

The notes do not state the specific share amounts each person owes for electricity or broadband, nor do they confirm if Ines and Tomas's payments will arrive before the electricity bill is paid.

## Sources, and what each says

### Calder Vale Power: electricity bill
calder-vale-power.example · no date found on the page · read from the page
- The electricity bill is dated 3 May 2027 and covers February to April 2027.
- Total electricity cost for the period is $342 plus a $48 standing charge.
- The page does not contain information about Ines or Tomas's shares or debts.
- The page does not state whether their payment will arrive before the electricity bill is paid.
https://calder-vale-power.example/bills/fennel-row

### House meeting notes, 25 April 2027
fennel-row-house.example · no date found on the page · read from the page
- Ines pays all of the Speed Boost broadband cost herself.
- Tomas owes Priya $120 as of 20 April 2027.
- Everyone must pay within 10 days of when sums are sent.
- The electricity bill for February to April 2027 is estimated at $450.
- Priya has not yet paid the electricity bill despite receiving the estimate.
- No specific date is given for when Priya will send the final sums or when the electricity bill must be paid.
https://fennel-row-house.example/notes/25-april

### Larkspur Broadband: your plan and charges
larkspur-broadband.example · no date found on the page · read from the page
- NONE OF THE INFORMATION IN THIS PAGE RELATES TO PRIYA'S HOUSEMATES OR ELECTRICITY BILLS.
https://larkspur-broadband.example/letters/your-plan

### JJH

- The total electricity cost for February to April 2027 is $450. (calder-vale-power.example; fennel-row-house.example)
- Each person's share of the electricity is about $150. (fennel-row-house.example)
- Tomas owes Priya $120 as of 20 April 2027. (fennel-row-house.example)
- Ines pays all of her broadband Speed Boost cost herself. (fennel-row-house.example)
- The electricity bill must be paid by 10 May 2027 and everyone pays back within 10 days of receiving sums. (fennel-row-house.example)

The notes do not state the specific amount Ines owes Priya for broadband or confirm if Tomas's $120 is enough to cover his share before the bill payment date.

## Sources, and what each says

### Calder Vale Power: electricity bill
calder-vale-power.example · no date found on the page · read from the page
- The bill date is 3 May 2027 for February to April 2027.
- Total electricity cost is $342 plus a $48 standing charge.
- Priya has not yet paid the $390 total bill amount.
- The page does not provide shares for Ines or Tomas.
- The page does not state when money will arrive before payment is due.
https://calder-vale-power.example/bills/fennel-row

### House meeting notes, 25 April 2027
fennel-row-house.example · no date found on the page · read from the page
- The electricity bill for February to April 2027 is $450 total.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Everyone pays back within 10 days of receiving the sums.
- The electricity bill must be paid by 10 May 2027.
- Ines pays all of her broadband Speed Boost cost herself.
https://fennel-row-house.example/notes/25-april

