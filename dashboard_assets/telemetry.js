const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
const fixture = `<svg class="fixture" viewBox="0 0 56 45" aria-hidden="true">
  <path class="beam" d="M27 12h17l10 31H18Z" fill="#f2df76" fill-opacity=".48"/>
  <path d="M15 43V21q0-8 11-11l13-4q5-1 6 2T40 12l-13 2" fill="none"
        stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
  <path class="core" d="m28 13 14-3" stroke="#f2df76" stroke-width="2.8" stroke-linecap="round"/>
</svg>`;
const metricIcons = {
  vehicles: '<path d="M4 16v-3l2-1 2-5h8l2 5 2 1v5m-16 0v2m16-2v2M4 18h16M7 15h2m6 0h2M6 12h12"/>',
  people: '<circle cx="13" cy="5" r="2"/><path d="m6 23 3-8m6 8-2-8-3-2 1-5m-1 2-4 3m6-3 3 4h4"/>',
  density: '<path d="M5 21v-5m7 5V11m7 10V5" stroke-width="3"/>',
  target: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19m0-14-1.5 1.5M6.5 17.5 5 19"/>',
};
const statusFields = [
  ["Observed lamp","observed"], ["Simulated status","simulated"],
  ["Brightness","brightness"], ["Target","target"], ["Visual status","visual"],
  ["Severity","severity"], ["Active faults","fault"],
];
const meterKeys = new Set(["target", "brightness", "energy"]);
const states = new WeakMap();
const formatters = new Map();
function fmt(num, digits) {
  if (!formatters.has(digits)) {
    formatters.set(digits, new Intl.NumberFormat("en-US", {
      minimumFractionDigits:digits, maximumFractionDigits:digits,
    }));
  }
  return formatters.get(digits).format(num);
}
const show = (value) => value === null || value === undefined || value === "" ? "—" : String(value);
const pretty = (value) => typeof value === "string" ? value.toLowerCase().replace(/\b[a-z]/g, c => c.toUpperCase()) : show(value);
const percent = value => typeof value === "number" ? `${fmt(value, 1)}%` : "—";

function metric(key) {
  const node = document.createElement("div");
  node.className = "metric";
  node.dataset.key = key;
  node.innerHTML = '<span></span><strong><b style="font-weight:inherit"></b><small class="metric-unit"></small></strong>';
  if (metricIcons[key]) {
    node.insertAdjacentHTML("beforeend", `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none"
      stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${metricIcons[key]}</svg>`);
  }
  if (meterKeys.has(key)) {
    node.insertAdjacentHTML("beforeend", '<span class="metric-meter" aria-hidden="true"></span>');
  }
  return node;
}

function updateMetric(tile, item, previous) {
  const [label, body] = tile.children;
  const [value, unit] = body.children;
  label.textContent = item.label;
  unit.textContent = item.value == null ? "" : item.unit || "";
  const meter = tile.querySelector(".metric-meter");
  if (meter && (item.level !== previous?.level || item.value !== previous?.value)) {
    const level = item.key === "energy" ? item.level : item.value == null ? null : item.value / 100;
    const known = Number.isFinite(level);
    tile.toggleAttribute("data-meter-known", known);
    meter.style.setProperty("--meter-level", known ? Math.max(0, Math.min(1, level)) : 0);
  }
  if (previous?.value === item.value && previous?.digits === item.digits) return;
  const animation = states.get(value);
  if (animation?.frame) cancelAnimationFrame(animation.frame);
  if (typeof item.value !== "number" || !Number.isFinite(item.value)) {
    value.textContent = show(item.value);
    states.delete(value);
    return;
  }
  const digits = item.digits ?? 0;
  const target = item.value;
  const startValue = animation?.display ?? 0;
  if (motion.matches || startValue === target) {
    value.textContent = fmt(target, digits);
    states.set(value, {display:target});
    return;
  }
  const startTime = performance.now();
  const state = {display:startValue, frame:0};
  states.set(value, state);
  function tick(now) {
    if (!value.isConnected) return;
    const t = motion.matches ? 1 : Math.min(1, (now - startTime) / 260);
    state.display = startValue + (target - startValue) * (1 - (1 - t)**3);
    const formatted = fmt(state.display, digits);
    if (value.textContent !== formatted) value.textContent = formatted;
    state.frame = t < 1 ? requestAnimationFrame(tick) : 0;
  }
  state.frame = requestAnimationFrame(tick);
}

function fieldValue(item, field) {
  return ["brightness", "target"].includes(field) ? percent(item[field]) : pretty(item[field]);
}

function statusTable(root, items) {
  let body = root.querySelector("tbody");
  if (!body) {
    root.tabIndex = 0;
    root.innerHTML = `<table><thead><tr><th scope="col">Streetlight</th>
      ${statusFields.map(([label]) => `<th scope="col">${label}</th>`).join("")}</tr></thead><tbody></tbody></table>`;
    body = root.querySelector("tbody");
  }
  items.forEach((item, index) => {
    const row = body.rows[index] || body.insertRow();
    const values = [item.id, ...statusFields.map(([, field]) => fieldValue(item, field))];
    values.forEach((value, index) => {
      const cell = row.cells[index] || row.insertCell();
      if (statusFields[index - 1]?.[1] === "severity") {
        if (!cell.firstChild) {
          cell.insertAdjacentHTML("afterbegin", '<span class="severity-dot" aria-hidden="true"></span>');
          cell.append(document.createTextNode(""));
        }
        if (cell.lastChild.data !== value) cell.lastChild.data = value;
      } else if (cell.textContent !== value) {
        cell.textContent = value;
      }
    });
    const severity = item.severity?.toLowerCase() || "";
    if (row.dataset.severity !== severity) row.dataset.severity = severity;
  });
}

