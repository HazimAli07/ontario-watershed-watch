const byId = (id) => document.getElementById(id);
const colors = ["#2e7678", "#15535a", "#ae542e"];
const measures = {
  CLIDUR: { name: "Chloride", unit: "mg/L", scale: 1 },
  PPUT: { name: "Total phosphorus", unit: "µg/L", scale: 1000 },
  NNOTUR: { name: "Nitrate + nitrite", unit: "mg/L", scale: 1 },
  RSP: { name: "Suspended solids", unit: "mg/L", scale: 1 },
};
const places = [
  ["Superior", -88.1, 47.85], ["Michigan", -87.0, 43.92], ["Huron", -82.8, 44.62],
  ["Erie", -81.6, 41.86], ["Ontario", -77.80, 43.70], ["Nipigon", -88.5, 50.1],
];
const pageSize = 8;
const numberFormat = new Intl.NumberFormat("en-CA", { maximumFractionDigits: 3 });
const format = (value) => numberFormat.format(value);
const byCode = new Map();
const state = {
  audit: null, lakes: [], rows: [], matches: [], selected: null, points: [],
  code: byId("analyte").value, breaks: [0, 0], page: 0, request: 0,
};

function node(tag, text, attributes = {}) {
  const element = document.createElement(tag);
  element.textContent = text;
  for (const [name, value] of Object.entries(attributes)) element.setAttribute(name, value);
  return element;
}

async function json(name) {
  const response = await fetch(new URL(name + ".json", import.meta.url));
  if (!response.ok) throw new Error("Could not load " + name);
  return response.json();
}

function failure(error) {
  byId("error").textContent = "The atlas data could not be loaded. Reload the page or open the source tables on GitHub.";
  byId("error").hidden = false;
  console.error(error);
}

function printValue(value) {
  const { unit, scale } = measures[state.code];
  return format(value * scale) + " " + unit;
}

function recordRow(row) {
  const [id, name, location, coordinates, median, p90, total, censored, date] = row;
  return { id, name, location, coordinates, median, p90, total, censored, date };
}

function facts(target, rows) {
  target.replaceChildren(...rows.map(([label, value]) => {
    const entry = node("div", "");
    entry.append(node("dt", label), node("dd", value));
    return entry;
  }));
}

function renderStation() {
  const site = state.selected;
  byId("station-heading").textContent = site?.name || site?.id || "No matching station";
  byId("station-location").textContent = site ? site.location || "Location description unavailable" : "";
  const median = byId("station-median");
  median.replaceChildren();
  if (site) {
    median.append(printValue(site.median), node("span", "Median concentration"));
    facts(byId("station-facts"), [
      ["90th percentile", printValue(site.p90)],
      ["Readings", format(site.total)],
      ["Below detection limit", format(site.censored)],
      ["Last sampled", site.date],
      ["Station ID", site.id],
      ["Coordinates", site.coordinates ? format(site.coordinates[1]) + "° N, " + format(-site.coordinates[0]) + "° W" : "Unavailable"],
    ]);
  } else {
    byId("station-facts").replaceChildren();
  }
  byId("extent").querySelector('option[value="station"]').disabled = !site?.coordinates;
  if (!site?.coordinates && byId("extent").value === "station") byId("extent").value = "network";
}

function bounds() {
  const view = byId("extent").value;
  if (view === "horseshoe") return [-79.7, 43.64, 1.98, 0.93];
  if (view === "station" && state.selected?.coordinates) {
    return [...state.selected.coordinates, 0.52, 0.34];
  }
  return [-83.9, 45.95, 10.15, 4.45];
}

