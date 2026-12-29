(function () {
  const PAGE_SIZE = 50;
  let indexData = null;
  let journalsData = [];
  let filtered = [];
  let page = 0;
  const shardCache = new Map();

  const qInput = document.getElementById("q-input");
  const qClear = document.getElementById("q-clear");
  const ruleFilter = document.getElementById("rule-filter");
  const yearFilter = document.getElementById("year-filter");
  const sortSelect = document.getElementById("sort-select");
  const statusLine = document.getElementById("status-line");
  const exactBanner = document.getElementById("exact-banner");
  const papersTbody = document.getElementById("papers-tbody");
  const prevBtn = document.getElementById("prev-page");
  const nextBtn = document.getElementById("next-page");
  const pageInfo = document.getElementById("page-info");

  const jInput = document.getElementById("j-input");
  const jSort = document.getElementById("j-sort");
  const journalsTbody = document.getElementById("journals-tbody");

  const chkInput = document.getElementById("chk-input");
  const chkRun = document.getElementById("chk-run");
  const chkSample = document.getElementById("chk-sample");
  const chkClear = document.getElementById("chk-clear");
  const chkOutput = document.getElementById("chk-output");

  const modal = document.getElementById("detail-modal");
  const modalIds = document.getElementById("modal-ids");
  const modalTitle = document.getElementById("modal-title");
  const modalMeta = document.getElementById("modal-meta");
  const modalLinks = document.getElementById("modal-links");
  const modalBody = document.getElementById("modal-body");

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function md5hex(str) {
    function add(x, y) { return (x + y) & 0xffffffff; }
    function rol(n, c) { return (n << c) | (n >>> (32 - c)); }
    function cmn(q, a, b, x, s, t) { return add(rol(add(add(a, q), add(x, t)), s), b); }
    function ff(a, b, c, d, x, s, t) { return cmn((b & c) | (~b & d), a, b, x, s, t); }
    function gg(a, b, c, d, x, s, t) { return cmn((b & d) | (c & ~d), a, b, x, s, t); }
    function hh(a, b, c, d, x, s, t) { return cmn(b ^ c ^ d, a, b, x, s, t); }
    function ii(a, b, c, d, x, s, t) { return cmn(c ^ (b | ~d), a, b, x, s, t); }

    const bytes = new TextEncoder().encode(str);
    const n = bytes.length;
    const words = new Int32Array((((n + 8) >> 6) + 1) * 16);
    for (let i = 0; i < n; i++) words[i >> 2] |= bytes[i] << ((i % 4) * 8);
    words[n >> 2] |= 0x80 << ((n % 4) * 8);
    words[words.length - 2] = n * 8;

    let a = 1732584193, b = -271733879, c = -1732584194, d = 271733878;
    for (let i = 0; i < words.length; i += 16) {
      const oa = a, ob = b, oc = c, od = d;
      a = ff(a, b, c, d, words[i + 0], 7, -680876936);
      d = ff(d, a, b, c, words[i + 1], 12, -389564586);
      c = ff(c, d, a, b, words[i + 2], 17, 606105819);
      b = ff(b, c, d, a, words[i + 3], 22, -1044525330);
      a = ff(a, b, c, d, words[i + 4], 7, -176418897);
      d = ff(d, a, b, c, words[i + 5], 12, 1200080426);
      c = ff(c, d, a, b, words[i + 6], 17, -1473231341);
      b = ff(b, c, d, a, words[i + 7], 22, -45705983);
      a = ff(a, b, c, d, words[i + 8], 7, 1770035416);
      d = ff(d, a, b, c, words[i + 9], 12, -1958414417);
      c = ff(c, d, a, b, words[i + 10], 17, -42063);
      b = ff(b, c, d, a, words[i + 11], 22, -1990404162);
      a = ff(a, b, c, d, words[i + 12], 7, 1804603682);
      d = ff(d, a, b, c, words[i + 13], 12, -40341101);
      c = ff(c, d, a, b, words[i + 14], 17, -1502002290);
      b = ff(b, c, d, a, words[i + 15], 22, 1236535329);

      a = gg(a, b, c, d, words[i + 1], 5, -165796510);
      d = gg(d, a, b, c, words[i + 6], 9, -1069501632);
      c = gg(c, d, a, b, words[i + 11], 14, 643717713);
      b = gg(b, c, d, a, words[i + 0], 20, -373897302);
      a = gg(a, b, c, d, words[i + 5], 5, -701558691);
      d = gg(d, a, b, c, words[i + 10], 9, 38016083);
      c = gg(c, d, a, b, words[i + 15], 14, -660478335);
      b = gg(b, c, d, a, words[i + 4], 20, -405537848);
      a = gg(a, b, c, d, words[i + 9], 5, 568446438);
      d = gg(d, a, b, c, words[i + 14], 9, -1019803690);
      c = gg(c, d, a, b, words[i + 3], 14, -187363961);
      b = gg(b, c, d, a, words[i + 8], 20, 1163531501);
      a = gg(a, b, c, d, words[i + 13], 5, -1444681467);
      d = gg(d, a, b, c, words[i + 2], 9, -51403784);
      c = gg(c, d, a, b, words[i + 7], 14, 1735328473);
      b = gg(b, c, d, a, words[i + 12], 20, -1926607734);

      a = hh(a, b, c, d, words[i + 5], 4, -378558);
      d = hh(d, a, b, c, words[i + 8], 11, -2022574463);
      c = hh(c, d, a, b, words[i + 11], 16, 1839030562);
      b = hh(b, c, d, a, words[i + 14], 23, -35309556);
      a = hh(a, b, c, d, words[i + 1], 4, -1530992060);
      d = hh(d, a, b, c, words[i + 4], 11, 1272893353);
      c = hh(c, d, a, b, words[i + 7], 16, -155497632);
      b = hh(b, c, d, a, words[i + 10], 23, -1094730640);
      a = hh(a, b, c, d, words[i + 13], 4, 681279174);
      d = hh(d, a, b, c, words[i + 0], 11, -358537222);
      c = hh(c, d, a, b, words[i + 3], 16, -722521979);
      b = hh(b, c, d, a, words[i + 6], 23, 76029189);
      a = hh(a, b, c, d, words[i + 9], 4, -640364487);
      d = hh(d, a, b, c, words[i + 12], 11, -421815835);
      c = hh(c, d, a, b, words[i + 15], 16, 530742520);
      b = hh(b, c, d, a, words[i + 2], 23, -995338651);

      a = ii(a, b, c, d, words[i + 0], 6, -198630844);
      d = ii(d, a, b, c, words[i + 7], 10, 1126891415);
      c = ii(c, d, a, b, words[i + 14], 15, -1416354905);
      b = ii(b, c, d, a, words[i + 5], 21, -57434055);
      a = ii(a, b, c, d, words[i + 12], 6, 1700485571);
      d = ii(d, a, b, c, words[i + 3], 10, -1894986606);
      c = ii(c, d, a, b, words[i + 10], 15, -1051523);
      b = ii(b, c, d, a, words[i + 1], 21, -2054922799);
      a = ii(a, b, c, d, words[i + 8], 6, 1873313359);
      d = ii(d, a, b, c, words[i + 15], 10, -30611744);
      c = ii(c, d, a, b, words[i + 6], 15, -1560198380);
      b = ii(b, c, d, a, words[i + 13], 21, 1309151649);
      a = ii(a, b, c, d, words[i + 4], 6, -145523070);
      d = ii(d, a, b, c, words[i + 11], 10, -1120210379);
      c = ii(c, d, a, b, words[i + 2], 15, 718787259);
      b = ii(b, c, d, a, words[i + 9], 21, -343485551);

      a = add(a, oa); b = add(b, ob); c = add(c, oc); d = add(d, od);
    }
    return [a, b, c, d].map(function (v) {
      let out = "";
      for (let j = 0; j < 4; j++) out += ((v >>> (j * 8)) & 255).toString(16).padStart(2, "0");
      return out;
    }).join("");
  }

  function decodeFlags(mask) {
    const out = [];
    const vocab = indexData.flags;
    for (let i = 0; i < vocab.length; i++) {
      if (mask & (1 << i)) out.push(vocab[i]);
    }
    return out;
  }

  function normalizeQuery(raw) {
    return raw.trim().replace(/^https?:\/\/(dx\.)?doi\.org\//i, "").replace(/^doi:\s*/i, "");
  }

  function looksLikeExactId(q) {
    return /^10\.\d{4,9}\/\S+$/i.test(q) || /^PMC\d+$/i.test(q);
  }

  function applyFilters() {
    if (!indexData) return;
    const rawQ = normalizeQuery(qInput.value);
    const q = rawQ.toLowerCase();
    const ruleIdx = ruleFilter.value === "" ? -1 : parseInt(ruleFilter.value, 10);
    const ruleBit = ruleIdx >= 0 ? (1 << ruleIdx) : 0;
    const yr = yearFilter.value === "" ? 0 : parseInt(yearFilter.value, 10);
    const journals = indexData.journals;

    const out = [];
    const rows = indexData.rows;
    let exactMatch = null;
    for (let i = 0; i < rows.length; i++) {
      const r = rows[i];
      if (ruleBit && !(r[7] & ruleBit)) continue;
      if (yr && r[4] !== yr) continue;
      if (q) {
        const pmcL = r[0].toLowerCase();
        const doiL = r[1].toLowerCase();
        const pmidL = r[2].toLowerCase();
        const jL = journals[r[3]].toLowerCase();
        const tL = r[8].toLowerCase();
        if (pmcL === q || doiL === q) exactMatch = r;
        if (!pmcL.includes(q) && !doiL.includes(q) && !pmidL.includes(q) && !jL.includes(q) && !tL.includes(q)) continue;
      }
      out.push(r);
    }

    const mode = sortSelect.value;
    if (mode === "cites") out.sort((a, b) => (b[5] - a[5]) || (b[6] - a[6]));
    else if (mode === "errors") out.sort((a, b) => (b[6] - a[6]) || (b[5] - a[5]));
    else if (mode === "year_desc") out.sort((a, b) => (b[4] - a[4]) || (b[5] - a[5]));
    else if (mode === "year_asc") out.sort((a, b) => (a[4] - b[4]) || (b[5] - a[5]));

    filtered = out;
    page = 0;

    if (looksLikeExactId(rawQ)) {
      exactBanner.classList.remove("hidden", "found", "clear");
      if (exactMatch) {
        exactBanner.classList.add("found");
        exactBanner.innerHTML =
          "<strong>Algorithmic flag found:</strong> " + esc(exactMatch[0]) +
          (exactMatch[1] ? " (" + esc(exactMatch[1]) + ")" : "") +
          " has <strong>" + exactMatch[6] + "</strong> unverified algorithmic discrepancy tuple(s). Click the row below to inspect snippets and verify against PubMed Central.";
      } else {
        exactBanner.classList.add("clear");
        exactBanner.innerHTML =
          "<strong>Not listed in the 34,906-paper flagged registry:</strong> <code>" + esc(rawQ) +
          "</code> either passed all 16 checks with zero flags or was outside the 523,218-article Europe PMC open-access clinical sample (2016–2026).";
      }
    } else {
      exactBanner.classList.add("hidden");
    }

    renderPapers();
  }

  function renderPapers() {
    const total = filtered.length;
    const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    const start = page * PAGE_SIZE;
    const slice = filtered.slice(start, start + PAGE_SIZE);
    const journals = indexData.journals;

    statusLine.textContent = "Showing " + (total ? (start + 1).toLocaleString() : 0) + "–" +
      Math.min(start + PAGE_SIZE, total).toLocaleString() + " of " + total.toLocaleString() + " flagged articles.";

    const html = slice.map(function (r) {
      const flags = decodeFlags(r[7]).map(f => '<span class="tag">' + esc(f) + "</span>").join("");
      return '<tr data-pmc="' + esc(r[0]) + '">' +
        '<td class="mono"><div>' + esc(r[0]) + '</div><div class="paper-journal">' + esc(r[1] || "—") + "</div></td>" +
        '<td><div class="paper-title">' + esc(r[8]) + '</div><div class="paper-journal">' + esc(journals[r[3]]) + "</div></td>" +
        '<td class="num">' + r[4] + "</td>" +
        '<td class="num">' + r[5].toLocaleString() + "</td>" +
        '<td class="num"><strong>' + r[6] + "</strong></td>" +
        "<td>" + flags + "</td>" +
        "</tr>";
    }).join("");

    papersTbody.innerHTML = html || '<tr><td colspan="6" style="text-align:center;padding:24px;color:#566573;">No matching articles.</td></tr>';
    pageInfo.textContent = "Page " + (page + 1) + " of " + totalPages.toLocaleString();
    prevBtn.disabled = page <= 0;
    nextBtn.disabled = page + 1 >= totalPages;
  }

  function formatDiag(d) {
    if (!d || typeof d !== "object") return "";
    const parts = [];
    if (d.est_s != null && d.l_s != null && d.u_s != null) {
      parts.push("Reported: " + d.est_s + " (95% CI: " + d.l_s + " to " + d.u_s + ")");
    }
    if (d.auc != null && d.l != null && d.u != null) {
      parts.push("Reported AUC: " + d.auc + " (95% CI: " + d.l + " to " + d.u + ")");
    }
    if (d.geom != null && d.arith != null) {
      parts.push("Geometric mean sqrt(LU)=" + d.geom + " | Arithmetic midpoint (L+U)/2=" + d.arith);
    }
    if (d.p_val != null) {
      parts.push("Reported p" + (d.p_op ? " " + d.p_op + " " : "=") + d.p_val);
    }
    if (d.p_wald_min != null && d.p_wald_max != null) {
      parts.push("CI-implied Wald p range: [" + d.p_wald_min + ", " + d.p_wald_max + "]");
    }
    if (d.group_sum != null && d.total_count != null) {
      parts.push("Subgroup sum=" + d.group_sum + " vs reported column total=" + d.total_count);
    }
    if (d.pct_rep != null) {
      parts.push("Reported percentage=" + d.pct_rep + "%");
    }
    if (d.header) {
      parts.push("Header: " + d.header);
    }
    if (!parts.length) return JSON.stringify(d);
    return parts.join(" · ");
  }

  async function openPaper(pmc) {
    const row = indexData.rows.find(r => r[0] === pmc);
    if (!row) return;
    const journal = indexData.journals[row[3]];

    modalIds.textContent = row[0] + (row[1] ? " · DOI: " + row[1] : "") + (row[2] ? " · PMID: " + row[2] : "");
    modalTitle.textContent = row[8];
    modalMeta.textContent = journal + " (" + row[4] + ") · " + row[5].toLocaleString() + " citations · " + row[6] + " algorithmic flag(s)";

    const pmcUrl = "https://pmc.ncbi.nlm.nih.gov/articles/" + encodeURIComponent(row[0]) + "/";
    let linksHtml = '<a href="' + pmcUrl + '" target="_blank" rel="noopener">Verify directly on PubMed Central ↗</a>';
    if (row[1]) {
      linksHtml += '<a href="https://doi.org/' + encodeURIComponent(row[1]) + '" target="_blank" rel="noopener">Open DOI ↗</a>';
    }
    if (row[2]) {
      linksHtml += '<a href="https://pubmed.ncbi.nlm.nih.gov/' + encodeURIComponent(row[2]) + '/" target="_blank" rel="noopener">Open PubMed ↗</a>';
    }
    modalLinks.innerHTML = linksHtml;
    modalBody.innerHTML = "<p>Loading verbatim snippets...</p>";
    modal.classList.remove("hidden");

    const sh = md5hex(pmc).slice(0, 2);
    try {
      if (!shardCache.has(sh)) {
        const resp = await fetch("data/shards/" + sh + ".json");
        shardCache.set(sh, await resp.json());
      }
      const items = shardCache.get(sh)[pmc] || [];
      modalBody.innerHTML = items.map(function (it, idx) {
        const tags = it.f.map(f => '<span class="tag">' + esc(f) + "</span>").join("");
        return '<div class="finding-box">' +
          '<div><strong>#' + (idx + 1) + "</strong> " + tags + "</div>" +
          '<div class="finding-meta">Metric: ' + esc(it.m) + " · Source: " + esc(it.s) + "</div>" +
          '<div class="finding-snip">' + esc(it.q) + "</div>" +
          '<div class="finding-diag">' + esc(formatDiag(it.d)) + "</div>" +
          "</div>";
      }).join("");
    } catch (err) {
      modalBody.innerHTML = "<p>Could not load shard file. If opening locally from disk, serve this folder with <code>python -m http.server</code>.</p>";
    }
  }

  function renderJournals() {
    const q = jInput.value.trim().toLowerCase();
    const mode = jSort.value;
    let list = journalsData.filter(j => !q || j.journal.toLowerCase().includes(q));
    if (mode === "err_asc") list.sort((a, b) => a.ratio_errors_per_1k - b.ratio_errors_per_1k);
    else if (mode === "err_desc") list.sort((a, b) => b.ratio_errors_per_1k - a.ratio_errors_per_1k);
    else if (mode === "disc_desc") list.sort((a, b) => (b.z_discontinuity_ratio || 0) - (a.z_discontinuity_ratio || 0));
    else if (mode === "ratios_desc") list.sort((a, b) => b.extracted_ratios - a.extracted_ratios);

    journalsTbody.innerHTML = list.map(function (j, idx) {
      const rateCls = j.ratio_errors_per_1k <= 5 ? "rate-low" : (j.ratio_errors_per_1k >= 30 ? "rate-high" : "");
      const discStr = j.z_discontinuity_ratio == null ? "—" : j.z_discontinuity_ratio.toFixed(2) + "×";
      return '<tr data-journal="' + esc(j.journal) + '">' +
        '<td class="num">' + (idx + 1) + "</td>" +
        '<td><strong>' + esc(j.journal) + "</strong></td>" +
        '<td class="num">' + j.papers.toLocaleString() + "</td>" +
        '<td class="num">' + j.extracted_ratios.toLocaleString() + "</td>" +
        '<td class="num">' + j.ratios_per_paper.toFixed(2) + "</td>" +
        '<td class="num ' + rateCls + '">' + j.ratio_errors_per_1k.toFixed(2) + "</td>" +
        '<td class="num">' + discStr + "</td>" +
        '<td class="num">' + j.flagged_papers.toLocaleString() + " (" + j.flagged_pct.toFixed(1) + "%)</td>" +
        "</tr>";
    }).join("");
  }

  function decimalPlaces(s) {
    const idx = s.indexOf(".");
    return idx >= 0 ? s.length - idx - 1 : 0;
  }

  function erfcApprox(x) {
    const z = Math.abs(x);
    const t = 1 / (1 + 0.5 * z);
    const r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 +
      t * (-0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277)))))))));
    return x >= 0 ? r : 2 - r;
  }

  function runLiveChecker() {
    const txt = chkInput.value || "";
    const ratioRx = /\b(a?HR|a?OR|a?RR|IRR|SHR|hazard\s+ratio|odds\s+ratio|relative\s+risk)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:[\(\[,;]\s*(?:95%?\s*CI\s*[:=]?\s*)?)(\d+(?:\.\d+)?)\s*(?:[-–—~]|to|,)\s*(\d+(?:\.\d+)?)\s*[\)\]]?(?:[^.\n]{0,28}?\b[pP]\s*([<>=])\s*(\d+(?:\.\d+)?))?/gi;
    const items = [];
    let m;
    while ((m = ratioRx.exec(txt)) !== null) {
      const label = m[1];
      const estS = m[2], lS = m[3], uS = m[4];
      const pOp = m[5] || null, pS = m[6] || null;
      const est = parseFloat(estS), l = parseFloat(lS), u = parseFloat(uS);
      const pVal = pS != null ? parseFloat(pS) : null;
      const epsE = 0.5 * Math.pow(10, -decimalPlaces(estS));
      const epsL = 0.5 * Math.pow(10, -decimalPlaces(lS));
      const epsU = 0.5 * Math.pow(10, -decimalPlaces(uS));
      const flags = [];
      let detail = "";

      if (l - epsL > u + epsU) {
        flags.push("INVERTED_CI");
        detail = "Lower limit (" + lS + ") exceeds upper limit (" + uS + ").";
      } else if (est + epsE < l - epsL || est - epsE > u + epsU) {
        flags.push("OUT_OF_BOUNDS");
        detail = "Point estimate (" + estS + ") lies outside [" + lS + ", " + uS + "].";
      } else if (est > 0 && l > 0 && u > l) {
        const geom = Math.sqrt(l * u);
        const arith = 0.5 * (l + u);
        const logSpan = Math.log(u) - Math.log(l);
        if (logSpan > 0.05) {
          const dLeft = Math.abs(Math.log(est) - Math.log(l));
          const dRight = Math.abs(Math.log(u) - Math.log(est));
          const relAsym = Math.abs(dLeft - dRight) / logSpan;
          const distArith = Math.abs(est - arith);
          const distGeom = Math.abs(est - geom);
          if (relAsym > 0.30 && Math.abs(est - geom) > epsE + 0.01) {
            flags.push("LOG_ASYMMETRY_SEVERE");
          }
          if (distArith <= epsE + 0.005 && distGeom > 2 * epsE + 0.02 && (arith - geom) > 0.025) {
            flags.push("LINEAR_POOLING_AMGM_VIOLATION");
          }
          const seLn = logSpan / (2 * 1.95996);
          const zWald = Math.abs(Math.log(est)) / seLn;
          const pWald = erfcApprox(zWald / Math.SQRT2);
          detail = "Geometric mean=" + geom.toFixed(3) + " | Arithmetic midpoint=" + arith.toFixed(3) + " | Implied Wald |z|=" + zWald.toFixed(2) + " (p≈" + (pWald < 0.0001 ? pWald.toExponential(1) : pWald.toFixed(4)) + ")";
        }
        if (pVal != null) {
          if (pVal > 1.0) {
            flags.push("P_GREATER_THAN_ONE");
          } else if (l + epsL < 1.0 && u - epsU > 1.0 && pVal < 0.04 && (pOp === "=" || pOp === "<")) {
            flags.push("CI_NULL_BUT_SIGNIFICANT_P");
          }
        }
      }
      items.push({ raw: m[0], label: label, flags: flags, detail: detail });
    }

    if (!items.length) {
      chkOutput.innerHTML = '<div class="search-card"><p class="status-line">No HR / OR / RR with 95% CI patterns detected. Try clicking "Load Example Text" to see supported formats.</p></div>';
      return;
    }

    const nFlagged = items.filter(x => x.flags.length > 0).length;
    chkOutput.innerHTML =
      '<p class="status-line">Parsed <strong>' + items.length + '</strong> ratio(s): <strong>' + nFlagged + '</strong> flagged, <strong>' + (items.length - nFlagged) + '</strong> consistent.</p>' +
      items.map(function (it, idx) {
        const isOk = it.flags.length === 0;
        const badges = isOk
          ? '<span class="tag tag-ok">CONSISTENT</span>'
          : it.flags.map(f => '<span class="tag tag-flag">' + esc(f) + "</span>").join("");
        return '<div class="finding-box ' + (isOk ? "ok-box" : "") + '">' +
          '<div><strong>#' + (idx + 1) + "</strong> " + badges + "</div>" +
          '<div class="finding-snip">' + esc(it.raw) + "</div>" +
          '<div class="finding-diag">' + esc(it.detail) + "</div>" +
          "</div>";
      }).join("");
  }

  document.querySelectorAll(".tab-btn").forEach(function (btn) {
    btn.addEventListener("click", function () {
      document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
    });
  });

  document.querySelectorAll(".pill").forEach(function (p) {
    p.addEventListener("click", function () {
      qInput.value = p.dataset.q;
      applyFilters();
    });
  });

  papersTbody.addEventListener("click", function (e) {
    const tr = e.target.closest("tr[data-pmc]");
    if (tr) openPaper(tr.dataset.pmc);
  });

  journalsTbody.addEventListener("click", function (e) {
    const tr = e.target.closest("tr[data-journal]");
    if (!tr) return;
    qInput.value = tr.dataset.journal;
    document.querySelector('.tab-btn[data-tab="papers"]').click();
    applyFilters();
  });

  document.getElementById("modal-close").addEventListener("click", () => modal.classList.add("hidden"));
  document.getElementById("modal-backdrop").addEventListener("click", () => modal.classList.add("hidden"));
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") modal.classList.add("hidden");
  });

  chkRun.addEventListener("click", runLiveChecker);
  chkSample.addEventListener("click", function () {
    chkInput.value =
      "Consistent example: HR 1.42 (95% CI 1.18–1.71), p = 0.0002\n" +
      "Inverted CI: HR 1.28 (95% CI 1.7–1.39)\n" +
      "Out of bounds: OR 2.9 (95% CI 1.1–1.78)\n" +
      "Linear AM-GM pooling: HR 1.48 (95% CI 1.04–1.92)\n" +
      "Null CI with significant p: OR 1.12 (95% CI 0.91–1.38), p = 0.012\n" +
      "Impossible p-value: HR 0.79 (95% CI 0.66–0.96), p = 1.02";
    runLiveChecker();
  });
  chkClear.addEventListener("click", function () {
    chkInput.value = "";
    chkOutput.innerHTML = "";
  });

  let debounceTimer = null;
  qInput.addEventListener("input", function () {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(applyFilters, 140);
  });
  qClear.addEventListener("click", function () {
    qInput.value = "";
    ruleFilter.value = "";
    yearFilter.value = "";
    applyFilters();
  });
  ruleFilter.addEventListener("change", applyFilters);
  yearFilter.addEventListener("change", applyFilters);
  sortSelect.addEventListener("change", applyFilters);
  prevBtn.addEventListener("click", function () { if (page > 0) { page--; renderPapers(); window.scrollTo(0, 0); } });
  nextBtn.addEventListener("click", function () { if ((page + 1) * PAGE_SIZE < filtered.length) { page++; renderPapers(); window.scrollTo(0, 0); } });
  jInput.addEventListener("input", renderJournals);
  jSort.addEventListener("change", renderJournals);

  Promise.all([
    fetch("data/index_papers.json").then(r => r.json()),
    fetch("data/journals_341.json").then(r => r.json()),
  ]).then(function (res) {
    indexData = res[0];
    journalsData = res[1];
    indexData.flags.forEach(function (f, i) {
      const opt = document.createElement("option");
      opt.value = String(i);
      opt.textContent = f;
      ruleFilter.appendChild(opt);
    });
    const params = new URLSearchParams(window.location.search);
    if (params.get("q")) qInput.value = params.get("q");
    applyFilters();
    renderJournals();
  }).catch(function () {
    statusLine.textContent = "Failed to load index. Serve this folder over HTTP (for example: python -m http.server 8000) or deploy on GitHub Pages.";
  });
})();
