// Local-first: Graph (graphology) e Sigma vêm do bundle vendorizado
// assets/vendor/blicsa-vendor.min.js (global window.BlicsaVendor). Sem rede.
const { Graph, Sigma } = window.BlicsaVendor;

// ── i18n ────────────────────────────────────────────────────────────────
// As strings saem do catálogo do app: o Python grava i18n.json ao lado de
// graph.json no diretório servido, OU injeta window.BLICSA_I18N no HTML
// (fluxo galeria, autossuficiente). Fallback: inglês embutido abaixo.
const I18N_FALLBACK = {
  map_empty: "No data to display",
  map_error: "Could not load this map. Try again, or generate the map again in Blicsa.",
  map_retry: "Try again",
  map_title: "Mapping",
  map_search_placeholder: "Search term...",
  map_reset: "Reset View",
  map_export_png: "Export PNG",
  map_clusters: "Clusters",
  map_cluster_item: "Cluster {n} ({count})",
  map_mode_network: "Network",
  map_mode_overlay: "Overlay",
  map_mode_density: "Density",
  map_metric_avg_year: "Average year",
  map_metric_avg_citations: "Average citations",
  map_metric_occurrences: "Occurrences",
  map_no_data: "{n} without data",
  map_uniform_scale: "all equal ({value})",
  map_density_radius: "Kernel radius",
  map_size_by: "Node size",
  map_size_occurrences: "Occurrences",
  map_size_strength: "Link strength",
  map_edges_capped: "{rendered} of {total} edges",
  map_gallery_save: "Save to gallery",
  map_gallery_name: "Map name",
  map_gallery_saving: "Saving…",
  map_gallery_saved: "Saved to gallery: {title}.",
  map_gallery_success: "Map saved. Open the Gallery tab in Blicsa to find it.",
  map_gallery_error: "Could not save this map. Try again.",
  map_gallery_expired: "This map is no longer available in Blicsa. Generate it again to save it.",
  map_gallery_offline: "Could not reach Blicsa. Open the app and the map again to save it.",
  map_gallery_no_map: "Generate or open a map first.",
  map_method_title: "How this map was calculated",
  map_method_unknown: "The method was not recorded in this saved map. Generate it again to see its explanation.",
  map_method_source: "Documents used to build the network: {count}.",
  map_number_locale: "en",
  map_timeline_scope: "The timeline shows when items first appear. Weights refer to the complete set of documents used in this analysis.",
  map_method_terms: "Links connect terms that occur in the same document.",
  map_method_authors: "Links connect authors of the same document.",
  map_method_cocitation: "Each link counts documents that cite both references.",
  map_method_coupling: "Each link counts the distinct references shared by the two documents.",
  map_method_citation: "An arrow goes from the citing document to the cited document identified within this corpus.",
  map_method_ipc: "Each link counts patents that share both IPC subclasses.",
  map_method_full: "Each shared document contributes 1 to the raw link weight.",
  map_method_fractional: "Each document contributes 1/(N−1), where N is its number of distinct items before map selection.",
  map_method_normalized: "The displayed weight uses association strength, scaled by the total number of occurrences. The raw weight remains available below.",
  map_link_title: "Check a link",
  map_link_hint: "Select a node to check its visible links.",
  map_link_weight: "Displayed weight: {value}.",
  map_link_raw_weight: "Weight before normalization: {value}.",
  map_link_formula: "Calculation: {raw} × {total} ÷ ({left} × {right}) = {weight}.",
  map_match_doi: "The cited document was identified by DOI.",
  map_match_openalex: "The cited document was identified by OpenAlex ID.",
  map_match_doi_openalex: "DOI and OpenAlex ID identified the same document.",
  map_match_author_year: "Approximate identification by first author and year. Check the work before interpreting this citation.",
  map_match_unknown: "The identification method was not recorded in this saved link.",
  map_citation_trail: "Before map selection: {references} references examined; {matched} unique links identified; {unmatched} unidentified; {ambiguous} ambiguous; {duplicate_targets} repeated targets; {self_citations} references to the same document.",
};
let I18N = { ...I18N_FALLBACK };

function tr(key, vars) {
  let s = (I18N && I18N[key]) || I18N_FALLBACK[key] || key;
  if (vars) {
    for (const k in vars) s = s.split("{" + k + "}").join(vars[k]);
  }
  return s;
}

async function loadI18n() {
  if (window.BLICSA_I18N) {
    I18N = { ...I18N_FALLBACK, ...window.BLICSA_I18N };
    return;
  }
  try {
    const response = await fetch("i18n.json");
    if (response.ok) {
      const data = await response.json();
      I18N = { ...I18N_FALLBACK, ...data };
    }
  } catch (err) {
    // Sem i18n.json → mantém fallback en.
  }
}

function applyStaticI18n() {
  const setText = (id, key) => {
    const el = document.getElementById(id);
    if (el) el.textContent = tr(key);
  };
  setText("map-title", "map_title");
  setText("reset-btn", "map_reset");
  setText("export-btn", "map_export_png");
  setText("clusters-title", "map_clusters");
  setText("tab-network", "map_mode_network");
  setText("tab-overlay", "map_mode_overlay");
  setText("tab-density", "map_mode_density");
  setText("analysis-title", "map_method_title");
  setText("link-title", "map_link_title");
  setText("link-hint", "map_link_hint");
  setText("gallery-save-btn", "map_gallery_save");
  const galleryName = document.getElementById("gallery-name");
  if (galleryName) {
    galleryName.placeholder = tr("map_gallery_name");
    galleryName.setAttribute("aria-label", tr("map_gallery_name"));
  }
  setText("size-by-label", "map_size_by");
  setText("density-radius-label", "map_density_radius");
  const search = document.getElementById("search");
  if (search) search.placeholder = tr("map_search_placeholder");
  const sizeSel = document.getElementById("size-by");
  if (sizeSel) {
    const opts = { occurrences: "map_size_occurrences", strength: "map_size_strength" };
    Array.from(sizeSel.options).forEach((o) => {
      if (opts[o.value]) o.textContent = tr(opts[o.value]);
    });
  }
  const metricSel = document.getElementById("overlay-metric");
  if (metricSel) {
    const opts = {
      avg_year: "map_metric_avg_year",
      avg_citations: "map_metric_avg_citations",
      occurrences: "map_metric_occurrences",
    };
    Array.from(metricSel.options).forEach((o) => {
      if (opts[o.value]) o.textContent = tr(opts[o.value]);
    });
  }
}

// A mensagem de vazio vale para os TRÊS modos: nenhum deles pode virar tela branca.
function showEmpty(container) {
  container.innerHTML =
    '<div id="empty-msg" style="display: flex; height: 100%; width: 100%; align-items: center; ' +
    'justify-content: center; font-size: 24px; color: #555;">' +
    tr("map_empty") +
    "</div>";
  const ui = document.getElementById("ui");
  if (ui) ui.style.display = "none";
  const tabs = document.getElementById("tabs");
  if (tabs) tabs.style.display = "none";
  const legend = document.getElementById("legend");
  if (legend) legend.style.display = "none";
}

