# Interview guide: 20 questions with 3-minute answer scripts

How to use this guide:
- Each question has **what the interviewer is testing**, an **answer script** of about
  2½–3 minutes spoken (260–400 words at a calm interview pace of about 110–130 words a minute), the **numbers to remember** with their source files, and
  **follow-ups** to expect.
- Learn the structure and the numbers, not the exact words, so it doesn't sound read out.
- For a short (30-second) version, say the first and last paragraphs of the script.

All numbers come from files the pipeline produced (`reports/metrics/*.json`,
`reports/metrics/llm_runs.csv`, `DECISIONS.md`). Percentages are shown to one decimal place
(D-38). **Always say "estimated" for root-cause figures and "exact" for complaint counts.**

**The one caveat to repeat whenever accuracy comes up:** 197 of the 200 reference labels were
written by Claude, an AI assistant, and 3 by me. So my validation numbers measure *agreement
between two AI models*, not accuracy against a human benchmark (D-24).

---

## Part A: Business and framing

### 1. In one minute: what problem does CardCause solve, for whom, and what did you find?

**Testing:** whether you can lead with the answer, name a stakeholder and a decision.

**Answer script**

> CardCause is a root-cause analysis of US credit-card complaints from the CFPB, the US consumer
> finance regulator. The user I had in mind is the Head of Complaints at a card issuer, who has to decide
> which three operational fixes to fund next quarter.
>
> The problem is that the CFPB's "issue" field only tells you what box the consumer ticked, such
> as "problem with a purchase on your statement". It doesn't tell you what failed inside the
> company. So I built a pipeline that reads the free-text narratives and labels each one with one
> of ten operational root causes, like "merchant dispute mishandled" or "fraud claim mishandled".
>
> The data is 179,521 credit-card complaints over 24 months, July 2024 to June 2026. 142,308 of
> them are about card issuers; the rest are about the three credit bureaus, which I kept
> separate. I labelled a seeded random sample of 20,063 narratives with Gemini on the free tier,
> then weighted them back to the full complaint counts in SQL.
>
> The main finding: mishandled merchant disputes and refunds are the largest root cause, an
> estimated 16.2% of issuer complaints, and the fastest growing, up an estimated 94.4% in the
> last 12 months. In the same period all issuer complaints grew 37.6%, which is an exact count. The second root cause,
> fraud claims mishandled, is close behind at 15.7%.
>
> The biggest monthly spike, January 2025, was +32.3%. But it was a broad, one-month surge, not one
> issuer's failure. So my recommendation is to fund the steady growth in disputes, not chase the
> spike. The deliverables are a Power BI report, a one-page memo with three ranked fixes, and a
> fully reproducible repo where every number traces to a metrics file.
>
> One honest caveat: the labels were checked against a reference set that was itself mostly
> written by an AI, so I report agreement, not human-verified accuracy.
>
> How I worked matters as much as the result. Every decision that could change a number, such as the
> window, the labels, the weighting or the recommendations, went into a decision register before it
> was built, with the alternatives and the trade-off. There are 38 of them. No result number in the README or
> memo is typed by hand: the memo template pulls each figure from a metrics file and keeps the
> source next to it, and a test fails if the memo and the metrics ever disagree.

**Numbers:** 179,521 / 142,308 complaints (`marts_summary.json`); 20,063 labelled; 16.2%,
94.4% est., 15.7% (`memo_numbers.json`); 37.6% exact; January 2025 +32.3% (`spike_rca.json`).

**Follow-ups:** "Why ten categories?" (Q13) · "How do you know the 94.4% is real?" (Q3, Q8).

---

### 2. Why should a complaints team care about root cause when the CFPB already gives an "issue" field?

**Testing:** whether you understand the business value of the classification, not just the tech.

**Answer script**

> The issue field is chosen by the consumer from a fixed form, before anyone has looked at the
> case. It describes the symptom from the customer's side: "problem with a purchase shown on your
> statement", "fees or interest", "other features, terms or problems". A complaints team can't
> fund a fix for a symptom. They fund a fix for a process: the dispute investigation, the fraud
> review, how a fee is disclosed.
>
> Take "problem with a purchase shown on your statement". That one issue can hide at least
> three different failures. The consumer didn't make the purchase, so it's a fraud claim. Or they
> made it but the merchant didn't deliver and the chargeback was denied, so it's a merchant dispute.
> Or a refund is stuck between the issuer and a payment platform. Those three go to three different teams
> with three different fixes.
>
> I tested this directly. I built a baseline that predicts the root cause from the issue field
> alone, using the most common root cause for each issue in the dev set. On the test set it got
> 0.45 accuracy and 0.2519 macro-F1, against 0.7833 and 0.7529 for the language model. So the
> issue field gets less than half the cases right on its own.
>
> There's also a crosstab of issue against root cause in the marts,
> `mart.issue_vs_root_cause`, which shows how each issue splits across root causes.
>
> In short, the issue field tells you where to look. The root cause tells you what to fix, and
> it's the thing that maps to an owner and a budget line.
>
> The baseline is a fair one, not a straw man. It was learned on the dev split and scored on the test
> split, exactly like the model. Its macro-F1 is especially low, 0.2519, because one issue maps to
> several root causes. The baseline can only ever predict one root cause per issue, so whole
> categories are never predicted at all.
>
> For the stakeholder, the practical point is routing. If complaints are routed by issue, a fraud
> case and a merchant-dispute case land in the same queue, are handled by the same script, and show
> up as the same line in a monthly report. Splitting by root cause is what makes each fix ownable
> and measurable.

**Numbers:** baseline 0.45 accuracy / 0.2519 macro-F1 vs model 0.7833 / 0.7529
(`validation_v2_test_test-b40.json`).

**Follow-ups:** "Couldn't you just use the sub-issue field?" Better, but still the consumer's
choice from a form. Q3 uses one sub-issue as an exact cross-check.

---

### 3. Your top recommendation is the merchant-dispute process. Why that one first, and how would you measure whether it worked?

