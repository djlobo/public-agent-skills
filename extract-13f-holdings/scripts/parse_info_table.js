// parse_info_table.js
//
// Runs in the page context of a 13F-HR information table XML page on EDGAR.
// Paste into Claude in Chrome's javascript_tool after navigating to the
// info table URL, e.g.:
//   https://www.sec.gov/Archives/edgar/data/{CIK}/{ACC}/{FILER}13F{DATE}.XML
//
// Why this exists:
//   - Chrome's built-in XML viewer wraps the source in pretty-print DOM,
//     so document.documentElement.outerHTML is NOT the raw XML.
//     We re-fetch via fetch(location.href) to get raw bytes.
//   - The XML uses a namespace; getElementsByTagNameNS('*', tag) ignores it.
//   - javascript_tool blocks large/encoded blobs and truncates output ~1KB.
//     So we parse in-browser, stash the result on window, and let the caller
//     retrieve compact CSV slices via subsequent calls.
//
// After running, the caller pulls rows like:
//   window.__csvHeader
//   window.__csvLines.slice(0, 10).join('\n')
//   window.__csvLines.slice(10, 20).join('\n')
//   ...
// Each line is ~80 chars, so 10 lines fits comfortably under the truncation cap.

(async function () {
  const raw = await fetch(location.href).then(r => r.text());
  const parser = new DOMParser();
  const doc = parser.parseFromString(raw, 'application/xml');

  function txt(parent, tag) {
    const el = parent.getElementsByTagNameNS('*', tag)[0];
    return el ? el.textContent.trim() : '';
  }

  const rows = Array.from(doc.getElementsByTagNameNS('*', 'infoTable')).map(r => {
    const shrs = r.getElementsByTagNameNS('*', 'shrsOrPrnAmt')[0];
    const voting = r.getElementsByTagNameNS('*', 'votingAuthority')[0];
    return {
      nameOfIssuer: txt(r, 'nameOfIssuer'),
      titleOfClass: txt(r, 'titleOfClass'),
      cusip: txt(r, 'cusip'),
      figi: txt(r, 'figi'),
      value: txt(r, 'value'),
      shrsAmt: shrs ? txt(shrs, 'sshPrnamt') : '',
      shrsType: shrs ? txt(shrs, 'sshPrnamtType') : '',
      putCall: txt(r, 'putCall'),
      investmentDiscretion: txt(r, 'investmentDiscretion'),
      otherManager: txt(r, 'otherManager'),
      voteSole: voting ? txt(voting, 'Sole') : '',
      voteShared: voting ? txt(voting, 'Shared') : '',
      voteNone: voting ? txt(voting, 'None') : ''
    };
  });

  const cols = [
    'nameOfIssuer', 'titleOfClass', 'cusip', 'value',
    'shrsAmt', 'shrsType', 'putCall', 'investmentDiscretion',
    'voteSole', 'voteShared', 'voteNone'
  ];

  function esc(v) {
    v = String(v ?? '');
    return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
  }

  window.__rows = rows;
  window.__csvHeader = cols.join(',');
  window.__csvLines = rows.map(r => cols.map(c => esc(r[c])).join(','));

  return {
    count: rows.length,
    totalValue: rows.reduce((s, r) => s + Number(r.value || 0), 0),
    rawBytes: raw.length,
    sampleRow: rows[0],
    maxLineLen: Math.max(...window.__csvLines.map(l => l.length))
  };
})()
