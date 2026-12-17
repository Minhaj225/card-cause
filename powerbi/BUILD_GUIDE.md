# BUILD_GUIDE.md: building cardcause.pbix on Windows

Follow the steps in order. Menu names can shift a little between monthly Power BI Desktop releases.
If one has moved, note it in `WINDOWS_NOTES.md` and carry on. You don't need to sign in to Power BI.

**Shortcut:** `powerbi/pbip/cardcause.pbip` is this report already built by `pbip/build_pbip.py`. Clone
to `C:\card-cause`, open it, **Refresh**, and save as `powerbi\cardcause.pbix`. Follow the steps below
to build it by hand instead.

**You need:** Power BI Desktop (Microsoft Store), Git for Windows, about 1 GB free.

## 1. Get the files

1. Open **Git Bash** and run:
   ```
   git clone https://github.com/Minhaj225/card-cause.git /c/card-cause
   ```
   A browser window asks you to sign in to GitHub. If the folder is already there:
   `cd /c/card-cause && git pull`.
2. Use exactly `C:\card-cause`. The .pbix stores the full path of its data files, and the repo goes
   public later, so a folder under `C:\Users\<your name>` would show your Windows user name.
3. Check that `C:\card-cause\powerbi\exports` has five `.parquet` files.

## 2. New report: options and theme

1. Open Power BI Desktop → **Blank report**.
2. **File → Options and settings → Options → Current file → Data Load**:
   - under *Relationships*, untick **Autodetect new relationships after data is loaded**;
   - under *Time intelligence*, untick **Auto date/time**. Then **OK**.
3. **View → Themes** (small arrow) **→ Browse for themes** → `C:\card-cause\powerbi\theme.json`.
4. **File → Save as** → `C:\card-cause\powerbi\cardcause.pbix`.

## 3. Load the data and build the model

1. **Home → Get data → More… → Parquet → Connect**. In the URL box type
   `C:\card-cause\powerbi\exports\dim_date.parquet` → **OK** → **Load**.
2. Repeat for `dim_stream.parquet`, `dim_company.parquet`, `dim_root_cause.parquet` and
   `fact_complaint.parquet`. Each table must have the same name as its file, without `.parquet`. If
   one is called something else (such as "Query1"), rename it in the Data pane.
3. Check the row counts in **Table view** (bottom left) against `reports/metrics/powerbi_export.json`
   → `files`.
4. **Relationships.** Open **Model view** → **Home → Manage relationships**. Delete any that exist,
   then use **New relationship** to add these four. Each one is *Many to one (\*:1)* from
   `fact_complaint`, cross-filter **Single**, **active** ticked:

   | fact_complaint column | Other table and column |
   |---|---|
   | date_key | dim_date, date_key |
   | stream_key | dim_stream, stream_key |
   | company_key | dim_company, company_key |
   | root_cause_key | dim_root_cause, root_cause_key |

5. **Date table.** Select `dim_date` in the Data pane → **Table tools → Mark as date table** → switch
   it on → column **date** → **Save**.
6. **Sort orders.** Select the column, then **Column tools → Sort by column**:

   | Column | Sort by |
   |---|---|
   | dim_date[month_name] | month_num |
   | dim_root_cause[short_label] | sort_order |
   | dim_root_cause[root_cause] | sort_order |
   | dim_company[company_short] | company_key |
   | dim_stream[stream_label] | stream_key |

7. **Stop Power BI adding up IDs.** Select `fact_complaint[complaint_id]` → **Column tools →
   Summarization → Don't summarize**. Do the same for `dim_date[year]` and `dim_company[volume_rank]`.
8. **Month format.** Select `dim_date[month_start]` → **Column tools → Format** → type `mmm yyyy`.

## 4. Create all the measures in one paste

1. **Home → Enter data** → name the table `_Measures` → **Load**. (The one empty column is fine.)
2. Open **DAX query view** (left edge) → new query tab → delete any text in it.
3. Open `C:\card-cause\powerbi\measures.dax` in Notepad, **Ctrl+A**, **Ctrl+C**, and paste it in.
4. Press **Run**. The result grid shows the headline sentence. If you see an error, copy its text into
   `WINDOWS_NOTES.md`: these measures could not be run on Fedora, so this is their first real test.
5. Click **Update model with changes** above the query → confirm. All measures appear under
   `_Measures`.
6. In the Data pane, right-click the empty `Column1` in `_Measures` → **Delete from model**.

If the button is missing, make each measure by hand: right-click `_Measures` → **New measure**, then
paste `Name = expression` (the part after `MEASURE _Measures[...] =`).

## 5. Formats and hidden fields