function renderMap() {
  const canvas = byId("map");
  const { width, height } = canvas.getBoundingClientRect();
  if (!width || !height) return;
  const density = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.round(width * density);
  canvas.height = Math.round(height * density);
  const ctx = canvas.getContext("2d");
  ctx.scale(density, density);
  ctx.fillStyle = "#e8e8da";
  ctx.fillRect(0, 0, width, height);
  const [longitude, latitude, spanX, spanY] = bounds();
  const longitudeScale = Math.cos(latitude * Math.PI / 180);
  const step = Math.min((width - 26) / (2 * spanX * longitudeScale), (height - 32) / (2 * spanY));
  const project = ([x, y]) => [
    width / 2 + (x - longitude) * longitudeScale * step,
    height / 2 - (y - latitude) * step,
  ];
  const increment = byId("extent").value === "network" ? 2 : byId("extent").value === "horseshoe" ? .5 : .2;
  ctx.strokeStyle = "#b5bcb0";
  ctx.fillStyle = "#516460";
  ctx.lineWidth = .55;
  ctx.font = "10px system-ui";
  ctx.beginPath();
  for (let x = -98; x <= -72 + 1e-8; x += increment) {
    const [edge] = project([x, latitude]);
    if (edge <= 18 || edge >= width - 30) continue;
    ctx.moveTo(edge, 0);
    ctx.lineTo(edge, height - 18);
    ctx.fillText(format(-x) + "° W", edge - 14, height - 6);
  }
  for (let y = 40; y <= 53 + 1e-8; y += increment) {
    const [, edge] = project([longitude, y]);
    if (edge <= 14 || edge >= height - 20) continue;
    ctx.moveTo(33, edge);
    ctx.lineTo(width, edge);
    ctx.fillText(format(y) + "° N", 4, edge + 3);
  }
  ctx.stroke();

  ctx.beginPath();
  for (const polygon of state.lakes) {
    for (const ring of polygon) {
      const [first, ...rest] = ring;
      ctx.moveTo(...project(first));
      for (const coordinate of rest) ctx.lineTo(...project(coordinate));
      ctx.closePath();
    }
  }
  ctx.fillStyle = "#c6dfe0";
  ctx.strokeStyle = "#94b3ae";
  ctx.fill("evenodd");
  ctx.stroke();

  ctx.font = "italic 13px Georgia";
  ctx.fillStyle = "#385d61";
  for (const [name, x, y] of places) {
    const [left, top] = project([x, y]);
    if (left > 12 && left < width - 60 && top > 13 && top < height - 19) ctx.fillText(name, left, top);
  }

  state.points = [];
  for (const site of [...state.matches].reverse()) {
    if (!site.coordinates) continue;
    const [x, y] = project(site.coordinates);
    if (x < 0 || x > width || y < 0 || y > height) continue;
    const band = site.median >= state.breaks[1] ? 2 : site.median >= state.breaks[0] ? 1 : 0;
    ctx.beginPath();
    ctx.arc(x, y, [2.45, 3, 3.7][band], 0, 2 * Math.PI);
    ctx.fillStyle = colors[band];
    ctx.fill();
    state.points.push({ site, x, y });
  }

  const marker = state.points.find(({ site }) => site === state.selected);
  if (marker) {
    const { x, y } = marker;
    ctx.beginPath();
    ctx.arc(x, y, 8, 0, 2 * Math.PI);
    ctx.strokeStyle = "#fffdf5";
    ctx.lineWidth = 4;
    ctx.stroke();
    ctx.strokeStyle = "#1a3534";
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }
  const unmapped = state.matches.filter((site) => !site.coordinates).length;
  byId("map-status").textContent = format(state.points.length) + " on map · " +
    format(state.matches.length) + " matching stations" + (unmapped ? " · " + unmapped + " without coordinates" : "");
}

function renderLegend() {
  const legend = byId("legend");
  const labels = ["Below " + printValue(state.breaks[0]), "≥ " + printValue(state.breaks[0]), "≥ " + printValue(state.breaks[1])];
  legend.replaceChildren(...labels.map((label, i) => {
    const group = node("span", "", { class: "legend-group" });
    const swatch = node("i", "", { class: "swatch", "aria-hidden": "true" });
    swatch.style.backgroundColor = colors[i];
    group.append(swatch, label);
    return group;
  }));
}

function setStation(site, moveToPage = false) {
  state.selected = site;
  if (moveToPage) state.page = Math.floor(state.matches.indexOf(site) / pageSize);
  renderStation();
  renderMap();
  for (const button of byId("station-rows").querySelectorAll("button")) {
    button.setAttribute("aria-pressed", String(button.dataset.stationId === site.id));
  }
  if (moveToPage) renderDirectory();
}

function renderDirectory() {
  const rows = state.matches.slice(state.page * pageSize, (state.page + 1) * pageSize);
  const body = byId("station-rows");
  body.replaceChildren();
  byId("median-heading").textContent = "Median (" + measures[state.code].unit + ")";
  for (const site of rows) {
    const row = node("tr", "");
    const button = node("button", site.name || "Unnamed station", {
      type: "button", "data-station-id": site.id, "aria-pressed": String(site === state.selected),
      "aria-label": (site.name || "Unnamed station") + ", " + site.id,
    });
    button.addEventListener("click", () => setStation(site));
    const selectCell = node("td", "");
    selectCell.append(button);
    row.append(selectCell, node("td", site.id),
      node("td", format(site.median * measures[state.code].scale)),
      node("td", format(site.total)), node("td", site.date));
    body.append(row);
  }
  if (!rows.length) {
    const row = node("tr", "");
    row.append(node("td", "No stations match your search.", { colspan: "5" }));
    body.append(row);
  }
  const pages = Math.ceil(state.matches.length / pageSize);
  byId("page-status").textContent = pages ? (state.page + 1) + " of " + pages : "0 results";
  byId("previous").disabled = state.page === 0;
  byId("next").disabled = state.page >= pages - 1;
  byId("export").disabled = !rows.length;
}