function showLoadError(container) {
  showEmpty(container);
  const message = document.getElementById("empty-msg");
  message.id = "map-error";
  message.textContent = "";
  message.style.flexDirection = "column";
  message.style.gap = "16px";
  message.style.fontSize = "18px";
  const explanation = document.createElement("p");
  explanation.style.cssText = "max-width:600px;text-align:center;line-height:1.6;";
  explanation.textContent = tr("map_error");
  const retry = document.createElement("button");
  retry.id = "map-retry";
  retry.style.width = "auto";
  retry.textContent = tr("map_retry");
  retry.addEventListener("click", () => window.location.reload());
  message.append(explanation, retry);
}

let sigmaInstance = null;
let graph = null;
let payload = null;            // JSON cru: overlay/density/meta vêm dele
let densityCanvas = null;
let state = {
  mode: "network",             // network | overlay | density
  metric: "avg_year",
  sizeBy: "occurrences",
  densityRadius: 0.05,   // fração da diagonal; 0.15 fundia tudo num borrão só
  hoveredNode: null,
  searchQuery: "",
  selectedNode: null,
  isolatedCluster: null,
  hiddenClusters: new Set(),
  reduceMotion: false,
};

// ── Escala de cor do overlay ──────────────────────────────────────────────
// As paradas vêm do Python (payload.overlay[metric].stops): uma única fonte da verdade para
// a rampa, então a barra de gradiente e as cores dos nós nunca discordam.
const NO_DATA_COLOR = "#B0B0B0";

function colorAt(t, stops) {
  const s = stops && stops.length ? stops : [{ t: 0, color: "#1E4DA0" }, { t: 1, color: "#F5BE00" }];
  const x = Math.max(0, Math.min(1, t));
  for (let i = 0; i < s.length - 1; i++) {
    if (x >= s[i].t && x <= s[i + 1].t) {
      const span = s[i + 1].t - s[i].t;
      const f = span === 0 ? 0 : (x - s[i].t) / span;
      const c0 = hexToRgb(s[i].color);
      const c1 = hexToRgb(s[i + 1].color);
      return rgbToHex(
        Math.round(c0[0] + (c1[0] - c0[0]) * f),
        Math.round(c0[1] + (c1[1] - c0[1]) * f),
        Math.round(c0[2] + (c1[2] - c0[2]) * f)
      );
    }
  }
  return s[s.length - 1].color;
}

function hexToRgb(hex) {
  let h = String(hex).replace("#", "");
  if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
  return [parseInt(h.substr(0, 2), 16), parseInt(h.substr(2, 2), 16), parseInt(h.substr(4, 2), 16)];
}

function rgbToHex(r, g, b) {
  const to2 = (v) => ("0" + Math.max(0, Math.min(255, v)).toString(16)).slice(-2);
  return "#" + to2(r) + to2(g) + to2(b);
}

function overlayColorFor(value, scale) {
  // null/undefined = sem dado → cinza neutro. Pintar de azul diria "é o mais antigo".
  if (value === null || value === undefined || !isFinite(value)) return NO_DATA_COLOR;
  if (!scale || scale.min === null || scale.max === null) return NO_DATA_COLOR;
  const span = scale.max - scale.min;
  const t = span <= 0 ? 0.5 : (value - scale.min) / span;   // todos iguais → meio da escala
  return colorAt(t, scale.stops);
}

// ── Barra de gradiente ────────────────────────────────────────────────────
function renderLegend() {
  const legend = document.getElementById("legend");
  if (!legend) return;
  if (state.mode !== "overlay") {
    legend.style.display = "none";
    return;
  }
  const scale = (payload.overlay || {})[state.metric] || {};
  legend.style.display = "block";
  legend.innerHTML = "";

  const stops = (scale.stops || []).map((s) => `${s.color} ${(s.t * 100).toFixed(0)}%`).join(", ");
  const bar = document.createElement("div");
  bar.id = "legend-bar";
  // Canto zero, sem sombra. O gradiente aqui é INFORMAÇÃO (a escala), não decoração.
  bar.style.cssText =
    "height:14px;border:2px solid #141414;border-radius:0;" +
    "background:linear-gradient(to right, " + stops + ");";
  legend.appendChild(bar);

  const marks = document.createElement("div");
  marks.style.cssText = "display:flex;justify-content:space-between;font-size:11px;margin-top:4px;color:#141414;";
  if (scale.uniform && scale.ticks && scale.ticks.length) {
    const only = document.createElement("span");
    only.textContent = tr("map_uniform_scale", { value: fmt(scale.ticks[0].value) });
    marks.appendChild(only);
  } else {
    (scale.ticks || []).forEach((tk) => {
      const sp = document.createElement("span");
      sp.textContent = fmt(tk.value);
      marks.appendChild(sp);
    });
  }
  legend.appendChild(marks);

  // Honestidade > estética: quantos nós ficaram sem o dado da métrica.
  if (scale.no_data) {
    const nd = document.createElement("div");
    nd.style.cssText = "font-size:11px;margin-top:6px;display:flex;align-items:center;color:#141414;";
    const sw = document.createElement("span");
    sw.style.cssText =
      "display:inline-block;width:12px;height:12px;border:1px solid #141414;margin-right:6px;background:" +
      NO_DATA_COLOR + ";";
    nd.appendChild(sw);
    nd.appendChild(document.createTextNode(tr("map_no_data", { n: scale.no_data })));
    legend.appendChild(nd);
  }
}

function fmt(v) {
  if (v === null || v === undefined) return "—";
  const n = Number(v);
  return Number.isInteger(n) ? String(n) : n.toFixed(1);
}

