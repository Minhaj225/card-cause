# CardCause root-cause taxonomy

**Status: APPROVED (v1.2) by Minhaj, 2026-12-15 (delegated: recommended options). v1.0 was the draft accepted by delegation; v1.1 applies D-25 (two categories merged); v1.2 applies the dev error analysis of prompt v1 (D-27).**

**How it was made:** drafted from the 100 reading-pack notes in `docs/reading_pack.md`. Under D-23, Claude wrote those notes at Minhaj's request. The plan's starter list (§9 Day 2) was a reference only: it was tested against the notes, not adopted as-is.
**Shape (D-09):** each complaint gets one required primary root cause and an optional secondary one. There are 10 categories (two keys were retired in v1.1 and are not reused), and the last is "Other / insufficient information".
**Question each label answers:** *what failed on the company's side*, as opposed to the CFPB issue the consumer chose on the form.

**Examples** are reading-pack complaint IDs. The reading pack is disjoint from the gold set, so no dev or test row is shown here, and none can leak into a prompt that quotes this file.

## Global tie-break rules

1. **Earliest failure in the causal chain.** For example, a late fee that follows a payment the company lost is RC-05, not RC-06.
2. **Templates without facts → RC-12 (checked first).** Ask: *what did the company do or fail to do?* If the narrative never says, use RC-12. This covers credit-repair-style letters that cite statutes but describe no event ("late payments are inaccurate, verify or delete"), and bare "these accounts are fraudulent, remove them" requests with no account facts.
3. **Credit-report complaints go to their cause next.** If the narrative says what happened (identity theft with account facts → RC-03, lost payment → RC-05, dispute denied → RC-01/02), use that cause. Use RC-11 (account-records failure) only when the reporting itself is the failure and the narrative has account-specific facts.
4. **RC-01 vs RC-02:** if the consumer says they did not make or authorise the transaction, use RC-01. If they made the purchase but dispute the goods, service or refund, use RC-02.
5. **RC-11 is a last resort.** If a payment, refund, dispute, hardship request or account decision failed, that is the root cause; poor service around it is RC-11 as secondary.
6. **Hardship first.** If the consumer asked for hardship help or a payment plan, or an agreed plan's amount or terms were changed, use RC-09 before RC-05 or RC-06.
7. **Secondary label:** use it only when a second, distinct failure is clearly stated (e.g. RC-01 primary + RC-11 when the issuer also never answered). Leave it empty otherwise.

---

## RC-01 · Unauthorized-charge or fraud claim mishandled
**Definition:** The consumer reports a charge they (or the account holder) did not make or authorise, and the company's fraud or dispute handling failed. This includes a denial without real investigation, refusing the consumer's evidence, reversing a provisional credit on a charge the consumer did not authorise, not removing confirmed fraud, or a slow or careless response such as card replacement.
**Include:** fraud claims denied with a canned reply; stolen or never-received card used for charges; authorized-user abuse (caregiver, employee) the issuer will not treat as fraud; charges beyond a one-time authorization; fraud response that left the consumer without a card.
**Exclude:** purchases the consumer did make but disputes on quality, delivery or refund (→ RC-02); new accounts opened in the consumer's name (→ RC-03).
**Tie-break:** if the complaint is mainly about credit-report damage after a denied fraud claim, it stays RC-01 (earliest failure).
**Examples:** 18981228, 16030984, 9787948, 15950046, 18360670, 12148619, 10690080, 18238559

## RC-02 · Merchant or partner dispute/refund mishandled
**Definition:** The consumer made the purchase, but the merchant did not deliver, refund or perform as promised, and the card company's dispute (chargeback) process sided with the merchant or stalled; or a refund or credit is stuck between the card issuer and a partner (retailer, payment platform), with each side pointing to the other.
**Include:** non-delivery or wrong address; service not performed; refunds promised by the merchant but not credited; recurring or subscription billing after cancel or pause; scams where the consumer authorised the payment; store-card return credits that never post; refunds a payment platform says it returned but the issuer can't find; a provisional credit reversed on a purchase the consumer made.
**Exclude:** transactions the consumer says they never authorised (→ RC-01).
**Examples:** 14488718, 21755227, 20961145, 17392558, 22320099, 15041002, 19072417, 9949318

## RC-03 · Identity theft or account opened without consent
**Definition:** An account, inquiry or balance exists that the consumer says they never applied for. The failure is weak identity verification at opening, or poor handling of the identity-theft claim afterwards (no investigation, application not provided, account still reported).
**Include:** accounts opened by strangers, family members or "credit repair/funding" firms using the consumer's data; unauthorized hard inquiries; accounts re-verified despite an FTC identity-theft report.
**Exclude:** unauthorized charges on the consumer's own account (→ RC-01); one-line or template claims with no account facts (→ RC-12).
**Examples:** 17839549, 11211159, 15255076, 15260948, 15162769, 23666100, 23157513

## RC-05 · Payment not processed, posted or allocated correctly
**Definition:** The company mishandled a payment or refund: failed or reversed autopay, payments wrongly marked returned, a payment misapplied by an agent or a system, a payment lost in transit, a credit-balance refund not delivered, or a payment allocated to the wrong balance bucket.
**Include:** autopay switched off without the consumer acting; "unable to locate account" returns; a phone rep keying the wrong account number; payments applied to 0% or new-purchase balances instead of interest-bearing or plan balances; pay-your-rent or mortgage features that lose the payment.
**Exclude:** the consumer simply missed a payment and asks for goodwill (→ RC-12 if nothing failed); fees that follow from a lost payment stay here and do not go to RC-06.
**Examples:** 13833148, 11085491, 19263519, 11091445, 20762659, 21072646, 11967572, 10438103

