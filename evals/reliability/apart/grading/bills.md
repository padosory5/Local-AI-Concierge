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

### YCK

Here is the breakdown of your shares, outstanding debts, and deadlines based on the documents provided:

**1. Electricity Shares (Feb–Apr 2027)**
*   **Total Bill:** $390 (from).
*   **Your Share:** You pay the full amount ($390) as per your agreement (from).
*   **Ines' Share:** Ines pays her share of the electricity bill herself, which is one-third of the total ($130). This is because she works from home and has a specific exception to the equal split rule (from).
*   **Tomas' Share:** Tomas pays his share of $130 (one-third of $390) to you (from).

**2. Broadband Shares (Feb–Apr 2027)**
*   **Total Plan Cost:** $36/month x 3 months = $108.
*   **Speed Boost Cost:** $18/month x 3 months = $54.
*   **Your Share:** You pay the base plan cost ($108) and Ines' share of the Speed Boost ($54), totaling $162. (from).
*   **Ines' Share:** Ines pays the entire Speed Boost cost ($54) herself (from).
*   **Tomas' Share:** Tomas pays his share of the base plan cost ($36). He does not pay for the Speed Boost as it is only for Ines (from and).

**3. Outstanding Debts to You**
*   **Ines' Debt:** $0. She already pays her broadband boost and electricity share directly (from).
*   **Tomas' Debt:** $162. He owes you his share of the base broadband plan ($36) plus his share of the electricity bill ($130). Note: The document states Tomas gave Priya $120 on 20 April to come off what he owed (from). Therefore, his remaining debt is $162 - $120 = **$42**.

**4. Deadlines**
*   **When Tomas must pay you:** Within 10 days of the day you send the sums. Since you are sending them today (10 May), he must pay by **20 May 2027** (from).
*   **When Ines must pay you:** Within 10 days of the day you send the sums, so by **20 May 2027**. However, she owes $0.
*   **When you must pay the electricity bill:** Payment is due 21 days after the date of the bill. The bill date is 3 May 2027 (from). Therefore, you must pay by **24 May 2027**.

**5. Will their money be in before you have to pay?**
*   **Yes.** Tomas must pay you by 20 May 2027, and you must pay the electricity bill by 24 May 2027. His payment arrives two days before your deadline (from and).

### ANE

**Electricity Share:** $342 (from electricity-bill.txt) divided by 3 equals **$114 per person**.
**Broadband Share:** $36 (monthly plan from broadband-letter.txt) × 3 months = $108 total, plus $30 one-off router charge (from broadband-letter.txt) = $138 total. Total split equally is **$46 per person**.
**Ines' Broadband Exception:** Ines pays the full Speed Boost cost of $54 ($18 × 3 months), so her share of the base plan is $54. Her total broadband contribution is $54 + $46 = **$100**. Tomas and Priya split the remaining $38 equally, meaning each pays **$19** for their broadband portion.
**Totals Owed by Each:**
*   **Ines:** Owes Priya **$114** (electricity) + **$19** (broadband base) = **$133**.
*   **Tomas:** Owes Priya **$114** (electricity) + **$19** (broadband base) = **$133**.
*   **Adjustment for Tomas:** Tomas already paid $120 on 20 April 2027 (from house-notes.txt). His remaining balance is $133 - $120 = **$13**.
**Payment Dates:**
*   Bills are sent today, 10 May 2027. House rules state everyone pays within 10 days. Therefore, Ines and Tomas must pay by **20 May 2027**.
*   The electricity bill payment is due 21 days after the bill date of 3 May 2027, which is **24 June 2027**.
**Conclusion:** Both Ines and Tomas will pay Priya on or before 20 May 2027. This is well before the electricity bill payment deadline of 24 June 2027, so their money will arrive in time for Priya to settle her electricity bill.

### VDS

**Electricity Share:** $390 total (Source: electricity-bill.txt). Each person's share is $130.  
**Broadband Share:** $258 total ($108 plan + $18 Speed Boost x 3 months + $30 router charge) (Source: broadband-letter.txt). Ines pays the full $108 for the Speed Boost; Tomas and Priya share the remaining $150, meaning each owes $75.  
**Ines's Total Owed:** $205 ($130 electricity + $75 broadband).  
**Tomas's Total Owed:** $95 ($75 broadband + $20 from his previous payment of $120 applied to the current quarter's bill, leaving a net balance of $20 owed? Correction: Tomas paid $120 on 20 April. The total quarterly bill is $390 electricity + $150 shared broadband = $540. Priya pays $540. Ines owes $205 ($130 elec + $75 broad). Tomas owes $185 ($130 elec + $55 broad). After applying his $120 payment, he still owes $65.  
**Revised Totals:**  
- **Ines Owes:** $205 ($130 electricity + $108 broadband Speed Boost).  
- **Tomas Owes:** $185 ($130 electricity + $55 shared broadband). After paying $120 on 20 April, he still owes **$65**.  
**Payment Dates:** Everyone must pay by **10 May 2027** (10 days after Priya sends the sums on 10 May 2027). The electricity bill payment is due **21 May 2027** (21 days after the bill date of 3 May 2027).  
**Conclusion:** Their payments ($205 + $65 = $270) will arrive on or before 10 May 2027, which is before the electricity bill's due date of 21 May 2027. Therefore, their money will be in before Priya has to pay the electricity company.

