"use strict";
const $ = (id) => document.getElementById(id);
let currentScene = null;

async function api(path, options) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) throw new Error(`${path}: ${res.status} ${await res.text()}`);
  return res.status === 204 ? null : res.json();
}
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function spotCard(item) {
  const occ = item.occupancy || {};
  return `<div class="spot ${esc(occ.state)}"><div>${esc(item.name)}</div>
    <div class="state">${esc(occ.state)}</div>
    <div class="muted">giro ${occ.turnover ?? 0}</div></div>`;
}

function render(state, events) {
  $("simulated-badge").classList.toggle("hidden", !state.simulated);
  $("parking").innerHTML = state.parking.spots.map(spotCard).join("") ||
    '<span class="muted">sem vagas nesta cena</span>';
  $("tables").innerHTML = state.tables.items.map(spotCard).join("") ||
    '<span class="muted">sem mesas nesta cena</span>';
  $("queues").innerHTML = state.queues.length ? `<table>
    <tr><th>Fila</th><th>Pessoas</th><th>Espera estimada</th><th>Atendidos</th><th>Abandonos</th></tr>
    ${state.queues.map((q) => `<tr><td>${esc(q.name)}</td><td>${q.size}</td>
      <td>${q.estimated_wait_seconds == null ? "sem taxa medida" :
        Math.round(q.estimated_wait_seconds) + "s"}</td>
      <td>${q.served}</td><td>${q.abandoned}</td></tr>`).join("")}</table>
    <p class="muted">Método: ${esc(state.queues[0].wait_method)}</p>`
    : '<span class="muted">sem filas nesta cena</span>';
  $("lines").innerHTML = state.lines.map((l) =>
    `<div>${esc(l.name)}: entraram ${l.in_count} · saíram ${l.out_count}</div>`).join("");
  $("speed").innerHTML = state.speed_estimates.map((s) =>
    `<div>track ${s.track_id} (${esc(s.class_name)}): ~${s.estimated_kmh} km/h
     (faixa ${s.range_kmh[0]}–${s.range_kmh[1]})</div>`).join("");
  $("speed-disclaimer").textContent = state.speed_disclaimer || "";
  const fmt = (e) => `<li><b>${esc(e.type)}</b> ${esc(e.zone_id || e.line_id || "")}
    ${e.track_id != null ? "track " + e.track_id : ""} <span class="muted">t=${e.timestamp}</span></li>`;
  $("alerts").innerHTML = state.alerts.map(fmt).join("") || '<li class="muted">nenhum</li>';
  $("events").innerHTML = events.slice(-30).reverse().map(fmt).join("");
  $("status").textContent = `${state.frames_processed} quadros processados`;
}

async function refresh() {
  if (!currentScene) return;
  const [state, events] = await Promise.all([
    api(`/scenes/${currentScene}/state`), api(`/scenes/${currentScene}/events?limit=100`)]);
  render(state, events);
}

async function loadScenes(selectId) {
  const scenes = await api("/scenes");
  $("scene-select").innerHTML = scenes.map((s) =>
    `<option value="${esc(s.id)}">${esc(s.name)}${s.simulated ? " (SIMULADO)" : ""}</option>`).join("");
  currentScene = selectId || (scenes[0] && scenes[0].id) || null;
  if (currentScene) {
    $("scene-select").value = currentScene;
    $("scene-json").value = JSON.stringify(await api(`/scenes/${currentScene}`), null, 2);
    await refresh();
  }
}

$("scene-select").addEventListener("change", async (e) => {
  currentScene = e.target.value;
  $("scene-json").value = JSON.stringify(await api(`/scenes/${currentScene}`), null, 2);
  await refresh();
});
$("refresh").addEventListener("click", refresh);
$("run-demo").addEventListener("click", async () => {
  await api("/demo/run", { method: "POST", body: JSON.stringify({ frames: 24 }) });
  await loadScenes("demo");
});
$("save-scene").addEventListener("click", async () => {
  const payload = JSON.parse($("scene-json").value);
  await api(`/scenes/${currentScene}`, { method: "PUT", body: JSON.stringify(payload) });
  await refresh();
});
$("new-scene").addEventListener("click", async () => {
  const payload = JSON.parse($("scene-json").value);
  await api("/scenes", { method: "POST", body: JSON.stringify(payload) });
  await loadScenes(payload.id);
});
setInterval(() => { if ($("poll").checked) refresh().catch(() => {}); }, 3000);
loadScenes().catch((err) => { $("status").textContent = String(err); });
