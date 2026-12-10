/* Condor rulebook renderer. Content lives in /condor/content. The Proposed
   marker is read only from content/meta.json (the "proposed" boolean). */
(function () {
  const ROOT = "/condor";
  const STATUS = {
    tested: "Decided by test",
    testing: "Up for testing",
    default: "Decided by default",
  };
  const state = { meta: null, glossary: null, manifest: null, texts: {}, data: {} };

  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));

  async function getJSON(path) {
    const res = await fetch(ROOT + path);
    if (!res.ok) throw new Error("Missing " + path);
    return res.json();
  }
  async function getText(path) {
    const res = await fetch(ROOT + path);
    if (!res.ok) throw new Error("Missing " + path);
    return res.text();
  }

  function inline(raw) {
    let s = esc(raw);
    s = s.replace(/`([^`]+)`/g, (_, c) => `<code>${c}</code>`);
    s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, t, u) => {
      const safe = /^(https?:|\/|#)/.test(u) ? u : "#";
      return `<a href="${esc(safe)}">${t}</a>`;
    });
    s = s.replace(/\[\[([a-z0-9-]+)(?:\|([^\]]+))?\]\]/g, (_, id, label) => {
      const g = (state.glossary || []).find((x) => x.id === id);
      const text = label || (g ? g.term : id);
      if (!g) return text;
      return `<a class="term" href="${ROOT}/glossary/#${id}" data-tip="${esc(g.tip)}">${text}</a>`;
    });
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/(^|[\s(])\*([^*]+)\*/g, "$1<em>$2</em>");
    return s;
  }

  function isBlock(line) {
    return (
      line.startsWith(":::caveat") || line.startsWith("```") || line.startsWith("|") ||
      line.startsWith("- ") || /^\d+\.\s/.test(line) || line.startsWith("### ") ||
      line.startsWith("## ") || line.startsWith("> ") || line.startsWith("<!--")
    );
  }

  function renderTable(rows) {
    const parsed = rows.map((r) => r.replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim()));
    const body = parsed.filter((r) => !r.every((c) => /^:?-+:?$/.test(c)));
    if (!body.length) return "";
    const head = body[0];
    const rest = body.slice(1);
    const th = head.map((c) => `<th class="wrap">${inline(c)}</th>`).join("");
    const tr = rest.map((r) => `<tr>${r.map((c) => `<td class="wrap">${inline(c)}</td>`).join("")}</tr>`).join("");
    return `<div class="table-wrap"><table class="data"><thead><tr>${th}</tr></thead><tbody>${tr}</tbody></table></div>`;
  }

  function renderMarkdown(md) {
    const lines = String(md || "").replace(/\r\n/g, "\n").split("\n");
    let html = "";
    let i = 0;
    while (i < lines.length) {
      const line = lines[i];
      if (line.trim() === "") { i++; continue; }
      if (line.trim().startsWith(":::caveat")) {
        const buf = [];
        i++;
        while (i < lines.length && lines[i].trim() !== ":::") { buf.push(lines[i]); i++; }
        if (i < lines.length) i++;
        html += `<aside class="caveat"><span class="caveat-label">Caveat</span>${inline(buf.join(" "))}</aside>`;
        continue;
      }
      if (line.startsWith("```")) {
        const lang = line.slice(3).trim();
        const buf = [];
        i++;
        while (i < lines.length && !lines[i].startsWith("```")) { buf.push(lines[i]); i++; }
        if (i < lines.length) i++;
        const cls = lang === "formula" ? "formula" : "code";
        html += `<pre class="${cls}">${esc(buf.join("\n"))}</pre>`;
        continue;
      }
      if (line.trim() === "<!-- prereg -->") {
        html += `<div class="chart-slot" data-chart="prereg"></div>`;
        i++; continue;
      }
      const marker = line.trim().match(/^<!--\s*(chart|table):([a-z0-9-]+)\s*-->$/);
      if (marker) {
        const kind = marker[1] === "chart" ? "chart-slot" : "table-slot";
        html += `<div class="${kind}" data-${marker[1]}="${marker[2]}"></div>`;
        i++; continue;
      }
      if (line.startsWith("|")) {
        const buf = [];
        while (i < lines.length && lines[i].startsWith("|")) { buf.push(lines[i]); i++; }
        html += renderTable(buf);
        continue;
      }
      if (line.startsWith("- ")) {
        const items = [];
        while (i < lines.length && lines[i].startsWith("- ")) { items.push(lines[i].slice(2)); i++; }
        html += `<ul>${items.map((t) => `<li>${inline(t)}</li>`).join("")}</ul>`;
        continue;
      }
      if (/^\d+\.\s/.test(line)) {
        const items = [];
        while (i < lines.length && /^\d+\.\s/.test(lines[i])) {
          items.push(lines[i].replace(/^\d+\.\s/, "")); i++;
        }
        html += `<ol>${items.map((t) => `<li>${inline(t)}</li>`).join("")}</ol>`;
        continue;
      }
      if (line.startsWith("> ")) {
        const buf = [];
        while (i < lines.length && lines[i].startsWith("> ")) { buf.push(lines[i].slice(2)); i++; }
        html += `<blockquote>${inline(buf.join(" "))}</blockquote>`;
        continue;
      }
      if (line.startsWith("### ")) { html += `<h4>${inline(line.slice(4))}</h4>`; i++; continue; }
      if (line.startsWith("## ")) { html += `<h2 id="${slug(line.slice(3))}">${inline(line.slice(3))}</h2>`; i++; continue; }
      const buf = [line];
      i++;
      while (i < lines.length && lines[i].trim() !== "" && !isBlock(lines[i])) { buf.push(lines[i]); i++; }
      html += `<p>${inline(buf.join(" "))}</p>`;
    }
    return html;
  }

  function slug(s) {
    return String(s).toLowerCase().replace(/<[^>]+>/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  }

  function badge(meta) {
    if (!meta) return "";
    const href = meta.evidence && meta.evidence.length ? `${ROOT}/evidence/#${meta.evidence[0]}` : `${ROOT}/evidence/`;
    const retest = meta.retest ? `<span class="retest">Retest ${esc(meta.retest)}</span>` : "";
    return `<a class="badge ${esc(meta.status)}" href="${href}">${STATUS[meta.status] || meta.status}</a>${retest}`;
  }

  function thresholds(meta) {
    if (!meta || !meta.thresholds || !meta.thresholds.length) return "";
    const rows = meta.thresholds.map((t) => `<dt>${esc(t.label)}</dt><dd>${esc(t.value)}</dd>`).join("");
    return `<dl class="thresholds">${rows}</dl>`;
  }

  function evidenceLinks(meta) {
    if (!meta || !meta.evidence || meta.evidence.length < 2) return "";
    const links = meta.evidence.map((id) => {
      const ev = (state.manifest.evidence || []).find((e) => e.id === id);
      const label = ev ? ev.code || ev.title : id;
      return `<a href="${ROOT}/evidence/#${id}">${esc(label)}</a>`;
    }).join(" · ");
    return `<p class="byline">Evidence: ${links}</p>`;
  }

  function brand() {
    const proposed = state.meta.proposed;
    const pill = proposed
      ? `<span class="rev-pill proposed">Proposed ${esc(state.meta.revision)}</span>`
      : `<span class="rev-pill">${esc(state.meta.revision)}</span>`;
    return `
      <div class="brand-row">
        <a class="brand-logo" href="https://strategy.atlaswealth.cc">
          <svg class="brand-mark" viewBox="0 0 40 40" fill="none" aria-hidden="true">
            <line x1="4" y1="32" x2="36" y2="32" stroke="#0F172A" stroke-width="2.5" stroke-linecap="round"/>
            <path d="M20 6L32 32H8L20 6Z" stroke="#0F172A" stroke-width="2.5" stroke-linejoin="round"/>
            <circle cx="20" cy="22" r="2.5" fill="#0F172A"/>
          </svg>
          <span class="brand-name"><span class="brand-name-atlas">ATLAS</span><span class="brand-name-wealth">WEA<span class="brand-slash">\\</span>TH</span></span>
        </a>
        ${pill}
      </div>`;
  }

  function nav(page) {
    const items = [
      ["overview", "Overview", `${ROOT}/`],
      ["rules", "Rules", `${ROOT}/rules/`],
      ["evidence", "Evidence", `${ROOT}/evidence/`],
      ["review", "Review", `${ROOT}/review/`],
      ["glossary", "Glossary", `${ROOT}/glossary/`],
    ];
    return `
      <div class="nav-row" id="nav-row">
        <nav class="section-nav" aria-label="Rulebook">
          ${items.map(([id, label, href]) => `<a href="${href}" ${page === id ? 'aria-current="page"' : ""}>${label}</a>`).join("")}
        </nav>
        <form class="search" role="search" id="search-form">
          <label class="sr-only" for="q">Search the rulebook</label>
          <input id="q" type="search" placeholder="Search rules and evidence" autocomplete="off" enterkeyhint="search">
          <div class="search-panel" id="search-panel" hidden></div>
        </form>
      </div>`;
  }

  function foot() {
    const rev = state.meta.proposed
      ? `Proposed ${state.meta.revision}`
      : state.meta.revision;
    return `
      <div class="page-foot">
        <div>Showing ${esc(rev)}, ${esc(state.meta.revisionDate)}. <a href="/ic-calculator/">Strike calculator</a></div>
        <div><a href="https://strategy.atlaswealth.cc">Strategy portal</a></div>
      </div>`;
  }

  function layout(tocHtml, sheetHtml) {
    return `
      <div class="layout">
        <aside class="toc" aria-label="On this page">${tocHtml}</aside>
        <div>
          <details class="toc-mobile"><summary>On this page</summary><div class="toc">${tocHtml}</div></details>
          <article class="sheet">${sheetHtml}${foot()}</article>
        </div>
      </div>`;
  }

  function toc(links) {
    if (!links.length) return `<div class="toc-label">On this page</div>`;
    return `<div class="toc-label">On this page</div>` + links.map((l) =>
      `<a class="${l.sub ? "sub" : ""}" href="#${l.id}">${esc(l.label)}</a>`).join("");
  }

  function splitMarked(md, key) {
    const re = new RegExp(`<!--\\s*${key}:([\\w-]+)\\s*-->`);
    const parts = String(md).split(re);
    const intro = parts[0].trim();
    const blocks = [];
    for (let i = 1; i < parts.length; i += 2) blocks.push({ id: parts[i], body: parts[i + 1] || "" });
    return { intro, blocks };
  }

  async function text(path) {
    if (!state.texts[path]) state.texts[path] = await getText(path);
    return state.texts[path];
  }

  function money(n) {
    const v = Math.round(n);
    const sign = v < 0 ? "−" : v > 0 ? "+" : "";
    return sign + "$" + Math.abs(v).toLocaleString("en-US");
  }

  async function data(name) {
    if (!state.data[name]) state.data[name] = await getJSON("/data/" + name + ".json");
    return state.data[name];
  }

  function chartBox(title, svg, caption, legend) {
    return `<figure class="chart"><h4>${esc(title)}</h4>${svg}${legend || ""}<p class="caption">${caption}</p></figure>`;
  }

  function svgOpen(w, h) {
    return `<svg viewBox="0 0 ${w} ${h}" role="img">`;
  }

  function legend(items) {
    return `<div class="legend">${items.map((it) => `<span><i class="swatch" style="background:${it.color}"></i>${esc(it.label)}</span>`).join("")}</div>`;
  }

  async function renderChart(id) {
    if (id === "t1-curve") return chartT1Curve(await data("t1_moments"));
    if (id === "t1-breach") return chartT1Breach();
    if (id === "t2-percentiles") return chartT2(await data("t2_vxn_change"));
    if (id === "t2-years") return chartT2Years(await data("t2_vxn_change"));
    if (id === "t3-paths") return chartT3(await data("t3_callbuy_bootstrap"));
    if (id === "t6-options") return chartT6(await data("t6_t7_t8"));
    if (id === "t8-income") return chartT8(await data("t6_t7_t8"));
    if (id === "t9-rates") return chartT9(await data("t9_vxn_baseline"));
    return `<p class="caveat">Chart “${esc(id)}” is not wired up.</p>`;
  }

  function chartT1Curve(moments) {
    const m = moments["2010-26 zc"];
    const w = 640, h = 250, pad = { l: 36, r: 16, t: 16, b: 36 };
    const x0 = -5, x1 = 4.2;
    const mean = m.mean, sd = m.sd;
    const pdf = (x) => Math.exp(-0.5 * ((x - mean) / sd) ** 2) / (sd * Math.sqrt(2 * Math.PI));
    const yMax = pdf(mean) * 1.15;
    const X = (x) => pad.l + (x - x0) / (x1 - x0) * (w - pad.l - pad.r);
    const Y = (y) => pad.t + (1 - y / yMax) * (h - pad.t - pad.b);
    let d = "";
    for (let i = 0; i <= 200; i++) {
      const x = x0 + (x1 - x0) * i / 200;
      d += (i ? "L" : "M") + X(x).toFixed(1) + " " + Y(pdf(x)).toFixed(1) + " ";
    }
    const ticks = [
      [m.min, "min " + m.min],
      [m.p01, "1st " + m.p01],
      [m.p99, "99th " + m.p99],
      [m.max, "max " + m.max],
    ];
    const marks = ticks.map(([x, lab], i) => {
      const xx = X(x);
      const yLab = h - (i % 2 === 0 ? 8 : 20);
      return `<line x1="${xx}" y1="${pad.t}" x2="${xx}" y2="${Y(0)}" stroke="#E2E8F0"/>
        <text x="${xx}" y="${yLab}" text-anchor="middle" font-size="10" fill="#475569">${esc(lab)}</text>`;
    }).join("");
    const x3 = X(-3);
    const svg = `${svgOpen(w, h)}
      <line x1="${pad.l}" y1="${Y(0)}" x2="${w - pad.r}" y2="${Y(0)}" stroke="#CBD5E1"/>
      <path d="${d}" fill="none" stroke="#0F172A" stroke-width="2"/>
      ${marks}
      <line x1="${x3}" y1="${pad.t}" x2="${x3}" y2="${Y(0)}" stroke="#B45309" stroke-width="1.5"/>
      <text x="${x3}" y="${pad.t + 12}" text-anchor="middle" font-size="11" fill="#B45309">−3σ</text>
    </svg>`;
    return chartBox(
      "Friday close, in sigma units, 2010–2026",
      svg,
      `The curve is the normal distribution with the reported mean (${m.mean}) and standard deviation (${m.sd}) from t1_moments.json, n = ${m.n}. Ticks are the reported minimum, 1st percentile, 99th percentile and maximum. The file has no histogram bins, so bar counts are not drawn. Skew ${m.skew}, excess kurtosis ${m.exkurt}. Closes below −3σ in this file: ${m.below_m3} (${m.below_m3_pct}%).`,
      legend([{ color: "#0F172A", label: "Normal curve at the reported mean and sd" }])
    );
  }

  function chartT1Breach() {
    const body = [
      ["Put close < 1.8σ", 4.42, 3.78],
      ["Put touch 1.8σ", 9.74, 7.19],
      ["Call close > 1.8σ", 3.40, 3.42],
    ];
    const tail = [
      ["Put close < 3.0σ", 0.79, 0.146],
      ["Put touch 3.0σ", 1.13, 0.27],
      ["Put close < 3.25σ", 0.34, 0.063],
      ["Put touch 3.25σ", 0.68, 0.115],
    ];
    const note = "Percent of 883 weeks. Observed and model figures are from the T1 report. They are not in t1_moments.json.";
    return groupedBars("Around 1.8σ, where the curve still fits", body, note, ["Observed", "Model"])
      + groupedBars("At 3σ and 3.25σ, where the left tail is fatter", tail, "Same weeks, drawn on their own scale so the tail is readable. The body chart is above.", ["Observed", "Model"]);
  }

  function groupedBars(title, rows, caption, names) {
    const w = 640, rowH = 28, pad = { l: 158, r: 92, t: 12, b: 12 };
    const h = pad.t + pad.b + rows.length * rowH;
    const max = Math.max(...rows.flatMap((r) => [r[1], r[2]])) * 1.08;
    const X = (v) => pad.l + v / max * (w - pad.l - pad.r);
    const bars = rows.map((r, i) => {
      const y = pad.t + i * rowH;
      return `
        <text x="${pad.l - 8}" y="${y + 16}" text-anchor="end" font-size="11" fill="#334155">${esc(r[0])}</text>
        <rect x="${pad.l}" y="${y + 3}" width="${Math.max(0, X(r[1]) - pad.l)}" height="8" fill="#0F172A"/>
        <rect x="${pad.l}" y="${y + 13}" width="${Math.max(0, X(r[2]) - pad.l)}" height="8" fill="#C4B5A0"/>
        <text x="${Math.max(X(r[1]), X(r[2])) + 6}" y="${y + 14}" font-size="10" fill="#0F172A">${r[1]} / ${r[2]}</text>`;
    }).join("");
    const svg = `${svgOpen(w, h)}<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${h - pad.b}" stroke="#E2E8F0"/>${bars}</svg>`;
    return chartBox(title, svg, caption, legend([
      { color: "#0F172A", label: names[0] },
      { color: "#C4B5A0", label: names[1] },
    ]));
  }

  function chartT2(d) {
    const keys = ["0.01", "0.05", "0.1", "0.25", "0.5", "0.75", "0.9", "0.95", "0.99"];
    const labels = ["1st", "5th", "10th", "25th", "50th", "75th", "90th", "95th", "99th"];
    const vals = keys.map((k) => d.pct[k]);
    const w = 640, h = 220, pad = { l: 44, r: 16, t: 28, b: 32 };
    const min = Math.min(...vals, 2), max = Math.max(...vals, 2);
    const X = (v) => pad.l + (v - min) / (max - min) * (w - pad.l - pad.r);
    const y = 100;
    const dots = vals.map((v, i) => `
      <line x1="${X(v)}" y1="${y - 28}" x2="${X(v)}" y2="${y + 8}" stroke="#CBD5E1"/>
      <circle cx="${X(v)}" cy="${y}" r="4" fill="#0F172A"/>
      <text x="${X(v)}" y="${i % 2 ? y + 28 : y - 36}" text-anchor="middle" font-size="10" fill="#475569">${labels[i]}</text>
      <text x="${X(v)}" y="${i % 2 ? y + 40 : y - 24}" text-anchor="middle" font-size="10" fill="#0F172A">${v}</text>
    `).join("");
    const x2 = X(2);
    const svg = `${svgOpen(w, h)}
      <line x1="${pad.l}" y1="${y}" x2="${w - pad.r}" y2="${y}" stroke="#94A3B8"/>
      ${dots}
      <line x1="${x2}" y1="16" x2="${x2}" y2="${h - 8}" stroke="#B45309" stroke-width="2"/>
      <text x="${x2}" y="12" text-anchor="middle" font-size="11" fill="#B45309">+2 skip</text>
    </svg>`;
    return chartBox(
      "Weekly change in opening VXN, percentile by percentile",
      svg,
      `n = ${d.n}. Mean ${d.mean.toFixed(2)}, standard deviation ${d.sd.toFixed(2)}. Weeks at or above +2.00: ${d.count_ge2} (${d.share_ge2}%). The output gives these percentiles, not histogram bins, so the chart marks the percentiles and the +2 line rather than bar counts. Source: t2_vxn_change.json.`,
      legend([{ color: "#0F172A", label: "Reported percentile" }, { color: "#B45309", label: "+2.00 skip line" }])
    );
  }

  function chartT2Years(d) {
    const years = Object.keys(d.per_year);
    const vals = years.map((y) => d.per_year[y]);
    const w = 640, h = 200, pad = { l: 28, r: 8, t: 16, b: 28 };
    const max = Math.max(...vals) * 1.15;
    const bw = (w - pad.l - pad.r) / years.length;
    const bars = vals.map((v, i) => {
      const bh = v / max * (h - pad.t - pad.b);
      const x = pad.l + i * bw;
      const y = h - pad.b - bh;
      return `<rect x="${x + 3}" y="${y}" width="${bw - 6}" height="${bh}" fill="#0F172A"/>
        <text x="${x + bw / 2}" y="${h - 10}" text-anchor="middle" font-size="9" fill="#64748B">${years[i].slice(2)}</text>`;
    }).join("");
    const svg = `${svgOpen(w, h)}${bars}</svg>`;
    return chartBox(
      "Weeks with VXN up 2 or more points, by year",
      svg,
      `Counts from t2_vxn_change.json. Lowest ${Math.min(...vals)} (2023), highest ${Math.max(...vals)} (2011 and 2018). This count includes weeks the gap rule also skips.`,
      ""
    );
  }

  function chartT3(d) {
    const debits = ["debit 0.20", "debit 0.35", "debit 0.50"];
    const colors = ["#0F172A", "#B45309", "#64748B"];
    const series = debits.map((k) => {
      const years = d[k].hist.yearly;
      let run = 0;
      return Object.keys(years).map((y) => {
        run += years[y];
        return { y, v: run };
      });
    });
    const w = 640, h = 260, pad = { l: 58, r: 12, t: 16, b: 32 };
    const all = series.flat().map((p) => p.v);
    const min = Math.min(0, ...all), max = Math.max(...all);
    const X = (i) => pad.l + i / (series[0].length - 1) * (w - pad.l - pad.r);
    const Y = (v) => pad.t + (1 - (v - min) / (max - min)) * (h - pad.t - pad.b);
    const paths = series.map((s, si) => {
      const dAttr = s.map((p, i) => (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(p.v).toFixed(1)).join(" ");
      return `<path d="${dAttr}" fill="none" stroke="${colors[si]}" stroke-width="2"/>`;
    }).join("");
    const labels = series[0].map((p, i) => i % 2 === 0
      ? `<text x="${X(i)}" y="${h - 10}" text-anchor="middle" font-size="10" fill="#64748B">${p.y.slice(2)}</text>` : "").join("");
    const svg = `${svgOpen(w, h)}
      <line x1="${pad.l}" y1="${Y(0)}" x2="${w - pad.r}" y2="${Y(0)}" stroke="#E2E8F0"/>
      ${paths}${labels}
      <text x="8" y="${Y(max)}" font-size="10" fill="#64748B">${money(max)}</text>
    </svg>`;
    return chartBox(
      "Call-buy cumulative result at year-end, 20 contracts",
      svg,
      "Built by adding the yearly totals in t3_callbuy_bootstrap.json. This is a year-end path, not a week-by-week drawdown. Weekly paths are not in the file. Dollars are the hypothetical 20-contract book, payouts scaled as in that test.",
      legend([
        { color: colors[0], label: "$0.20 debit" },
        { color: colors[1], label: "$0.35 debit" },
        { color: colors[2], label: "$0.50 debit" },
      ])
    );
  }

  function chartT6(d) {
    const rows = d.T6_options.map((o) => [o.option.replace(/:.*/, ""), o.net_yr, o.trades_yr]);
    const w = 640, h = 230, pad = { l: 150, r: 48, t: 12, b: 12 };
    const max = Math.max(...rows.map((r) => r[1])) * 1.15;
    const rowH = (h - pad.t - pad.b) / rows.length;
    const X = (v) => pad.l + Math.max(0, v) / max * (w - pad.l - pad.r);
    const bars = rows.map((r, i) => {
      const y = pad.t + i * rowH;
      return `<text x="${pad.l - 8}" y="${y + 14}" text-anchor="end" font-size="11" fill="#334155">${esc(r[0])}</text>
        <rect x="${pad.l}" y="${y + 4}" width="${X(r[1]) - pad.l}" height="14" fill="#0F172A"/>
        <text x="${X(r[1]) + 4}" y="${y + 15}" font-size="10" fill="#0F172A">${money(r[1])}</text>`;
    }).join("");
    const svg = `${svgOpen(w, h)}${bars}</svg>`;
    return chartBox(
      "Put-side variants, net per year at 17 contracts on $100k",
      svg,
      "Read from T6_options in t6_t7_t8.json. O2 and O3 widen the strike and the income collapses because the $0.08 floor almost never clears.",
      ""
    );
  }

  function chartT8(d) {
    const rows = d.T8.map((o) => [o.option.split(":")[0], o.net_yr]);
    const w = 640, h = 160, pad = { l: 150, r: 56, t: 12, b: 12 };
    const max = Math.max(...rows.map((r) => r[1])) * 1.2;
    const rowH = (h - pad.t - pad.b) / rows.length;
    const bars = rows.map((r, i) => {
      const y = pad.t + i * rowH;
      const bw = r[1] / max * (w - pad.l - pad.r);
      return `<text x="${pad.l - 8}" y="${y + 18}" text-anchor="end" font-size="11" fill="#334155">${esc(r[0])}</text>
        <rect x="${pad.l}" y="${y + 6}" width="${bw}" height="16" fill="${i === 1 ? "#B45309" : "#0F172A"}"/>
        <text x="${pad.l + bw + 6}" y="${y + 18}" font-size="11" fill="#0F172A">${money(r[1])}/yr</text>`;
    }).join("");
    return chartBox(
      "Income if model credits are shifted by the real-order gap",
      `${svgOpen(w, h)}${bars}</svg>`,
      "Net per year, 17 contracts on the $100k book, from the T8 array. R1 borrows the 20–25 correction for VXN under 20, where there are no fills. R2 leaves those weeks uncorrected.",
      ""
    );
  }

  function chartT9(d) {
    const want = [
      ["A Monday open", "A"],
      ["B Friday close", "B"],
      ["C Either", "C"],
    ];
    const rows = want.map(([label, set]) => {
      const row = d.risk.find((r) => r.universe === "gap-eligible" && r.set === set);
      return [label, row.stop.rate_flag, row.stop.rate_unflag, row.stop.flag, row.stop.unflag, row.n_flag, row.n_unflag];
    });
    const w = 640, h = 180, pad = { l: 120, r: 16, t: 16, b: 16 };
    const max = 4;
    const rowH = (h - pad.t - pad.b) / rows.length;
    const X = (v) => pad.l + v / max * (w - pad.l - pad.r) * 0.72;
    const bars = rows.map((r, i) => {
      const y = pad.t + i * rowH;
      return `<text x="${pad.l - 8}" y="${y + 20}" text-anchor="end" font-size="11" fill="#334155">${esc(r[0])}</text>
        <rect x="${pad.l}" y="${y + 4}" width="${X(r[1])}" height="10" fill="#0F172A"/>
        <rect x="${pad.l}" y="${y + 18}" width="${X(r[2])}" height="10" fill="#C4B5A0"/>
        <text x="${pad.l + X(r[1]) + 6}" y="${y + 13}" font-size="10" fill="#0F172A">${r[1].toFixed(1)}% (${r[3]}/${r[5]})</text>`;
    }).join("");
    return chartBox(
      "Stop rate when VXN is up 2 points, by baseline",
      `${svgOpen(w, h)}${bars}</svg>`,
      "Gap-eligible weeks only, from t9_vxn_baseline.json. Dark bar: weeks the baseline flags. Pale bar: the other weeks. A is last Monday's open. B is the prior Friday close. Counts are stops, not closes through the strike.",
      legend([{ color: "#0F172A", label: "Flagged weeks" }, { color: "#C4B5A0", label: "Other weeks" }])
    );
  }

  function fmtPct(x) {
    if (x === null || x === undefined || Number.isNaN(x)) return "";
    const n = Math.abs(x) >= 10 ? x.toFixed(0) : x.toFixed(1);
    return (x > 0 ? "+" : x < 0 ? "−" : "") + String(n).replace("-", "") + (String(x).includes("%") ? "" : "");
  }

  async function renderTableSlot(id) {
    if (id === "t2-buckets") return tableT2Buckets(await data("t2_vxn_change"));
    if (id === "t6-weeks") return tableT6Weeks(await data("t6_t7_t8"));
    if (id === "t6-options") return tableT6Options(await data("t6_t7_t8"));
    if (id === "t8") return tableT8(await data("t6_t7_t8"));
    if (id === "t9-books") return tableT9Books(await data("t9_vxn_baseline"));
    if (id === "t3-summary") return tableT3(await data("t3_callbuy_bootstrap"));
    if (id === "t4-constants") return tableT4(await data("t4_formula"));
    if (id === "t7-dte") return tableT7(await data("t6_t7_t8"));
    return `<p class="err">Unknown table ${esc(id)}</p>`;
  }

  function wrapTable(headers, rows) {
    const th = headers.map((h) => `<th class="wrap">${esc(h)}</th>`).join("");
    const tr = rows.map((r) => `<tr>${r.map((c) => `<td class="wrap">${c}</td>`).join("")}</tr>`).join("");
    return `<div class="table-wrap"><table class="data"><thead><tr>${th}</tr></thead><tbody>${tr}</tbody></table></div>`;
  }

  function tableT2Buckets(d) {
    const rows = d.by_bucket.map((b) => [
      esc(b.bucket), String(b.n), String(b.share_ge2), String(b.pctile_of_plus2),
      String(b.sd), String(b.plus2_as_pct_of_median_prevV),
    ]);
    return wrapTable(["Previous VXN", "Weeks", "Share ≥ +2, %", "+2 sits at percentile", "Sd of change", "+2 as % of median VXN"], rows);
  }

  function tableT6Weeks(d) {
    const rows = d.T6_weeks.map((w) => [
      esc(w.fri),
      Number(w.vx).toFixed(2),
      (w.gap_pct > 0 ? "+" : "") + Number(w.gap_pct).toFixed(2) + "%",
      (w.dV > 0 ? "+" : "") + Number(w.dV).toFixed(2),
      esc(w.status),
      esc(w.exit_if_traded),
      money(w.net_17_if_traded) + ` (${Number(w.pct_100k_if_traded).toFixed(2)}%)`,
      money(w.actual_under_rules_17),
    ]);
    return wrapTable(["Week ending", "VXN", "Gap", "VXN change", "What the rules did", "Exit if traded", "If traded, 17 contracts", "Actual under the rules"], rows);
  }

  function tableT6Options(d) {
    const rows = d.T6_options.map((o) => [
      esc(o.option), String(o.trades_yr), String(o.stops), money(o.net_yr),
      o.net_yr_pct.toFixed(2) + "%", money(o.worst_week), String(o.fat_tail_traded),
    ]);
    return wrapTable(["Option", "Trades/yr", "Stops", "Net/yr", "% of $100k", "Worst week", "Fat-tail weeks traded"], rows);
  }

  function tableT8(d) {
    const rows = d.T8.map((o) => [
      esc(o.option),
      (o.eligible_pass_share * 100).toFixed(1) + "%",
      String(o.trades_yr),
      String(o.stops),
      money(o.net_yr),
      o.net_yr_pct.toFixed(2) + "%",
      money(o.worst_week),
      String(o.fat_tail_traded),
    ]);
    return wrapTable(["Book", "Eligible weeks passing $0.08", "Trades/yr", "Stops", "Net/yr", "% of $100k", "Worst week", "Fat-tail weeks traded"], rows);
  }

  function tableT9Books(d) {
    const rows = d.books_17.map((b) => [
      esc(b.book), String(b.trades_yr), String(b.stops), money(b.net_yr),
      b.net_yr_pct.toFixed(2) + "%", money(b.worst_week), b.max_dd_pct.toFixed(1) + "%",
      String(b.stops_avoided),
    ]);
    return wrapTable(["Baseline", "Trades/yr", "Stops", "Net/yr", "% of $100k", "Worst week", "Max drawdown", "Stops avoided"], rows);
  }

  function tableT3(d) {
    const keys = ["debit 0.20", "debit 0.35", "debit 0.50"];
    const rows = keys.map((k) => {
      const h = d[k].hist;
      const a = d[k].A_year_permutation;
      const b = d[k].B_block_bootstrap.block26;
      const c = d[k].C_rolling_starts;
      return [
        esc(k.replace("debit ", "$")),
        money(h.total),
        money(h.maxdd),
        String(h.underwater_weeks) + " wk",
        `${money(a.maxdd.median)} / ${money(a.maxdd.p5)} / ${money(a.maxdd.worst)}`,
        `${money(b.total_p5)} / ${money(b.total_worst)}`,
        (b.share_total_below0 * 100).toFixed(2) + "%",
        c["156w"].share_below0 + "%",
        money(c["156w"].worst),
      ];
    });
    return wrapTable([
      "Debit", "Historical total", "Historical max drawdown", "Longest under water",
      "Shuffled max DD median / 5th / worst", "26-wk block total 5th / worst",
      "Block draws below zero", "3-year windows that lose", "Worst 3-year window",
    ], rows);
  }

  function tableT4(d) {
    const rows = [
      ["DTE 4 constant, exact", d.const_dte4.toFixed(8)],
      ["DTE 3 constant, exact", d.const_dte3.toFixed(8)],
      ["DTE 2 constant, exact", d.const_dte2.toFixed(8)],
      ["Card rounding 0.0010782 matches exactly", String(d["card_0.0010782_matches"])],
      ["Session factor, DTE 4", d["sqrt((4+6.5/24)/4)"].toFixed(4)],
      ["Session factor, DTE 3", d["sqrt((3+6.5/24)/3)"].toFixed(4)],
      ["Session factor, DTE 2", d["sqrt((2+6.5/24)/2)"].toFixed(4)],
    ];
    const scenarios = ["VXN20 S650 3.0", "VXN40 S650 3.0", "Tuesday DTE3 VXN30 S650 3.0"];
    scenarios.forEach((name) => {
      const s = d[name];
      rows.push([name + ", raw strike", s.K_raw.toFixed(2) + " → " + s.K_rounded_down]);
      rows.push([name + ", 1σ in dollars", "$" + s["one_sigma_$"].toFixed(2)]);
      rows.push([name + ", strike lower if the 0.5σ² term is flipped", "$" + s["diff_$_plus_vs_minus"].toFixed(2)]);
      rows.push([name + ", flat VXN×1.03 put delta / P(below)", s["flat_VXNx1.03"].put_delta.toFixed(5) + " / " + (s["flat_VXNx1.03"].P_below * 100).toFixed(3) + "%"]);
      rows.push([name + ", own-IV distance at the 1.376× fill ratio", s.z_in_own_IV_realfill.toFixed(2) + "σ, P " + (s["real_fill_ratio_1.376xVXN"].P_below * 100).toFixed(2) + "%"]);
    });
    return wrapTable(["Check", "Value"], rows.map((r) => r.map(esc)));
  }

  function tableT7(d) {
    const rows = d.T7_dte.map((r) => [
      String(r.dte), String(r.weeks), (r.share * 100).toFixed(1) + "%",
      r.const_flat103.toFixed(7), r.k_session.toFixed(3),
      "$" + r.median_dK.toFixed(1), "$" + r.max_dK.toFixed(1),
      (r.share_dK_ge1 * 100).toFixed(1) + "%",
    ]);
    return wrapTable(["DTE", "Weeks", "Share", "Constant at 1.03", "Session factor", "Median strike gap", "Max strike gap", "Weeks the strike differs by $1+"], rows);
  }

  async function hydrate(root) {
    const charts = [...root.querySelectorAll(".chart-slot")];
    const tables = [...root.querySelectorAll(".table-slot")];
    await Promise.all([
      ...charts.map(async (el) => { el.outerHTML = await renderChart(el.dataset.chart); }),
      ...tables.map(async (el) => { el.innerHTML = await renderTableSlot(el.dataset.table); }),
    ]);
  }

  function wireSearch(index) {
    const input = document.getElementById("q");
    const panel = document.getElementById("search-panel");
    if (!input) return;
    const run = () => {
      const q = input.value.trim().toLowerCase();
      if (q.length < 2) { panel.hidden = true; panel.innerHTML = ""; return; }
      const words = q.split(/\s+/);
      const hits = index.filter((item) => words.every((w) => item.hay.includes(w))).slice(0, 12);
      panel.hidden = false;
      panel.innerHTML = hits.length ? hits.map((h) => `
        <a href="${h.href}">
          <div class="hit-kicker">${esc(h.kicker)}</div>
          <div class="hit-title">${esc(h.title)}</div>
          <div class="hit-snip">${esc(h.snip)}</div>
        </a>`).join("") : `<div class="search-empty">No matches.</div>`;
    };
    input.addEventListener("input", run);
    input.addEventListener("keydown", (e) => {
      if (e.key === "Escape") { panel.hidden = true; input.blur(); }
    });
    document.addEventListener("click", (e) => {
      const panelNow = document.getElementById("search-panel");
      if (panelNow && !e.target.closest(".search")) panelNow.hidden = true;
    });
  }

  function wireToc() {
    const links = [...document.querySelectorAll(".toc a")];
    const ids = links.map((a) => document.getElementById(a.getAttribute("href").slice(1))).filter(Boolean);
    if (!ids.length || !("IntersectionObserver" in window)) return;
    const obs = new IntersectionObserver((entries) => {
      entries.forEach((en) => {
        if (!en.isIntersecting) return;
        links.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === "#" + en.target.id));
      });
    }, { rootMargin: "-20% 0px -70% 0px", threshold: 0 });
    ids.forEach((el) => obs.observe(el));
  }

  function wireTerms() {
    document.addEventListener("click", (e) => {
      const t = e.target.closest("a.term");
      if (!t) {
        document.querySelectorAll("a.term.open").forEach((n) => n.classList.remove("open"));
        return;
      }
      if (window.matchMedia("(hover: none)").matches) {
        if (!t.classList.contains("open")) {
          e.preventDefault();
          document.querySelectorAll("a.term.open").forEach((n) => n.classList.remove("open"));
          t.classList.add("open");
        }
      }
    });
  }

  function plainText(md) {
    return String(md || "")
      .replace(/<!--[\s\S]*?-->/g, " ")
      .replace(/```[\s\S]*?```/g, " ")
      .replace(/:::caveat|:::/g, " ")
      .replace(/\[\[([a-z0-9-]+)(?:\|([^\]]+))?\]\]/g, (_, id, label) => label || id.replace(/-/g, " "))
      .replace(/\[([^\]]+)\]\([^)]+\)/g, "$1")
      .replace(/^[#>\-\d.\s|]+/gm, " ")
      .replace(/[*_`|#]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
  }

  function buildIndex() {
    const index = [];
    const add = (kicker, title, href, text) => {
      const plain = plainText(text);
      index.push({
        kicker, title, href,
        snip: plain.slice(0, 180),
        hay: (title + " " + plain).toLowerCase(),
      });
    };
    add("Overview", "The way of the Condor", `${ROOT}/`, state.texts["/content/overview.md"] || "");
    (state.manifest.ruleOrder || []).forEach((id) => {
      const meta = state.manifest.rules[id];
      const body = state.ruleBodies[id] || "";
      add("Rule", meta.title, `${ROOT}/rules/#${id}`, body);
    });
    (state.manifest.evidence || []).forEach((ev) => {
      add(ev.code || "Evidence", ev.title, `${ROOT}/evidence/#${ev.id}`, (ev.finding || []).join(" ") + " " + (state.texts[ev.file] || ""));
    });
    (state.glossary || []).forEach((g) => add("Glossary", g.term, `${ROOT}/glossary/#${g.id}`, g.definition));
    add("Review", "Review dates", `${ROOT}/review/`, state.texts["/content/review.md"] || "");
    return index;
  }

  async function renderOverview() {
    const md = await text("/content/overview.md");
    const parts = splitMarked(md, "block");
    const byId = Object.fromEntries(parts.blocks.map((b) => [b.id, b.body]));
    const cardRows = state.manifest.card.map((id) => {
      const meta = state.manifest.rules[id];
      return `<tr>
        <td><a class="rowlink" href="${ROOT}/rules/#${id}">${esc(meta.title)}</a></td>
        <td>${esc(meta.cardValue)}</td>
        <td>${badge(meta)}</td>
      </tr>`;
    }).join("");
    const sheet = `
      <div class="kicker">${esc(state.meta.sectionLabel)}</div>
      <h1 id="top">${esc(state.meta.title)}</h1>
      <p class="dek">${inline(state.meta.oneLine)}</p>
      <p class="byline">${esc(state.meta.proposed ? "Proposed " : "")}${esc(state.meta.revision)}, ${esc(state.meta.revisionDate)}. ${esc(state.meta.proposedNote || "")}</p>
      <div id="frame">${renderMarkdown(byId.frame || "")}</div>
      <h2 id="rhythm">The week</h2>
      ${renderMarkdown(byId.rhythm || "")}
      <h2 id="card">Rule card</h2>
      <p>Every figure below is the value the rule uses. The badge links to the test behind it. The name links to the full rule.</p>
      <div class="table-wrap"><table class="rule-card">
        <thead><tr><th>Rule</th><th>Value</th><th>Status</th></tr></thead>
        <tbody>${cardRows}</tbody>
      </table></div>
      <h2 id="expect">What to expect</h2>
      ${renderMarkdown(byId.expect || "")}
      <h2 id="next">Where to read next</h2>
      <div class="next-links">
        <a href="${ROOT}/rules/">The rules</a>
        <a href="${ROOT}/evidence/">The evidence</a>
        <a href="${ROOT}/review/">Review dates</a>
        <a href="${ROOT}/glossary/">Glossary</a>
        <a href="/ic-calculator/">Strike calculator</a>
      </div>`;
    const links = [
      { id: "frame", label: "The frame" },
      { id: "what-it-is", label: "What it is", sub: true },
      { id: "why-it-can-work", label: "Why it can work", sub: true },
      { id: "what-can-go-wrong", label: "What can go wrong", sub: true },
      { id: "how-a-rule-is-decided", label: "How a rule is decided", sub: true },
      { id: "rhythm", label: "The week" },
      { id: "card", label: "Rule card" },
      { id: "expect", label: "What to expect" },
    ];
    return layout(toc(links), sheet);
  }

  async function renderRules() {
    state.ruleBodies = {};
    const chunks = [];
    const links = [];
    for (const sec of state.manifest.sections) {
      const md = await text(sec.file);
      const parts = splitMarked(md, "rule");
      chunks.push(`<h2 id="sec-${sec.id}">${esc(sec.title)}</h2>`);
      links.push({ id: "sec-" + sec.id, label: sec.title });
      if (parts.intro) chunks.push(renderMarkdown(parts.intro));
      for (const block of parts.blocks) {
        const meta = state.manifest.rules[block.id];
        state.ruleBodies[block.id] = block.body;
        if (!meta) {
          chunks.push(`<p class="err">No metadata for rule ${esc(block.id)}</p>`);
          continue;
        }
        links.push({ id: block.id, label: meta.title, sub: true });
        chunks.push(`
          <section class="rule" id="${block.id}">
            <div class="rule-head"><h3>${esc(meta.title)}</h3><div>${badge(meta)}</div></div>
            ${thresholds(meta)}
            ${evidenceLinks(meta)}
            ${meta.retestNote ? `<p class="byline">${esc(meta.retestNote)}</p>` : ""}
            ${renderMarkdown(block.body)}
          </section>`);
      }
    }
    const sheet = `
      <div class="kicker">Rules</div>
      <h1 id="top">The rules</h1>
      <p class="dek">The Monday routine, the skips, the size, the exits, and the call side. A badge says how each rule was decided, and links to the evidence.</p>
      ${chunks.join("")}`;
    return layout(toc(links), sheet);
  }

  async function renderEvidence(hashId) {
    const groups = [];
    for (const ev of state.manifest.evidence) {
      if (!groups.includes(ev.group)) groups.push(ev.group);
    }
    if (!hashId) {
      const cards = groups.map((g) => {
        const items = state.manifest.evidence.filter((e) => e.group === g).map((ev) => `
          <a class="ev-card" href="#${ev.id}">
            <div class="top"><span class="solidity">${esc(ev.code)} · ${esc(ev.solidity)}</span></div>
            <h3>${esc(ev.title)}</h3>
            <p>${esc(ev.finding[0])}</p>
          </a>`).join("");
        return `<h2 id="${slug(g)}">${esc(g)}</h2><div class="evidence-list">${items}</div>`;
      }).join("");
      const intro = await text("/content/evidence-intro.md");
      const sheet = `
        <div class="kicker">Evidence</div>
        <h1 id="top">The tests</h1>
        ${renderMarkdown(intro)}
        ${cards}`;
      const links = [{ id: "top", label: "How to read this" }].concat(groups.map((g) => ({ id: slug(g), label: g })));
      return layout(toc(links), sheet);
    }
    const ev = state.manifest.evidence.find((e) => e.id === hashId);
    if (!ev) {
      return layout(toc([]), `<h1>Not found</h1><p>No test with id ${esc(hashId)}. <a href="${ROOT}/evidence/">Back to the tests</a>.</p>`);
    }
    const body = await text(ev.file);
    const prereg = ev.prereg ? `
      <div class="prereg" id="prereg">
        <h4>Pre-registration</h4>
        <p><strong>${esc(ev.prereg.name)}</strong>, written ${esc(ev.prereg.written)}.</p>
        ${ev.prereg.sha256 ? `<p>sha256 <code>${esc(ev.prereg.sha256)}</code></p>` : `<p>No sha256 is given for this file.</p>`}
        <p>${esc(ev.prereg.pass)}</p>
      </div>` : `<div class="prereg" id="prereg"><h4>Pre-registration</h4><p>This work predates the December 2026 pre-registrations. The method is the one the notes describe. No sha256 is given in the sources used here.</p></div>`;
    const rendered = renderMarkdown(body).replace('<div class="chart-slot" data-chart="prereg"></div>', prereg);
    const withPrereg = rendered.includes('id="prereg"') ? rendered : rendered + prereg;
    const sheet = `
      <div class="kicker"><a href="${ROOT}/evidence/">Evidence</a> · ${esc(ev.code)}</div>
      <h1 id="top">${esc(ev.title)}</h1>
      <p class="byline">${esc(ev.solidity)}</p>
      <div class="finding ${esc(ev.tone)}"><span class="finding-label">Finding</span>
        <p>${esc(ev.finding[0])}</p><p>${esc(ev.finding[1])}</p>
      </div>
      ${withPrereg}`;
    const links = [{ id: "top", label: "Finding" }];
    const tmp = document.createElement("div");
    tmp.innerHTML = renderMarkdown(body);
    tmp.querySelectorAll("h2").forEach((h) => links.push({ id: h.id, label: h.textContent, sub: true }));
    return layout(toc(links), sheet);
  }

  async function renderReview() {
    const md = await text("/content/review.md");
    const sheet = `
      <div class="kicker">Review</div>
      <h1 id="top">What happens next</h1>
      <p class="dek">Dates already written into this revision. Nothing here adds a test or moves a threshold.</p>
      ${renderMarkdown(md)}`;
    return layout(toc([{ id: "top", label: "Review dates" }, { id: "tests-not-yet-run", label: "Tests not yet run", sub: true }]), sheet);
  }

  async function renderGlossary() {
    const items = state.glossary.map((g) => `
      <dt id="${g.id}">${esc(g.term)}</dt>
      <dd>${inline(g.definition)}</dd>`).join("");
    const links = state.glossary.map((g) => ({ id: g.id, label: g.term }));
    const sheet = `
      <div class="kicker">Glossary</div>
      <h1 id="top">Terms</h1>
      <p>Underlined words in the rules open the short definition. On a small screen, tap once for the definition and again to open it here.</p>
      <dl class="glossary-list">${items}</dl>`;
    return layout(toc(links), sheet);
  }

  async function main() {
    const app = document.getElementById("app");
    const page = document.body.dataset.page;
    try {
      const [meta, glossary, manifest] = await Promise.all([
        getJSON("/content/meta.json"),
        getJSON("/content/glossary.json"),
        getJSON("/content/manifest.json"),
      ]);
      state.meta = meta;
      state.glossary = glossary;
      state.manifest = manifest;
      document.title = `${meta.proposed ? "Proposed " : ""}${meta.revision} — ${meta.title}`;
      const banner = meta.proposed ? `<div class="banner"><strong>Proposed.</strong> ${esc(meta.proposedBanner)}</div>` : "";
      let body = "";
      if (page === "overview") body = await renderOverview();
      else if (page === "rules") body = await renderRules();
      else if (page === "review") body = await renderReview();
      else if (page === "glossary") body = await renderGlossary();
      else if (page === "evidence") body = await renderEvidence((location.hash || "").replace("#", ""));
      app.innerHTML = banner + `<div class="shell">${brand()}${nav(page)}${body}</div>`;
      await hydrate(app);
      if (!state.ruleBodies) state.ruleBodies = {};
      for (const sec of manifest.sections) {
        const md = await text(sec.file);
        const parts = splitMarked(md, "rule");
        parts.blocks.forEach((b) => { state.ruleBodies[b.id] = b.body; });
      }
      await text("/content/overview.md");
      await text("/content/review.md");
      await Promise.all(manifest.evidence.map((ev) => text(ev.file)));
      wireSearch(buildIndex());
      wireToc();
      if (!window.__condorDocWired) {
        window.__condorDocWired = true;
        wireTerms();
        document.addEventListener("scroll", () => {
          const navRow = document.getElementById("nav-row");
          if (navRow) navRow.classList.toggle("stuck", navRow.getBoundingClientRect().top <= 0);
        }, { passive: true });
      }
      if (location.hash && page !== "evidence") {
        const el = document.getElementById(location.hash.slice(1));
        if (el) el.scrollIntoView();
      }
    } catch (err) {
      app.innerHTML = `<div class="shell"><p class="err">The rulebook did not load. ${esc(err.message)}</p></div>`;
      console.error(err);
    }
  }

  let booting = false;
  const boot = () => {
    if (booting) return;
    booting = true;
    main().finally(() => { booting = false; });
  };
  window.addEventListener("hashchange", () => {
    if (document.body.dataset.page === "evidence") boot();
  });
  boot();
})();