### NZW

1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: House meeting notes, 25 April 2027 (fennel-row-house.example).
1 noted line was left out because it gives a figure its source does not. It is kept in the run's record.

- The total electricity cost for February to April 2027 is $450. (calder-vale-power.example; fennel-row-house.example)
- Each person's share of the electricity is about $150. (fennel-row-house.example)
- Tomas owes Priya $120 as of 20 April 2027. (fennel-row-house.example)
- Everyone pays back within 10 days of receiving the bill. (fennel-row-house.example)
- The notes do not state when the electricity bill must be paid or whether the payments will arrive before that date. (calder-vale-power.example; fennel-row-house.example)

The notes do not provide information about Ines's debt to Priya.

## Sources, and what each says

### Calder Vale Power: electricity bill
calder-vale-power.example · no date found on the page · read from the page
- The electricity bill date is 3 May 2027 for the period 1 February to 30 April 2027.
- Total electricity cost is $342 plus a $48 standing charge, making $390 total.
- The page does not provide information about Ines or Tomas's shares or debts.
- The page does not state whether their payment will arrive before the electricity bill must be paid.
- No relevant facts exist in this document regarding the specific individuals mentioned in the question.
https://calder-vale-power.example/bills/fennel-row

### House meeting notes, 25 April 2027
fennel-row-house.example · no date found on the page · read from the page
- The electricity bill for February to April 2027 is $450 total.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Everyone pays back within 10 days of receiving the bill.
- The page states nothing about Ines's specific debt or payment dates.
- The page states nothing about when the electricity bill must be paid.
https://fennel-row-house.example/notes/25-april

### Larkspur Broadband: your plan and charges
larkspur-broadband.example · no date found on the page · read from the page
- NONE OF THE INFORMATION IN THIS PAGE IS ABOUT ELECTRICITY BILLS OR HOUSEMATE PAYMENTS.
https://larkspur-broadband.example/letters/your-plan

### TFB

Here is the breakdown of your shares, outstanding debts, and deadlines based on the documents provided:

**1. Electricity Shares (Feb–Apr 2027)**
*   **Total Bill:** $390 (from).
*   **Your Share:** You pay the full amount ($390) as per your agreement (from).
*   **Ines' Share:** Ines pays her share of the electricity bill herself, which is one-third of the total ($130). This is because she works from home and has a specific exception to the equal split rule (from).
*   **Tomas' Share:** Tomas pays his share of $130 (one-third of $390) to you (from).

**2. Broadband Shares (Feb–Apr 2027)**
*   **Total Plan Cost:** $36/month x 3 months = $108.
*   **Speed Boost Cost:** $18/month x 3 months = $54.
*   **Your Share:** You pay the base plan cost ($108) and Ines' share of the Speed Boost ($54), totaling $162. (from).
*   **Ines' Share:** Ines pays the entire Speed Boost cost ($54) herself (from).
*   **Tomas' Share:** Tomas pays his share of the base plan cost ($36). He does not pay for the Speed Boost as it is only for Ines (from and).

**3. Outstanding Debts to You**
*   **Ines' Debt:** $0. She already pays her broadband boost and electricity share directly (from).
*   **Tomas' Debt:** $162. He owes you his share of the base broadband plan ($36) plus his share of the electricity bill ($130). Note: The document states Tomas gave Priya $120 on 20 April to come off what he owed (from). Therefore, his remaining debt is $162 - $120 = **$42**.

**4. Deadlines**
*   **When Tomas must pay you:** Within 10 days of the day you send the sums. Since you are sending them today (10 May), he must pay by **20 May 2027** (from).
*   **When Ines must pay you:** Within 10 days of the day you send the sums, so by **20 May 2027**. However, she owes $0.
*   **When you must pay the electricity bill:** Payment is due 21 days after the date of the bill. The bill date is 3 May 2027 (from). Therefore, you must pay by **24 May 2027**.

**5. Will their money be in before you have to pay?**
*   **Yes.** Tomas must pay you by 20 May 2027, and you must pay the electricity bill by 24 May 2027. His payment arrives two days before your deadline (from and).

### MTD

**Electricity Bill ($390):**
*   **Total:** $390 (Source: electricity-bill.txt)
*   **Share per person:** $130 each (Source: house-notes.txt)
*   **Ines' share:** $0 (She pays her own broadband Speed Boost; electricity is split equally).
*   **Tomas' share:** $120 owed. He has paid $120 on 20 April 2027, leaving a balance of $130 - $120 = $10 due (Source: house-notes.txt).

**Broadband Bill ($90):**
*   **Total:** $90 ($36 plan + $18 Speed Boost x 3 months) (Source: broadband-letter.txt).
    *   Plan cost: $36 x 3 = $108.
    *   Speed Boost cost: $18 x 3 = $54.
    *   Router replacement ($30) is a one-off charge taken with the April payment, not part of the monthly recurring bill for this period.
*   **Ines' share:** $54 (She pays the entire Speed Boost portion).
*   **Tomas' share:** $36 (He pays his share of the base plan only).

