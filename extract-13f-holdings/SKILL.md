---
name: extract-13f-holdings
description: Pull an institutional manager's 13F-HR position-level holdings from SEC EDGAR and deliver a clean spreadsheet — full standard 13F columns (issuer, CUSIP, value, shares, voting authority, etc.) plus % of portfolio. Use whenever the user asks for "13F", "13F-HR", "13F holdings", "institutional holdings", "fund holdings", "position-level data", or names a hedge fund / institutional manager (Viking Global, Tiger Global, Coatue, Bridgewater, Renaissance, Citadel, Two Sigma, Pershing Square, Greenlight, Third Point, Berkshire Hathaway, etc.) and wants their positions, top holdings, or quarterly portfolio. Also trigger on phrases like "what does {fund} own", "{fund}'s portfolio", "{fund}'s latest filing", "pull the latest 13F for X", "compare {fund} this quarter to last quarter", or any request for fund-level position data. This skill knows the EDGAR URL patterns by heart, handles the Cowork network blocks that hit sec.gov, and produces a finished xlsx with totals that reconcile to the SEC cover page exactly.
---

# extract-13f-holdings

## What this skill does

Pulls a single institutional manager's most recent (or any specified) Form 13F-HR filing from SEC EDGAR, parses the information table, and produces an Excel spreadsheet with the standard 13F columns plus % of portfolio. Verifies totals against the cover page so you know the data is intact.

The skill works end-to-end through Claude in Chrome when Cowork's network allowlist blocks `sec.gov` (which it does by default).

## Read this first — every run

Before touching anything, **read `LESSONS.md`** in this directory. It is the institutional memory of every blocker, workaround, and "weird thing the SEC does" that previous runs hit. It saves a lot of dead-end wandering.

When a run hits a *new* blocker that isn't in `LESSONS.md`, append a new entry at the end of the file before finishing the task. The format is documented at the top of `LESSONS.md`. This is how the skill gets sharper over time — if you skip this step, the next run rediscovers the same potholes.

## The workflow

### 1. Capture intent

Use `AskUserQuestion` early — even seemingly simple 13F requests have ambiguity:

- **Which entity?** Many managers file under multiple entities (e.g., "Viking Global Investors LP" vs. "Viking Global Performance LLC"). Default to the LP/main filer unless told otherwise.
- **Detail level?** Standard 13F columns / +ticker lookup from CUSIP / top-N summary.
- **Time scope?** Most recent / latest + prior quarter (for Q-over-Q comparison) / last 4 quarters.

Skip the question only when the user's prompt is already specific on all three.

### 2. Find the CIK

Web search: `"{Filer Name}" SEC EDGAR CIK 13F`. The CIK appears in the first 1–2 results virtually always. Format it as a 10-digit zero-padded number (e.g., `0001103804`). You'll use it stripped of leading zeros in the Archives URL path.

### 3. List recent filings

Server-rendered HTML — `get_page_text` returns the full filings table:

```
https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={CIK}&type=13F-HR&dateb=&owner=include&count=10
```

Pull the accession number, date filed, and reporting period for the filing(s) the user asked for.

### 4. Open the filing index

```
https://www.sec.gov/Archives/edgar/data/{CIK_no_leading_zeros}/{accession_no_dashes}/
```

For accession `0001103804-26-000004`, that's `/Archives/edgar/data/1103804/000110380426000004/`. The directory listing shows exactly two files that matter:

- `primary_doc.xml` — cover page (totals, filer info, signature, period of report)
- `{NAME}13F{date}.XML` — the information table with all positions (typically 30–60KB)

### 5. Read the cover page first

Always pull `primary_doc.xml` before the info table. It tells you four ground-truth numbers:

- `periodOfReport` — confirms which quarter you're reading
- `tableEntryTotal` — expected number of holdings
- `tableValueTotal` — expected sum in **dollars** (post-2023 13F amendment; pre-2023 filings used thousands — see LESSONS.md)
- `otherIncludedManagersCount` — non-zero means positions have `otherManager` references to map

Hold these as checksums for step 7.

### 6. Parse the information table in-browser

The XML has a fixed schema set by SEC. Use the parser in `scripts/parse_info_table.js` — it handles the namespace, the SH/PRN wrapper, and voting authority sub-elements correctly. Paste it into `javascript_tool` after navigating to the info table URL.

