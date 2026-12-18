# WINDOWS_NOTES.md

Minhaj fills this in on Windows. Claude Code reads it at the start of the next Fedora session.

Date: 2026-12-17
Power BI Desktop version (File → About): 2.161.851.0 (Microsoft Store)

Built by Claude Code on Windows. Minhaj asked it to follow BUILD_GUIDE.md through step 10.

## Reconciliation (RECONCILE.md)

Ran the RECONCILE.md query in DAX query view (it is saved in the .pbix as the tab "Query 2"),
with the stream slicer on Card issuers.

| # | Power BI shows | Match? (yes / no) |
|---|---|---|
| 1 | issuer 142,308 · bureau 37,213 | yes |
| 2 | spike MoM 32.3% · change +1,544 | yes |
| 3 | Merchant or partner dispute/refund mishandled · 16.23% | yes |
| 4 | timely 98.83% · untimely 271 | yes |
| 5 | index 1.44 | yes |
| Cards on page 1 | Complaints 142,308 · MoM % (Latest Month) -3.5% · YoY % (Last 12 Months) 37.6% · Headline: "Merchant or partner dispute/refund mishandled is the top root cause at 16.2% of complaints about card issuers (Jul 2024 – Jun 2026), followed by Unauthorized-charge or fraud claim mishandled at 15.7%." | yes |
| Headline changes with the stream slicer | yes. Credit bureaus gives "Identity theft or account opened without consent is the top root cause at 39.2% … followed by Customer-service, communication or account-records failure at 26.8%". Saved with Card issuers selected. | yes |

Other checks:

- Step 3 row counts match `reports/metrics/powerbi_export.json`: dim_date 730, dim_stream 2,
  dim_company 12, dim_root_cause 10, fact_complaint 20,063.
- Exactly four relationships (`INFO.VIEW.RELATIONSHIPS()`): each from fact_complaint, many to one,
  single direction, active. Autodetect relationships and Auto date/time are off for the file.
- Step 4: `measures.dax` ran in DAX query view with **no errors** (it returned the headline), and
  "Update model with changes" showed 0. So the 29 model measures are the same as the file. It is
  saved in the .pbix as the tab "Query 1".
- Drill-through tested: on page 2, right-click a table row → Drill through → Sample complaints opens the
  page filtered to that root cause, with the stream filter kept and only `evidence_found = True` rows.
- The page 3 company slicer doesn't list Credit bureaus. The page 3 matrix shows issuers only.

## Steps in BUILD_GUIDE.md that were wrong or unclear

- **Step 1, folder.** The repo was cloned to `C:\card-cause`, not `C:\cardcause`. That path still has
  no Windows user name. The .pbix reads its data from `C:\card-cause\powerbi\exports\*.parquet`, and
  a search of the unpacked .pbix found no user name (the compressed DataModel can't be searched this
  way). Update the guide if the name matters.
- **Step 7, headline card (64 high, 16 pt).** Two lines at 16 pt don't fit in 64 px. The card cuts the
  text with "…", so the runner-up root cause (the RECONCILE check) doesn't show. Text wrap is on by
  default and doesn't help. Fixed by making the card **76** high, with padding top/bottom 4 and
  *Source spacing* off. To keep the 720 canvas, everything below moved: slicers y 104, KPI cards
  y 176, line and bar charts y 280 with height **378** (was 390). The footnote is unchanged.
- **New default theme.** This Desktop uses the base theme Fluent2-CY26SU12, which turns on an
  automatic subtitle on every chart ("X by Y") and draws smooth lines. I turned the subtitles off and
  set the lines to straight. The guide doesn't mention either.
- **Locale.** This PC uses the en-IN region, so Desktop shows numbers as 1,42,308 and slicer dates
  as dd-mm-yyyy. The model culture is en-US, the DAX `FORMAT` results are 142,308, and viewers see
  their own locale. The number is the same, so this is only a display difference.

## Changes I made that the guide doesn't mention

- **How it was built.** Clicking every step was replaced by writing the report as a Power BI Project
  (PBIP): `powerbi/pbip/build_pbip.py` writes the TMDL model and the PBIR pages from the guide's
  tables. The measures are parsed from `measures.dax`, so it stays the single source. Desktop then
  opened the project, loaded the data, passed the checks above, and was saved as
  `powerbi/cardcause.pbix`. `powerbi/pbip/` is committed (its data cache and per-machine
  settings are git-ignored). Ruff wasn't available on Windows, so lint `build_pbip.py` on Fedora. To rebuild:
  `python powerbi/pbip/build_pbip.py`, open `cardcause.pbip`, Refresh, then save as .pbix.
- `dim_date[date]` format is `yyyy-mm-dd`, so the drill-through table shows short dates.
- Drill-through table: `evidence_span` wraps its text.
- Page 2 (1280 × 1080) uses *Fit to width* page view, so it scrolls rather than shrinking.
- Measures carry the `measures.dax` comments as descriptions (hover text in the Data pane).
- The two DAX query tabs (measures.dax run and reconciliation) are saved in the .pbix.
- Not set (so Desktop defaults apply): the line-chart axis/marker style beyond what the guide lists,
  scatter marker size (8 was requested; the property may not have taken), and the scatter Y axis
  (auto range, which doesn't start at 0, as the guide asks).

## Day 6 part B (2026-12-18, Windows)

- **Regional format** set to English (United States) (`Set-Culture en-US`) for the screenshots and the
  video; cards now show 142,308. Change it back to en-IN after the video.
- **Refresh:** done. RECONCILE "Query 2" re-run: all 9 rows match (142,308; 37,213; 32.3%; +1,544;
  Merchant or partner dispute/refund mishandled; 16.23%; 98.83%; 271; 1.44). Page 1 cards: 142,308,
  -3.5%, 37.6%, 99.0%.
- **Page 1 spike marker:** the orange January 2025 marker (6.3K) was already showing; no change needed.
- **Sample complaints page:** the leftover filter was on the drill-through field `short_label`
  ("is Service / records failure"), not in the Filters pane. Cleared to "is (All)"; the drill-through
  field itself is kept. Saved on page 1 with Card issuers selected.
- **Screenshots** (`docs/screenshots/01–04`): captured from the Power BI window itself (Windows
  PrintWindow), cropped to the report, one note and one arrow each. Every number in a note matches the
  report and its source. One wording change: note 03 says **37.6%** for all issuer complaints, the value
  the page 1 card shows (memo_numbers.json `exact_counts.yoy_l12m_pct` 0.3759), instead of the
  checklist's rounded "38%". For 04 the page 3 matrix was scrolled sideways so the Rewards column shows
  (American Express 17.7%; title "3.0x"); the scroll position isn't saved.
- Note for the memo/README: the "+94%" dispute growth is the RC-02 estimate (memo_numbers.json
  `root_causes.RC-02.yoy_l12m_pct` 0.944). The exact CFPB sub-issue count grew 84.7%
  (`exact_counts.dispute_yoy_l12m_pct`); the memo shows it as +85%. The memo also writes the all-issuer
  growth as 38% while the dashboard shows 37.6%; check on Fedora whether that rounding is OK under the
  "never round" rule.
- **Video:** https://youtu.be/-p5VjaN2WKc (YouTube, Unlisted)