**Testing:** whether recommendations follow from evidence and have a measurable outcome.

**Answer script**

> I ranked the fixes on three things: how big the root cause is, how fast it's growing, and the
> timeliness risk. Merchant disputes come first on all three.
>
> Size: an estimated 16.2% of issuer complaints, the largest of the ten. Growth: up an estimated
> 94.4% in the last 12 months against the 12 before, while all issuer complaints grew 37.6%.
> Timeliness: issuers answer almost everything on time, 98.8% for this category, but
> merchant disputes still have the most late responses, an estimated 271 over the 24 months.
>
> Because the 94.4% is an estimate from AI labels, I cross-checked it with something that uses no
> labels at all. The CFPB has a sub-issue for purchase disputes that weren't resolved. Its exact
> count went from 11,541 to 21,314, which is +84.7%. That's a different definition, so the
> numbers don't match, but both say disputes are growing more than twice as fast as complaints
> overall. Dispute complaints also grew at all ten of the largest issuers, so it isn't one
> company.
>
> The fix itself is process: one owner per case, a checklist of the evidence needed, and a
> written reason that answers the customer's evidence before a dispute is closed or a provisional
> credit is reversed.
>
> To measure it, I'd track dispute complaints per 1,000 disputes filed. That's a rate, so it
> doesn't fall just because the business shrinks. The issuer has the dispute counts internally; the CFPB data doesn't.
> I'd compare it before and after, and check it against peer issuers in the same CFPB data as a
> control.
>
> The second fix is a second review before denying a fraud claim, at 15.7% of complaints and
> +54.3%. The third is clearer fee and promo terms, at 11.4% and +29.4%.
>
> The second and third fixes have their own evidence. For fraud claims, 27.4% of these complaints
> ended with the issuer paying money back. When over a quarter end in monetary relief, the first
> denial was often wrong, so a second review before denying is cheaper than reversing later. Its
> success metric is the share of denied claims later reversed. For fees and terms, 26.2% ended with
> money paid back, and the metric is fee and interest complaints per 10,000 accounts.

**Numbers:** 16.2%, +94.4% est., 98.8% timely, 271 late est. (from 34 labelled late cases);
11,541 → 21,314 (+84.7%, exact); 10 of 10 issuers (`memo_numbers.json`).

**Follow-ups:** "Why fees third and not customer service, which is bigger?" Customer service
is 11.5% vs 11.4%, nearly equal, but it's a broad catch-all category, and its labels are less
reliable (test F1 0.6667 vs 0.8108). Fees and terms is a narrower problem with a concrete fix (D-37).

---

### 4. Why do you recommend funding the steady growth in disputes rather than the January 2025 spike?

**Testing:** whether you can tell a one-off from a trend, and how you ruled out an artifact.

**Answer script**

> The spike rule was set before I looked at it: the largest absolute month-on-month increase among full
> months, with at least a 30% relative rise (D-13). January 2025 qualified: 6,330 issuer
> complaints, up 1,544, or +32.3%.
>
> First I checked it was real and not a data artifact. The rise shows in all complaints, not
> only in narratives (32.3% vs 33.7%), so it isn't a change in how many people published their
> story. No issue labels were added or dropped that month, so the CFPB form didn't change.
>
> Then I decomposed it. Because each labelled complaint is weighted to its month and company
> group, the root-cause contributions add up exactly to the 1,544. The largest root cause,
> identity theft, explains only 22.3% of the rise. The largest single cell, one root cause at
> one company group, explains 9.4%. By company, the many smaller issuers together explain 30.9%,
> and Capital One explains 24.7%. Part of the rise was repeated credit-repair letters.
>
> And it didn't last: February fell back to 4,836 complaints, about the level before the spike.
>
> So the spike was broad and short. Nothing points to one process failing at one company, so
> there isn't a clear fix to fund. Disputes, by contrast, grew steadily across twelve months
> and at all ten large issuers. A budget should go where the problem is persistent and
> attributable, and that's disputes.
>
> If I were inside the issuer, I'd still look at January. A seasonal effect after the holidays is
> plausible, and with the issuer's own data you could check that against previous Januaries. But
> my window has only two Januaries, so I didn't claim seasonality.
>
> I chose the spike rule in advance deliberately. If you look at the chart first and then pick
> "the interesting month", you can always find a story. A fixed rule means the spike would have
> been analysed even if it had pointed somewhere inconvenient.
>
> In the dashboard the January 2025 point is marked in orange on the page-one trend, and the
> chart title gives the +32.3%. In the repo, a waterfall chart of root-cause contributions
> (`reports/figures/08_spike_waterfall.png`) shows at a glance that no single bar dominates. That visual is the quickest way to make the case that this is noise to monitor, not a
> process to fix.

**Numbers:** 6,330, +1,544, +32.3%; narratives +33.7%; RC-03 22.3%; top cell 9.4%; All other
30.9%, Capital One 24.7%; February 4,836 (`spike_rca.json`).

**Follow-ups:** "What's a template letter and why does it matter?" (D-34) Near-identical
credit-repair texts inflate some cells. I measured near-duplicate shares and named them as a
caveat rather than deleting rows.

---

## Part B: Data

### 5. Why did you use the FOIA narratives archive instead of the live CFPB database?

**Testing:** awareness of the source, and whether you check data provenance.

**Answer script**