function applyFilters(selectedId) {
  const search = byId("query").value.toLocaleLowerCase().trim();
  state.matches = state.rows.filter((site) =>
    [site.name, site.id, site.location].some((value) => value.toLocaleLowerCase().includes(search)));
  state.selected = state.matches.find((site) => site.id === selectedId) || state.matches[0] || null;
  state.page = 0;
  renderStation();
  renderMap();
  renderDirectory();
}

function renderHistory() {
  const historic = state.audit.network;
  const chosenYear = Number(byId("year").value);
  const max = Math.max(...historic.map(([, measurements]) => measurements));
  const selected = historic.find(([year]) => year === chosenYear);
  byId("bars").replaceChildren(...historic.map(([year, count]) => {
    const bar = node("span", "", { title: year + ": " + format(count) + " measurements" });
    bar.style.height = 100 * count / max + "%";
    if (year === chosenYear) bar.classList.add("active");
    return bar;
  }));
  byId("annual-selected").textContent = chosenYear + " · " + format(selected[1]) + " measurements · " +
    format(selected[2]) + " sampled station IDs";
  const matched = state.audit.matched.filter(([code]) => code === state.code);
  byId("matched-title").textContent = measures[state.code].name + " at matched stations";
  byId("matched-note").textContent = format(matched[0][3]) +
    " station IDs had at least five numeric readings in each year. Values are medians of station medians.";
  facts(byId("matched-values"), matched.map(([, year, value]) => [year, printValue(value)]));
}

async function loadMeasure(code) {
  const request = ++state.request;
  const stations = byCode.get(code) || (await json(code)).map(recordRow);
  byCode.set(code, stations);
  if (request !== state.request) return;
  const ordered = stations.map((site) => site.median).sort((left, right) => left - right);
  state.breaks = [.5, .9].map((p) => ordered[Math.floor(p * (ordered.length - 1))]);
  state.code = code;
  state.rows = stations;
  applyFilters(state.selected?.id);
  renderLegend();
  renderHistory();
  byId("error").hidden = true;
}

function download() {
  const header = ["station_id", "waterbody", "location", "longitude", "latitude", "analyte",
    "median_mg_l", "p90_mg_l", "readings", "below_detection", "latest_sample"];
  const records = state.matches.map((site) => [
    site.id, site.name, site.location, site.coordinates?.[0] ?? "", site.coordinates?.[1] ?? "",
    state.code, site.median, site.p90, site.total, site.censored, site.date,
  ]);
  const escape = (field) => {
    const text = typeof field === "string" && /^[=+@\-\t\r]/.test(field) ? "'" + field : String(field);
    return '"' + text.replaceAll('"', '""') + '"';
  };
  const csv = [header, ...records].map((row) => row.map(escape).join(",")).join("\r\n") + "\r\n";
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const link = node("a", "", { href: url, download: "ontario-stations-2025-" + state.code + ".csv" });
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function initialize() {
  [state.audit, state.lakes] = await Promise.all([json("audit"), json("lakes")]);
  byId("year").replaceChildren(...state.audit.network.map(([year]) => node("option", year, { value: year })));
  byId("year").value = state.audit.network.at(-1)[0];
  byId("record-count").replaceChildren(format(state.audit.snapshot.raw_rows), " ", node("small", "source measurements"));
  await loadMeasure(byId("analyte").value);
  byId("analyte").addEventListener("change", () => loadMeasure(byId("analyte").value).catch(failure));
  byId("query").addEventListener("input", () => applyFilters(state.selected?.id));
  byId("extent").addEventListener("change", renderMap);
  byId("year").addEventListener("change", renderHistory);
  byId("export").addEventListener("click", download);
  byId("previous").addEventListener("click", () => { state.page -= 1; renderDirectory(); });
  byId("next").addEventListener("click", () => { state.page += 1; renderDirectory(); });
  document.querySelector("form").addEventListener("submit", (event) => event.preventDefault());
  byId("map").addEventListener("click", (event) => {
    const rect = byId("map").getBoundingClientRect();
    let nearest = null;
    let distance = 13;
    for (const { site, x, y } of state.points) {
      const candidate = Math.hypot(x - event.clientX + rect.left, y - event.clientY + rect.top);
      if (candidate < distance) {
        distance = candidate;
        nearest = site;
      }
    }
    if (nearest) setStation(nearest, true);
  });
  new ResizeObserver(renderMap).observe(byId("map"));
}

initialize().catch(failure);