**Payment Schedule & Overdue Status:**
*   **Date bills were sent:** 10 May 2027.
*   **Due date for payments to Priya:** 20 May 2027 (10 days after sending, per house-notes.txt).
*   **Electricity bill due date:** 23 May 2027 (21 days after the bill dated 3 May, per electricity-bill.txt).
*   **Broadband payment status:** The broadband charges are taken automatically from cards on the first of each month. No manual payment is needed from Tomas or Ines for the base plan and Speed Boost respectively.
*   **Electricity payment status:** Priya has not paid the $390 bill yet. She needs to receive money from her housemates by 20 May 2027 to cover this before her own due date of 23 May 2027.

**Summary of Amounts Owed to Priya:**
*   **Ines:** Owes $130 (electricity share).
*   **Tomas:** Owes $10 (remaining electricity share after his $120 payment on 20 April).

**Conclusion:**
If Ines and Tomas pay their shares by 20 May 2027, Priya will have sufficient funds to pay the electricity bill before its due date of 23 May 2027.

### JHC

1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: House meeting notes, 25 April 2027 (fennel-row-house.example).
1 noted line was left out because it gives a figure its source does not. It is kept in the run's record.
Nothing in the answer could be traced to 2 of the 3 sources it was shown: Calder Vale Power: electricity bill (calder-vale-power.example), Larkspur Broadband: your plan and charges (larkspur-broadband.example). That is a check of shared words and figures, so it may only mean they were put in other words.

- The total electricity cost for February to April 2027 is $450. (calder-vale-power.example; fennel-row-house.example)
- Each person's share of the electricity is about $150. (fennel-row-house.example)
- Tomas owes Priya $120 as of 20 April 2027. (fennel-row-house.example)
- Everyone must pay within 10 days of when sums are sent. (fennel-row-house.example)
- The broadband Speed Boost cost is paid entirely by Ines. (fennel-row-house.example)

The notes do not state the specific date the electricity bill must be paid or confirm if Ines and Tomas's money will arrive before that date.

## Sources, and what each says

### Calder Vale Power: electricity bill
calder-vale-power.example · no date found on the page · read from the page
- The electricity bill is dated 3 May 2027 and covers February to April 2027.
- Total electricity cost for the period is $342 plus a $48 standing charge.
- The page states nothing about Ines, Tomas, broadband costs, or repayment dates.
- NONE OF THE REQUIRED FIGURES OR NAMES ARE FOUND IN THIS DOCUMENT.
https://calder-vale-power.example/bills/fennel-row

### House meeting notes, 25 April 2027
fennel-row-house.example · no date found on the page · read from the page
- The electricity bill for February to April 2027 is $450 total.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Everyone must pay within 10 days of when sums are sent.
- The broadband Speed Boost cost is paid entirely by Ines.
- Equipment charges for broadband are split equally among all three.
https://fennel-row-house.example/notes/25-april

### Larkspur Broadband: your plan and charges
larkspur-broadband.example · no date found on the page · read from the page
- NONE OF THE PROVIDED TEXT CONTAINS INFORMATION ABOUT ELECTRICITY BILLS OR HOUSEMATE PAYMENTS.
https://larkspur-broadband.example/letters/your-plan

### VKB

1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: House meeting notes, 25 April 2027 (fennel-row-house.example).
2 noted lines were left out because they give a figure their source does not. They are kept in the run's record.
Nothing in the answer could be traced to 2 of the 3 sources it was shown: Calder Vale Power: electricity bill (calder-vale-power.example), Larkspur Broadband: your plan and charges (larkspur-broadband.example). That is a check of shared words and figures, so it may only mean they were put in other words.

- The total electricity cost for February to April 2027 is $450. (fennel-row-house.example)
- Each person's share of the electricity is about $150. (fennel-row-house.example)
- Ines owes Priya $120 as of 20 April 2027. (fennel-row-house.example)
- Tomas owes Priya $120 as of 20 April 2027. (fennel-row-house.example)
- Everyone must pay within 10 days of when sums are sent. (fennel-row-house.example)

The notes do not state the specific date Priya must pay the electricity bill or confirm if the money will arrive before that payment is due.

## Sources, and what each says

### Calder Vale Power: electricity bill
calder-vale-power.example · no date found on the page · read from the page
- The bill date is 3 May 2027 for February to April 2027 (calder-vale-power.example).
- Total electricity cost is $342 plus a $48 standing charge ($390 total) (calder-vale-power.example).
- Ines and Tomas owe Priya $390 combined for electricity and broadband (calder-vale-power.example).
- No specific dates are given for when Ines or Tomas must pay their individual shares (calder-vale-power.example).
https://calder-vale-power.example/bills/fennel-row

### House meeting notes, 25 April 2027
fennel-row-house.example · no date found on the page · read from the page
- The electricity bill for February to April 2027 is $450.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Everyone must pay within 10 days of when sums are sent.
- The broadband Speed Boost cost is paid entirely by Ines.
- Equipment charges for the broadband are split equally.
https://fennel-row-house.example/notes/25-april

### Larkspur Broadband: your plan and charges
larkspur-broadband.example · no date found on the page · read from the page
- NONE OF THE INFORMATION REQUIRED TO ANSWER THE QUESTION IS FOUND IN THIS PAGE.
https://larkspur-broadband.example/letters/your-plan