The parser stashes results on `window.__rows`, `window.__csvLines`, and `window.__csvHeader`, then returns `{count, totalValue}` for an immediate sanity check.

### 7. Verify against the cover page

Before doing anything else with the data:

- Row count must equal `tableEntryTotal` from the cover page
- Sum of `value` column must equal `tableValueTotal` **to the dollar**
- Quick sanity on units: post-2023 totals are usually 10–12 digits ($1B–$100B). If you see 7–9 digits for a major fund, you're probably looking at a pre-2023 filing in thousands.

If these don't tie out, stop and investigate — don't deliver bad data.

### 8. Pull CSV rows out of the browser

The `javascript_tool` truncates output around 1000 characters and blocks large or encoded blobs. The parser already produced compact CSV-format lines (~80 chars each), so pull them in slices of 10 rows per call, batched with `browser_batch`. For a typical 60–100 holding fund this is 6–10 calls — fast.

### 9. Build the spreadsheet

Use `scripts/build_xlsx.py`. It takes the raw CSV and emits a two-sheet workbook:

- **Summary** — filer info, CIK, accession, period, date filed, signatory, holding count, total value, source URLs, and a top-10 holdings block with formula-driven `% of Portfolio`
- **Holdings** — 12 standard columns, sorted by value descending, total row with SUM formulas, autofilter, frozen header

The script writes to a path you provide. After running, always run `recalc.py` from the xlsx skill to evaluate formulas and check for errors.

### 10. Present the file

Save the final xlsx to the workspace folder (not the outputs scratchpad) and present it via `present_files`. Don't write a long postamble — link the file and give the user the headline reconciliation (e.g., "77 rows, $35.7B, matches cover page exactly").

## Default spreadsheet columns

The Holdings sheet uses these 12 columns in this order. This is the convention — match it unless the user asks for something different.

1. Name of Issuer
2. Title of Class
3. CUSIP
4. Value ($)
5. % of Portfolio  *(formula: value / total)*
6. Shares/Principal Amount
7. SH/PRN Type
8. Put/Call
9. Investment Discretion
10. Voting Authority — Sole
11. Voting Authority — Shared
12. Voting Authority — None

Optional 13th column when the user asks for tickers: **Ticker** (mapped from CUSIP — best effort, gaps are normal especially for foreign listings, ADRs, and recent IPOs).

## Multi-fund / recurring runs

The skill is designed so a future caller can pull holdings for a set of funds on a schedule, not just one fund at a time.

The pattern, when you build it out:

- A `funds.json` config in the calling directory listing `{name, cik, alias}` for each tracked fund. See `references/funds.example.json`.
- Iterate the workflow over each entry, writing each fund's xlsx to a per-quarter subdirectory under `runs/`.
- For comparison runs, pull the prior quarter alongside and build a Q-over-Q diff sheet (new positions, exits, value changes).

This isn't built yet — leave it as a hook. When the user asks for the recurring/multi-fund case, point at this section, then implement.

## Common variations to be ready for

- **Restatements (13F-HR/A).** Filed when a manager corrects an earlier filing. Treat these as authoritative over the original. EDGAR's filings list shows them with type `13F-HR/A`. Two of Viking's 2021 filings were restated in 2022 — see how the underlying data shifted.
- **Confidential treatment.** Managers can request that certain positions be omitted from the public filing while they accumulate. `isConfidentialOmitted` on the cover page flags this — if `true`, the public information table is incomplete.
- **Multiple included managers.** When `otherIncludedManagersCount > 0`, positions have `otherManager` index references pointing into a list on the cover page. Pull that list if the user cares about attribution.
- **Pre-2023 filings.** Value column was in thousands ($000s). Post-2023, it's in dollars. The cover-page total in the same units tells you which.

## What good output looks like

A finished run delivers:

- An xlsx in the user's workspace folder, not in `outputs/`
- Total value in the Holdings sheet's total row exactly equals `tableValueTotal` from the cover page
- Zero formula errors after `recalc.py`
- A response under 5 sentences that includes the file link and the reconciliation headline

If LESSONS.md gained a new entry this run, briefly note that to the user too — "Logged a new workaround for X in LESSONS.md."