1. In **Model view**, Ctrl+click the measures in each group, then set the format in **Properties →
   Formatting**:

   | Format | Measures |
   |---|---|
   | Whole number, thousands separator on | Complaints, Complaints (Full Months), Issuer Complaints, Bureau Complaints, Labelled Narratives, Complaints PM, Complaints PY, MoM Change, Untimely Complaints, Spike Marker |
   | Percentage, 1 decimal | MoM %, YoY %, MoM % (Latest Month), YoY % (Last 12 Months), Root Cause Share %, Peer Share %, Top 3 Share %, Timely Response %, Monetary Relief % |
   | Decimal number, 2 decimals | Share Index vs Peers |

2. Hide these in report view (the eye icon next to the field): every column ending in `_key` in all
   tables, `dim_date[month_num]`, `dim_date[is_full_month]`, `dim_root_cause[sort_order]`,
   `fact_complaint[sample_weight]`.
3. **Ctrl+S.**

## 6. Reconcile before drawing anything

Run the query in `RECONCILE.md` and write the results in `WINDOWS_NOTES.md`. If a number is wrong,
check the four relationships and the date table first. Don't change a measure to force a match.

## 7. Page 1: Executive summary

Set each visual's size and position in **Format → General → Properties**. The canvas is 1280 × 720.
Rename the page `Executive summary`.

The Fluent2 default theme adds an automatic subtitle ("X by Y") to every chart and draws smooth
lines. On every chart in steps 7 to 9, turn off *General → Title → Subtitle* and set the line type to
**Straight**.

| # | Visual | Fields | X, Y, W, H |
|---|---|---|---|
| 1 | Card | `Headline` | 20, 16, 1240, 76 |
| 2 | Slicer (stream) | `dim_stream[stream_label]` | 20, 104, 280, 60 |
| 3 | Slicer (months) | `dim_date[month_start]` | 316, 104, 420, 60 |
| 4 | Slicer (peer group) | `dim_company[peer_group]` | 752, 104, 508, 60 |
| 5 | Card | `Complaints` | 20, 176, 298, 92 |
| 6 | Card | `MoM % (Latest Month)` | 334, 176, 298, 92 |
| 7 | Card | `YoY % (Last 12 Months)` | 648, 176, 298, 92 |
| 8 | Card | `Timely Response %` | 962, 176, 298, 92 |
| 9 | Line chart | X `dim_date[month_start]`; Y `Issuer Complaints`, `Bureau Complaints`, `Spike Marker` | 20, 280, 730, 378 |
| 10 | Clustered bar chart | Y `dim_root_cause[short_label]`; X `Root Cause Share %` | 766, 280, 494, 378 |
| 11 | Text box | Footnote, below | 20, 668, 1240, 40 |

Settings:

1. **Headline card:** callout value 16 pt, text wrap on, category label off; padding top and
   bottom 4, *Source spacing* off. A smaller card cuts off the second line of the headline.
2. **Stream slicer:** *Slicer settings → Options → Style* **Tile**; *Selection* → **Single select** on.
   Click **Card issuers**. The report opens with whatever is selected when you save, so this is the
   default view.
3. **Month slicer:** style **Between**.
4. **Peer-group slicer:** style **Tile**. In the Filters pane, under *Filters on this visual*, untick
   **Credit bureaus** (the stream slicer already covers it).
5. **Display units:** set **None** on cards 5 to 8, so you see the full number and not "142K".
6. **Line chart:**
   - X axis type **Continuous**, both axis titles off, legend on top.
   - *Lines → Series:* Issuer Complaints `#257DE0`; Bureau Complaints `#A6A6A6`; Spike Marker `#F47230`.
   - *Markers:* on for **Spike Marker** only, size 9. *Data labels:* on for **Spike Marker** only.
   - Right-click each field in the *Y-axis* well → **Rename for this visual**: `Card issuers`,
     `Credit bureaus`, `Spike month`.
   - *General → Title →* **fx** → Format style **Field value** → `Spike Note`.
7. **Bar chart:**
   - *Y axis → Title* off; *X axis* off; *Data labels* on.
   - *Bars → Color →* **fx** → Format style **Field value** → `dim_root_cause[colour]` (First).
   - Visual menu **… → Sort axis →** `Root Cause Share %`, **Sort descending**.
   - *General → Title →* **fx** → Field value → `Title Mix`.
8. **Footnote text:** `Volumes are exact counts of CFPB credit-card complaints. Root-cause shares and
   response rates are estimates from a labelled sample of narratives. Complaints are unverified, and
   some are repeated template letters. The three credit bureaus are shown separately because they
   don't issue cards.`

## 8. Page 2: Root-cause drilldown

Add a page named `Root-cause drilldown`. *Format page → Canvas settings → Type* **Custom**, width 1280,
height 1080.