> On 14 August 2026 the CFPB stopped publishing complaint narratives in the live database. The
> narratives that had been published are now in a narratives archive in the CFPB's FOIA
> Electronic Reading Room, as a set of export ZIP files. Since the whole project is about reading
> narratives, the archive was the only official source of the text (D-03).
>
> The archive holds every complaint, across all products, with the same 16 columns as the old
> export. Only some complaints carry a narrative, because consumers have to consent to
> publication. I read 12,549,970 rows across all products.
>
> I handled it as an engineering problem as well as a data one. The download is resumable. It
> writes to a `.part` file and only renames it when the size matches the server, and every file's
> SHA-256 goes into a manifest. The ingest reads the CSV straight out of each ZIP into DuckDB, with
> no extraction to disk. It records the hash it loaded, so a rerun skips finished files and a
> changed file gets reloaded. A header check stops the load if a file's columns ever differ from
> the approved schema.
>
> I kept all products in the raw table even though I only analyse credit cards. That gives me
> in-file denominators: I can measure narrative coverage, and I can check whether a spike shows in
> all complaints or only in narratives.
>
> Profiling found no duplicate complaint IDs across exports, but the staging SQL still
> de-duplicates, keeping the latest export, and a test covers that rule.
>
> Profiling also shaped the labelling design. The median narrative is 1,006 characters, about 251
> tokens; the 99th percentile is 5,957 characters. With that distribution I didn't need to
> truncate anything, and the token estimate per narrative fed straight into the quota estimate
> that I showed before every large run. CFPB redactions, the "XXXX" strings, are left exactly as
> they are, and the prompt tells the model to ignore them.
>
> And privacy: only the public narrative, its ID, the product and issue context and the taxonomy
> are sent to the free-tier model. No file paths, no keys, nothing personal.

**Numbers:** 12,549,970 raw rows (`profile.json` `overall.raw_rows`); cutoff 14 August 2026.

**Follow-ups:** "Is the archive complete?" It's the official publication, but narratives from
the last weeks before the cutoff mostly never got published (Q6).

---

### 6. Why does your window end in June 2026, when the archive runs to August 2026?

**Testing:** whether you catch right-censoring before it turns into a fake trend.

**Answer script**

> Profiling caught this. Narratives aren't published the day a complaint arrives. There's a lag
> while the company responds and the text is scrubbed of personal details. When the CFPB stopped
> publishing on 14 August 2026, the complaints from the last few weeks before that hadn't been
> published yet, and they never were.
>
> So in the data, total credit-card complaints stay flat into July and August 2026, but the share with a
> narrative collapses. If I'd counted narratives, it would have looked like complaints fell off a
> cliff in summer 2026. That's a publication artifact, not a real drop.
>
> I compared the last months against a 12-month baseline and decided on the window: July 2024 to
> June 2026, 24 full months (D-20). That needed one extra export ZIP, number 6, to get July 2024,
> and I checked that month's coverage before using it. July 2026 and the August export stay in
> the raw table for context but are excluded from trends.
>
> 24 full months also gives a clean year-over-year comparison: the last 12 months against the 12
> before.
>
> The second fix was to count volume from all complaints, not narratives (D-21). The narratives
> only give the mix of root causes; the complaint counts give the volume. That way a change in
> how many people consent to publish can't show up as a change in complaints. The chart is in
> `reports/figures/02_narrative_coverage.png`.
>
> The numbers make it concrete. Over the baseline year, April 2025 to March 2026, the median
> narrative coverage for credit cards was 45.0%. In July 2026 it was 22.7%, and in August 2026 it
> was zero, while the number of complaints stayed around 8,000 a month. Even May and June 2026 are
> slightly low, 38.3% and 38.1%. That's another reason volume comes from all complaints: a dip in
> coverage changes how many narratives I can label, but not the complaint counts I report.

**Numbers:** 24 full months (`profile.json` `overall.full_months`); window D-20.

**Follow-ups:** "What would have happened if you'd missed it?" A fake decline in the last
months, which would have hidden the dispute growth in the YoY.

---

### 7. Equifax, TransUnion and Experian appear under "Credit card". What did you do with them, and why?

**Testing:** domain sense, and whether you look at who's in the data before modelling it.

**Answer script**

> When I ranked companies by volume, the three nationwide credit bureaus were among the largest
> "credit card" complaint receivers. Most of those complaints are about credit reports showing card
> accounts, not about anything a card issuer did. And the bureaus don't issue cards, so they
> can't act on a recommendation about dispute processes.
>
> They also caused a technical problem. Few bureau complaints have a narrative, so each bureau
> cell in my weighting had only a small number of labels, and many of those narratives were
> paraphrased credit-repair templates. In an early version of the spike analysis, a bureau cell
> came out as the "driver". It was really a template artifact.
>
> So I raised a decision, D-33, and chose to report the bureaus as a separate stream rather than
> delete them. In the marts, `stream` is a column. All bureau rows stay in, so the weighted totals
> still reconcile to the full complaint count: 142,308 issuer plus 37,213 bureau gives 179,521.
> But the company benchmark, the spike selection and the recommendations use issuers only. In
> Power BI the stream is its own dimension with a single-select slicer that defaults to card
> issuers, and the trend chart always shows both lines so nothing is hidden.
>
> The general lesson is to check who the entities are before you aggregate. A peer average that
> includes the bureaus would be comparing banks with credit reporting agencies.
>
> The contrast in the data is stark. Capital One had 20,333 complaints and 10,014 of them have a
> narrative. Equifax had 13,601 complaints but only 1,580 narratives. So a bureau looks big in
> volume but is thin in text, which is exactly where sample estimates get unstable.
>
> On the dashboard you can still switch the stream slicer to credit bureaus and see their
> picture. Nothing is hidden; it just isn't mixed into the issuer story.

**Numbers:** 142,308 issuer + 37,213 bureau = 179,521 (`marts_summary.json`
`complaints_by_stream`).

**Follow-ups:** "Why not just filter them out?" A filter would break the reconciliation to
total complaints and hide a real complaint stream. A column keeps both.

---

### 8. Volumes come from all complaints, but root-cause shares come from narratives. Why split it that way, and what does the weighting do?

**Testing:** statistics: sampling, weighting, bias.

**Answer script**