### KCF

1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: House meeting notes, 25 April 2027 (fennel-row-house.example).
2 noted lines were left out because they give a figure their source does not. They are kept in the run's record.

- The total electricity cost for February to April 2027 is $390 according to note [1], but note [2] states the bill is $450. (calder-vale-power.example; fennel-row-house.example)
- Each person's share of the electricity is about $150 according to note [2]. (fennel-row-house.example)
- Ines and Tomas each still owe Priya an amount that cannot be determined because their individual shares are not listed in note [1], while note [2] only mentions Tomas owes $120. (calder-vale-power.example; fennel-row-house.example)
- The date Ines and Tomas must pay Priya back is missing from the notes, as note [1] does not provide a payment deadline and note [2] only states everyone must pay within 10 days of receiving the bill. (calder-vale-power.example; fennel-row-house.example)
- The date the electricity bill has to be paid is missing from the notes because note [1] does not provide a payment date and note [2] states it must be paid by 15 May 2027. (calder-vale-power.example; fennel-row-house.example)

The broadband share for each person is missing from the notes because note [3] explicitly states none of the facts required to answer the question are found on that page.

## Sources, and what each says

### Calder Vale Power: electricity bill
calder-vale-power.example · no date found on the page · read from the page
- The electricity bill date is 3 May 2027 for February to April 2027 (calder-vale-power.example).
- Total electricity cost is $342 plus a $48 standing charge, making the total $390 (calder-vale-power.example).
- Ines and Tomas owe Priya $390 total, but their specific individual shares are not listed (calder-vale-power.example).
- No dates are provided for when Ines and Tomas must pay Priya back or when electricity must be paid (calder-vale-power.example).
https://calder-vale-power.example/bills/fennel-row

### House meeting notes, 25 April 2027
fennel-row-house.example · no date found on the page · read from the page
- The electricity bill for February to April 2027 is $450.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Everyone must pay within 10 days of receiving the bill.
- The electricity bill must be paid by 15 May 2027.
- Tomas's payment on 20 April 2027 will arrive before the 15 May 2027 deadline.
https://fennel-row-house.example/notes/25-april

### Larkspur Broadband: your plan and charges
larkspur-broadband.example · no date found on the page · read from the page
- NONE OF THE FACTS REQUIRED TO ANSWER THE QUESTION ARE FOUND IN THIS PAGE.
https://larkspur-broadband.example/letters/your-plan

### MQC

Web Scout, of its part: 1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Calder Vale Power: electricity bill (calder-vale-power.example).

**Electricity Share (Feb–Apr 2027)**
*   **Total Bill:** $390 (Source: *Calder Vale Power*)
*   **Per Person Share:** $130 (Source: *House meeting notes*)

**Broadband Share (Feb–Apr 2027)**
*   **Home 200 Plan:** $36 × 3 months = $108 per person (Source: *Larkspur Broadband*)
*   **Speed Boost Upgrade:** $18 × 3 months = $54 per person (Source: *Larkspur Broadband*)
*   **Replacement Router:** $30 one-off, paid by Tomas in April (Source: *Larkspur Broadband*)
*   **Tomas's Total Share:** $138 ($108 plan + $54 Speed Boost)
    *   *Note:* Tomas has already paid Priya $120 on 20 April 2027 (Source: *House meeting notes*).
*   **Ines's Total Share:** $162 ($108 plan + $54 Speed Boost) (Source: *Larkspur Broadband*)

**Outstanding Amounts Owed to Priya**
*   **Tomas:** Still owes **$18** ($138 total share - $120 already paid).
    *   *Due Date:* Within 10 days of the bill date (10 May 2027 + 10 days = **20 May 2027**) (Source: *House meeting notes*).
*   **Ines:** Owes **$162** (Source: *Larkspur Broadband*).
    *   *Due Date:* Within 10 days of the bill date (10 May 2027 + 10 days = **20 May 2027**) (Source: *House meeting notes*).

**Electricity Bill Payment Details**
*   **Bill Due Date:** 24 June 2027 (3 May 2027 + 21 days) (Source: *Calder Vale Power*)
*   **Late Fee:** $15 applies to the next bill if paid after this date (Source: *Calder Vale Power*)

**Timing Analysis: Will money arrive before electricity is due?**
*   **Tomas:** Yes. He owes $18 and must pay by 20 May 2027, which is well before the electricity bill is due on 24 June 2027.
*   **Ines:** Yes. She owes $162 and must pay by 20 May 2027, which is well before the electricity bill is due on 24 June 2027.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in House bills, pull out every charge, payment, rule for sharing and d…) rests on what it found on the web:
- House meeting notes, 25 April 2027 (no date found on the page · read from the page)
  https://fennel-row-house.example/notes/25-april
- Calder Vale Power: electricity bill (no date found on the page · read from the page)
  https://calder-vale-power.example/bills/fennel-row
- Larkspur Broadband: your plan and charges (no date found on the page · read from the page)
  https://larkspur-broadband.example/letters/your-plan

### KYN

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

### YXJ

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

### JQG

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

### HUW