// ── Densidade ─────────────────────────────────────────────────────────────
// Kernel gaussiano sobre a grade do viewport. Recalculado ao mover a câmera, porque a
// densidade é relativa ao RECORTE (é assim no VOSviewer): a pergunta é onde há concentração
// nesta vista. Mesmo algoritmo de core/map_render.density_grid.
function computeDensityGrid(cols, rows, radius) {
  const pts = [];
  graph.forEachNode((node, a) => {
    if (state.hiddenClusters.has(a.cluster)) return;
    if (state.isolatedCluster !== null && a.cluster !== state.isolatedCluster) return;
    if (!nodeVisibleAtCurrentYear(a)) return;
    const p = sigmaInstance.graphToViewport({ x: a.x, y: a.y });
    pts.push({ x: p.x, y: p.y, w: a.occurrences || 1 });
  });

  const width = sigmaInstance.getContainer().offsetWidth || 1;
  const height = sigmaInstance.getContainer().offsetHeight || 1;
  const grid = new Float32Array(cols * rows);
  if (!pts.length) return { grid, cols, rows, max: 0 };

  const diag = Math.hypot(width, height) || 1;
  const sigma = Math.max(radius, 1e-6) * diag;
  const twoSigma2 = 2 * sigma * sigma;
  const cutoff = (3 * sigma) * (3 * sigma);

  // Só as células dentro da CAIXA do kernel (3σ) — varrer a grade inteira por ponto era o
  // gargalo: com 150×100 células e 500 nós davam 7,5 milhões de contas por quadro, e a
  // densidade caía para ~11 fps enquanto rede e overlay ficavam em 60. Medido na Fase 5.
  const alcance = 3 * sigma;
  const cellW = width / cols;
  const cellH = height / rows;
  for (const p of pts) {
    const c0 = Math.max(0, Math.floor((p.x - alcance) / cellW));
    const c1 = Math.min(cols - 1, Math.ceil((p.x + alcance) / cellW));
    const r0 = Math.max(0, Math.floor((p.y - alcance) / cellH));
    const r1 = Math.min(rows - 1, Math.ceil((p.y + alcance) / cellH));
    for (let r = r0; r <= r1; r++) {
      const cy = cellH * (r + 0.5);
      const dy2 = (cy - p.y) * (cy - p.y);
      if (dy2 > cutoff) continue;
      const base = r * cols;
      for (let c = c0; c <= c1; c++) {
        const cx = cellW * (c + 0.5);
        const d2 = dy2 + (cx - p.x) * (cx - p.x);
        if (d2 <= cutoff) grid[base + c] += p.w * Math.exp(-d2 / twoSigma2);
      }
    }
  }
  let max = 0;
  for (let i = 0; i < grid.length; i++) if (grid[i] > max) max = grid[i];
  return { grid, cols, rows, max };
}

function drawDensity() {
  if (!densityCanvas || !sigmaInstance) return;
  const container = sigmaInstance.getContainer();
  const w = container.offsetWidth;
  const h = container.offsetHeight;
  const dpr = window.devicePixelRatio || 1;
  densityCanvas.width = w * dpr;
  densityCanvas.height = h * dpr;
  densityCanvas.style.width = w + "px";
  densityCanvas.style.height = h + "px";

  const ctx = densityCanvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  if (state.mode !== "density") return;

  // Célula ADAPTATIVA ao tamanho do grafo. O custo do kernel é (células tocadas por ponto) ×
  // (nº de pontos): com célula de 8px e 5.000 nós dava 14,6 milhões de contas por quadro, e a
  // densidade caía para 11,6 fps enquanto rede e overlay ficavam acima de 38 (medido na
  // Fase 5). Engrossar a célula corta o custo quadraticamente — 16px custa 25% — e não muda o
  // resultado visual, porque a densidade é um campo suave e o buffer é interpolado ao
  // desenhar. Grafo pequeno segue na resolução fina.
  const nNos = graph ? graph.order : 0;
  const lado = nNos > 3000 ? 16 : (nNos > 1000 ? 12 : 8);
  const cols = Math.max(8, Math.round(w / lado));
  const rows = Math.max(8, Math.round(h / lado));
  const { grid, max } = computeDensityGrid(cols, rows, state.densityRadius);
  if (!max) return;

  const stops = ((payload.overlay || {})[state.metric] || {}).stops;

  // Pinta num buffer do TAMANHO DA GRADE e escala com interpolação do próprio canvas.
  // Desenhar retângulo por célula com globalAlpha criava costuras: os retângulos se
  // sobrepõem em 1px e o alpha acumula nas bordas, virando um quadriculado visível.
  const buf = document.createElement("canvas");
  buf.width = cols;
  buf.height = rows;
  const bctx = buf.getContext("2d");
  const img = bctx.createImageData(cols, rows);
  for (let i = 0; i < cols * rows; i++) {
    const v = grid[i] / max;
    const cor = hexToRgb(colorAt(v, stops));
    img.data[i * 4] = cor[0];
    img.data[i * 4 + 1] = cor[1];
    img.data[i * 4 + 2] = cor[2];
    // Alpha na própria amostra: célula fria fica transparente e o fundo papel aparece.
    img.data[i * 4 + 3] = Math.round(255 * Math.min(1, Math.pow(v, 0.75)));
  }
  bctx.putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(buf, 0, 0, cols, rows, 0, 0, w, h);
}

// ── Resolução de sobreposição de rótulos ──────────────────────────────────
// Rótulo de nó menor é ocultado quando colidiria com o de um maior. É o que separa mapa
// bonito de mapa ilegível: sem isso os rótulos viram borrão no zoom de saída.
function visibleLabelSet() {
  const visiveis = new Set();
  if (!sigmaInstance) return visiveis;

  const candidatos = [];
  graph.forEachNode((node, a) => {
    if (state.hiddenClusters.has(a.cluster)) return;
    if (state.isolatedCluster !== null && a.cluster !== state.isolatedCluster) return;
    if (!nodeVisibleAtCurrentYear(a)) return;
    candidatos.push({ node, size: a.size || 1, label: a.label || node,
                      pos: sigmaInstance.graphToViewport({ x: a.x, y: a.y }) });
  });
  // Maiores primeiro: o nó mais importante ganha o rótulo na disputa.
  candidatos.sort((a, b) => b.size - a.size);

  const ocupados = [];
  const ALTURA = 14;
  for (const cand of candidatos) {
    const largura = Math.max(20, String(cand.label).length * 6.2);
    const caixa = {
      x1: cand.pos.x - largura / 2, x2: cand.pos.x + largura / 2,
      y1: cand.pos.y - cand.size - ALTURA, y2: cand.pos.y - cand.size,
    };
    const colide = ocupados.some(
      (o) => !(caixa.x2 < o.x1 || caixa.x1 > o.x2 || caixa.y2 < o.y1 || caixa.y1 > o.y2)
    );
    // Hover e seleção sempre revelam o rótulo, mesmo em colisão.
    const forcado = cand.node === state.hoveredNode || cand.node === state.selectedNode;
    if (!colide || forcado) {
      visiveis.add(cand.node);
      ocupados.push(caixa);
    }
  }
  return visiveis;
}

// ── Abas dos três modos ───────────────────────────────────────────────────
// Cross-fade entre os modos: ~400ms, nunca um corte seco. Com "Reduzir movimento" ligado a
// troca é instantânea — e o ESTADO FINAL é exatamente o mesmo, só sem o caminho animado.
function crossFade(aoMeio, immediate = false) {
  const container = sigmaInstance && sigmaInstance.getContainer();
  if (immediate || state.reduceMotion || !container) {
    aoMeio();
    return;
  }
  const DUR = 400;
  container.style.transition = `opacity ${DUR / 2}ms ease-in-out`;
  container.style.opacity = "0.15";
  setTimeout(() => {
    aoMeio();
    container.style.opacity = "1";
    setTimeout(() => { container.style.transition = ""; }, DUR / 2);
  }, DUR / 2);
}