> There are two problems to solve. First, only consumers who consent publish a narrative, and
> that rate varies by month and by company. Second, I labelled a sample, 20,063 of the 76,431
> narratives, which is 26.2%, because the free LLM quota couldn't cover them all.
>
> So I separated the two jobs. Volume, meaning how many complaints, comes from the exact count of
> all complaints. Mix, meaning which root cause, comes from the labelled sample. Then I join them
> with post-stratification weights (D-31). The cells are month × company group: the top 10
> issuers plus "All other", and the bureaus. Each labelled complaint gets the weight "complaints in
> its cell divided by labelled rows in its cell".
>
> That has a useful property. Every weighted total equals the real complaint count for its month
> and company group. So the dashboard can sum the weights for volume and still split them by root
> cause. And the spike decomposition adds up exactly to the real change. There are 285 cells, and
> none has zero labels, so nothing is dropped. If one did, the marts report it as
> "unallocated" instead of losing it.
>
> Why company as well as month: narrative rates differ by issuer. With month-only weights, an
> issuer whose customers write narratives more often would look bigger than it is.
>
> The sample itself is a seeded random order over the whole frame, and rows that failed are
> retried first. That matters: if failures were dropped, any kind of narrative that fails more
> often, for example very long ones, would be under-represented.
>
> The limit: shares are estimates with sampling error, so I always say "estimated" for them, and
> I cross-check the headline trend with an exact count where one exists.
>
> A quick way to picture a weight: say a cell, one month at one issuer, had 600 complaints and 150
> labelled narratives. Each labelled row then stands for four complaints. If 30 of the 150 are
> merchant disputes, the estimate for that cell is 120 dispute complaints. Add that up over all
> cells and you get the totals on the dashboard. (Those are illustrative numbers, not real ones.)

**Numbers:** 20,063 / 76,431 = 26.2% (`marts_summary.json` `labelled_ok_rows`, `frame_rows`,
`label_coverage`); 285 weight cells, 0 without labels (`weight_cells`, `weight_cells_without_labels`).

**Follow-ups:** "Did you compute confidence intervals for the shares?" No, not for the mart
shares; that's a gap I'd close next (bootstrap over the labelled rows within each cell).

---

## Part C: Labelling and validation

### 9. Your reference labels were written by an AI. What does your 0.75 macro-F1 actually prove, and what doesn't it prove?

**Testing:** honesty and understanding of validity. This is the most important answer to get right.

**Answer script**

> The plan was for me to hand-label a 200-row gold set and validate against it. Labelling took
> much longer than planned. I made a recorded decision, D-24, to have Claude, a different AI model,
> label 197 of the 200, and I kept the 3 I'd already done.
>
> So on the 120-row test split, Gemini's labels agree with the reference at macro-F1 0.7529,
> accuracy 0.7833, and Cohen's kappa 0.7522. What that proves: two different AI models, reading
> the same taxonomy, reach the same root cause about three times in four, and much more often
> than a baseline from the issue field, which gets 0.45 accuracy. It also shows the taxonomy is
> usable: the categories are distinct enough that independent readers agree.
>
> What it doesn't prove: that the labels are correct in a human expert's eyes. Both models can
> share the same blind spots. And Claude also drafted the taxonomy, so agreement may be higher
> than it would be against a human.
>
> I added two checks that don't depend on that reference. A third model, Groq's gpt-oss-120b,
> agreed with Gemini on 0.775 of test rows, kappa 0.7391. And running Gemini twice on the same dev
> batches gave kappa 0.8997, so the labels are stable from run to run.
>
> I've stated the caveat everywhere: the README, the memo and the resume say "agreement with an
> AI-written reference set", never "hand-labelled". If I had another week, the first thing I'd do
> is label the 120 test rows myself and report the human number.
>
> I also report the uncertainty, not just the point estimate. The 95% confidence interval on test
> macro-F1 is 0.6334 to 0.8309, from 2,000 bootstrap resamples. The lower end is below my own
> acceptance bar of 0.70. So the honest summary is: the bar was met on the point estimate,
> and with 120 rows over ten classes the true agreement could plausibly be lower.

**Numbers:** 197 Claude + 3 Minhaj; test n 120; macro-F1 0.7529 (95% CI 0.6334–0.8309);
accuracy 0.7833 (0.7083–0.85); κ 0.7522; baseline 0.45 (`validation_v2_test_test-b40.json`);
Groq agreement 0.775, κ 0.7391 (`second_opinion_v2_test.json`); run-to-run κ 0.8997
(`validation_v1_dev_dev-b40-r1.json`).

**Follow-ups:** "Why is the CI so wide?" 120 rows over 10 classes; some classes have under 10
test rows. "Would you trust it in production?" For aggregate shares yes, with the caveat; not
for individual case decisions.

---

### 10. How did you stop the test set from leaking into prompt design?

**Testing:** evaluation discipline.

**Answer script**

> I set four rules before any model run.
>
> One: the 200 reference rows were split 80 dev and 120 test by a seeded random draw (D-08), and
> the reading pack I used to draft the taxonomy was drawn from the remaining rows, so it doesn't
> overlap with either split.
>
> Two: all prompt iteration happened on dev only. I ran prompt v1 on dev and wrote an error analysis
> of every disagreement, sorted into prompt gaps, taxonomy ambiguity, ambiguous narratives and possible
> reference errors. Then I wrote prompt v2 from that.
>
> Three: the freeze rule was written down before I saw v2's dev result. Freeze v2 if its dev
> macro-F1 beats v1's 0.659. If not, allow one more revision, then freeze the better one. v2 scored 0.7255 on dev,
> so it was frozen. The production labelling command refuses to run unless the prompt version
> matches the frozen one in config.
>
> Four: the test split was scored once for the frozen version, and every test run is logged in
> `reports/metrics/test_runs.jsonl`, so anyone can count how many times I looked. The classify
> command needs an explicit flag before it will touch the test split.
>
> And the prompt has no few-shot examples at all, so no reference label can leak into it that
> way.
>
> I also didn't "fix" reference labels to match the model. Error analysis flagged two reference
> labels as possibly wrong, but I left them unchanged, because changing them after seeing model
> output moves the reference towards the model.
>
> The error analysis was concrete. On prompt v1 at batch 40 there were 23 disagreements on dev. I
> sorted them: 10 were prompt gaps, 5 taxonomy ambiguity, 6 genuinely ambiguous narratives, and 2
> where the reference label itself looked wrong. Only the first two kinds can be fixed by changing the
> prompt or the taxonomy, so v2 targeted those, mostly by reordering the rules so they couldn't
> contradict each other.