| # | Visual | Fields | X, Y, W, H |
|---|---|---|---|
| 1 | Slicer (stream) | copy from page 1 and choose **Sync** | 20, 16, 280, 60 |
| 2 | Slicer (months) | copy from page 1 and choose **Sync** | 316, 16, 420, 60 |
| 3 | Matrix | Rows `dim_root_cause[short_label]`; Columns `dim_date[year_month]`; Values `Root Cause Share %` | 20, 88, 1240, 270 |
| 4 | Line chart (small multiples) | X `dim_date[month_start]`; Y `Complaints`; Small multiples `dim_root_cause[short_label]` | 20, 370, 610, 330 |
| 5 | Table | `dim_root_cause[short_label]`, `Complaints`, `Timely Response %`, `Untimely Complaints`, `Monetary Relief %`, `Labelled Narratives` | 646, 370, 614, 330 |
| 6 | Matrix (heatmap) | Rows `fact_complaint[issue]`; Columns `dim_root_cause[short_label]`; Values `Root Cause Share %` | 20, 712, 1240, 310 |
| 7 | Text box | `Estimates from labelled narratives. Cells with few labelled narratives are noisy.` | 20, 1032, 1240, 32 |

Settings:

1. **Matrix 3:** row and column subtotals off; text size 8. *Cell elements → Background color* on →
   **fx** → Format style **Gradient**, based on `Root Cause Share %`, minimum `#F2F7FE`, maximum
   `#519CED`. Title **fx** → `Title Growth`.
2. **Small multiples:** grid 2 rows × 5 columns, line colour `#257DE0` for all (each panel is named, so
   it doesn't need its own colour). Title: `Monthly complaints by root cause`.
3. **Table:** sort by `Untimely Complaints`, descending. Title **fx** → `Title Outcomes`.
4. **Heatmap 6:** column subtotals off, row subtotals off, same gradient as matrix 3.
   Title: `What each CFPB issue hides: root-cause share within the issue`.

### Drill-through page

1. Add a page named `Sample complaints`. In *Build visual → Drill through*, add
   `dim_root_cause[short_label]` and `dim_company[company_short]`. A back button appears.
2. Add a **Table** (20, 88, 1240, 600): `fact_complaint[complaint_id]`, `dim_date[date]`,
   `fact_complaint[company_name]`, `fact_complaint[issue]`, `fact_complaint[evidence_span]`. If `date`
   shows as a hierarchy, open its menu and pick **date**.
3. *Filters on this page:* `fact_complaint[evidence_found]` is **True**, so only word-for-word quotes
   show.
4. Table title: `Sample complaints with the quote behind each label`.
5. Right-click the page tab → **Hide page**. Test it: on page 2, right-click a row in the table →
   **Drill through → Sample complaints**.

## 9. Page 3: Company benchmark

Add a page named `Company benchmark` (1280 × 720). *Filters on this page:* `dim_stream[stream]` is
**issuer**. Open **View → Sync slicers** and make sure the stream slicer is not synced to this page.

| # | Visual | Fields | X, Y, W, H |
|---|---|---|---|
| 1 | Slicer (company) | `dim_company[company_short]`, style **Dropdown** | 20, 16, 280, 60 |
| 2 | Slicer (months) | copy from page 1 and choose **Sync** | 316, 16, 420, 60 |
| 3 | Matrix | Rows `dim_company[company_short]`; Columns `dim_root_cause[short_label]`; Values `Root Cause Share %` | 20, 88, 1240, 330 |
| 4 | Scatter chart | Values `dim_company[company_short]`; X `Complaints`; Y `Timely Response %` | 20, 430, 760, 270 |
| 5 | Text box | Note, below | 796, 430, 464, 270 |

Settings:

1. **Company slicer:** in its visual filters, untick **Credit bureaus**.
2. **Matrix:** row and column subtotals off. *Cell elements → Background color* → **fx** →
   **Gradient**, based on `Share Index vs Peers`, tick **Add a middle color**:

   | Point | Type | Value | Colour |
   |---|---|---|---|
   | Minimum | Custom | 0 | `#84B9F3` |
   | Center | Custom | 1 | `#EFEFEF` |
   | Maximum | Custom | 2 | `#F5A3A3` |

   Title **fx** → `Title Benchmark`.
3. **Scatter:** category labels on, legend off, marker colour `#257DE0`, size 8. Don't start the Y axis
   at 0: nearly all responses are timely, so the points would overlap.
   Title: `Complaint volume and timely response by issuer`.
4. **Note text:** `How to read this: each cell is the share of a company's complaints with that root
   cause. Red means above the share for all issuers together, blue means below. More complaints
   doesn't mean worse service: the data has no customer or account counts, so larger issuers get more
   complaints. "All other issuers" pools every issuer outside the top ten.`

## 10. Finish

1. Go through the cards in `RECONCILE.md` and finish `WINDOWS_NOTES.md`.
2. On page 1, check that **Card issuers** is selected and the other slicers are clear. Stay on page 1
   and press **Ctrl+S**.
3. Commit and push from Git Bash:
   ```
   cd /c/card-cause
   git add powerbi/cardcause.pbix powerbi/WINDOWS_NOTES.md
   git commit -m "Day 5B: Power BI report built; reconciliation notes"
   git push
   ```
   If git asks who you are, set `git config user.name` and `git config user.email` first.
4. Switch back to Fedora.