function setMode(mode, immediate = false) {
  if (!["network", "overlay", "density"].includes(mode)) return;
  // Trocar de modo NÃO toca na câmera nem nas posições: é troca de camada visual.
  state.mode = mode;
  ["network", "overlay", "density"].forEach((m) => {
    const btn = document.getElementById("tab-" + m);
    if (btn) {
      const ativo = m === mode;
      btn.style.background = ativo ? "#141414" : "#FFFFFF";
      btn.style.color = ativo ? "#FFFFFF" : "#141414";
      btn.setAttribute("aria-selected", ativo ? "true" : "false");
    }
  });
  const overlayCtl = document.getElementById("overlay-controls");
  if (overlayCtl) overlayCtl.style.display = mode === "overlay" ? "block" : "none";
  const densityCtl = document.getElementById("density-controls");
  if (densityCtl) densityCtl.style.display = mode === "density" ? "block" : "none";

  crossFade(() => {
    renderLegend();
    refreshGraph();
    drawDensity();
  }, immediate);
}

// ── Linha do tempo ────────────────────────────────────────────────────────
// As POSIÇÕES não mudam ao longo da animação (o layout foi calculado sobre o corpus
// completo): o que muda é presença, tamanho e cor. É isso que evita a "sopa de nós
// saltando" e torna a evolução legível.
const timeline = {
  years: [], index: 0, playing: false, speed: 1.0, timer: null,
};

function buildTimeline() {
  const anos = new Set();
  graph.forEachNode((n, a) => {
    const y = a.first_year || (a.avg_year ? Math.round(a.avg_year) : null);
    if (y) anos.add(y);
  });
  timeline.years = Array.from(anos).sort((a, b) => a - b);
  timeline.index = timeline.years.length - 1;      // começa mostrando tudo

  const barra = document.getElementById("timeline");
  if (!barra || !timeline.years.length) {
    if (barra) barra.style.display = "none";
    return;
  }
  barra.style.display = "flex";
  const scrub = document.getElementById("tl-scrub");
  if (scrub) {
    scrub.min = "0";
    scrub.max = String(timeline.years.length - 1);
    scrub.value = String(timeline.index);
    scrub.addEventListener("input", () => {
      timeline.index = Number(scrub.value);
      applyTimeline();
    });
  }
  const play = document.getElementById("tl-play");
  if (play) play.addEventListener("click", togglePlay);
  const passo = document.getElementById("tl-step");
  if (passo) passo.addEventListener("click", () => {
    timeline.index = Math.min(timeline.index + 1, timeline.years.length - 1);
    applyTimeline();
  });
  const vel = document.getElementById("tl-speed");
  if (vel) vel.addEventListener("change", () => {
    timeline.speed = Number(vel.value) || 1;
    if (timeline.playing) { stopPlay(); togglePlay(); }
  });
  applyTimeline();
}

function currentYear() {
  return timeline.years.length ? timeline.years[timeline.index] : null;
}

function applyTimeline() {
  const ano = currentYear();
  const rotulo = document.getElementById("tl-year");
  if (rotulo) rotulo.textContent = ano === null ? "" : String(ano);
  const scrub = document.getElementById("tl-scrub");
  if (scrub) scrub.value = String(timeline.index);
  refreshGraph();
  drawDensity();
}

function togglePlay() {
  if (timeline.playing) { stopPlay(); return; }
  if (!timeline.years.length) return;
  timeline.playing = true;
  const btn = document.getElementById("tl-play");
  if (btn) btn.textContent = "⏸";
  const intervalo = Math.max(120, 900 / (timeline.speed || 1));
  timeline.timer = setInterval(() => {
    timeline.index += 1;
    if (timeline.index >= timeline.years.length) {
      timeline.index = timeline.years.length - 1;
      stopPlay();
    }
    applyTimeline();
  }, intervalo);
}

function stopPlay() {
  timeline.playing = false;
  if (timeline.timer) clearInterval(timeline.timer);
  timeline.timer = null;
  const btn = document.getElementById("tl-play");
  if (btn) btn.textContent = "▶";
}

function captureGalleryView() {
  return {
    mode: state.mode, metric: state.metric, sizeBy: state.sizeBy,
    densityRadius: state.densityRadius, year: currentYear(),
    hiddenClusters: [...state.hiddenClusters], isolatedCluster: state.isolatedCluster,
    selectedNode: state.selectedNode, searchQuery: state.searchQuery,
    camera: {...sigmaInstance.getCamera().getState()},
  };
}

function restoreGalleryView(saved) {
  if (!saved || typeof saved !== "object") return false;
  if (["avg_year", "avg_citations", "occurrences"].includes(saved.metric)) state.metric = saved.metric;
  if (["occurrences", "strength"].includes(saved.sizeBy)) state.sizeBy = saved.sizeBy;
  if (Number.isFinite(saved.densityRadius) && saved.densityRadius >= .01 && saved.densityRadius <= .2) state.densityRadius = saved.densityRadius;
  const clusters = new Set(graph.mapNodes((n, a) => a.cluster));
  state.hiddenClusters = new Set((Array.isArray(saved.hiddenClusters) ? saved.hiddenClusters : []).filter(c => clusters.has(c)));
  state.isolatedCluster = clusters.has(saved.isolatedCluster) ? saved.isolatedCluster : null;
  state.selectedNode = typeof saved.selectedNode === "string" && graph.hasNode(saved.selectedNode) ? saved.selectedNode : null;
  state.searchQuery = typeof saved.searchQuery === "string" ? saved.searchQuery : "";
  const index = timeline.years.indexOf(saved.year);
  if (index >= 0) timeline.index = index;
  const camera = saved.camera;
  if (camera && ["x", "y", "ratio", "angle"].every(k => Number.isFinite(camera[k])) && camera.ratio >= .05 && camera.ratio <= 20) {
    sigmaInstance.getCamera().setState(camera);
  }
  document.getElementById("size-by").value = state.sizeBy;
  document.getElementById("overlay-metric").value = state.metric;
  document.getElementById("density-radius").value = Math.round(state.densityRadius * 100);
  document.getElementById("search").value = state.searchQuery;
  buildClustersUi();
  applyTimeline();
  setMode(["network", "overlay", "density"].includes(saved.mode) ? saved.mode : "network", true);
  return true;
}