**Numbers:** 80/120 split; v1 dev 0.659 → v2 dev 0.7255 (`validation_v1_dev_dev-b40-r1.json`,
`validation_v2_dev_dev-b40.json`); single test look logged in `test_runs.jsonl`.

**Follow-ups:** "Isn't the dev score overfitted?" Yes, slightly. That's why the dev score is
never the reported number.

---

### 11. The model ignores temperature. How are your labels reproducible?

**Testing:** how you deal with non-determinism in LLM pipelines.

**Answer script**

> The plan said temperature zero. When I set up the model, the provider's docs said that
> Gemini 3.6 and later ignore custom temperature values, so I couldn't rely on it (D-22).
>
> I separated two kinds of reproducibility. The first is reproducible numbers downstream. Every label
> is computed once and cached in a DuckDB table, `core.labels`, keyed by complaint ID, prompt
> version, model and run ID. The marts, the dashboard and the memo all read that table, and the
> LLM is never called from them. So the analysis is deterministic. I checked that this week:
> rebuilding the marts, the Power BI export and the memo from the cache gave byte-identical
> outputs.
>
> The second is how stable the labeller is. I measured that instead of assuming it. I ran the same
> prompt on the same dev batches twice. Batches are shuffled with a fixed seed, so both runs saw
> identical inputs. The two runs agreed on 91.25% of rows, kappa 0.8997. So 8.75% of labels
> changed between two identical runs, which is the noise floor for any comparison I make.
>
> Because the cache key includes the run ID, a repeat run never overwrites production labels. Experiments
> get their own run IDs like `dev-b40-r1`, and the marts read only the run called `main`.
>
> In practice the run IDs tell the story. `dev-b10` and `dev-b40-r1` were the batch-size test,
> `dev-b40-r2` was the repeat run for stability, `test-b40` was the single look at the test split,
> and `main` is production. Because every one of those sits side by side in the same table, I can
> recompute any metric later without calling the API again.
>
> I checked the downstream determinism on 18 December by rebuilding everything from the cache: the
> memo text and the Parquet files were byte-for-byte identical. The only differences were a timestamp and the last digit of two
> floating-point numbers, from summation order.

**Numbers:** run-to-run agreement 0.9125, κ 0.8997 (`validation_v1_dev_dev-b40-r1.json`
`vs_runs.dev-b40-r2`).

**Follow-ups:** "What if the provider changes the model?" The model ID is part of the cache
key and is set in config, so a new model means a new run, re-validated on dev and test.

---

### 12. Why batch 40 narratives per request instead of one? What did you check before deciding?

**Testing:** cost/quality trade-off, and making a decision with a pre-set rule.

**Answer script**

> On the free tier the limit that binds is requests per day, 500 for the model I used. One narrative per request
> would have meant one request per label. Batching 40 cuts requests by 40 times.
>
> But batching can hurt quality. Items can bleed into each other, or the model can lose track of
> IDs. So I set a rule first (D-17): compare batch 10 and batch 40 on dev, and use 40 only if
> macro-F1 drops by no more than 0.03.
>
> Result with prompt v1 on dev: batch 10 scored 0.6643 and batch 40 scored 0.659, a drop of
> 0.0053. Well inside the tolerance, so batch 40.
>
> To make batching safe, every item carries its complaint ID, and the batch is shuffled so
> neighbours are random. The JSON schema requires the answer to return exactly the same set of IDs.
> The code checks for missing, extra, duplicate or invalid IDs. Good answers are kept, and only
> failed items are retried, as single requests. An unparseable response re-sends the whole batch
> once. The production run also stops by itself if schema or missing-ID errors pass 2% of answered
> items (D-32).
>
> The result: the production run labelled 20,063 complaints with 575 successful requests and
> about 9.6 million tokens, all on the free tier.
>
> The quota maths was shown before every big run. On the last labelling day, for example, the
> estimate said 6,097 rows still to do, 153 requests, about 2.84 million tokens, one day, and I only
> started after an explicit go. The measured cost per complaint on the test run was about 454
> tokens, prompt and answer included. That's possible because the long system prompt with the taxonomy is shared by 40
> narratives instead of one.

**Numbers:** dev macro-F1 batch 10 0.6643 vs batch 40 0.659 (`validation_v1_dev_*.json`);
575 requests, 9,615,726 tokens (`llm_runs.csv`, `classify:main`, ok); RPD 500
(`config/settings.yaml`).

**Follow-ups:** "Why not 100?" I didn't test above 40. A bigger batch means a failure wastes
more quota and there are more IDs to track; 40 passed the pre-set test, so I stopped there.

---

### 13. Which category is weakest, why, and what would you do about it?

**Testing:** error analysis and honesty about limitations.

**Answer script**

