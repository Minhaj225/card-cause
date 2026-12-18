# Mock interview: 20 questions (Day 7)

Answer each in 30–90 seconds, out loud or in writing, **without looking at the repo**. Claude
then flags weak answers: missing numbers, wrong numbers, or a claim the data doesn't support.
Model answers are in `docs/WALKTHROUGH.md`, `DECISIONS.md` and the README. Read them only after
answering.

## Business and framing
1. In one minute: what problem does CardCause solve, for whom, and what did you find?
2. Why should a complaints team care about root cause when the CFPB already gives an "issue" field?
3. Your top recommendation is the merchant-dispute process. Why that one first, and how would you measure whether it worked?
4. Why do you recommend funding the steady growth in disputes rather than the January 2025 spike?

## Data
5. Why did you use the FOIA narratives archive instead of the live CFPB database?
6. Why does your window end in June 2026, when the archive runs to August 2026?
7. Equifax, TransUnion and Experian appear under "Credit card". What did you do with them, and why?
8. Volumes come from all complaints, but root-cause shares come from narratives. Why split it that way, and what does the weighting do?

## Labelling and validation
9. Your reference labels were written by an AI. What does your 0.75 macro-F1 actually prove, and what doesn't it prove?
10. How did you stop the test set from leaking into prompt design?
11. The model ignores temperature. How are your labels reproducible?
12. Why batch 40 narratives per request instead of one? What did you check before deciding?
13. Which category is weakest, why, and what would you do about it?
14. How do you know the model isn't making up its evidence quotes?

## SQL, modelling and dashboard
15. Walk me through the star schema: what's the grain of the fact table and why?
16. How did you make sure the Power BI numbers match the SQL?
17. What does "Share Index vs Peers" mean, and what's the biggest gap you found?

## Engineering and judgement
18. The free quota ran out and the API returned 503s. How did the pipeline cope without losing work or spending money?
19. What would you do differently with two more weeks, or with a budget?
20. What's the weakest part of this analysis, and how would you defend the recommendations anyway?

---

## Answers and flags

| Q | Minhaj's answer (summary) | Flag (Claude) |
|---|---|---|
| 1 | | |