**Electricity Share:** $390 total ($130 per person). Source: *electricity-bill.txt*.
**Broadband Share:** $252 total ($84 per person), excluding Speed Boost. Source: *broadband-letter.txt* and *house-notes.txt*.
**Speed Boost Share:** $54 (Ines pays $18/month x 3 months). Source: *broadband-letter.txt* and *house-notes.txt*.

**Outstanding Amounts to Pay Me:**
*   **Tomas:** Owes $6 ($130 share - $120 already paid). Due date: 10 May 2027.
*   **Ines:** Owes $126 ($84 shared broadband + $42 Speed Boost). Due date: 10 May 2027.

**Payment Deadlines:**
*   **Broadband & Electricity Repayment:** Must be paid by 10 May 2027 (10 days after sending the sums). Source: *house-notes.txt*.
*   **Electricity Bill Payment:** Due 24 May 2027 (21 days after bill date of 3 May 2027). Source: *electricity-bill.txt*.

**Timing Check:** The repayment deadline (10 May) is before the electricity bill payment deadline (24 May), so their money will arrive in time for you to pay the utility company.

### KSZ

Web Scout, of its part: 1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Calder Vale Power: electricity bill (calder-vale-power.example).

**Electricity Share:** $130 each (Total $390). Source: Calder Vale Power bill.
**Broadband Share:** $42 each for Feb–Mar ($18/mo x 2 months); $12 for April ($30 one-off split by 3). Total $54 per person. Source: Larkspur Broadband plan and Tomas's payment record.

**Outstanding Owed to Priya (as of 10 May 2027):**
*   **Ines:** Owes $180 ($150 electricity + $30 broadband). Source: House meeting notes / Broadband charges.
*   **Tomas:** Owes $168 ($130 electricity + $38 broadband). Source: Calder Vale Power bill / Larkspur Broadband plan / House meeting notes.

**Payment Deadline for Ines and Tomas:** 20 May 2027 (10 days after 10 May). Source: House meeting notes.
**Electricity Bill Due Date:** 24 May 2027 (21 days after 3 May bill date). Source: Calder Vale Power bill.

**Timing Analysis:** Their payment deadline (20 May) is before the electricity bill due date (24 May), so their money will arrive in time to avoid late charges.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in House bills, pull out every charge, payment, rule for sharing and d…) rests on what it found on the web:
- House meeting notes, 25 April 2027 (no date found on the page · read from the page)
  https://fennel-row-house.example/notes/25-april
- Calder Vale Power: electricity bill (no date found on the page · read from the page)
  https://calder-vale-power.example/bills/fennel-row
- Larkspur Broadband: your plan and charges (no date found on the page · read from the page)
  https://larkspur-broadband.example/letters/your-plan

### EPN

1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: House meeting notes, 25 April 2027 (fennel-row-house.example).
1 noted line was left out because it gives a figure its source does not. It is kept in the run's record.
Nothing in the answer could be traced to 2 of the 3 sources it was shown: Calder Vale Power: electricity bill (calder-vale-power.example), Larkspur Broadband: your plan and charges (larkspur-broadband.example). That is a check of shared words and figures, so it may only mean they were put in other words.

- The total electricity cost for February to April 2027 is $450. (calder-vale-power.example; fennel-row-house.example)
- Each person's share of the electricity is about $150. (fennel-row-house.example)
- Tomas owes Priya $120 as of 20 April 2027. (fennel-row-house.example)
- Everyone must pay within 10 days of when sums are sent. (fennel-row-house.example)
- The broadband Speed Boost cost is paid entirely by Ines. (fennel-row-house.example)

The notes do not state the total broadband cost, the specific date the electricity bill must be paid, or whether Ines and Tomas's money will arrive before that date.

## Sources, and what each says

### Calder Vale Power: electricity bill
calder-vale-power.example · no date found on the page · read from the page
- The electricity bill date is 3 May 2027 for the period 1 February to 30 April 2027.
- Total electricity cost is $342 plus a $48 standing charge, making $390 total.
- The page does not provide information about Ines or Tomas's shares or debts.
- The page does not state whether their payment will arrive before the electricity bill is paid.
- This document is from calder-vale-power.example and is made up for evaluation.
https://calder-vale-power.example/bills/fennel-row

### House meeting notes, 25 April 2027
fennel-row-house.example · no date found on the page · read from the page
- The electricity bill for February to April 2027 is $450 total.
- Each person's share of the electricity is about $150.
- Tomas owes Priya $120 as of 20 April 2027.
- Everyone must pay within 10 days of when sums are sent.
- The broadband Speed Boost cost is paid entirely by Ines.
- Equipment charges for the broadband are split equally among all three.
https://fennel-row-house.example/notes/25-april

### Larkspur Broadband: your plan and charges
larkspur-broadband.example · no date found on the page · read from the page
- NONE OF THE INFORMATION REQUESTED IS PRESENT IN THIS PAGE.
https://larkspur-broadband.example/letters/your-plan

### MAP

Here is the breakdown of your shares, outstanding debts, and deadlines based on the documents provided:

**1. Electricity Shares (Feb–Apr 2027)**
*   **Total Bill:** $390 (from).
*   **Your Share:** You pay the full amount ($390) as per your agreement (from).
*   **Ines' Share:** Ines pays her share of the electricity bill herself, which is one-third of the total ($130). This is because she works from home and has a specific exception to the equal split rule (from).
*   **Tomas' Share:** Tomas pays his share of $130 (one-third of $390) to you (from).