> The weakest is RC-12, "Other or insufficient information". Its test F1 is 0.375, and recall is
> about 0.23: the model found 3 of the 13 test rows the reference put there.
>
> The reason is structural. "Other" is defined by what it isn't. Many of these narratives are
> credit-repair templates: legal-sounding letters citing the Fair Credit Reporting Act that say "these
> accounts are fraudulent, remove them" without describing any actual event. The model tends to
> take the claim at face value and labels them identity theft. In prompt v1 that was a rule
> conflict: the identity-theft rule beat the templates-to-Other rule, and RC-12 recall on dev was
> 0.0833. Prompt v2 put the "insufficient information" test first, which helped, but it's still
> the weakest class.
>
> The next weakest is customer-service and records failure, F1 0.6667. It's a broad category that
> overlaps with everything, so the prompt tells the model to use it as a last resort.
>
> The strongest are the two that matter most for the recommendations: merchant disputes at 0.9
> and fraud claims at 0.8889. That's partly why I'm comfortable leading with them, and why I didn't
> put customer service in the top three despite its size.
>
> What I'd do: add a template detector before the LLM. I already measure near-duplicate text in
> the spike analysis, so templates could be flagged by rule rather than by the model. I'd also
> write a few synthetic examples for RC-12 and re-test on dev. Earlier I merged two categories that had
> only 3 and 2 reference rows, because a class you can't validate isn't worth reporting (D-25).
>
> The taxonomy shape also came from data. Two categories had only 3 and 2 reference rows. The
> partner-handoff refunds were merged into merchant disputes, which was renamed "merchant or partner dispute",
> and credit-report record errors were merged into customer-service and records failure. That left ten
> categories, each with enough rows to be scored.

**Numbers:** RC-12 F1 0.375, recall 0.2308; RC-11 0.6667; RC-02 0.9; RC-01 0.8889
(`validation_v2_test_test-b40.json` `per_class`); v1 dev RC-12 recall 0.0833
(`validation_v1_dev_dev-b40-r1.json`).

**Follow-ups:** "Does a weak Other class bias your shares?" It mostly moves templates into
identity theft, so RC-03 may be over-estimated. The top two root causes are unaffected.

---

### 14. How do you know the model isn't making up its evidence quotes?

**Testing:** hallucination checks.

**Answer script**

> Every label has to come with an evidence span, which the schema requires to be a verbatim substring
> of the narrative. After the response comes back, the code checks it. After whitespace is
> normalised, the quote has to appear in the narrative; if the model uses "...", each piece must
> appear. The share of quotes not found is my hallucination indicator.
>
> On the test split, 2.5% of quotes were not found verbatim.
>
> When I read the misses on dev, most weren't fabrications. They differed in letter case, or the
> CFPB text has "Chase 's" with a space where the model wrote "Chase's", or the model dropped
> markdown asterisks. One did change a fact, "4 times" instead of "3 times". So the strict check
> over-states fabrication. I kept it, and added a loose version that ignores case and those
> formatting quirks (D-28). Both are reported, so a reader can see the gap.
>
> I don't use the evidence span for anything downstream; the root cause is what's aggregated. The
> check is there to catch a model that is answering from the issue field or from other items in
> the batch rather than from the text.
>
> On dev the strict rate was higher, 0.1, which is why I read every one of those 8 cases rather than
> trusting the number. That reading is what turned "10% hallucination" into "mostly formatting, one
> real error".
>
> The quote is also useful for people. When a stakeholder drills into a root cause, the evidence span is
> the one sentence that justifies the label, so they can check a case in seconds instead of
> reading a long narrative. And because it must be verbatim, it can't put words in the consumer's
> mouth.

**Numbers:** evidence not found 0.025 on test (`validation_v2_test_test-b40.json`
`evidence_not_found_rate`).

**Follow-ups:** "Does a found quote mean the label is right?" No. It means the model is pointing
at real text. The label can still be the wrong reading of it.

---

## Part D: SQL, modelling and dashboard

### 15. Walk me through the star schema: what's the grain of the fact table and why?

**Testing:** dimensional modelling.

**Answer script**

> The fact table, `fact_complaint`, has one row per labelled complaint: 20,063 rows. Each row has
> four foreign keys: date, company group, root cause and stream. It also carries the complaint ID,
> the outcome fields like timely response and monetary relief, and `sample_weight`.
>
> There are four dimensions. A date table with 730 days, marked as the date table, with auto
> date/time switched off. Company group: the top 10 issuers, "All other", and the credit bureaus.
> Root cause: the ten categories, with short labels and a sort order. And stream: issuers or
> bureaus. All relationships are one-to-many, single direction, and the dimensions aren't
> related to each other.
>
> The key design choice is the grain plus the weight. Only labelled complaints have a root cause,
> so the grain has to be the labelled complaint. But each row's weight is "complaints in its
> month × company cell divided by labelled rows in that cell". So summing the weight by month and
> company gives the real complaint count, and the same table answers both "how many" and "why".
> Every measure sums the weight; a plain row count is never used as volume.
>
> The alternative was two fact tables, one with exact counts and one with labels. That adds
> relationships and the risk of mixing them up in a measure. One weighted fact is simpler,
> and it reconciles exactly.
>
> The tables are exported from DuckDB as Parquet, five files. Parquet keeps the types and needs no
> ODBC driver. The largest file is about 1.3 MB, so it's committed to the repo and Power BI loads it on
> Windows.
>
> The measures follow the same idea. Complaints is the sum of the weight. Root-cause share is
> complaints in the root cause over complaints across all root causes in the current filter. The KPI cards
> use separate measures for the latest month against the month before and the last 12 months
> against the 12 before (D-35). A plain year-over-year formula over the whole 24-month selection
> would compare 24 months with 12 and give a meaningless number, so the per-month versions go blank
> unless a single month is in context.

**Numbers:** fact rows 20,063; dim_date 730 rows; 5 Parquet files (`powerbi_export.json`
`files`).

**Follow-ups:** "Why company group and not company?" 537 companies have narratives (`profile.json`);
small issuers have too few labels per cell for a stable estimate.

---

### 16. How did you make sure the Power BI numbers match the SQL?

**Testing:** validation habits across tools.

**Answer script**