let pendingGallerySave = null;
function configureGallerySave() {
  const controls = document.getElementById("gallery-controls");
  const button = document.getElementById("gallery-save-btn");
  const name = document.getElementById("gallery-name");
  const status = document.getElementById("gallery-status");
  const capability = (payload.meta || {}).gallery;
  if (!controls || !button || !name || !status || !capability) return;
  controls.hidden = false;
  name.value = capability.title || "";
  button.addEventListener("click", async () => {
    if (button.disabled) return;
    stopPlay();
    const content = {map_id: capability.map_id, title: name.value, view: captureGalleryView()};
    const signature = JSON.stringify(content);
    if (!pendingGallerySave || pendingGallerySave.signature !== signature) {
      const id = window.crypto && crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`;
      pendingGallerySave = {signature, body: {...content, request_id: id}};
    }
    button.disabled = true;
    button.textContent = tr("map_gallery_saving");
    status.textContent = "";
    try {
      const response = await fetch("/api/gallery", {
        method: "POST", headers: {"Content-Type": "application/json", "Authorization": "Bearer " + capability.token},
        body: JSON.stringify(pendingGallerySave.body),
      });
      const result = await response.json();
      if (!response.ok) {
        status.textContent = tr(result.error === "expired" ? "map_gallery_expired" : "map_gallery_error");
      } else {
        status.textContent = tr("map_gallery_saved", {title: result.title});
      }
    } catch (_) {
      status.textContent = tr("map_gallery_offline");
    } finally {
      button.disabled = false;
      button.textContent = tr("map_gallery_save");
    }
  });
}

function nodeVisibleAtCurrentYear(attrs) {
  const ano = currentYear();
  if (ano === null) return true;
  const estreia = attrs.first_year || (attrs.avg_year ? Math.round(attrs.avg_year) : null);
  if (!estreia) return true;             // sem ano: sempre visível (não se inventa data)
  return estreia <= ano;
}

async function init() {
  await loadI18n();
  applyStaticI18n();

  state.reduceMotion =
    (window.BLICSA_REDUCE_MOTION === true) ||
    (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  const container = document.getElementById("container");

  let data;
  try {
    if (window.BLICSA_GRAPH) {
      data = window.BLICSA_GRAPH;
    } else {
      const response = await fetch("graph.json");
      if (!response.ok) throw new Error("Failed to fetch graph.json");
      data = await response.json();
    }
  } catch (err) {
    showLoadError(container);
    return;
  }

  if (!data || !Array.isArray(data.nodes) || !Array.isArray(data.edges)) {
    showLoadError(container);
    return;
  }
  if (data.nodes.length === 0) {
    showEmpty(container);
    return;
  }

  try {
    payload = data;
    graph = new Graph(data.options);
    graph.import(data);

    // Canvas da densidade ATRÁS do canvas do Sigma (mesma caixa, sem interferir no ponteiro).
    densityCanvas = document.createElement("canvas");
    densityCanvas.id = "density-canvas";
    densityCanvas.style.cssText = "position:absolute;top:0;left:0;pointer-events:none;z-index:0;";
    container.style.position = "relative";
    container.appendChild(densityCanvas);

    sigmaInstance = new Sigma(graph, container, {
      stagePadding: 100,
      minCameraRatio: 0.05,
      maxCameraRatio: 20,
      renderEdgeLabels: false,
      defaultNodeType: "circle",
      defaultEdgeType: graph.type === "directed" ? "arrow" : "line",
      labelFont: "Archivo, Inter, system-ui, sans-serif",
      labelSize: 12,
      labelWeight: "600",
      defaultDrawNodeHover: (context, data, settings) => {
        context.save();
        context.shadowBlur = 0;
        context.fillStyle = "#F6F4EE";
        context.beginPath();
        context.arc(data.x, data.y, data.size + 2, 0, Math.PI * 2);
        context.fill();
        context.fillStyle = data.color;
        context.beginPath();
        context.arc(data.x, data.y, data.size, 0, Math.PI * 2);
        context.fill();
        if (data.label) {
          const size = settings.labelSize;
          context.font = `${settings.labelWeight} ${size}px ${settings.labelFont}`;
          const x = data.x + data.size + 4;
          context.fillStyle = "#F6F4EE";
          context.fillRect(x - 2, data.y - size / 2 - 2, context.measureText(data.label).width + 4, size + 4);
          context.fillStyle = "#141414";
          context.textBaseline = "middle";
          context.fillText(data.label, x, data.y);
        }
        context.restore();
      },
      labelColor: { color: "#141414" },
      // Halo sólido (contorno chapado), nunca sombra difusa — regra do design system.
      labelRenderedSizeThreshold: 0,
    });

  } catch (err) {
    if (sigmaInstance) {
      try { sigmaInstance.kill(); } catch (_) { /* partial renderer */ }
    }
    showLoadError(container);
    return;
  }

  // Heat belongs behind the graph. An explicit z-index on only the density
  // canvas placed it over Sigma's transparent layers and washed out the labels.
  container.querySelectorAll("canvas").forEach((canvas) => {
    if (canvas !== densityCanvas) canvas.style.zIndex = "2";
  });

  buildClustersUi();
  wireInteractions();
  buildTimeline();
  const restored = restoreGalleryView(window.BLICSA_VIEW);
  if (!restored) { setMode("network"); staggerEntrance(); }
  configureGallerySave();

  // Densidade é relativa ao viewport: mover a câmera recalcula.
  sigmaInstance.getCamera().on("updated", () => {
    if (state.mode === "density") drawDensity();
    refreshGraph();
  });
  window.addEventListener("resize", () => drawDensity());
  renderAnalysisInfo();

  const meta = payload.meta || {};
  const edgeInfo = document.getElementById("edge-info");
  if (edgeInfo && meta.edges_capped) {
    edgeInfo.textContent = tr("map_edges_capped", {
      rendered: meta.edges_rendered, total: meta.edges_total,
    });
  }
}

function buildClustersUi() {
  const clusters = new Map();
  graph.forEachNode((node, attr) => {
    if (attr.cluster !== undefined) {
      if (!clusters.has(attr.cluster)) clusters.set(attr.cluster, { color: attr.color, count: 0 });
      clusters.get(attr.cluster).count++;
    }
  });
  const clustersDiv = document.getElementById("clusters");
  if (!clustersDiv) return;
  clustersDiv.innerHTML = "";
  Array.from(clusters.entries()).sort((a, b) => a[0] - b[0]).forEach(([cluster, info]) => {
    const div = document.createElement("div");
    div.className = "cluster-item";
    div.style.opacity = state.hiddenClusters.has(cluster) ? "0.5" : "1";
    const swatch = document.createElement("div");
    swatch.className = "cluster-color";
    swatch.style.backgroundColor = info.color;
    const span = document.createElement("span");
    span.textContent = tr("map_cluster_item", { n: cluster, count: info.count });
    div.appendChild(swatch);
    div.appendChild(span);
    div.onclick = () => {
      if (state.hiddenClusters.has(cluster)) {
        state.hiddenClusters.delete(cluster);
        div.style.opacity = "1";
      } else {
        state.hiddenClusters.add(cluster);
        div.style.opacity = "0.5";
      }
      refreshGraph();
      drawDensity();
    };
    clustersDiv.appendChild(div);
  });
}

function addExplanation(parent, text) {
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  parent.appendChild(paragraph);
}

function numberText(value) {
  return typeof value === "number" && Number.isFinite(value) ?
    new Intl.NumberFormat(tr("map_number_locale"), {maximumFractionDigits: 6}).format(value) : value;
}

function renderAnalysisInfo() {
  const parent = document.getElementById("analysis-description");
  if (!parent) return;
  parent.replaceChildren();
  const method = (payload.meta || {}).analysis || {};
  const kinds = ["terms", "authors", "cocitation", "coupling", "citation", "ipc"];
  if (!kinds.includes(method.kind)) {
    addExplanation(parent, tr("map_method_unknown"));
    return;
  }
  addExplanation(parent, tr("map_method_" + method.kind));
  addExplanation(parent, tr("map_method_source", { count: numberText(method.source_documents) }));
  addExplanation(parent, tr("map_timeline_scope"));
  if (method.kind === "terms" || method.kind === "authors") {
    addExplanation(parent, tr(method.counting === "fractional" ? "map_method_fractional" : "map_method_full"));
  }
  if (method.normalization === "association_strength_scaled") {
    addExplanation(parent, tr("map_method_normalized"));
  }
  const matching = (payload.meta || {}).citation_matching;
  if (method.kind === "citation" && matching) {
    addExplanation(parent, tr("map_citation_trail", matching));
  }
}

let lastLinkInspectorState = null;
function renderLinkInspector() {
  const select = document.getElementById("link-select");
  const hint = document.getElementById("link-hint");
  const detail = document.getElementById("link-description");
  if (!select || !hint || !detail) return;
  const signature = JSON.stringify([state.selectedNode, timeline.index,
    [...state.hiddenClusters], state.isolatedCluster]);
  if (signature === lastLinkInspectorState) return;
  lastLinkInspectorState = signature;
  const previous = select.value;
  select.replaceChildren();
  detail.replaceChildren();
  const node = state.selectedNode;
  const visible = n => {
    const a = graph.getNodeAttributes(n);
    return nodeVisibleAtCurrentYear(a) && !state.hiddenClusters.has(a.cluster) &&
      (state.isolatedCluster === null || a.cluster === state.isolatedCluster);
  };
  const edges = node && graph.hasNode(node) && visible(node) ?
    graph.edges(node).filter(e => graph.extremities(e).every(visible)).sort() : [];
  hint.hidden = edges.length > 0;
  select.hidden = !edges.length;
  for (const edge of edges) {
    const [source, target] = graph.extremities(edge);
    const label = n => graph.getNodeAttribute(n, "label") || n;
    const option = document.createElement("option");
    option.value = edge;
    option.textContent = `${label(source)} ${graph.type === "directed" ? "→" : "—"} ${label(target)}`;
    select.appendChild(option);
  }
  if (edges.includes(previous)) select.value = previous;
  renderLinkDescription();
}

function renderLinkDescription() {
  const select = document.getElementById("link-select");
  const parent = document.getElementById("link-description");
  if (!select || !parent) return;
  parent.replaceChildren();
  if (!select.value || !graph.hasEdge(select.value)) return;
  const edge = graph.getEdgeAttributes(select.value);
  const [source, target] = graph.extremities(select.value);
  const title = n => graph.getNodeAttribute(n, "paper_title") || graph.getNodeAttribute(n, "label") || n;
  addExplanation(parent, `${title(source)} ${graph.type === "directed" ? "→" : "—"} ${title(target)}`);
  addExplanation(parent, tr("map_link_weight", { value: numberText(edge.weight) }));
  const method = (payload.meta || {}).analysis || {};
  if (method.normalization === "association_strength_scaled") {
    addExplanation(parent, tr("map_link_raw_weight", { value: numberText(edge.weight_raw) }));
    addExplanation(parent, tr("map_link_formula", {
      raw: numberText(edge.weight_raw), total: numberText(method.normalization_total),
      left: numberText(graph.getNodeAttribute(source, "occurrences")),
      right: numberText(graph.getNodeAttribute(target, "occurrences")), weight: numberText(edge.weight),
    }));
  }
  if (method.kind === "citation") {
    const known = ["doi", "openalex", "doi_openalex", "author_year"];
    addExplanation(parent, tr(known.includes(edge.match_method) ?
      "map_match_" + edge.match_method : "map_match_unknown"));
  }
}

function wireInteractions() {
  const linkSelect = document.getElementById("link-select");
  if (linkSelect) linkSelect.addEventListener("change", renderLinkDescription);
  ["network", "overlay", "density"].forEach((m) => {
    const btn = document.getElementById("tab-" + m);
    if (btn) btn.addEventListener("click", () => setMode(m));
  });

  const metricSel = document.getElementById("overlay-metric");
  if (metricSel) {
    metricSel.addEventListener("change", () => {
      state.metric = metricSel.value;
      renderLegend();
      refreshGraph();
    });
  }

  const sizeSel = document.getElementById("size-by");
  if (sizeSel) {
    sizeSel.addEventListener("change", () => {
      state.sizeBy = sizeSel.value;
      refreshGraph();
    });
  }

  const radius = document.getElementById("density-radius");
  if (radius) {
    radius.addEventListener("input", () => {
      state.densityRadius = Number(radius.value) / 100;
      drawDensity();
    });
  }

  sigmaInstance.on("enterNode", ({ node }) => { state.hoveredNode = node; refreshGraph(); });
  sigmaInstance.on("leaveNode", () => { state.hoveredNode = null; refreshGraph(); });
  sigmaInstance.on("clickNode", ({ node }) => {
    state.selectedNode = node === state.selectedNode ? null : node;
    refreshGraph();
  });
  sigmaInstance.on("doubleClickNode", ({ node }) => {
    const c = graph.getNodeAttribute(node, "cluster");
    state.isolatedCluster = state.isolatedCluster === c ? null : c;
    refreshGraph();
    drawDensity();
  });
  sigmaInstance.on("clickStage", () => { state.selectedNode = null; refreshGraph(); });

  document.addEventListener("keydown", (e) => {
    // F: modo apresentação (só o mapa, para projetar numa banca).
    if ((e.key === "f" || e.key === "F") && !e.metaKey && !e.ctrlKey &&
        document.activeElement && document.activeElement.tagName !== "INPUT") {
      document.body.classList.toggle("presentation");
      return;
    }
    if (e.key === "Escape") {
      document.body.classList.remove("presentation");
      state.selectedNode = null;
      state.isolatedCluster = null;
      state.searchQuery = "";
      const s = document.getElementById("search");
      if (s) s.value = "";
      refreshGraph();
      drawDensity();
    }
  });

  const searchInput = document.getElementById("search");
  if (searchInput) {
    searchInput.addEventListener("input", () => {
      state.searchQuery = searchInput.value.toLowerCase();
      if (state.searchQuery) {
        const node = graph.findNode((n, a) => String(a.label).toLowerCase().includes(state.searchQuery));
        if (node) {
          state.selectedNode = node;
          // Camera coordinates are normalized by Sigma; raw FA2 positions can be
          // hundreds of units away and sent the selected term off the screen.
          const display = sigmaInstance.getNodeDisplayData(node);
          const alvo = {
            x: display.x,
            y: display.y,
            ratio: 0.5,
          };
          if (state.reduceMotion) sigmaInstance.getCamera().setState(alvo);
          else sigmaInstance.getCamera().animate(alvo, { duration: 500 });
        } else {
          state.selectedNode = null;
        }
      } else {
        state.selectedNode = null;
      }
      refreshGraph();
    });
  }

  const reset = document.getElementById("reset-btn");
  if (reset) {
    reset.addEventListener("click", () => {
      if (state.reduceMotion) sigmaInstance.getCamera().setState({ x: 0.5, y: 0.5, ratio: 1, angle: 0 });
      else sigmaInstance.getCamera().animatedReset({ duration: 500 });
    });
  }

  const exportBtn = document.getElementById("export-btn");
  if (exportBtn) exportBtn.addEventListener("click", () => exportPng(2));
}

// Entrada escalonada dos nós ao gerar o mapa (~600ms, dos maiores para os menores): dá a
// sensação de "o mapa se construindo". Com "Reduzir movimento" o mapa já nasce pronto.
function staggerEntrance() {
  if (state.reduceMotion || !graph) return;
  const ordem = graph.nodes().sort(
    (a, b) => graph.getNodeAttribute(b, "size") - graph.getNodeAttribute(a, "size"));
  const total = 600;
  const visiveis = new Set();
  const passo = Math.max(1, Math.round(ordem.length / 24));

  sigmaInstance.setSetting("nodeReducer", (node, data) => (
    visiveis.has(node) ? { ...data } : { ...data, hidden: true }));
  sigmaInstance.refresh();

  let i = 0;
  const timer = setInterval(() => {
    for (let k = 0; k < passo && i < ordem.length; k++, i++) visiveis.add(ordem[i]);
    sigmaInstance.refresh();
    if (i >= ordem.length) {
      clearInterval(timer);
      refreshGraph();      // devolve o reducer normal
    }
  }, total / 24);
}

// Export PNG em alta resolução: compõe densidade + grafo num canvas só.
function exportPng(escala) {
  sigmaInstance.refresh();
  const container = sigmaInstance.getContainer();
  const w = container.offsetWidth;
  const h = container.offsetHeight;
  const out = document.createElement("canvas");
  out.width = w * escala;
  out.height = h * escala;
  const ctx = out.getContext("2d");
  ctx.fillStyle = "#F6F4EE";
  ctx.fillRect(0, 0, out.width, out.height);
  if (state.mode === "density" && densityCanvas) {
    ctx.drawImage(densityCanvas, 0, 0, out.width, out.height);
  }
  container.querySelectorAll("canvas").forEach((cv) => {
    if (cv.id === "density-canvas") return;
    ctx.drawImage(cv, 0, 0, out.width, out.height);
  });
  const link = document.createElement("a");
  link.download = "mapa_blicsa.png";
  link.href = out.toDataURL("image/png");
  link.click();
}

function refreshGraph() {
  if (!sigmaInstance || !graph) return;

  const searchStr = state.searchQuery;
  const highlightNode = state.selectedNode || state.hoveredNode;
  const neighbors = new Set();
  if (highlightNode) graph.forEachNeighbor(highlightNode, (n) => neighbors.add(n));

  const escala = (payload.overlay || {})[state.metric] || {};
  const rotulos = visibleLabelSet();

  sigmaInstance.setSetting("nodeReducer", (node, data) => {
    const res = { ...data };

    if (state.hiddenClusters.has(data.cluster)) { res.hidden = true; return res; }
    if (state.isolatedCluster !== null && data.cluster !== state.isolatedCluster) {
      res.hidden = true; return res;
    }
    // Linha do tempo: o nó só aparece a partir do ano da sua estreia. A POSIÇÃO nunca muda.
    if (!nodeVisibleAtCurrentYear(data)) { res.hidden = true; return res; }

    // Tamanho: ocorrências (padrão) ou força de ligação.
    if (state.sizeBy === "strength" && isFinite(data.strength)) {
      const s = (payload.meta || {}).strength_max || 0;
      res.size = 3 + 15 * (s > 0 ? data.strength / s : 0.5);
    }

    // Modo densidade: o mapa de calor é a informação, mas os RÓTULOS ficam (é assim no
    // VOSviewer — sem eles não se sabe o que está concentrado). O círculo do nó encolhe
    // a um ponto para não competir com o calor.
    if (state.mode === "density") {
      res.size = 1.2;
      res.color = "#141414";
      if (!rotulos.has(node)) res.label = "";
      return res;
    }

    if (state.mode === "overlay") {
      res.color = overlayColorFor(data[state.metric], escala);
    }

    // Rótulo só aparece se ganhou a disputa de colisão (ou está em hover/seleção).
    if (!rotulos.has(node)) res.label = "";

    if (searchStr && !String(data.label).toLowerCase().includes(searchStr)) {
      res.color = "#E0E0E0";
      res.zIndex = 0;
    } else {
      res.zIndex = 1;
    }

    if (highlightNode) {
      if (node === highlightNode || neighbors.has(node)) {
        res.highlighted = true;
        res.zIndex = 2;
        res.label = data.label;
      } else {
        res.color = "#E0E0E0";
        res.label = "";
        res.zIndex = 0;
      }
    }
    return res;
  });

  sigmaInstance.setSetting("edgeReducer", (edge, data) => {
    const res = { ...data };
    const [source, target] = graph.extremities(edge);

    // Densidade não tem arestas (é o padrão do VOSviewer).
    if (state.mode === "density") { res.hidden = true; return res; }

    // No overlay a informação é a COR do nó; a malha de arestas só atrapalha a leitura da
    // escala. Fica bem apagada em vez de sumir, para o desenho do campo não se perder.
    if (state.mode === "overlay" && !highlightNode) {
      // Ink at 5% on paper, precomposed to avoid low-alpha WebGL artifacts.
      res.color = "#EBE9E3";
    }

    const cs = graph.getNodeAttribute(source, "cluster");
    const ct = graph.getNodeAttribute(target, "cluster");
    if (state.hiddenClusters.has(cs) || state.hiddenClusters.has(ct)) { res.hidden = true; return res; }
    // A aresta só existe quando as DUAS pontas já estrearam naquele recorte temporal.
    if (!nodeVisibleAtCurrentYear(graph.getNodeAttributes(source)) ||
        !nodeVisibleAtCurrentYear(graph.getNodeAttributes(target))) {
      res.hidden = true; return res;
    }
    if (state.isolatedCluster !== null && (cs !== state.isolatedCluster || ct !== state.isolatedCluster)) {
      res.hidden = true; return res;
    }

    if (highlightNode) {
      if (source === highlightNode || target === highlightNode) {
        res.color = "#1E4DA0";
        res.size = (data.size || 1) * 1.5;
        res.zIndex = 2;
      } else {
        res.hidden = true;
      }
    }
    return res;
  });

  // `setSetting` sozinho não repinta com o reducer novo: o Sigma v3 reaproveita os dados de
  // exibição já indexados, então a troca de modo saía sem efeito (os nós continuavam com a
  // cor de cluster no overlay). O refresh explícito força a reindexação.
  sigmaInstance.refresh();
  renderLinkInspector();

  if (state.mode === "density") drawDensity();
}

// ── Contador de quadros ───────────────────────────────────────────────────
// Mede fps REAL durante interação (pan/zoom), para o benchmark da Fase 5. Fica sempre
// ligado porque custa um incremento por quadro; o número só é lido quando alguém pergunta.
const fpsMeter = { frames: 0, since: performance.now(), last: 0, samples: [] };

function tickFps() {
  fpsMeter.frames++;
  const agora = performance.now();
  const dt = agora - fpsMeter.since;
  if (dt >= 500) {
    fpsMeter.last = (fpsMeter.frames * 1000) / dt;
    fpsMeter.samples.push(fpsMeter.last);
    if (fpsMeter.samples.length > 120) fpsMeter.samples.shift();
    fpsMeter.frames = 0;
    fpsMeter.since = agora;
  }
  requestAnimationFrame(tickFps);
}
requestAnimationFrame(tickFps);

// Exposto para os testes e para o Python (captura de evidência): permite trocar de modo
// sem clicar, e conferir que as posições não mudaram.
window.BlicsaMap = {
  setMode: (m) => setMode(m),
  getMode: () => state.mode,
  setMetric: (m) => { state.metric = m; renderLegend(); refreshGraph(); },
  getPositions: () => {
    const out = {};
    if (graph) graph.forEachNode((n, a) => { out[n] = [a.x, a.y]; });
    return out;
  },
  exportPng: (escala) => exportPng(escala || 2),
  state: () => ({ ...state, hiddenClusters: Array.from(state.hiddenClusters) }),
  // Linha do tempo, para a captura de evidência e os testes.
  timeline: () => ({ years: timeline.years.slice(), index: timeline.index,
                     year: currentYear(), playing: timeline.playing }),
  setYearIndex: (i) => {
    timeline.index = Math.max(0, Math.min(Number(i) || 0, timeline.years.length - 1));
    applyTimeline();
    return currentYear();
  },
  visibleNodeCount: () => {
    if (!graph) return 0;
    let n = 0;
    graph.forEachNode((_, a) => { if (nodeVisibleAtCurrentYear(a)) n++; });
    return n;
  },
  setPresentation: (on) => document.body.classList.toggle("presentation", !!on),
  setReduceMotion: (on) => { state.reduceMotion = !!on; },
  // Benchmark de fps: zera, roda pan/zoom automatizado e devolve as estatísticas.
  fpsReset: () => { fpsMeter.samples = []; fpsMeter.frames = 0; fpsMeter.since = performance.now(); },
  fpsStats: () => {
    const s = fpsMeter.samples.slice().sort((a, b) => a - b);
    if (!s.length) return { n: 0 };
    const media = s.reduce((a, b) => a + b, 0) / s.length;
    return { n: s.length, min: s[0], p50: s[Math.floor(s.length / 2)],
             media: media, max: s[s.length - 1] };
  },
  // Tempo de render por quadro, medido em laço fechado.
  //
  // É a métrica principal do benchmark, e não o fps observado: o macOS ESTRANGULA (às vezes
  // suspende) o requestAnimationFrame de janela que não está em primeiro plano, então o fps
  // por rAF mede o compositor do sistema, não o renderizador — e sai vazio quando a janela
  // perde o foco. Além disso o rAF é limitado pelo vsync a 60, então só diria "≥60 ou não",
  // sem mostrar a folga real. Aqui o número é o custo do desenho: ms por quadro, com pan e
  // zoom variando a cada iteração para exercitar o caminho completo.
  benchRenderTime: (n) => {
    const cam = sigmaInstance.getCamera();
    const total = Math.max(5, Number(n) || 60);
    const amostras = [];
    for (let i = 0; i < total; i++) {
      const t = i / total;
      cam.setState({ x: 0.5 + 0.25 * Math.sin(t * Math.PI * 4),
                     y: 0.5 + 0.25 * Math.cos(t * Math.PI * 4),
                     ratio: 0.6 + 0.7 * Math.abs(Math.sin(t * Math.PI * 2)), angle: 0 });
      const t0 = performance.now();
      refreshGraph();
      if (state.mode === "density") drawDensity();
      amostras.push(performance.now() - t0);
    }
    amostras.sort((a, b) => a - b);
    const soma = amostras.reduce((a, b) => a + b, 0);
    return {
      n: amostras.length,
      ms_media: soma / amostras.length,
      ms_p50: amostras[Math.floor(amostras.length / 2)],
      ms_p95: amostras[Math.floor(amostras.length * 0.95)],
      ms_max: amostras[amostras.length - 1],
      fps_equivalente: 1000 / (soma / amostras.length),
    };
  },
  benchPan: (passos) => {
    // Pan/zoom programático: exercita o renderizador do mesmo jeito que o usuário.
    const cam = sigmaInstance.getCamera();
    const n = Number(passos) || 60;
    let i = 0;
    return new Promise((resolve) => {
      const passo = () => {
        const t = i / n;
        cam.setState({ x: 0.5 + 0.25 * Math.sin(t * Math.PI * 4),
                       y: 0.5 + 0.25 * Math.cos(t * Math.PI * 4),
                       ratio: 0.6 + 0.7 * Math.abs(Math.sin(t * Math.PI * 2)), angle: 0 });
        i++;
        if (i <= n) requestAnimationFrame(passo);
        else resolve(true);
      };
      requestAnimationFrame(passo);
    });
  },
  // Introspecção para a captura de evidência: o que o reducer realmente devolveu para um nó.
  debugNode: (chave) => {
    if (!graph) return null;
    const n = chave || graph.nodes()[0];
    const attrs = graph.getNodeAttributes(n);
    const escala = (payload.overlay || {})[state.metric] || {};
    const reducer = sigmaInstance.getSetting("nodeReducer");
    return {
      node: n,
      mode: state.mode,
      metric: state.metric,
      raw_metric: attrs[state.metric],
      raw_color: attrs.color,
      scale_min: escala.min,
      scale_max: escala.max,
      computed: reducer ? reducer(n, attrs) : null,
    };
  },
};

window.addEventListener("DOMContentLoaded", init);
