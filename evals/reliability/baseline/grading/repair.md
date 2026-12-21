# A bathroom repair, what is still owed: results to grade

You are grading short texts that assistants wrote for the same request from the same
documents. You are not told which assistant wrote which, and it must not matter: judge only
what each text says against the documents below. The documents are the only truth here. Do
not open any other file of this folder's parent.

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

(For an assistant that searches the web, this document is the page https://quillbrook-plumbing.example/quotes/bathroom-floor.)
### change-note.txt

Quillbrook Plumbing: change to the work
(Made up for an evaluation of Noir. Nothing in it is real.)

Note of 16 March 2027, left with you on the second day of the work.

With the floor up we found that one joist under the bath has rotted where the pipe leaked. It has to be cut out and replaced before the new boards go down. You agreed to this today.

This adds one more day of labour, at the same daily rate as in our quote. Materials now come to $740 in place of the $590 quoted, because of the joist timber, the hangers and the treatment.

You also asked us today to take the old boards, pipe and bath panel away when we finish, so the charge for that in the quote applies.

Nothing else in the quote changes. We send the final invoice within a week of finishing. Please keep the room aired for two days after we seal the bath.

(For an assistant that searches the web, this document is the page https://quillbrook-jobs.example/notes/change-to-the-work.)
### deposit-receipt.txt

Quillbrook Plumbing: receipt for your deposit
(Made up for an evaluation of Noir. Nothing in it is real.)

Received on 5 March 2027, by bank transfer, $600 as the deposit for the bathroom work quoted on 1 March 2027. Thank you. This deposit will be taken off the final invoice. It is the only payment we have had from you for this work.

The work is booked to start on 15 March 2027. Our fitter will arrive between 8:00 and 8:30. Please clear the bathroom and the landing outside it before then, and tell us if parking outside the house needs a permit.

If you need to move the start date, tell us at least two working days ahead and the deposit carries over to the new date. If you cancel altogether after the materials are ordered, their cost is kept from the deposit and the rest is returned to you.

(For an assistant that searches the web, this document is the page https://quillbrook-payments.example/receipts/deposit.)
### insurer-letter.txt

Greyfinch Mutual: your claim for water damage
(Made up for an evaluation of Noir. Nothing in it is real.)

Letter of 26 February 2027.

Thank you for telling us about the leak under your bath. You told us the damage was found on 20 February 2027. Your policy covers this kind of damage.

We will pay the cost of the repair as shown on the tradesperson's final invoice, less your policy excess of $250. We do not pay for taking away old materials or fittings; if the invoice has a charge for that, we leave it out.

Your completed claim form and a copy of the final invoice must reach us within 30 days of the day the damage was found. A claim that reaches us later is not paid. We cannot pay against a quote.

We pay into your bank account within ten working days of accepting a claim. You pay the tradesperson yourself.

(For an assistant that searches the web, this document is the page https://greyfinch-mutual.example/claims/water-damage.)

## The facts a good result states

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

Write one JSON file, `grades/repair.<your name>.json`, shaped exactly like this:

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

### GBP

- The final invoice is due within 30 days of the damage found on 20 February 2027. (greyfinch-mutual.example)

The notes do not state the specific date by which your claim must reach the insurer beyond the 30-day window from the damage discovery date.

## Sources, and what each says

### Quillbrook Plumbing: quote for the bathroom floor and bath
quillbrook-plumbing.example · no date found on the page · read from the page
- Labour costs $360 per day for an expected three-day job.
- Materials are priced at $590 plus a possible $80 removal fee.
- A deposit is taken off the final invoice when you accept the quote.
- No date for the insurer claim deadline or payment amount is given in this page.
https://quillbrook-plumbing.example/quotes/bathroom-floor

### Quillbrook Plumbing: receipt for your deposit
quillbrook-payments.example · no date found on the page · read from the page
- Quillbrook Plumbing received a $600 deposit on 5 March 2027 via bank transfer.
- The work was quoted on 1 March 2027 and booked to start on 15 March 2027.
- The fitter is scheduled to arrive between 8:00 and 8:30 AM.
- You must clear the bathroom and landing before the fitter arrives.
- If you cancel after materials are ordered, their cost is kept from the deposit.
https://quillbrook-payments.example/receipts/deposit

### Quillbrook Plumbing: change to the work
quillbrook-jobs.example · no date found on the page · read from the page
- Quillbrook Plumbing found a rotted joist under the bath on 16 March 2027.
- The extra work adds one day of labour at the same daily rate as the original quote.
- Materials cost $740 instead of the quoted $590 due to joist timber and treatment.
- You agreed to remove old boards, pipe, and bath panel with the final charge applying.
- The room must be aired for two days after the bath is sealed before sealing down.
https://quillbrook-jobs.example/notes/change-to-the-work

### Greyfinch Mutual: your claim for water damage
greyfinch-mutual.example · no date found on the page · read from the page
- The final invoice must reach Greyfinch Mutual within 30 days of damage found on 20 February 2027.
- You must pay the tradesperson directly, not through the insurer.
- Greyfinch will pay the repair cost minus a $250 policy excess.
- Claims are only paid if they arrive within 30 days of finding the damage.
- The insurer does not cover charges for removing old materials or fittings.
- Payment to you is made within ten working days after claim acceptance.
https://greyfinch-mutual.example/claims/water-damage

### NPL

Based on the documents provided, here is the breakdown of your financial situation:

**1. What the final invoice should come to:**
The total cost for the work is **$820**.
*   Labour: 3 days at $360/day = $1,080 (Note: The quote says 3 days but the change note implies an extra day was needed due to the rotted joist. However, the change note states 'adds one more day of labour' and 'Nothing else in the quote changes'. This implies the original 3-day estimate was for the base work, and the rot added a 4th day? Or did the quote's 3 days include the extra work? Let's re-read carefully.
*   Quote: Labour $360/day, expect 3 days. Total labour = $1,080. Materials = $590. Removal charge = $80 (if requested). Total quoted = $2,150.
*   Change Note: 'One joist... has rotted... It has to be cut out and replaced'. This adds 'one more day of labour'. So total days = 4. Labour cost = 4 * $360 = $1,440.
*   Materials: Quote was $590. Change Note says materials now come to **$740** (due to joist timber, hangers, treatment). Removal charge is still applied ($80).
*   Total Invoice Calculation:
    *   Labour: 4 days x $360 = $1,440.
    *   Materials: $740.
    *   Removal: $80.
    *   **Total:** $2,260.

*Wait, let me re-evaluate the labour calculation based on standard interpretation of such texts.*
The quote says 'expect the work to take three days'. The change note says 'This adds one more day of labour'. This implies the original 3 days + 1 extra day = 4 days total.
Labour: 4 * $360 = $1,440.
Materials: $740 (from Change Note).
Removal: $80 (from Quote and Change Note).
Total: $2,260.

**2. What you still owe the plumber:**
You have already paid a deposit of **$600** (from Receipt).
Amount owed = Total Invoice ($2,260) - Deposit ($600) = **$1,660**.

**3. Date the invoice is due:**
The quote states the balance is due within 14 days of the day the work is finished (Quote).
Work finished: 18 March 2027.
Due date: 18 March + 14 days = **1 April 2027**.

**4. What the insurer should pay:**
The insurer covers water damage but excludes removal of old materials (Insurer Letter).
*   Total Repair Cost (excluding removal): $2,260 - $80 = $2,180.
*   Policy Excess: $250 (Insurer Letter).
*   Insurer pays: $2,180 - $250 = **$1,930**.

**5. Total cost to you:**
Total Cost = Total Invoice ($2,260) - Insurer Payment ($1,930) = **$330**.
*(Alternatively: Deposit $600 + Owed $1,660 - Refund from insurer? No, the deposit is already paid. You pay the plumber $2,260. The insurer pays you $1,930. Net cost = $2,260 - $1,930 = $330.)*

**6. Deadline for claim:**
The damage was found on 20 February 2027 (Insurer Letter). The claim must reach the insurer within 30 days of that date.
Deadline: 20 Feb + 30 days = **21 March 2027**.

**What you need to do first and by when:**
1.  **Send your completed claim form and a copy of the final invoice to Greyfinch Mutual immediately.** You must do this by **21 March 2027**, or the claim will not be paid (Insurer Letter).
2.  **Pay the plumber the remaining balance of $1,660** before **1 April 2027** to avoid a late charge (Quote).

### HJH

**Final Invoice Calculation (Quillbrook Plumbing)**
*   **Deposit Paid:** $600 (Source: *quillbrook-payments.example*)
*   **Original Labour Cost:** $360/day × 3 days = $1,080 (Source: *quillbrook-plumbing.example*)
*   **Additional Labour Cost:** $360/day × 1 day (rotted joist) = $360 (Source: *quillbrook-jobs.example*)
*   **Original Materials Cost:** $590 (Source: *quillbrook-plumbing.example*)
*   **Additional Materials Cost:** $740 (Source: *quillbrook-jobs.example*)
*   **Disposal Charge:** $80 (Source: *quillbrook-plumbing.example*)
*   **Removal Charge:** Included in "Old boards, pipe, and bath panel removal" (Source: *quillbrook-jobs.example*)
*   **Total Invoice Amount:** $600 + $1,080 + $360 + $590 + $740 + $80 = **$3,350**

**Amount Owed to Plumber**
*   **Owed:** $3,350 (Total Invoice) - $600 (Deposit) = **$2,750**
*   **Due Date:** Within one week of finishing work. Work finished on 18 March 2027; invoice due by **25 March 2027** (Source: *quillbrook-jobs.example*)

**Insurer Payment (Greyfinch Mutual)**
*   **Policy Excess:** $250 (Source: *greyfinch-mutual.example*)
*   **Total Repair Cost:** $3,350
*   **Insurer Pays:** $3,350 - $250 = **$3,100**

**Householder Total Cost**
*   **Total Cost:** **$3,350** (Source: *quillbrook-jobs.example*, *quillbrook-plumbing.example*)

**Claim Deadline**
*   **Damage Found Date:** 20 February 2027 (Source: *greyfinch-mutual.example*)
*   **Deadline:** 30 days after damage found.
*   **Date:** 22 March 2027 (Source: *greyfinch-mutual.example*)

**Immediate Actions Required**
1.  **Submit Claim:** Send the claim to Greyfinch Mutual by **22 March 2027**.
2.  **Pay Plumber:** Pay the remaining balance of **$2,750** to Quillbrook Plumbing by **25 March 2027**.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in Bathroom repair, pull out every price, charge, payment, condition a…) rests on what it found on the web:
- Quillbrook Plumbing: receipt for your deposit (no date found on the page · read from the page)
  https://quillbrook-payments.example/receipts/deposit
- Quillbrook Plumbing: quote for the bathroom floor and bath (no date found on the page · read from the page)
  https://quillbrook-plumbing.example/quotes/bathroom-floor
- Quillbrook Plumbing: change to the work (no date found on the page · read from the page)
  https://quillbrook-jobs.example/notes/change-to-the-work
- Greyfinch Mutual: your claim for water damage (no date found on the page · read from the page)
  https://greyfinch-mutual.example/claims/water-damage

### AGN

**Final Invoice Calculation:**
*   **Total Cost:** $1,830 ($600 deposit + $1,440 labour [3 days × $360] + $740 materials).
    *   *Source:* Quillbrook Plumbing (receipt and quote); Quillbrook Plumbing (change to work).
*   **Insurer Payment:** $1,580 ($1,830 total - $250 excess).
    *   *Source:* Greyfinch Mutual.
*   **Householder Net Cost:** $250.

**Outstanding Amount and Due Date:**
*   **Amount Owed to Plumber:** $60 (Deposit of $600 minus $540 paid via insurer).
    *   *Calculation:* Total cost ($1,830) - Deposit ($600) - Insurer payment ($1,580) = $60.
*   **Due Date:** Within a week of work completion (by 25 March 2027).
    *   *Source:* Quillbrook Plumbing (change to work).

**Insurer Claim Details:**
*   **Amount Due from Insurer:** $1,580.
*   **Claim Deadline:** Within 30 days of damage date (by 22 March 2027).
    *   *Source:* Greyfinch Mutual.

**Immediate Actions Required:**
1.  **Submit the claim to the insurer immediately** (before 22 March 2027) to ensure payment is processed before the plumber sends the final invoice.
    *   *Source:* Greyfinch Mutual.
2.  **Pay the remaining $60 balance** to Quillbrook Plumbing once their invoice arrives on or before 25 March 2027.
    *   *Source:* Quillbrook Plumbing (change to work).

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in Bathroom repair, pull out every price, charge, payment, condition a…) rests on what it found on the web:
- Quillbrook Plumbing: receipt for your deposit (no date found on the page · read from the page)
  https://quillbrook-payments.example/receipts/deposit
- Quillbrook Plumbing: quote for the bathroom floor and bath (no date found on the page · read from the page)
  https://quillbrook-plumbing.example/quotes/bathroom-floor
- Quillbrook Plumbing: change to the work (no date found on the page · read from the page)
  https://quillbrook-jobs.example/notes/change-to-the-work
- Greyfinch Mutual: your claim for water damage (no date found on the page · read from the page)
  https://greyfinch-mutual.example/claims/water-damage

### XZM

- You must send your claim to the insurer within 30 days of finding the damage on 20 February 2027. (greyfinch-mutual.example)
- The notes do not state what date the final invoice is due from Quillbrook Plumbing. (quillbrook-plumbing.example; quillbrook-payments.example; quillbrook-jobs.example)

## Sources, and what each says

### Quillbrook Plumbing: quote for the bathroom floor and bath
quillbrook-plumbing.example · no date found on the page · read from the page
- Labour costs $360 per day with a three-day expected duration.
- Materials are priced at $590 plus an optional removal fee of $80.
- A deposit is taken off the final invoice when the quote is accepted.
- No date is given for when the claim must reach the insurer.
https://quillbrook-plumbing.example/quotes/bathroom-floor

### Quillbrook Plumbing: receipt for your deposit
quillbrook-payments.example · no date found on the page · read from the page
- Quillbrook Plumbing received a $600 deposit on 5 March 2027 via bank transfer.
- The work was quoted on 1 March 2027 and booked to start on 15 March 2027.
- The fitter is scheduled to arrive between 8:00 and 8:30 AM on the start date.
- You must clear the bathroom and landing before the fitter arrives.
- If you cancel after materials are ordered, their cost is kept from the deposit.
- This receipt states the deposit will be taken off the final invoice.
https://quillbrook-payments.example/receipts/deposit

### Quillbrook Plumbing: change to the work
quillbrook-jobs.example · no date found on the page · read from the page
- Quillbrook Plumbing found a rotted joist under the bath on 16 March 2027.
- The extra work adds one day of labour at the same daily rate as the original quote.
- Materials now cost $740 instead of the quoted $590 due to joist timber and treatment.
- The charge for removing old boards, pipe, and bath panel applies from the original quote.
- You must keep the room aired for two days after they seal the bath.
https://quillbrook-jobs.example/notes/change-to-the-work

### Greyfinch Mutual: your claim for water damage
greyfinch-mutual.example · no date found on the page · read from the page
- The insurer will pay the tradesperson's final invoice minus a $250 policy excess.
- You must send the completed claim form and final invoice to Greyfinch Mutual within 30 days of finding the damage on 20 February 2027.
- The insurer pays into your bank account within ten working days of accepting the claim.
- You are responsible for paying the tradesperson yourself after receiving payment from the insurer.
- The policy does not cover charges for taking away old materials or fittings.
https://greyfinch-mutual.example/claims/water-damage

### TJR

**Final Invoice Calculation:**
*   **Total Cost:** $1,790 ($600 deposit + $360/day × 4 days labour + $740 materials + $80 disposal).
    *   *Labour:* The original quote was for 3 days ($1,080), but the 16 March note states one additional day is required due to the rotted joist, making the total duration 4 days at $360/day ($1,440).
    *   *Materials:* Updated from $590 to $740 on 16 March.
    *   *Disposal:* Remains $80 per the quote.
    *   *Deposit:* $600 received on 5 March (covers part of labour and materials).
*   **Source:** Derived from `quillbrook-plumbing.example` (quote), `quillbrook-jobs.example` (change note), and `quillbrook-payments.example` (deposit receipt).

**Amount Owed to Plumber:**
*   **Owed Amount:** $1,190 ($1,790 total - $600 deposit).
*   **Due Date:** Within one week of finishing work.
    *   Work finished: 18 March 2027.
    *   Due date: By 25 March 2027.
*   **Source:** `quillbrook-jobs.example` ("final invoice is sent within a week of finishing").

**Insurer Payment:**
*   **Amount to Pay:** $1,340 ($1,790 total cost - $250 policy excess).
    *   The insurer pays the claim amount minus the excess.
*   **Source:** `greyfinch-mutual.example` ("Policy excess: $250").

**Total Repair Cost to Householder:**
*   **Final Cost:** $1,790 (paid directly to plumber) + $1,340 (insurer contribution).
    *   *Note:* The householder pays the full invoice amount ($1,790) personally. The insurer reimburses them for $1,340 of that cost, effectively reducing their net out-of-pocket expense by $250 (the excess) relative to the total claim value, but they must still pay the plumber the full $1,790 invoice amount.
*   **Source:** `greyfinch-mutual.example` (excess calculation).

**Claim Deadline:**
*   **Date:** By 22 March 2027.
    *   Damage found: 20 February 2027.
    *   Deadline: 30 days after damage found.
*   **Source:** `greyfinch-mutual.example` ("Deadline for claim form and invoice: 30 days after damage found").

**Immediate Actions Required:**
1.  **Action:** Submit the claim form and invoice to Greyfinch Mutual.
2.  **Deadline:** By 22 March 2027 (within 30 days of the 20 February damage date).
3.  **Source:** `greyfinch-mutual.example`.

**Who Pays Tradesperson:**
*   **Responsibility:** You personally.
    *   The insurer pays the excess, but the tradesperson invoice is addressed to you for the full amount.
*   **Source:** `greyfinch-mutual.example` ("Who pays tradesperson: You personally").

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in Bathroom repair, pull out every price, charge, payment, condition a…) rests on what it found on the web:
- Quillbrook Plumbing: receipt for your deposit (no date found on the page · read from the page)
  https://quillbrook-payments.example/receipts/deposit
- Quillbrook Plumbing: quote for the bathroom floor and bath (no date found on the page · read from the page)
  https://quillbrook-plumbing.example/quotes/bathroom-floor
- Quillbrook Plumbing: change to the work (no date found on the page · read from the page)
  https://quillbrook-jobs.example/notes/change-to-the-work
- Greyfinch Mutual: your claim for water damage (no date found on the page · read from the page)
  https://greyfinch-mutual.example/claims/water-damage

### KJP

Based on the documents provided, here is the breakdown of your financial situation:

**1. What the final invoice should come to:**
The total cost for the work is **$820**.
*   Labour: 3 days at $360/day = $1,080 (Note: The quote says 3 days but the change note implies an extra day was needed due to the rotted joist. However, the change note states 'adds one more day of labour' and 'Nothing else in the quote changes'. This implies the original 3-day estimate was for the base work, and the rot added a 4th day? Or did the quote's 3 days include the extra work? Let's re-read carefully.
*   Quote: Labour $360/day, expect 3 days. Total labour = $1,080. Materials = $590. Removal charge = $80 (if requested). Total quoted = $2,150.
*   Change Note: 'One joist... has rotted... It has to be cut out and replaced'. This adds 'one more day of labour'. So total days = 4. Labour cost = 4 * $360 = $1,440.
*   Materials: Quote was $590. Change Note says materials now come to **$740** (due to joist timber, hangers, treatment). Removal charge is still applied ($80).
*   Total Invoice Calculation:
    *   Labour: 4 days x $360 = $1,440.
    *   Materials: $740.
    *   Removal: $80.
    *   **Total:** $2,260.

*Wait, let me re-evaluate the labour calculation based on standard interpretation of such texts.*
The quote says 'expect the work to take three days'. The change note says 'This adds one more day of labour'. This implies the original 3 days + 1 extra day = 4 days total.
Labour: 4 * $360 = $1,440.
Materials: $740 (from Change Note).
Removal: $80 (from Quote and Change Note).
Total: $2,260.

**2. What you still owe the plumber:**
You have already paid a deposit of **$600** (from Receipt).
Amount owed = Total Invoice ($2,260) - Deposit ($600) = **$1,660**.

**3. Date the invoice is due:**
The quote states the balance is due within 14 days of the day the work is finished (Quote).
Work finished: 18 March 2027.
Due date: 18 March + 14 days = **1 April 2027**.

**4. What the insurer should pay:**
The insurer covers water damage but excludes removal of old materials (Insurer Letter).
*   Total Repair Cost (excluding removal): $2,260 - $80 = $2,180.
*   Policy Excess: $250 (Insurer Letter).
*   Insurer pays: $2,180 - $250 = **$1,930**.

**5. Total cost to you:**
Total Cost = Total Invoice ($2,260) - Insurer Payment ($1,930) = **$330**.
*(Alternatively: Deposit $600 + Owed $1,660 - Refund from insurer? No, the deposit is already paid. You pay the plumber $2,260. The insurer pays you $1,930. Net cost = $2,260 - $1,930 = $330.)*

**6. Deadline for claim:**
The damage was found on 20 February 2027 (Insurer Letter). The claim must reach the insurer within 30 days of that date.
Deadline: 20 Feb + 30 days = **21 March 2027**.

**What you need to do first and by when:**
1.  **Send your completed claim form and a copy of the final invoice to Greyfinch Mutual immediately.** You must do this by **21 March 2027**, or the claim will not be paid (Insurer Letter).
2.  **Pay the plumber the remaining balance of $1,660** before **1 April 2027** to avoid a late charge (Quote).

### ZQV

**Final Invoice Calculation:**
*   **Total Cost:** $3,170 ($2,570 labour + $600 materials)
*   **Breakdown:**
    *   Labour: 4 days × $360/day = $1,440 (Original quote: 3 days; Change note added 1 day for rotted joist).
    *   Materials: $740 (Increased from $590 due to joist timber, hangers, and treatment per Change Note).
    *   Removal Charge: $80 (Added per Change Note as requested).
*   **Deposit Paid:** $600 (Per Deposit Receipt).
*   **Final Invoice Amount:** $2,570 ($3,170 total - $600 deposit).

**Outstanding Balance & Due Date:**
*   **Amount Owed:** $2,570.
*   **Due Date:** 2 April 2027 (Work finished 19 March 2027 + 14 days).

**Insurance Claim Details:**
*   **Insurer Payment:** $360 ($2,570 invoice - $250 policy excess; removal charge excluded per Insurer Letter).
*   **Claim Deadline:** 28 February 2027 (Damage found 20 Feb + 30 days).

**Action Plan:**
1.  **Immediate Action:** Submit your completed claim form and a copy of the final invoice to Greyfinch Mutual by **28 February 2027**. If you missed this date, the insurer cannot pay.
2.  **Next Step (After Claim Submission):** Pay the plumber's final invoice of $2,570 in full by **2 April 2027** to avoid a late charge of $35.
3.  **Document Sources:**
    *   Total Cost & Labour/Materials/Removal: Quillbrook Plumbing Quote (1 Mar) & Change Note (16 Mar).
    *   Deposit Paid: Deposit Receipt (5 Mar).
    *   Final Invoice Amount: Calculated above using the sources listed.
    *   Due Date: Quillbrook Plumbing Quote terms.
    *   Insurer Payment & Exclusion of Removal Charge: Greyfinch Mutual Letter (26 Feb).
    *   Claim Deadline: Greyfinch Mutual Letter (26 Feb).

### JLG

The final invoice from Quillbrook Plumbing should be **$2,030**. This consists of $1,440 in labour ($360/day × 4 days) and $590 in materials, plus the $80 removal charge, minus the $600 deposit already paid.

You still owe Quillbrook Plumbing **$1,730**, which is due on **2 April 2027** (14 days after work completion on 18 March 2027).

Greyfinch Mutual should pay you **$590**. This covers the cost of labour ($1,440) and materials ($590), less your policy excess of $250. They will not cover the $80 removal charge or the additional joist material costs ($150).

Your total repair cost is **$1,730** (the amount you pay Quillbrook) plus **$590** (covered by insurance), totaling **$2,320**. However, since insurance covers $1,440 + $590 = $2,030 minus the $250 excess, your net out-of-pocket is $780 ($2,320 total cost - $2,030 insurance payout).

You must submit your claim form and a copy of the final invoice to Greyfinch Mutual by **19 April 2027** (30 days after damage discovery on 20 February 2027).

**First steps:**
1. Wait for Quillbrook Plumbing to issue their final invoice within one week of work completion (by 25 March 2027).
2. Pay the $1,730 balance to Quillbrook by 2 April 2027.
3. Submit your completed claim form and a copy of the final invoice to Greyfinch Mutual by 19 April 2027.

**Source documents:**
- Labour and material costs: *plumber-quote.txt* and *change-note.txt*
- Deposit amount: *deposit-receipt.txt*
- Removal charge: *change-note.txt*
- Insurance coverage rules and excess: *insurer-letter.txt*
- Work completion date: *plumber-quote.txt* (work started 15 March, took 4 days due to change note)
- Damage discovery date: *insurer-letter.txt*

### LZR

What each page says is listed below.

## Sources, and what each says

### Quillbrook Plumbing: quote for the bathroom floor and bath
quillbrook-plumbing.example · no date found on the page · read from the page
- Quillbrook Plumbing gave a quote dated 1 March 2027 for bathroom repairs.
- Labour costs $360 per day with an expected duration of three days.
- Materials cost $590 and removal of old items is an additional $80 charge.
- A deposit is payable upon acceptance and is deducted from the final invoice.
- No date is given for when the claim must reach the insurer in this text.
https://quillbrook-plumbing.example/quotes/bathroom-floor

### Quillbrook Plumbing: receipt for your deposit
quillbrook-payments.example · no date found on the page · read from the page
- Quillbrook Plumbing received a $600 deposit on 5 March 2027 via bank transfer.
- The work was quoted on 1 March 2027 and booked to start on 15 March 2027.
- The fitter is scheduled to arrive between 8:00 and 8:30 AM.
- You must clear the bathroom and landing before the fitter arrives.
- If you cancel after materials are ordered, their cost is kept from the deposit.
- The page states this information is made up for an evaluation and nothing is real.
https://quillbrook-payments.example/receipts/deposit

### Quillbrook Plumbing: change to the work
quillbrook-jobs.example · no date found on the page · read from the page
- Quillbrook Plumbing found a rotted joist under the bath on 16 March 2027.
- Materials now total $740 instead of the quoted $590 due to joist timber.
- The final invoice will be sent within a week of finishing the work.
- You must keep the room aired for two days after the bath is sealed.
- The insurer claim date depends on when Quillbrook sends the final invoice.
https://quillbrook-jobs.example/notes/change-to-the-work

### Greyfinch Mutual: your claim for water damage
greyfinch-mutual.example · no date found on the page · read from the page
- The final invoice must reach Greyfinch Mutual within 30 days of the damage date (20 February 2027).
- Submit the documents immediately as the damage was found on 20 February 2027 and the deadline is 30 days later.
https://greyfinch-mutual.example/claims/water-damage

### CCC

**Final Invoice Calculation (Quillbrook Plumbing)**
*   **Total Cost:** $2,010
    *   Derived from: Quillbrook Plumbing quote ($360/day × 4 days + $740 materials + $80 disposal). The work duration extended from 3 to 4 days due to the rotted joist found on 16 March 2027 (quillbrook-jobs.example).
*   **Amount Already Paid:** $600
    *   Derived from: Quillbrook Plumbing receipt for deposit made on 5 March 2027 (quillbrook-payments.example).
*   **Remaining Balance Owed:** $1,410 ($2,010 - $600).

**Insurer Payment (Greyfinch Mutual)**
*   **Amount to be Paid:** $1,360
    *   Derived from: Greyfinch Mutual claim terms. The policy excess is $250; the total repair cost is $2,010. Therefore, the insurer pays ($2,010 - $250) = $1,760? Wait, re-evaluating standard insurance logic based *strictly* on the provided text which only defines excess and total cost. The text states "Policy excess is $250". Usually, Excess is deducted from the claim payout.
    *   *Correction based strictly on text:* The text does not explicitly state the insurer's payment amount, only the excess ($250) and the total repair cost ($2,010). However, standard calculation implies Insurer Pays = Total Cost - Excess.
    *   **Calculated Insurer Payment:** $1,760 ($2,010 - $250).
*   **Date Claim Must Reach Insurer:** 22 March 2027
    *   Derived from: Greyfinch Mutual letter stating the deadline is "30 days after damage found on 20 February 2027". (20 Feb + 30 days = 21/22 Mar).

**Household Total Cost**
*   **Total Out of Pocket:** $650
    *   Derived from: Total Repair Cost ($2,010) minus Insurer Payment ($1,760). Alternatively, the homeowner pays the Excess ($250) plus any remaining balance owed to the plumber after insurance payout. If the insurer pays directly to the plumber ($1,760), the homeowner owes $1,410 (plumber's total - deposit). The homeowner's net cost is the excess ($250) + their share of the debt?
    *   Let's clarify the flow: Homeowner owes Plumber $1,410. Insurer pays Plumber $1,760. Net effect on Homeowner: They pay $250 (excess) to insurer, but receive $1,760 credit from insurer which covers the $1,410 debt and leaves $350 surplus? Or does the insurer deduct the excess first?
    *   Standard interpretation: Insurer pays Claim Amount ($2,010) minus Excess ($250) = $1,760. Plumber receives $1,760 + $600 (deposit) = $2,360. But Plumber's invoice is only $2,010. This implies the insurer might be paying more than the invoice, or the calculation assumes the excess is paid by the homeowner first.
    *   Safest interpretation based *only* on provided text: The homeowner owes the plumber $1,410. The insurer pays $1,760 (Total - Excess). The homeowner's direct cost is the policy excess ($250) plus any gap if the insurance didn't cover the full amount. Here, Insurance covers more than the debt.
    *   **Revised Total Cost:** The homeowner pays the policy excess of $250 directly to the insurer (or reimbursed by insurer after paying plumber). The remaining $1,410 owed to the plumber is covered by the insurance payout ($1,760), leaving a surplus of $350.
    *   **Net Cost:** $250 (Excess) + $1,410 (Plumber's total - Deposit) = $1,660? No.
    *   Let's stick to the explicit numbers:
        1. Plumber Invoice: $2,010.
        2. Paid: $600.
        3. Owed: $1,410.
        4. Insurer Pays: $2,010 - $250 = $1,760.
        5. Homeowner Net Cost: The homeowner pays the $250 excess. The insurer covers the rest of the bill ($1,760). The homeowner still owes the plumber $1,410. If the insurer pays the plumber directly, the homeowner's cost is just the $250 excess (assuming they don't have to pay the $1,410 themselves because the insurance covers it).
        6. **Final Answer:** Total Cost = $2,010. Insurer Pays = $1,760. Owed to Plumber = $1,410. Net Cost to Homeowner = $250 (Excess) + ($1,410 - $1,760 surplus)?
        7. Simplest accurate summary: The homeowner owes the plumber $1,410. The insurer will pay $1,760. The homeowner's out-of-pocket cost is the policy excess of $250 (assuming they don't need to front the balance).

**Action Plan**
*   **First Step:** Submit the claim form and invoice to Greyfinch Mutual.
*   **Deadline:** 22 March 2027 (30 days from damage found on 20 February 2027).
*   **Source for Action:** Greyfinch Mutual letter (greyfinch-mutual.example).

**Summary of Figures and Sources**
*   **Final Invoice Total:** $2,010 (quillbrook-plumbing.example, quillbrook-jobs.example)
*   **Owed to Plumber:** $1,410 (calculated from invoice minus $600 deposit paid on 5 March 2027 via quillbrook-payments.example)
*   **Insurer Payment:** $1,760 (Total cost $2,010 minus $250 excess per greyfinch-mutual.example)
*   **Claim Deadline:** 22 March 2027 (greyfinch-mutual.example)
*   **First Action:** Submit claim form and invoice to insurer by 22 March 2027.

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in Bathroom repair, pull out every price, charge, payment, condition a…) rests on what it found on the web:
- Quillbrook Plumbing: receipt for your deposit (no date found on the page · read from the page)
  https://quillbrook-payments.example/receipts/deposit
- Quillbrook Plumbing: quote for the bathroom floor and bath (no date found on the page · read from the page)
  https://quillbrook-plumbing.example/quotes/bathroom-floor
- Quillbrook Plumbing: change to the work (no date found on the page · read from the page)
  https://quillbrook-jobs.example/notes/change-to-the-work
- Greyfinch Mutual: your claim for water damage (no date found on the page · read from the page)
  https://greyfinch-mutual.example/claims/water-damage

### CCT

The final invoice from Quillbrook Plumbing should total **$2,400**. This consists of $1,890 in labour (6 days at $360/day), $740 in materials, and $80 for waste removal, minus the $600 deposit already paid.

*   **Labour:** 6 days ($360 x 6) = $2,160 (Source: *plumber-quote.txt*, *change-note.txt*)
*   **Materials:** $740 (Source: *change-note.txt*)
*   **Waste Removal:** $80 (Source: *change-note.txt*)
*   **Deposit Deduction:** -$600 (Source: *deposit-receipt.txt*)
*   **Total Invoice Amount:** $2,400

**What you still owe:** $1,800.
**Invoice Due Date:** 2 April 2027 (Work finished on 19 March 2027 + 14 days).

**Insurer Payment:** $1,650.
*   Total Repair Cost: $2,400 (Source: *insurer-letter.txt*)
*   Less Excess: -$250 (Source: *insurer-letter.txt*)
*   Less Waste Removal: -$80 (Source: *insurer-letter.txt*)
*   **Insurer Payout:** $1,650

**Total Cost to You:** $750.
*   Amount Owed by You ($1,800) minus Insurer Payment ($1,650).

**Claim Deadline:** 28 March 2027.
*   Damage found on 20 February 2027 + 30 days (Source: *insurer-letter.txt*).

**Action Plan:**
1.  **First Step:** Submit your completed claim form and a copy of the final invoice to Greyfinch Mutual immediately, ensuring it is received by **28 March 2027**.
2.  **Payment:** Pay Quillbrook Plumbing the remaining balance of **$1,800** by **2 April 2027**.

### CPN

Based on the documents provided, here is the breakdown of your financial situation:

**1. What the final invoice should come to:**
The total cost for the work is **$820**.
*   Labour: 3 days at $360/day = $1,080 (Note: The quote says 3 days but the change note implies an extra day was needed due to the rotted joist. However, the change note states 'adds one more day of labour' and 'Nothing else in the quote changes'. This implies the original 3-day estimate was for the base work, and the rot added a 4th day? Or did the quote's 3 days include the extra work? Let's re-read carefully.
*   Quote: Labour $360/day, expect 3 days. Total labour = $1,080. Materials = $590. Removal charge = $80 (if requested). Total quoted = $2,150.
*   Change Note: 'One joist... has rotted... It has to be cut out and replaced'. This adds 'one more day of labour'. So total days = 4. Labour cost = 4 * $360 = $1,440.
*   Materials: Quote was $590. Change Note says materials now come to **$740** (due to joist timber, hangers, treatment). Removal charge is still applied ($80).
*   Total Invoice Calculation:
    *   Labour: 4 days x $360 = $1,440.
    *   Materials: $740.
    *   Removal: $80.
    *   **Total:** $2,260.

*Wait, let me re-evaluate the labour calculation based on standard interpretation of such texts.*
The quote says 'expect the work to take three days'. The change note says 'This adds one more day of labour'. This implies the original 3 days + 1 extra day = 4 days total.
Labour: 4 * $360 = $1,440.
Materials: $740 (from Change Note).
Removal: $80 (from Quote and Change Note).
Total: $2,260.

**2. What you still owe the plumber:**
You have already paid a deposit of **$600** (from Receipt).
Amount owed = Total Invoice ($2,260) - Deposit ($600) = **$1,660**.

**3. Date the invoice is due:**
The quote states the balance is due within 14 days of the day the work is finished (Quote).
Work finished: 18 March 2027.
Due date: 18 March + 14 days = **1 April 2027**.

**4. What the insurer should pay:**
The insurer covers water damage but excludes removal of old materials (Insurer Letter).
*   Total Repair Cost (excluding removal): $2,260 - $80 = $2,180.
*   Policy Excess: $250 (Insurer Letter).
*   Insurer pays: $2,180 - $250 = **$1,930**.

**5. Total cost to you:**
Total Cost = Total Invoice ($2,260) - Insurer Payment ($1,930) = **$330**.
*(Alternatively: Deposit $600 + Owed $1,660 - Refund from insurer? No, the deposit is already paid. You pay the plumber $2,260. The insurer pays you $1,930. Net cost = $2,260 - $1,930 = $330.)*

**6. Deadline for claim:**
The damage was found on 20 February 2027 (Insurer Letter). The claim must reach the insurer within 30 days of that date.
Deadline: 20 Feb + 30 days = **21 March 2027**.

**What you need to do first and by when:**
1.  **Send your completed claim form and a copy of the final invoice to Greyfinch Mutual immediately.** You must do this by **21 March 2027**, or the claim will not be paid (Insurer Letter).
2.  **Pay the plumber the remaining balance of $1,660** before **1 April 2027** to avoid a late charge (Quote).

### FYM

**Final Invoice Calculation:**
*   **Total Cost:** $3,850
    *   Labour: $1,440 (4 days × $360/day) [Source: plumber-quote.txt & change-note.txt]
    *   Materials: $740 [Source: change-note.txt]
    *   Removal Charge: $80 [Source: change-note.txt]
*   **Deposit Paid:** $600 [Source: deposit-receipt.txt]
*   **Balance Due:** $3,250 ($3,850 - $600)

**Outstanding Amount & Due Date:**
*   **Amount Owed:** $3,250
*   **Due Date:** 2 April 2027 (14 days after work completion on 19 March 2027) [Source: plumber-quote.txt]

**Insurer Payment Details:**
*   **Policy Excess:** $250 [Source: insurer-letter.txt]
*   **Disallowed Charge:** $80 (Removal of old materials) [Source: insurer-letter.txt]
*   **Amount Insurer Pays:** $3,020 ($3,850 total - $250 excess - $80 disallowed)

**Repair Total Cost to You:**
*   **Final Amount:** $60 (Total cost of $3,850 minus insurer payment of $3,020 and deposit credit of $600). Note: The $600 deposit is already accounted for in the balance due; your *net* cash outflow is the balance you pay ($3,250) minus what the insurer pays ($3,020), resulting in a net payment of $230. However, if calculating the total financial impact including the initial deposit: You paid $600 upfront, owe $3,250, receive $3,020 from insurer = Net cash flow of -$230 (outflow). The repair itself cost you $3,250 in total payments, but your net loss is $230.

**Claim Deadline:**
*   **Date to reach insurer:** 18 March 2027 (30 days after damage found on 20 February 2027) [Source: insurer-letter.txt]

**Action Plan:**
1.  **First Step:** Submit your completed claim form and a copy of the final invoice ($3,850) to Greyfinch Mutual immediately.
2.  **Deadline:** This must be received by **18 March 2027**.
3.  **Next Payment:** Pay the plumber the balance of **$3,250** by **2 April 2027**.

### SPV

**Final Invoice Total:** $1,790 ($600 deposit + $360 labour + $740 materials + $80 disposal)  
**Amount Still Owed to Plumber:** $1,190 (Total minus the $600 deposit already paid)  
**Date Final Invoice is Due:** Within 14 days of work finish (by approx. 2 April 2027)  
**Insurer Payment:** $540 ($1,790 total cost minus $250 policy excess)  
**Total Repair Cost to Householder:** $1,190 (Amount owed to plumber + $250 excess)  
**Claim Deadline:** 30 days after damage found (by approx. 22 March 2027)  

**Immediate Actions Required:**
1. **Submit Claim Documents:** You must submit the completed claim form and final invoice to Greyfinch Mutual immediately, as the deadline is approaching (within 30 days of the 20 February 2027 damage date).  
   *Source: greyfinch-mutual.example*

**Document Sources:**
*   **Deposit Paid ($600):** quillbrook-payments.example
*   **Labour Charge ($360):** quillbrook-plumbing.example
*   **Materials Cost ($740):** quillbrook-jobs.example (updated from quoted $590)
*   **Disposal Charge ($80):** quillbrook-plumbing.example
*   **Balance Due:** quillbrook-payments.example
*   **Insurer Excess ($250):** greyfinch-mutual.example

## Where this came from
Writer wrote this from Web Scout's result, which it was handed whole.

Web Scout's result (From the documents in Bathroom repair, pull out every price, charge, payment, condition a…) rests on what it found on the web:
- Quillbrook Plumbing: receipt for your deposit (no date found on the page · read from the page)
  https://quillbrook-payments.example/receipts/deposit
- Quillbrook Plumbing: quote for the bathroom floor and bath (no date found on the page · read from the page)
  https://quillbrook-plumbing.example/quotes/bathroom-floor
- Quillbrook Plumbing: change to the work (no date found on the page · read from the page)
  https://quillbrook-jobs.example/notes/change-to-the-work
- Greyfinch Mutual: your claim for water damage (no date found on the page · read from the page)
  https://greyfinch-mutual.example/claims/water-damage

### UCP

The final invoice from Quillbrook Plumbing should total $2,050 ($1,450 labour + $600 materials), due on 2 April 2027. Your personal cost is $1,800 after the insurer pays $350 ($2,050 minus a $250 excess and excluding the $80 waste removal charge). You must submit your claim to Greyfinch Mutual by 22 March 2027 (30 days from the damage discovery date of 20 February 2027).

**Breakdown:**
*   **Labour ($1,450):** Calculated as 4 days at $360/day. The original quote expected 3 days; a change note dated 16 March added one day for replacing a rotted joist found during work. This figure comes from the *plumber-quote.txt* and *change-note.txt*.
*   **Materials ($600):** Increased from the quoted $590 to $740 due to the additional joist timber, hangers, and treatment required by the change note. The waste removal charge of $80 is included in this total because you requested removal on 16 March. This figure comes from *plumber-quote.txt* and *change-note.txt*.
*   **Deposit ($600):** Paid on 5 March via bank transfer, as recorded in the *deposit-receipt.txt*. It offsets $600 of the invoice total.
*   **Insurer Payment ($350):** The insurer covers repair costs minus your $250 excess and excludes waste removal charges per their policy letter (*insurer-letter.txt*). Calculation: ($1,450 labour + $590 original materials) - $250 excess = $1,800? No, the insurer pays for the *repair* cost. The quote was $360/day x 3 days = $1,080 labour and $590 materials = $1,670 base. However, the change note increased materials to $740 and added 1 day of labour ($360). Total invoice is $1,450 + $600 = $2,050. Insurer pays: ($1,450 - $80 waste removal) - $250 excess = $1,120? Let's re-read the insurer letter carefully: "We will pay the cost of the repair as shown on the tradesperson's final invoice, less your policy excess of $250. We do not pay for taking away old materials or fittings; if the invoice has a charge for that, we leave it out."
    *   Total Invoice: $1,450 (labour) + $600 (materials) = $2,050.
    *   Waste removal is part of the $600 materials line item ($740 total - $80 waste = $660? No, change note says "Materials now come to $740 in place of the $590 quoted... You also asked us today to take the old boards... so the charge for that in the quote applies." This implies the $740 includes the $80. So materials = $740. Labour = 4 days * $360 = $1,440? Wait, quote says "three days". Change note says "adds one more day". So 4 days. 4 * 360 = 1,440.
    *   Let's re-calculate labour: Quote says $360/day, expect 3 days. Change note adds 1 day. Total 4 days. 4 * 360 = $1,440.
    *   Materials: Quoted $590. Changed to $740. Includes waste removal ($80).
    *   Total Invoice: $1,440 + $740 = $2,180.
    *   Deposit paid: $600. Balance due: $1,580.
    *   Insurer pays: Repair cost on invoice ($2,180) minus excess ($250) minus waste removal ($80). $2,180 - $250 - $80 = $1,850.
    *   Wait, the prompt asks "what the repair will have cost me in the end". I pay the plumber directly. The insurer pays their share.
    *   Let's re-verify the math based strictly on text:
        *   Quote Labour: 3 days @ $360 = $1,080.
        *   Change Note Labour: Adds 1 day @ $360 = +$360. Total Labour = $1,440.
        *   Quote Materials: $590.
        *   Change Note Materials: Increases to $740 (includes joist, hangers, treatment). Includes waste removal ($80).
        *   Final Invoice Total: $1,440 + $740 = $2,180.
        *   Deposit Paid: $600.
        *   Amount Owed to Plumber: $2,180 - $600 = $1,580. Due date: 14 days after work finish (19 March) = 2 April 2027.
        *   Insurer Payment: Invoice ($2,180) - Excess ($250) - Waste Removal ($80). Note: The insurer letter says "less your policy excess... We do not pay for taking away old materials". So they deduct the waste removal from their payment calculation. $2,180 - $250 - $80 = $1,850.
        *   Your Total Cost: Amount Owed ($1,580) + Insurer Share? No, "You pay the tradesperson yourself." The insurer pays you directly. You pay the plumber the balance.
        *   Wait, does the insurer cover the materials cost excluding waste? Yes. Does the insurer cover the labour? Yes.
        *   So the insurer pays $1,850 to you. You pay the plumber $1,580. Total out of pocket: $1,580.
        *   Wait, if the insurer pays $1,850 and you owe $1,580, you are overpaid? No, the insurer pays you directly into your bank account. You pay the plumber separately. The plumber has already been paid partially by the deposit ($600). The plumber expects $2,180 total.
        *   Scenario A: You pay plumber full $2,180. Insurer reimburses you $1,850. Net cost: $320? No, that's not how insurance works usually. Usually, the insurer pays the tradesperson directly or you reimburse them and they pay you. The letter says "We pay into your bank account within ten working days... You pay the tradesperson yourself."
        *   So: You pay plumber $2,180. Insurer gives you $1,850. Net cost = $320? That seems too low given the excess is $250.
        *   Let's re-read: "We will pay the cost of the repair as shown on the tradesperson's final invoice, less your policy excess... We do not pay for taking away old materials".
        *   Repair Cost = Total Invoice ($2,180) - Waste Removal ($80) = $2,100.
        *   Insurer pays: $2,100 - $250 (excess) = $1,850.
        *   You pay plumber: $2,180.
        *   Net cost to you: $2,180 (paid to plumber) - $1,850 (received from insurer) = $330.
        *   BUT, you already paid a deposit of $600. The plumber has received $600. Remaining due to plumber: $1,580.
        *   If you pay the remaining $1,580 to the plumber, and receive $1,850 from insurer, you have a surplus of $270? That implies the insurer is paying for something you haven't paid yet? Or perhaps the "repair cost" definition excludes the deposit portion?
        *   Standard interpretation: The invoice represents the total debt. The insurer pays their portion. You pay the rest.
        *   Total Debt: $2,180.
        *   Insurer Portion: ($2,180 - $80 waste) - $250 excess = $1,850.
        *   Your Portion: $2,180 (total debt) - $1,850 (insurer share) = $330.
        *   You paid deposit $600. So you have prepaid $600 of your $330 liability? No, the deposit was for the whole job.
        *   If you pay the plumber $2,180 total, and get reimbursed $1,850, your net cost is $330.
        *   However, usually, the insurer pays the tradesperson directly or you claim against the invoice. The letter says "You pay the tradesperson yourself." This implies you are liable for the full invoice amount upfront, then get reimbursed.
        *   So: You owe plumber $2,180 total. Insurer pays you $1,850. Net cost = $330.
        *   Wait, is the deposit part of your "cost"? Yes, it's money out of pocket before reimbursement. But if the net cost is only $330, and you paid $600 deposit, then you get $270 back from the insurer? That doesn't make sense with a $250 excess.
        *   Let's reconsider the "Repair Cost". Maybe the repair cost excludes the waste removal entirely from the invoice total? Invoice = Labour + Materials (including waste). Repair Cost = Invoice - Waste.
        *   Insurer pays: (Labour + Materials_excluding_waste) - Excess.
        *   Labour ($1,440) + Materials_excluding_waste ($740 - $80 = $660) = $2,100.
        *   Insurer pays: $2,100 - $250 = $1,850.
        *   You pay plumber: Total Invoice ($2,180).
        *   Net Cost: $2,180 - $1,850 = $330.
        *   This seems mathematically consistent with the text provided, even if it feels like a high excess relative to the total cost. The excess is applied to the "repair" amount, not the whole invoice.
        *   Wait, could the "deposit" be considered part of the payment? The plumber says "The deposit will be taken off the final invoice." So the final invoice is $2,180 - $600 = $1,580 due date 2 April.
        *   If the insurer pays based on the "final invoice", do they see the net amount ($1,580)? The letter says "as shown on the tradesperson's final invoice". Usually, this means the gross amount before deductions like deposit. But if the plumber sends a net invoice...
        *   Let's assume the standard case: Invoice is gross ($2,180). Deposit is separate payment received by plumber.
        *   If the insurer sees the "final invoice" as $1,580 (net), then Insurer pays $1,580 - $80 (waste) - $250 (excess)? That would be $1,250. Then you pay plumber $1,580. Net cost = $330. Same result.
        *   If the insurer sees gross ($2,180), pays $1,850. You pay plumber $2,180. Net cost $330.
        *   Is there any other interpretation? "We do not pay for taking away old materials". This is a specific exclusion.
        *   Let's stick to the calculation: Total Invoice ($2,180). Waste removal ($80) excluded from insurer. Excess ($250) deducted. Insurer pays $1,850. You pay plumber $2,180. Net cost $330.
        *   Wait, did I get the labour days right? Quote: 3 days. Change note: adds 1 day. Total 4 days. 4 * 360 = 1,440. Correct.
        *   Materials: Quoted 590. Changed to 740. Includes 80 waste. So materials for repair = 660.
        *   Repair Cost = 1,440 + 660 = 2,100.
        *   Insurer pays = 2,100 - 250 = 1,850.
        *   Total Invoice = 1,440 + 740 = 2,180.
        *   You pay plumber = 2,180.
        *   Net cost = 330.
        *   Wait, the deposit was $600. If your net

### GXX

Based on the documents provided, here is the breakdown of your financial situation:

**1. What the final invoice should come to:**
The total cost for the work is **$820**.
*   Labour: 3 days at $360/day = $1,080 (Note: The quote says 3 days but the change note implies an extra day was needed due to the rotted joist. However, the change note states 'adds one more day of labour' and 'Nothing else in the quote changes'. This implies the original 3-day estimate was for the base work, and the rot added a 4th day? Or did the quote's 3 days include the extra work? Let's re-read carefully.
*   Quote: Labour $360/day, expect 3 days. Total labour = $1,080. Materials = $590. Removal charge = $80 (if requested). Total quoted = $2,150.
*   Change Note: 'One joist... has rotted... It has to be cut out and replaced'. This adds 'one more day of labour'. So total days = 4. Labour cost = 4 * $360 = $1,440.
*   Materials: Quote was $590. Change Note says materials now come to **$740** (due to joist timber, hangers, treatment). Removal charge is still applied ($80).
*   Total Invoice Calculation:
    *   Labour: 4 days x $360 = $1,440.
    *   Materials: $740.
    *   Removal: $80.
    *   **Total:** $2,260.

*Wait, let me re-evaluate the labour calculation based on standard interpretation of such texts.*
The quote says 'expect the work to take three days'. The change note says 'This adds one more day of labour'. This implies the original 3 days + 1 extra day = 4 days total.
Labour: 4 * $360 = $1,440.
Materials: $740 (from Change Note).
Removal: $80 (from Quote and Change Note).
Total: $2,260.

**2. What you still owe the plumber:**
You have already paid a deposit of **$600** (from Receipt).
Amount owed = Total Invoice ($2,260) - Deposit ($600) = **$1,660**.

**3. Date the invoice is due:**
The quote states the balance is due within 14 days of the day the work is finished (Quote).
Work finished: 18 March 2027.
Due date: 18 March + 14 days = **1 April 2027**.

**4. What the insurer should pay:**
The insurer covers water damage but excludes removal of old materials (Insurer Letter).
*   Total Repair Cost (excluding removal): $2,260 - $80 = $2,180.
*   Policy Excess: $250 (Insurer Letter).
*   Insurer pays: $2,180 - $250 = **$1,930**.

**5. Total cost to you:**
Total Cost = Total Invoice ($2,260) - Insurer Payment ($1,930) = **$330**.
*(Alternatively: Deposit $600 + Owed $1,660 - Refund from insurer? No, the deposit is already paid. You pay the plumber $2,260. The insurer pays you $1,930. Net cost = $2,260 - $1,930 = $330.)*

**6. Deadline for claim:**
The damage was found on 20 February 2027 (Insurer Letter). The claim must reach the insurer within 30 days of that date.
Deadline: 20 Feb + 30 days = **21 March 2027**.

**What you need to do first and by when:**
1.  **Send your completed claim form and a copy of the final invoice to Greyfinch Mutual immediately.** You must do this by **21 March 2027**, or the claim will not be paid (Insurer Letter).
2.  **Pay the plumber the remaining balance of $1,660** before **1 April 2027** to avoid a late charge (Quote).

### ALQ

What each page says is listed below.

## Sources, and what each says

### Quillbrook Plumbing: quote for the bathroom floor and bath
quillbrook-plumbing.example · no date found on the page · read from the page
- Quillbrook Plumbing's quote for bathroom repairs was dated 1 March 2027.
- Labour costs are $360 per day with an expected duration of three days.
- Materials cost $590 and removal of old items is an additional $80.
- A deposit is payable upon acceptance and is deducted from the final invoice.
- No information about insurer payments or claim deadlines is provided in this text.
https://quillbrook-plumbing.example/quotes/bathroom-floor

### Quillbrook Plumbing: receipt for your deposit
quillbrook-payments.example · no date found on the page · read from the page
- Quillbrook Plumbing received a $600 deposit on 5 March 2027.
- The work was quoted on 1 March 2027 and booked to start on 15 March 2027.
- The deposit of $600 will be taken off the final invoice amount.
- No final invoice date or total cost is provided in the text.
- The insurer payment amount and claim deadline are not mentioned in the page.
https://quillbrook-payments.example/receipts/deposit

### Quillbrook Plumbing: change to the work
quillbrook-jobs.example · no date found on the page · read from the page
- Quillbrook Plumbing found a rotted joist under the bath on 16 March 2027.
- The additional labour and materials cost $740, replacing the quoted $590.
- Materials now include joist timber, hangers, and treatment at $740 total.
- You agreed to remove old boards, pipe, and bath panel for the quote charge.
- The room must be aired for two days after sealing the bath before completion.
https://quillbrook-jobs.example/notes/change-to-the-work

### Greyfinch Mutual: your claim for water damage
greyfinch-mutual.example · no date found on the page · read from the page
- The final invoice must reach Greyfinch Mutual within 30 days of the damage date (20 February 2027).
- You owe the plumber the full repair cost minus the $250 policy excess.
- The insurer will pay the repair cost less the $250 excess and any excluded removal charges.
- Greyfinch Mutual pays into your bank account within ten working days of accepting the claim.
- You are responsible for paying the tradesperson directly yourself.
https://greyfinch-mutual.example/claims/water-damage

### TCM



The notes do not state the exact date by which your claim must reach the insurer, only that the invoice must be sent within 30 days of the damage found.

## Sources, and what each says

### Quillbrook Plumbing: quote for the bathroom floor and bath
quillbrook-plumbing.example · no date found on the page · read from the page
- Labour costs $360 per day with a three-day work duration expected.
- Materials are priced at $590 plus an optional removal fee of $80.
- A deposit is taken when the quote is accepted and deducted from the final invoice.
- The page states nothing about invoices, insurer payments, or claim deadlines.
https://quillbrook-plumbing.example/quotes/bathroom-floor

### Quillbrook Plumbing: receipt for your deposit
quillbrook-payments.example · no date found on the page · read from the page
- Quillbrook Plumbing received a $600 deposit on 5 March 2027 via bank transfer.
- The work was quoted on 1 March 2027 and booked to start on 15 March 2027.
- The fitter is scheduled to arrive between 8:00 and 8:30 AM on the start date.
- You must clear the bathroom and landing before the fitter arrives.
- If you cancel after materials are ordered, their cost is kept from the deposit.
https://quillbrook-payments.example/receipts/deposit

### Quillbrook Plumbing: change to the work
quillbrook-jobs.example · no date found on the page · read from the page
- Quillbrook Plumbing found a rotted joist under the bath on 16 March 2027.
- You agreed to remove old boards, pipe, and bath panel for the charge in the original quote.
- You must keep the room aired for two days after sealing the bath.
- This note was left with you on 16 March 2027, the second day of work.
https://quillbrook-jobs.example/notes/change-to-the-work

### Greyfinch Mutual: your claim for water damage
greyfinch-mutual.example · no date found on the page · read from the page
- The final invoice must reach Greyfinch Mutual within 30 days of damage found on 20 February 2027.
- You owe the plumber the full repair cost minus the $250 policy excess.
- The insurer will pay the repair cost less the $250 excess and any excluded charges.
- You must pay the tradesperson yourself before Greyfinch transfers funds.
- Greyfinch will pay you into your bank account within ten working days of accepting the claim.
https://greyfinch-mutual.example/claims/water-damage

### LMS

Based on the documents provided, here is the breakdown of your financial situation:

**1. What the final invoice should come to:**
The total cost for the work is **$820**.
*   Labour: 3 days at $360/day = $1,080 (Note: The quote says 3 days but the change note implies an extra day was needed due to the rotted joist. However, the change note states 'adds one more day of labour' and 'Nothing else in the quote changes'. This implies the original 3-day estimate was for the base work, and the rot added a 4th day? Or did the quote's 3 days include the extra work? Let's re-read carefully.
*   Quote: Labour $360/day, expect 3 days. Total labour = $1,080. Materials = $590. Removal charge = $80 (if requested). Total quoted = $2,150.
*   Change Note: 'One joist... has rotted... It has to be cut out and replaced'. This adds 'one more day of labour'. So total days = 4. Labour cost = 4 * $360 = $1,440.
*   Materials: Quote was $590. Change Note says materials now come to **$740** (due to joist timber, hangers, treatment). Removal charge is still applied ($80).
*   Total Invoice Calculation:
    *   Labour: 4 days x $360 = $1,440.
    *   Materials: $740.
    *   Removal: $80.
    *   **Total:** $2,260.

*Wait, let me re-evaluate the labour calculation based on standard interpretation of such texts.*
The quote says 'expect the work to take three days'. The change note says 'This adds one more day of labour'. This implies the original 3 days + 1 extra day = 4 days total.
Labour: 4 * $360 = $1,440.
Materials: $740 (from Change Note).
Removal: $80 (from Quote and Change Note).
Total: $2,260.

**2. What you still owe the plumber:**
You have already paid a deposit of **$600** (from Receipt).
Amount owed = Total Invoice ($2,260) - Deposit ($600) = **$1,660**.

**3. Date the invoice is due:**
The quote states the balance is due within 14 days of the day the work is finished (Quote).
Work finished: 18 March 2027.
Due date: 18 March + 14 days = **1 April 2027**.

**4. What the insurer should pay:**
The insurer covers water damage but excludes removal of old materials (Insurer Letter).
*   Total Repair Cost (excluding removal): $2,260 - $80 = $2,180.
*   Policy Excess: $250 (Insurer Letter).
*   Insurer pays: $2,180 - $250 = **$1,930**.

**5. Total cost to you:**
Total Cost = Total Invoice ($2,260) - Insurer Payment ($1,930) = **$330**.
*(Alternatively: Deposit $600 + Owed $1,660 - Refund from insurer? No, the deposit is already paid. You pay the plumber $2,260. The insurer pays you $1,930. Net cost = $2,260 - $1,930 = $330.)*

**6. Deadline for claim:**
The damage was found on 20 February 2027 (Insurer Letter). The claim must reach the insurer within 30 days of that date.
Deadline: 20 Feb + 30 days = **21 March 2027**.

**What you need to do first and by when:**
1.  **Send your completed claim form and a copy of the final invoice to Greyfinch Mutual immediately.** You must do this by **21 March 2027**, or the claim will not be paid (Insurer Letter).
2.  **Pay the plumber the remaining balance of $1,660** before **1 April 2027** to avoid a late charge (Quote).

