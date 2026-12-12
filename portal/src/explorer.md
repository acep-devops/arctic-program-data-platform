<nav class="portal-nav">
  <a href="./" class="active">Overview</a>
  <a href="./impact">Publications &amp; Impact</a>
  <a href="./explorer">Spatial Explorer</a>
</nav>

# Spatial & Thematic Explorer

```js
import * as topojson from "npm:topojson-client";

const rawSpatial = await FileAttachment("data/spatial.json").json();
const world = await fetch("[https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json](https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json)").then(r => r.json());
const land = topojson.feature(world, world.objects.land);
const borders = topojson.mesh(world, world.objects.countries, (a, b) => a !== b);

const spatial = rawSpatial
  .map(d => ({
    ...d,
    lat: Number(d.lat ?? d.latitude),
    lon: Number(d.lon ?? d.lng ?? d.longitude),
    _title: d.subtask_name || d.project_name || d.program_name || d.location || d.community || d.title || "Project Location"
  }))
  .filter(d => Number.isFinite(d.lat) && Number.isFinite(d.lon));

const viewMode = view(Inputs.radio(["3D Globe", "Flat Map"], {value: "3D Globe", label: "Map View"}));
```

<div class="card">

```js
display(Plot.plot({
  width: 960,
  height: 540,
  projection: viewMode === "3D Globe"
    ? {type: "orthographic", rotate: [148, -64]}
    : {type: "equirectangular"},
  marks: [
    Plot.sphere({fill: "#dbeafe"}),
    Plot.geo(land, {fill: "#f1f5f9", stroke: "#94a3b8", strokeWidth: 0.6}),
    Plot.geo(borders, {stroke: "#cbd5e1", strokeWidth: 0.4}),
    Plot.dot(spatial, {
      x: "lon",
      y: "lat",
      r: 5.5,
      fill: "#1d4ed8",
      stroke: "#ffffff",
      strokeWidth: 1.5,
      tip: true,
      title: d => [
        d._title,
        d.cohort || d.proj_acronym ? `Cohort: ${d.cohort || d.proj_acronym}` : null,
        d.location || d.community ? `Location: ${d.location || d.community}` : null,
        `${d.lat.toFixed(3)}°N, ${d.lon.toFixed(3)}°E`
      ].filter(Boolean).join("\n")
    })
  ]
}));
```

</div>