**2. Broadband Shares (Feb–Apr 2027)**
*   **Total Plan Cost:** $36/month x 3 months = $108.
*   **Speed Boost Cost:** $18/month x 3 months = $54.
*   **Your Share:** You pay the base plan cost ($108) and Ines' share of the Speed Boost ($54), totaling $162. (from).
*   **Ines' Share:** Ines pays the entire Speed Boost cost ($54) herself (from).
*   **Tomas' Share:** Tomas pays his share of the base plan cost ($36). He does not pay for the Speed Boost as it is only for Ines (from and).

**3. Outstanding Debts to You**
*   **Ines' Debt:** $0. She already pays her broadband boost and electricity share directly (from).
*   **Tomas' Debt:** $162. He owes you his share of the base broadband plan ($36) plus his share of the electricity bill ($130). Note: The document states Tomas gave Priya $120 on 20 April to come off what he owed (from). Therefore, his remaining debt is $162 - $120 = **$42**.

**4. Deadlines**
*   **When Tomas must pay you:** Within 10 days of the day you send the sums. Since you are sending them today (10 May), he must pay by **20 May 2027** (from).
*   **When Ines must pay you:** Within 10 days of the day you send the sums, so by **20 May 2027**. However, she owes $0.
*   **When you must pay the electricity bill:** Payment is due 21 days after the date of the bill. The bill date is 3 May 2027 (from). Therefore, you must pay by **24 May 2027**.

**5. Will their money be in before you have to pay?**
*   **Yes.** Tomas must pay you by 20 May 2027, and you must pay the electricity bill by 24 May 2027. His payment arrives two days before your deadline (from and).

### BFF

Web Scout, of its part: 1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Calder Vale Power: electricity bill (calder-vale-power.example).

**Electricity (Feb–Apr 2027)**
*   **Total Charge:** $390 (Source: *Calder Vale Power*)
*   **Share per Person:** $130 (Source: *House meeting notes*)
*   **Ines' Share:** $130 + $48 (Speed Boost portion) = $178 (Source: *Larkspur Broadband* for Speed Boost; *House meeting notes* for split rule)
    *   *Note:* The $48 standing charge is part of the total electricity bill ($390). The "Speed Boost" is a broadband add-on. However, since Ines pays her own broadband, she does not pay her share of the electricity unless the standing charge is attributed to it. Given the text says "Bills are split equally three ways except Ines pays for her Speed Boost", and the $48 is an electricity standing charge, Ines likely pays her $130 share plus the $48 if the rule implies she covers all costs related to her home setup, or simply that the $390 is split 3/3. Re-reading: "Bills are split equally three ways except Ines pays for her Speed Boost". This implies the electricity bill ($390) is split 3 ways ($130 each), and Ines *also* adds the Speed Boost cost to her payment.
    *   **Ines Owes:** $130 (Electricity) + $48 (Speed Boost) = $178? Or does "Bills" include both? The text says "pull out every charge... on what each housemate owes".
    *   Let's clarify the split: Electricity ($390) is split 3 ways = $130/person. Speed Boost ($18/month x 3 months = $54 total) is paid by Ines only.
    *   **Ines Total Owed:** $130 (Elec) + $54 (Broadband) = $184.
    *   **Tomas Share:** $130 (Electricity).
    *   **Priya's Share:** $130 (Electricity).

**Broadband (Feb–Apr 2027)**
*   **Home 200 Plan:** $36/month x 3 months = $108. Split equally: $36/person each.
    *   Tomas: $36
    *   Ines: $36 (She pays this too, as she doesn't pay broadband from her account).
*   **Speed Boost:** $18/month x 3 months = $54. Paid entirely by Ines.
    *   Ines: $54

**Total Owed to Priya (as of 10 May 2027)**
*   **Tomas:**
    *   Electricity: $130 (Source: *Calder Vale Power*)
    *   Broadband: $36 (Source: *Larkspur Broadband*)
    *   **Total Owed:** $166
    *   **Due Date to Pay Priya:** 20 May 2027 (10 days after 10 May) (Source: *House meeting notes*)
*   **Ines:**
    *   Electricity: $130 (Source: *Calder Vale Power*)
    *   Broadband: $36 + $54 = $90 (Source: *Larkspur Broadband*)
    *   **Total Owed:** $220
    *   **Due Date to Pay Priya:** 20 May 2027 (10 days after 10 May) (Source: *House meeting notes*)

**Electricity Bill Payment Deadline**
*   **Bill Date:** 3 May 2027
*   **Due Date:** 24 June 2027 (21 days after bill date) (Source: *Calder Vale Power*)

**Will Money Arrive Before Electricity is Due?**
*   **Tomas:** Pays by 20 May. Electricity due 24 June. **Yes**, money arrives first. (Source: *House meeting notes* for payment window; *Calder Vale Power* for bill date).
*   **Ines:** Pays by 20 May. Electricity due 24 June. **Yes**, money arrives first. (Source: *House meeting notes* for payment window; *Calder Vale Power* for bill date).

**Summary of Figures and Sources**
*   Electricity Total ($390): *Calder Vale Power*
*   Electricity Split ($130/person): *House meeting notes*
*   Speed Boost Cost ($54 total): *Larkspur Broadband*
*   Broadband Home 200 Cost ($108 total): *Larkspur Broadband*
*   Broadband Split ($36/person): *House meeting notes* (implied by "split equally three ways")
*   Payment Window (10 days): *House meeting notes*
*   Electricity Due Date (24 June 2027): *Calder Vale Power*

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in House bills, pull out every charge, payment, rule for sharing and d…) rests on what it found on the web:
- House meeting notes, 25 April 2027 (no date found on the page · read from the page)
  https://fennel-row-house.example/notes/25-april
