# EDGAR URL cheat sheet

Quick reference for the URL patterns the skill uses. Memorize the conventions
because the leading-zero handling is inconsistent across paths and it's the
single most common typo.

## Filings list (server-rendered HTML — get_page_text works)

```
https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={CIK_10_DIGIT_PADDED}&type=13F-HR&dateb=&owner=include&count=10
```

- `CIK` is the 10-digit zero-padded form, e.g. `0001103804`
- `type=13F-HR` filters to holdings reports. Use `13F-HR%2F` or just leave `type=13F` to include amendments (`13F-HR/A`) and notices (`13F-NT`)
- `count` accepts up to 100 (`count=100`)

## Filing index page (lists all docs in the filing)

```
https://www.sec.gov/Archives/edgar/data/{CIK_NO_LEADING_ZEROS}/{ACCESSION_NO_DASHES}/
```

- CIK here drops leading zeros: `1103804` not `0001103804`
- Accession drops dashes: `000110380426000004` from `0001103804-26-000004`

Example: `/Archives/edgar/data/1103804/000110380426000004/`

The page lists:
- `primary_doc.xml` — cover page (always ~2KB)
- `{FILER}13F{DATE}.XML` — info table (~20–100KB, filer-specific naming)
- `*-index.html` — human-readable filing index
- `*.txt` — full filing concatenated

## Cover page XML

```
https://www.sec.gov/Archives/edgar/data/{CIK_NO_LEADING_ZEROS}/{ACCESSION_NO_DASHES}/primary_doc.xml
```

Standard schema across all 13F filers. Key fields:

```xml
<periodOfReport>03-31-2026</periodOfReport>
<filingManager>
  <name>VIKING GLOBAL INVESTORS LP</name>
  <address>...</address>
</filingManager>
<summaryPage>
  <otherIncludedManagersCount>0</otherIncludedManagersCount>
  <tableEntryTotal>77</tableEntryTotal>
  <tableValueTotal>35748670967</tableValueTotal>
  <isConfidentialOmitted>false</isConfidentialOmitted>
</summaryPage>
```

## Information table XML

Filename is **not predictable** — different filers use different conventions
(`MSFS13F{date}.XML`, `infotable.xml`, `form13fInfoTable.xml`, etc.). Always
read the directory listing first to get the actual filename.

Schema (namespaced — use `getElementsByTagNameNS('*', tag)`):

```xml
<informationTable xmlns="http://www.sec.gov/edgar/document/thirteenf/informationtable">
  <infoTable>
    <nameOfIssuer>VISA INC</nameOfIssuer>
    <titleOfClass>COM CL A</titleOfClass>
    <cusip>92826C839</cusip>
    <value>1912630634</value>
    <shrsOrPrnAmt>
      <sshPrnamt>6328185</sshPrnamt>
      <sshPrnamtType>SH</sshPrnamtType>
    </shrsOrPrnAmt>
    <putCall></putCall>
    <investmentDiscretion>SOLE</investmentDiscretion>
    <otherManager></otherManager>
    <votingAuthority>
      <Sole>6328185</Sole>
      <Shared>0</Shared>
      <None>0</None>
    </votingAuthority>
  </infoTable>
  <!-- ... repeated N times ... -->
</informationTable>
```

## 13F filing deadlines

- Q4: due February 14 (sometimes 15 if 14 falls on a weekend)
- Q1: due May 15 (sometimes 16)
- Q2: due August 14 (sometimes 15)
- Q3: due November 14 (sometimes 15)

If the run date is within ~2 weeks after one of these, the most recent filing
on EDGAR may not yet appear on 13f.info, whalewisdom, or other mirrors.

## Useful EDGAR endpoints (server-rendered, work via WebFetch when sec.gov is allowed)

| What | URL pattern |
| --- | --- |
| Company search by name | `/cgi-bin/browse-edgar?company={NAME}&CIK=&type=13F&owner=include&action=getcompany` |
| Filings by CIK | `/cgi-bin/browse-edgar?action=getcompany&CIK={CIK}&type={FORM}` |
| Filing index page | `/Archives/edgar/data/{CIK}/{ACC_NO_DASHES}/{ACC_WITH_DASHES}-index.html` |
| Filing directory listing | `/Archives/edgar/data/{CIK}/{ACC_NO_DASHES}/` |
| Full submission text | `/Archives/edgar/data/{CIK}/{ACC_NO_DASHES}/{ACC_WITH_DASHES}.txt` |
| Latest filings RSS | `/cgi-bin/browse-edgar?action=getcurrent&type=13F-HR&output=atom` |

## SEC User-Agent requirement

When fetching from sec.gov directly (curl, requests, etc.), the SEC requires a
User-Agent header with a name and contact email, e.g. `Your Name your@email.com`.
Without it, requests get rejected. Browsers and Claude in Chrome handle this
automatically. Important if/when the Cowork sandbox allowlists sec.gov.
