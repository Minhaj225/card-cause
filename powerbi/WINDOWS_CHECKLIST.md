# Windows checklist: Day 6 part B

## 1. Before opening Power BI

1. `cd /c/card-cause && git pull`
2. Numbers currently show as 1,42,308 because Windows uses the Indian format. For the screenshots and the
   video, set **Settings → Time & language → Language & region → Regional format** to
   **English (United States)**. Change it back afterwards.

## 2. Refresh and fix (`powerbi/cardcause.pbix`)

1. **Home → Refresh.** The data files didn't change, so every number should stay the same.
2. Re-check `RECONCILE.md` (DAX query view, tab "Query 2") and the four cards on page 1.
3. **Page 1 line chart:** is there an orange marker at January 2025? If not: *Format visual → Markers →
   Series: Spike month → Show* on, size 9.
4. **Sample complaints page** (hidden): in the Filters pane, clear the leftover "Service / records failure"
   filter on `short_label`.
5. Go to page 1, stream slicer on **Card issuers**, other slicers clear, then **Ctrl+S**.

## 3. Screenshots → `docs/screenshots/`

Use **Win+Shift+S** and crop to the report page, so no file path or account name shows. Add the note with
Paint or Snipping Tool: one short text and one arrow.

| File | Page | Note to add | Point at |
|---|---|---|---|
| `01_executive_summary.png` | 1 | Merchant disputes lead at 16.2%, just ahead of fraud claims at 15.7% | top two bars |
| `02_spike.png` | 1, line chart only | January 2025: +32.3% in a month, back to about the December level in February | orange marker |
| `03_drilldown.png` | 2, top half | Dispute complaints up 94% in 12 months, against 38% for all issuer complaints | merchant-dispute row |
| `04_benchmark.png` | 3 | Red = above all issuers together. American Express: rewards complaints at 3× the overall share | Amex × rewards cell |

Sources: memo_numbers.json (`root_causes`, `exact_counts`), spike_rca.json (`spike.mom_pct`,
`artifact_checks.next_month_vs_before_pct`), and mart.company_root_cause over all months (Amex × RC-07:
17.65% vs 5.86%, index 3.01). If the report shows a different number, don't add the note; write it in
`WINDOWS_NOTES.md`.

## 4. Video

1. Read `docs/VIDEO_SCRIPT.md` aloud once with a timer. Aim for two minutes.
2. In OBS use **Window Capture**, not Display Capture, so notifications and other windows stay out.
3. Upload to YouTube as **Unlisted**. The channel name is visible to anyone with the link.
4. Paste the link in `WINDOWS_NOTES.md`.

## 5. Commit, push, go back to Fedora

Add a dated "Day 6 part B" section to `WINDOWS_NOTES.md` (reconciliation result, marker, video link), then:

```
cd /c/card-cause
git add powerbi/cardcause.pbix powerbi/WINDOWS_NOTES.md docs/screenshots
git commit -m "Day 6B: final .pbix, screenshots, video link"
git push
```

Switch back to Fedora when the push is done. Day 7 runs there.