function paintRoad(root, items, events) {
  let road = root.querySelector(".road");
  if (!road) {
    root.innerHTML = `<div class="road"><div class="roadway"></div><span class="grass" aria-hidden="true"></span>
      ${items.map((item, i) => `
      <button type="button" class="road-lamp ${i >= 3 ? "opposite" : ""}" aria-pressed="false">
        <span>${item.id}</span>${fixture}<b></b>
      </button>`).join("")}</div>
      <div class="inspect" hidden><header><strong></strong><button type="button" aria-label="Close lamp details">Close</button></header>
        <dl>${statusFields.map(([label, field]) => `<div><dt>${label}</dt><dd data-field="${field}"></dd></div>`).join("")}</dl>
        <div class="lamp-events"></div></div>`;
    road = root.querySelector(".road");
  }
  const lamps = [...road.querySelectorAll("button")];
  const inspector = root.querySelector(".inspect");
  function select(id) {
    const item = items.find(candidate => candidate.id === id);
    root.dataset.selection = id || "";
    inspector.hidden = !item;
    lamps.forEach((button, index) => button.setAttribute("aria-pressed", String(items[index].id === id)));
    if (!item) return;
    inspector.querySelector("strong").textContent = `Streetlight ${id}`;
    for (const [, field] of statusFields) {
      inspector.querySelector(`[data-field="${field}"]`).textContent = fieldValue(item, field);
    }
    const actions = inspector.querySelector(".lamp-events");
    if (actions.dataset.selection === id && actions.dataset.events === JSON.stringify(events)) return;
    actions.dataset.selection = id;
    actions.dataset.events = JSON.stringify(events);
    actions.replaceChildren(...events.filter(event => event.light === id).map(event => {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = `Watch ${event.kind === "RECOVERY" ? "recovery" : "fault"} · ${pretty(event.name)} · ${event.time.toFixed(2)} s`;
      button.onclick = () => document.dispatchEvent(new CustomEvent("streetlight-seek", {detail:event}));
      return button;
    }));
  }

  lamps.forEach((button, index) => {
    const item = items[index];
    button.dataset.severity = item.severity?.toLowerCase() || "";
    button.dataset.flicker = String(item.flicker);
    button.style.setProperty("--lamp-level", Math.max(0, Math.min(100, item.brightness ?? 0)) / 100);
    button.querySelector("b").textContent = percent(item.brightness);
    button.setAttribute("aria-label", `Inspect ${item.id}`);
    button.onclick = () => select(root.dataset.selection === item.id ? "" : item.id);
  });
  inspector.querySelector("header button").onclick = () => {
    lamps.find((_, index) => items[index].id === root.dataset.selection)?.focus();
    select("");
  };
  select(root.dataset.selection || "");
  return select;
}

export default function ({parentElement, data}) {
  let root = parentElement.querySelector(".telemetry");
  if (!root) {
    root = document.createElement("div");
    root.className = `telemetry ${data.kind}`;
    root.setAttribute("role","group");
    root.setAttribute("aria-label", data.kind === "metrics" ? "Traffic and lighting metrics" : "Six streetlight monitors");
    parentElement.append(root);
  }
  let selectLamp;
  function render(items) {
    if (data.kind === "lamps") {
      selectLamp = paintRoad(root, items, data.events);
      return;
    }
    if (data.kind === "status") {
      statusTable(root, items);
      return;
    }
    const previous = states.get(root) || [];
    items.forEach((item, index) => {
      if (!root.children[index]) root.append(metric(item.key));
      updateMetric(root.children[index], item, previous[index]);
    });
    while (root.children.length > items.length) root.lastElementChild.remove();
    states.set(root, items);
  }

  render(data.items);
  const monitor = data.kind === "lamps" ? document.querySelector(".st-key-streetlight_cards") : null;
  const select = event => selectLamp?.(event.detail);
  monitor?.addEventListener("select-streetlight", select);
  const main = document.querySelector('[data-testid="stMain"]');
  if (!data.live || !main) return () => monitor?.removeEventListener("select-streetlight", select);

  const selector = ".ss-telemetry-feed";
  let previousPayload;
  function syncFeed() {
    const payload = main.querySelector(selector)?.dataset.values;
    if (payload && payload !== previousPayload) {
      previousPayload = payload;
      render(JSON.parse(payload)[data.kind === "status" ? "lamps" : data.kind]);
    }
  }
  const observer = new MutationObserver(mutations => {
    if (mutations.some(({type, addedNodes}) => type === "attributes" ||
      [...addedNodes].some(node => node.nodeType === 1 &&
        (node.matches(selector) || node.querySelector(selector))))) syncFeed();
  });
  observer.observe(main, {childList:true, subtree:true, attributes:true, attributeFilter:["data-values"]});
  syncFeed();
  return () => {
    observer.disconnect();
    monitor?.removeEventListener("select-streetlight", select);
  };
}