> I worked on three levels.
>
> First, inside the export. After the Python script writes the Parquet files, it opens them
> again in a separate in-memory database and recomputes the key numbers from the files alone: issuer
> and bureau totals, the spike, the top root cause and its share, the benchmark index, latest MoM
> and YoY. If any of them differs from the marts, the export fails. So if Power BI is off, the
> cause has to be a relationship, a measure or a filter, not the data.
>
> Second, a generated `RECONCILE.md` lists each number, the mart it comes from, and a DAX query
> to run in Power BI. Because the script generates the file, the expected values can't go stale.
>
> Third, the actual check on Windows. I ran the DAX reconciliation query in Power BI Desktop, and
> all nine rows matched: 142,308 issuer complaints, 37,213 bureau complaints, the 32.3% spike,
> +1,544, the top root cause, its 16.23% share, 98.83% timely, 271 untimely, and a test index of
> 1.44 for one January 2025 cell. The
> page-one cards showed 142,308, −3.5% latest-month MoM, and +37.6% YoY.
>
> There's one more safeguard. The report itself is saved as a Power BI Project, text files for the
> model and every visual, generated by a script. A changed measure shows up line by line in git,
> and Desktop showed zero differences against `measures.dax`.
>
> One small detail shows why the check is automated. Because the weights are fractions, the issuer
> total recomputed from the Parquet files comes out as 142,307.9999999925, not 142,308. The script
> compares with a tiny tolerance, one in a billion, so floating-point noise passes and a real
> difference fails. Doing that comparison by eye on a dashboard would be easy to get wrong.

**Numbers:** 9 of 9 reconcile rows matched (`powerbi/WINDOWS_NOTES.md`); cards 142,308,
−3.5%, 37.6% (`powerbi_export.json` `marts`).

**Follow-ups:** "What broke along the way?" Desktop dropped some visual settings on save, and
a drill-through filter was left set. Both were found and fixed in the Windows notes.

---

### 17. What does "Share Index vs Peers" mean, and what's the biggest gap you found?

**Testing:** whether you can explain a metric and its limits.

**Answer script**

> It compares the mix, not the volume. For a given company and root cause, the index is the company's share of
> complaints in that root cause divided by the peer share. Peer share is the pooled share of that
> root cause across all issuers (D-30). An index of 1 means the company looks like its peers;
> 1.5 means that root cause is 50% more prominent in its complaints than in the market.
>
> I use the mix because the CFPB data has no customer or account counts. A big issuer gets more
> complaints just by being big, so raw volume can't rank quality. The mix is size-neutral.
>
> The largest gap over the full two years: rewards and card benefits at American Express. That's 17.7% of
> its complaints against 5.9% for all issuers together, an index of 3.01. Next come rewards at
> JPMorgan Chase, 2.77, and fees and terms at Bread Financial, 2.50, and Synchrony, 2.33.
>
> How to read it: American Express's complainants raise rewards problems three times as often as
> the market does. It doesn't say American Express has more rewards problems per customer. It's
> also an estimate from labelled samples. In an interview with that issuer I'd say: this is where
> to look first, not a verdict.
>
> The peer average is computed inside the stream, so issuers are compared with issuers, never
> with the credit bureaus.
>
> The index needs enough volume to mean something, which is why the benchmark uses the ten
> largest issuers plus "All other", not all 537 companies with narratives. On the benchmark page
> it's a matrix of share by issuer and root cause: red means above the share for all issuers
> together, blue means below, and the page title names the largest gap. The top gap also shows why care is
> needed: a rewards-heavy card business will plausibly get more rewards complaints, so the index
> can flag a difference in business model as well as a service problem.

**Numbers:** American Express RC-07 17.7% vs 5.9%, index 3.01; JPMorgan Chase RC-07 2.77;
Bread Financial RC-06 2.50; Synchrony RC-06 2.33 (`memo_numbers.json` `benchmark_top_gaps`).
Don't confuse this with the 1.44 in the reconciliation: that's one January 2025 test cell
(Capital One, fees), not the largest gap.

**Follow-ups:** "Why pooled and not the average of companies?" Pooled weights each complaint
equally, so tiny issuers with noisy shares don't swing the benchmark.

---

## Part E: Engineering and judgement

### 18. The free quota ran out and the API returned 503s. How did the pipeline cope without losing work or spending money?

**Testing:** robust engineering under constraints.

**Answer script**

> I had a hard rule: free tiers only, no billing linked, and no paid fallback in the code.
>
> The first model I chose, gemini-3.8-flash, had a 20-request daily limit and was overloaded.
> It succeeded on only 2 of 19 attempts over two days, and failed attempts still counted against the quota. So I
> switched to gemini-3.5-flash-lite, with a 500-request daily limit (D-06).
>
> Resilience is built in layers. The client throttles to the per-minute limits and retries
> with backoff on server errors. It stops hard on a daily-quota error, or when its own 24-hour count would
> pass the limit. Every request is logged with tokens and latency, but never the prompt or the key.
>
> The runner is idempotent: labels are cached per complaint, prompt version, model and run, and a
> rerun skips everything already labelled. So after a quota reset you just run the same command.
> If a batch fails all its attempts, the run stops rather than spending the rest of the day's quota on an overloaded service.
>
> The overload came in bursts of a few minutes, so I added an unattended wrapper (D-29). It waits
> 20 minutes after a stop and restarts, at most 10 times a day. That caps the waste at about 30
> failed requests out of 500.
>
> In the production run that meant 575 successful requests and 180 failed attempts across 15 to
> 17 December, and no row was lost or labelled twice. Before any run over 50 rows the code
> prints a quota estimate (requests, tokens, days) and waits for an explicit go.
>
> Total for the whole project: 821 requests, about 10 million tokens, zero rupees.
>
> Two lessons came from failures. First, AI Studio counted failed attempts against the daily limit,
> so retries were expensive. I cut the client's retries from four to two, and the guard now counts every
> attempt, including interrupted ones. Second, the 2% error stop is counted over the whole
> production run, not per invocation (D-32). Otherwise a series of short restarts could each stay under
> 2% while the run as a whole drifted above it.

**Numbers:** 2 of 19 attempts (`reports/what_didnt_work.md`); 575 ok / 180 failed, 15–17 Dec
(`llm_runs.csv`, `classify:main`); 821 requests, 9,978,222 tokens all LLM work (`llm_runs.csv`);
RPD 500 (`config/settings.yaml`).

**Follow-ups:** "What about two runs at once?" DuckDB allows one writer; the first parallel
start lost the lock, so labelling runs are single-process by design.

