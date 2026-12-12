# ARCTIC Program Overview

*Citation counts and FWCI sourced from OpenAlex (structured scholarly index; counts differ from Google Scholar, which also indexes preprints and theses).*

```js
const portfolio = await FileAttachment("data/portfolio.json").json();
const pubs = await FileAttachment("data/publications.csv").csv({typed: true});
const isPub = (d) => d.is_published === true || String(d.is_published).toLowerCase() === "true";

const published = pubs.filter(isPub);
const totalCitations = d3.sum(published, d => d.citations || 0);
const citedPct = d3.mean(published, d => (d.citations || 0) > 0 ? 1 : 0) || 0;

const cleanList = (v) => {
  if (!v) return "N/A";
  if (Array.isArray(v)) return v.join(", ");
  return String(v).replace(/[\[\]"]/g, "").trim() || "N/A";
};

const fmtDate = (v) => {
  if (!v) return "—";
  const d = new Date(v);
  return isNaN(d) ? String(v) : d.toLocaleDateString("en-US", {month: "short", year: "numeric", timeZone: "UTC"});
};
```

<div class="grid grid-cols-4">
  <div class="card">
    <h2>Active Programs</h2>
    <span class="big">${portfolio.length}</span>
  </div>
  <div class="card">
    <h2>Published Works</h2>
    <span class="big">${published.length}</span>
    <span class="muted">${pubs.length - published.length} pending / in progress</span>
  </div>
  <div class="card">
    <h2>Total Citations</h2>
    <span class="big">${totalCitations.toLocaleString()}</span>
  </div>
  <div class="card">
    <h2>% Cited</h2>
    <span class="big">${(citedPct * 100).toFixed(0)}%</span>
  </div>
</div>

## Active Cohorts

```js
display(html`<div class="grid grid-cols-3">
  ${portfolio.map(p => {
    const isOnTrack = String(p.health_check || "").toLowerCase() === "on track";
    return html`
      <div class="card" style="display:flex;flex-direction:column;gap:0.5rem;">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <strong style="font-size:1.15rem;">${p.proj_acronym}</strong>
          <span style="padding:2px 10px;border-radius:999px;font-size:0.75rem;font-weight:600;background:${isOnTrack ? "#dcfce7" : "#e2e8f0"};color:${isOnTrack ? "#166534" : "#334155"};">
            ${p.health_check || "Active"}
          </span>
        </div>
        <div style="font-size:0.85rem;color:var(--theme-foreground-muted);">${p.program_name}</div>
        <div style="font-size:0.85rem;margin-top:0.25rem;display:flex;flex-direction:column;gap:0.2rem;">
          <div><strong>PI:</strong> ${cleanList(p.principal_investigator)}</div>
          <div><strong>PM:</strong> ${cleanList(p.program_manager)}</div>
          <div><strong>Timeline:</strong> ${fmtDate(p.kickoff_date_raw)} →${fmtDate(p.end_date_raw)}</div>
        </div>
        ${p.project_website ? html`<a href="${p.project_website}" target="_blank" rel="noopener noreferrer" style="font-size:0.8rem;margin-top:auto;">Program Website ↗</a>` : ""}
      </div>
    `;
  })}
</div>`);
```