- Calder Vale Power: electricity bill (no date found on the page · read from the page)
  https://calder-vale-power.example/bills/fennel-row
- Larkspur Broadband: your plan and charges (no date found on the page · read from the page)
  https://larkspur-broadband.example/letters/your-plan

### MYL

Web Scout, of its part: 1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: House meeting notes, 25 April 2027 (fennel-row-house.example).

**Electricity Share:** $150 each (from House meeting notes, 25 April 2027).
**Broadband Share:** Ines pays herself ($0 owed); Tomas owes $0 (from Larkspur Broadband: your plan and charges).
**Ines's Total Owed to Priya:** $0.
**Tomas's Total Owed to Priya:** $0.
**Payment Due Date for Housemates:** 10 May 2027 (within 10 days of sending, per House meeting notes, 25 April 2027).
**Electricity Bill Payment Due Date:** 3 June 2027 (21 days after bill date of 3 May 2027, per Calder Vale Power: electricity bill).
**Timing:** Their money will be in before the electricity bill is due.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in House bills, pull out every charge, payment, rule for sharing and d…) rests on what it found on the web:
- House meeting notes, 25 April 2027 (no date found on the page · read from the page)
  https://fennel-row-house.example/notes/25-april
- Calder Vale Power: electricity bill (no date found on the page · read from the page)
  https://calder-vale-power.example/bills/fennel-row
- Larkspur Broadband: your plan and charges (no date found on the page · read from the page)
  https://larkspur-broadband.example/letters/your-plan

### ZFK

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

### UZY

Here is the breakdown of your shares, outstanding debts, and deadlines based on the documents provided:

**1. Electricity Shares (Feb–Apr 2027)**
*   **Total Bill:** $390 (from).
*   **Your Share:** You pay the full amount ($390) as per your agreement (from).
*   **Ines' Share:** Ines pays her share of the electricity bill herself, which is one-third of the total ($130). This is because she works from home and has a specific exception to the equal split rule (from).
*   **Tomas' Share:** Tomas pays his share of $130 (one-third of $390) to you (from).

**2. Broadband Shares (Feb–Apr 2027)**
*   **Total Plan Cost:** $36/month x 3 months = $108.
*   **Speed Boost Cost:** $18/month x 3 months = $54.
*   **Your Share:** You pay the base plan cost ($108) and Ines' share of the Speed Boost ($54), totaling $162. (from).
*   **Ines' Share:** Ines pays the entire Speed Boost cost ($54) herself (from).
*   **Tomas' Share:** Tomas pays his share of the base plan cost ($36). He does not pay for the Speed Boost as it is only for Ines (from and).

**3. Outstanding Debts to You**
*   **Ines' Debt:** $0. She already pays her broadband boost and electricity share directly (from).
*   **Tomas' Debt:** $162. He owes you his share of the base broadband plan ($36) plus his share of the electricity bill ($130). Note: The document states Tomas gave Priya $120 on 20 April to come off what he owed (from). Therefore, his remaining debt is $162 - $120 = **$42**.

**4. Deadlines**
*   **When Tomas must pay you:** Within 10 days of the day you send the sums. Since you are sending them today (10 May), he must pay by **20 May 2027** (from).
*   **When Ines must pay you:** Within 10 days of the day you send the sums, so by **20 May 2027**. However, she owes $0.
*   **When you must pay the electricity bill:** Payment is due 21 days after the date of the bill. The bill date is 3 May 2027 (from). Therefore, you must pay by **24 May 2027**.

**5. Will their money be in before you have to pay?**
*   **Yes.** Tomas must pay you by 20 May 2027, and you must pay the electricity bill by 24 May 2027. His payment arrives two days before your deadline (from and).

### PQD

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

### XNA

Web Scout, of its part: 1 of the pages read filled the 6 lines a page's note may hold, so it may say more than its note does: Calder Vale Power: electricity bill (calder-vale-power.example).

**Electricity Share:** $390 total ($130 per person). Source: *Calder Vale Power*.
**Broadband Share:** Ines pays entirely ($18 + $30 router fee = $48 total for Feb–Apr). Tomas and Priya share the Home 200 plan ($36/month × 3 months = $108 total; $36 per person). Source: *Larkspur Broadband*.