## RC-06 · Fee, interest or term not as disclosed or agreed
**Definition:** The consumer was charged a fee or interest, or put on a term, that was not clearly disclosed, not agreed to, or against the stated terms.
**Include:** deferred-interest promos where the issuer's suggested payment could not clear the balance; a promo APR not applied; new or raised fees with inadequate notice; fees or interest after account closure; unclear defaults (autopay set to "minimum"); pay-over-time plans applied by accident; a hard credit pull the screen only said "may" happen; products linked without informed consent (overdraft protection by cash advance).
**Exclude:** fees that are consequences of a payment failure (→ RC-05); rewards or offer terms (→ RC-07).
**Examples:** 16848957, 17212944, 23495886, 12701031, 17294100, 20826995, 15663655, 17630267

## RC-07 · Rewards, offers or card benefits not honoured
**Definition:** Points, cash back, card-linked offers or paid card benefits were not credited, were clawed back without a clear explanation, or were refused on terms the consumer could not reasonably see.
**Include:** offer credits not posted; a system miscategorising a qualifying purchase; offers needing a hidden "activation" step; rewards debits after returns; benefit claims (purchase or phone protection) that cannot be filed.
**Exclude:** refunds or credits stuck between partners (→ RC-02).
**Examples:** 9955584, 9396933, 19366041, 10842877

## RC-08 · Account decision without adequate notice or reason
**Definition:** The company made a credit decision on the account (closure, credit-limit cut, application denial) without notice, or with a reason too generic to act on.
**Include:** accounts closed without a letter; limit cuts right after payoff ("balance chasing"); risk or anti-money-laundering closures with no explanation; adverse-action notices with generic reasons; denials the consumer contests.
**Exclude:** closures that are part of a fraud response (→ RC-01); closures during a hardship request (→ RC-09).
**Examples:** 15072526, 15580717, 18329579, 12542225, 12587949, 18445734, 12309782, 18009316

## RC-09 · Hardship, collections or payment-plan handling
**Definition:** The consumer asked for hardship help or a payment plan, or was in collections, and the company mishandled it: terms never provided, wrong information about plan status, SCRA protections not applied, or aggressive or misdirected collection contact.
**Include:** a hardship plan with no written terms; an agreed payment plan whose amount or terms the company changed; agents taking catch-up payments without disclosing that the account was already closed; collection calls to someone the company says is not authorised.
**Exclude:** third-party debt-collector validation letters with no facts (→ RC-12).
**Examples:** 17834325, 11216980

## RC-11 · Customer-service, communication or account-records failure
**Definition:** The consumer could not get help or information (statements or letters not delivered, phone trees or apps that loop, locked online accounts, broken features, agents giving conflicting information, escalations that go nowhere), or the company kept inaccurate account records, including data furnished to credit bureaus. This is the primary cause only when no earlier, more specific failure is described.
**Include:** statements never received, leading to late payments; online statements unreachable; card cannot be added to a mobile wallet; app pop-ups blocking payment; addresses that cannot be updated; a late payment reported on a closed account; an agreed credit-report correction never sent; a deleted item re-inserted; a duplicate inquiry.
**Exclude:** poor service that follows a specific failure in another category (use that category as primary and RC-11 as secondary).
**Examples:** 13588541, 9737254, 14115271, 16321801, 14673236, 13284380, 11346601

## RC-12 · Other / insufficient information
**Definition:** The narrative does not say what failed on the company's side, or the problem is outside card servicing.
**Include:** templated credit-repair or statute-citing letters with no event; one-line complaints; debt-validation demands; complaints about marketing mail, network content policy or unrelated topics; prepaid or gift cards; privacy or data-sharing preferences; disputes aimed only at a credit bureau; legal theories with no servicing event ("secured party creditor", UCC filings, arbitration demands).
**Exclude:** anything with enough facts to place in another category.
**Examples:** 13390313, 16068199, 12295473, 16904129, 15534976, 11388340, 12213376, 12270860, 14869772

---

## Changelog
- v0.1 (2026-12-14): first draft from the reading-pack notes (D-23).
- v1.0 (2026-12-14): approved by Minhaj without edits ("do the for you to do part for me").
- v1.2 (2026-12-15): D-27 (dev error analysis of prompt v1, approved by Minhaj's delegation). Tie-break: the RC-12 template test now comes before the credit-report rule; new rules "RC-11 last resort" and "hardship first". RC-01 provisional-credit wording limited to unauthorised charges; RC-02 include gains reversed provisional credits on purchases the consumer made; RC-09 include gains changed payment-plan terms; RC-12 include gains prepaid/gift cards, privacy, bureau-only disputes and legal theories. No category added or removed; no gold label changed.
- v1.1 (2026-12-14): D-25 approved. RC-10 (partner handoff) merged into RC-02; RC-04 (credit-reporting error) merged into RC-11. Keys RC-04 and RC-10 retired. 10 categories.
