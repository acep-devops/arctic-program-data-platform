<nav class="portal-nav">
  <a href="./" class="active">Overview</a>
  <a href="./impact">Publications &amp; Impact</a>
  <a href="./explorer">Spatial Explorer</a>
</nav>

# Bibliometrics & Citation Impact

```js
const pubs = await FileAttachment("data/publications.csv").csv({typed: true});

const isPub = (d) => d.is_published === true || String(d.is_published).toLowerCase() === "true";

// Shorten verbose Airtable publication types for a clean legend
const shortType = (t) => {
  const s = String(t || "").toLowerCase();
  if (s.includes("journal")) return "Journal Article";
  if (s.includes("conference")) return "Conference";
  if (s.includes("grey") || s.includes("report") || s.includes("white paper")) return "Report / Grey Lit";
  if (s.includes("book") || s.includes("thesis") || s.includes("dissertation")) return "Book / Thesis";
  return "Other";
};

// Extract clean "ARCTIC 1, ARCTIC 2" tags from long Airtable strings
const shortCohort = (c) => {
  const matches = String(c || "").match(/ARCTIC\s*[123]/gi);
  return matches ? [...new Set(matches.map(m => m.toUpperCase().replace(/\s+/, " ")))].join(", ") : "Unassigned";
};

// Build a clickable URL from a DOI or raw link
const toUrl = (raw) => {
  if (!raw) return null;
  const s = String(raw).trim();
  const doi = s.match(/10\.\d{4,9}\/[-._;()/:A-Za-z0-9]+/);
  if (doi) {
    // Strip trailing punctuation like ., ), ], ;
    const cleanDoi = doi[0].replace(/[.,;)\]]+$/, "");
    return `https://doi.org/${encodeURI(cleanDoi)}`;
  }
  const urlMatch = s.match(/https?:\/\/[^\s<>"]+/i);
  return urlMatch ? encodeURI(urlMatch[0].replace(/[.,;)\]]+$/, "")) : null;
};

const enriched = pubs.map(d => ({
  ...d,
  clean_type: shortType(d.pub_type),
  clean_cohort: shortCohort(d.cohort),
  url: toUrl(d.doi_or_link)
}));

const selectedCohort = view(Inputs.radio(["All", "ARCTIC 1", "ARCTIC 2", "ARCTIC 3"], {value: "All", label: "Cohort"}));
const onlyPublished = view(Inputs.toggle({label: "Published works only", value: true}));
```

```js
const filtered = enriched.filter(d => {
  const cohortMatch = selectedCohort === "All" || d.clean_cohort.includes(selectedCohort);
  const statusMatch = !onlyPublished || isPub(d);
  return cohortMatch && statusMatch;
});
const chartData = filtered.filter(d => Number.isFinite(d.year));
```

<div class="card">
  <h2>Publications by Year</h2>
  ${Plot.plot({
    width: 960,
    height: 340,
    marginLeft: 45,
    color: {
      legend: true,
      domain: ["Journal Article", "Conference", "Report / Grey Lit", "Book / Thesis", "Other"],
      range: ["#1d4ed8", "#0ea5e9", "#f59e0b", "#8b5cf6", "#94a3b8"]
    },
    x: {tickFormat: "d", label: "Year"},
    y: {grid: true, label: "Publications"},
    marks: [
      Plot.barY(chartData, Plot.groupX({y: "count"}, {x: "year", fill: "clean_type", tip: true})),
      Plot.ruleY([0])
    ]
  })}
</div>

## Publications Catalog

*Citation counts and FWCI sourced from OpenAlex (structured scholarly index; counts differ from Google Scholar, which also indexes preprints and theses).*

```js
const search = view(Inputs.search(filtered, {placeholder: "Search title, topic, type, or cohort..."}));
```

<div class="card">

```js
display(Inputs.table(search, {
  columns: ["year", "clean_cohort", "clean_type", "title", "citations", "fwci", "primary_topic"],
  header: {
    year: "Year",
    clean_cohort: "Cohort",
    clean_type: "Type",
    title: "Title",
    citations: "Citations",
    fwci: "FWCI",
    primary_topic: "Topic"
  },
  width: {
    year: 55,
    clean_cohort: 95,
    clean_type: 125,
    title: 380,
    citations: 75,
    fwci: 60,
    primary_topic: 200
  },
  format: {
    year: d => d ? String(d) : "—",
    fwci: d => d != null ? d.toFixed(2) : "—",
    primary_topic: d => d || "—",
    title: (d, i, data) => {
      const row = data[i];
      return row.url
        ? html`<a href="${row.url}" target="_blank" rel="noopener noreferrer" style="color:#1d4ed8;text-decoration:none;font-weight:500;">${d} ↗</a>`
        : d;
    }
  },
  sort: "citations",
  reverse: true,
  rows: 18
}));
```

</div>