---

### 19. What would you do differently with two more weeks, or with a budget?

**Testing:** self-awareness and prioritisation.

**Answer script**

> In order of value:
>
> One, a human benchmark. I'd label the 120 test rows myself, blind, and re-label 30 a few days later
> for intra-rater consistency. That turns "agreement between AIs" into real accuracy, and it's the
> biggest weakness in the project today. With a budget, the money would go here first: two
> independent human labellers and an agreement score between them.
>
> Two, confidence intervals on the mart shares, by bootstrapping the labelled rows within each
> weighting cell. Right now the test metrics have CIs but the shares don't. That would tell the
> stakeholder whether 16.2% against 15.7% is a real gap. The memo already calls them nearly tied.
>
> Three, label more of the frame. 26.2% is enough for issuer-level shares, but small issuers and
> single months are thin.
>
> Four, fix the weak class. Detect credit-repair templates by rule before the LLM, and re-test
> RC-12 on dev.
>
> Five, the dashboard. Chart the issue-vs-root-cause crosstab, which exists as a mart but isn't on
> a page, and update one page title that shows "+94%" without "estimated".
>
> Six, with an issuer's own data, the memo's success metrics become measurable: complaints per
> 1,000 disputes, denied fraud claims later reversed.
>
> What I wouldn't change: the decision register, the single-look test rule and the reconciliation.
> Those are why I can defend every number.
>
> I'd also put a person back into the taxonomy. The reading-pack notes that the categories were
> drafted from were written by Claude at my instruction (D-23). A domain expert, someone who has
> worked a dispute queue, reviewing the definitions would catch distinctions an AI would miss.

**Numbers:** 26.2% label coverage (`marts_summary.json`); 16.2% vs 15.7% (`memo_numbers.json`).

**Follow-ups:** "Which one first, and why?" The human benchmark, because every other number
depends on label quality.

---

### 20. What's the weakest part of this analysis, and how would you defend the recommendations anyway?

**Testing:** judgement under uncertainty, without getting defensive.

**Answer script**

> The weakest part is label validity. The reference set is mostly AI-written, so 0.75 macro-F1 is
> agreement between two models, not accuracy against a person. Second, complaints are one-sided and
> unverified, and there are no account counts, so I can't say any issuer is worse per customer.
> Third, the root-cause shares are sample estimates without their own confidence intervals.
>
> Here's why the top recommendation still stands. It doesn't rest on one number.
>
> The dispute finding is confirmed three ways. The labelled estimate says merchant disputes grew
> 94.4%. An exact CFPB count that uses no AI labels at all, the unresolved-purchase-dispute sub-issue, grew 84.7%,
> from 11,541 to 21,314. And the estimate rose at all ten large issuers. Two
> different methods, the same direction, and both more than double the 37.6% growth of all complaints.
>
> It's also the root cause with the best label quality: test F1 0.9 for merchant disputes and 0.8889 for
> fraud claims. The two recommendations that lead are the ones the classifier is most reliable on.
>
> Where the evidence is weaker, I said so. Customer-service failures are slightly bigger than
> fees, but I ranked fees third because the customer-service labels are less reliable. I called the January
> spike a broad surge rather than inventing a driver. And the memo says plainly that the fixes'
> effect hasn't been tested, and gives a success metric so the issuer can test them.
>
> So I'd present it as: strong evidence on where the problem is growing, a reasonable hypothesis
> on the fix, and a clear way to find out if I'm wrong.
>
> And the scope limits are stated, not hidden. It covers the US only. Only consumers who agreed to publish
> have a narrative. Some narratives are credit-repair templates, which I measured and named rather
> than deleted (D-34). The credit bureaus are reported separately. Each of those is in the memo's
> limits section, so the reader knows what the evidence covers before acting on it.

**Numbers:** 94.4% est.; 84.7% exact (11,541 → 21,314); 10 of 10; 37.6% (`memo_numbers.json`);
F1 0.9 / 0.8889 (`validation_v2_test_test-b40.json`).

**Follow-ups:** "If the human benchmark came back at 0.6, would you change the memo?" I'd
re-check the dispute and fraud classes specifically. The exact-count cross-check would still
hold for disputes.

---

## Numbers cheat sheet

| What | Value | Source |
|---|---|---|
| Window | Jul 2024 – Jun 2026, 24 months | D-20 |
| Complaints (issuer / bureau / total) | 142,308 / 37,213 / 179,521 | `marts_summary.json` |
| Narratives / labelled / coverage | 76,431 / 20,063 / 26.2% | `marts_summary.json` |
| Top root causes (share, est.) | disputes 16.2%, fraud 15.7%, service 11.5%, payments 11.4%, fees 11.4% | `memo_numbers.json` |
| Growth, last 12 vs prior 12 | all issuer complaints +37.6% (exact); disputes +94.4% (est.); dispute sub-issue +84.7% (exact) | `memo_numbers.json` |
| Spike | Jan 2025: 6,330, +1,544, +32.3% | `spike_rca.json` |
| Test (n = 120) | accuracy 0.7833, macro-F1 0.7529, κ 0.7522 | `validation_v2_test_test-b40.json` |
| Baseline (issue field) | accuracy 0.45, macro-F1 0.2519 | same |
| Second model / run-to-run | 0.775 (κ 0.7391) / 0.9125 (κ 0.8997) | `second_opinion_v2_test.json`, `validation_v1_dev_dev-b40-r1.json` |
| Benchmark (largest gap) | American Express rewards 17.7% vs 5.9%, index 3.01 | `memo_numbers.json` `benchmark_top_gaps` |
| LLM usage | 575 production requests, 9,615,726 tokens; 821 / 9,978,222 in total; ₹0 | `llm_runs.csv` |
| Dashboard | 29 DAX measures; 3 pages + a hidden drill-through page | `_Measures.tmdl`, `powerbi/pbip/cardcause.Report/definition/pages/` |