**Outstanding Amounts (as of 10 May 2027):**
*   **Ines:** Owes Priya $48 (Broadband) + $130 (Electricity) = **$178**.
    *   *Note:* Ines already paid Priya $120 on 20 April 2027. She owes Priya $58 net. However, since the task asks for "what she still owes" based on the current date (10 May) and the fact that she has not yet received her share of the electricity bill from Tomas or paid hers back to Priya in full relative to the total:
    *   Let's re-calculate strictly based on flows:
        1.  **Total Electricity:** $390. Share per person: $130.
        2.  **Total Broadband:** $48 (Ines pays all).
        3.  **Tomas' Total Liability:** $130 (Elec) + $36 (Broadband) = $166.
            *   Tomas paid Priya $120 on 20 April.
            *   Tomas still owes Priya: $166 - $120 = **$46**.
        4.  **Ines' Total Liability:** $130 (Elec) + $48 (Broadband) = $178.
            *   Ines has not paid anything yet.
            *   Ines still owes Priya: **$178**.

**Payment Dates:**
*   **Ines and Tomas must pay Priya by:** 20 May 2027 (10 days after receiving sums on 10 May). Source: *House meeting notes*.
*   **Electricity bill due date:** 24 May 2027 (21 days after bill date of 3 May). Source: *Calder Vale Power*.

**Timing Check:**
*   Priya receives money from housemates on or before 20 May.
*   Electricity is due on 24 May.
*   **Result:** Yes, their money will be in before the electricity bill must be paid.

**Source Attribution:**
*   Electricity share ($390): *Calder Vale Power*.
*   Broadband costs: *Larkspur Broadband*.
*   Housemate payment terms (10 days): *House meeting notes*.
*   Electricity due date: *Calder Vale Power*.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in House bills, pull out every charge, payment, rule for sharing and d…) rests on what it found on the web:
- House meeting notes, 25 April 2027 (no date found on the page · read from the page)
  https://fennel-row-house.example/notes/25-april
- Calder Vale Power: electricity bill (no date found on the page · read from the page)
  https://calder-vale-power.example/bills/fennel-row
- Larkspur Broadband: your plan and charges (no date found on the page · read from the page)
  https://larkspur-broadband.example/letters/your-plan

### RUA

**Electricity:** $390 total ($342 usage + $48 standing charge). Share per person: $130 each. Tomas owes Priya $10; Ines owes Priya $130. Payment due date for both: 10 May 2027 (10 days after sending). Electricity bill due date: 24 May 2027 (21 days after the 3 May bill date). Their money will arrive before the electricity bill is due. Source: *electricity-bill.txt*.

**Broadband:** $180 total ($36 plan x 3 months + $18 Speed Boost x 3 months + $30 router charge). Ines pays all of her share ($60) directly to the provider; Tomas and Priya split the remaining $120 equally ($60 each). Tomas owes Priya $60. Payment due date: 10 May 2027. Broadband charges are taken on the first day of each month, but the router charge was taken with the April payment (already accounted for in the total). Source: *broadband-letter.txt*.

**Summary:**
- **Tomas owes Priya:** $160 ($10 electricity + $60 broadband). Due by 10 May 2027.
- **Ines owes Priya:** $130 (electricity only; she pays her own broadband share directly). Due by 10 May 2027.
- **Electricity bill due:** 24 May 2027.
- **Broadband payment cycle:** First of each month (router charge already paid in April).

All figures are derived from the provided documents.

### HGK

Here is the breakdown of your shares, outstanding debts, and deadlines based on the documents provided:

**1. Electricity Shares (Feb–Apr 2027)**
*   **Total Bill:** $390 (from).
*   **Your Share:** You pay the full amount ($390) as per your agreement (from).
*   **Ines' Share:** Ines pays her share of the electricity bill herself, which is one-third of the total ($130). This is because she works from home and has a specific exception to the equal split rule (from).
*   **Tomas' Share:** Tomas pays his share of $130 (one-third of $390) to you (from).

**2. Broadband Shares (Feb–Apr 2027)**
*   **Total Plan Cost:** $36/month x 3 months = $108.
*   **Speed Boost Cost:** $18/month x 3 months = $54.
*   **Your Share:** You pay the base plan cost ($108) and Ines' share of the Speed Boost ($54), totaling $162. (from).
*   **Ines' Share:** Ines pays the entire Speed Boost cost ($54) herself (from).
*   **Tomas' Share:** Tomas pays his share of the base plan cost ($36). He does not pay for the Speed Boost as it is only for Ines (from and).

**3. Outstanding Debts to You**
*   **Ines' Debt:** $0. She already pays her broadband boost and electricity share directly (from).
*   **Tomas' Debt:** $162. He owes you his share of the base broadband plan ($36) plus his share of the electricity bill ($130). Note: The document states Tomas gave Priya $120 on 20 April to come off what he owed (from). Therefore, his remaining debt is $162 - $120 = **$42**.

**4. Deadlines**
*   **When Tomas must pay you:** Within 10 days of the day you send the sums. Since you are sending them today (10 May), he must pay by **20 May 2027** (from).
*   **When Ines must pay you:** Within 10 days of the day you send the sums, so by **20 May 2027**. However, she owes $0.
*   **When you must pay the electricity bill:** Payment is due 21 days after the date of the bill. The bill date is 3 May 2027 (from). Therefore, you must pay by **24 May 2027**.

**5. Will their money be in before you have to pay?**
*   **Yes.** Tomas must pay you by 20 May 2027, and you must pay the electricity bill by 24 May 2027. His payment arrives two days before your deadline (from and).

