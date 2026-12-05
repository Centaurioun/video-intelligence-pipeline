const tokenMeta = document.querySelector('meta[name="workbench-token"]');
const WORKBENCH_TOKEN = tokenMeta ? tokenMeta.getAttribute("content") || "" : "";

const statusBanner = document.getElementById("status-banner");

function setStatus(message) {
  if (statusBanner) {
    statusBanner.textContent = String(message);
  }
}

async function apiRequest(path, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("X-Workbench-Token", WORKBENCH_TOKEN);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const resp = await fetch(path, {
    method: options.method || "GET",
    headers,
    body: options.body,
    credentials: "same-origin",
  });
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.error || `HTTP ${resp.status}`);
  }
  return data;
}

function clearElement(el) {
  while (el.firstChild) {
    el.removeChild(el.firstChild);
  }
}

function makeTextEl(tag, className, text) {
  const el = document.createElement(tag);
  if (className) {
    el.className = className;
  }
  el.textContent = String(text);
  return el;
}

async function loadGallery() {
  const grid = document.getElementById("gallery-grid");
  const query = (document.getElementById("gallery-search")?.value || "").trim();
  const suffix = query ? `?q=${encodeURIComponent(query)}` : "";
  const data = await apiRequest(`/api/assets${suffix}`);
  clearElement(grid);

  for (const asset of data.assets || []) {
    const card = document.createElement("article");
    card.className = "asset-card";
    if (asset.media_thumb_url) {
      const img = document.createElement("img");
      img.src = asset.media_thumb_url;
      img.alt = asset.asset_id;
      card.appendChild(img);
    }
    card.appendChild(makeTextEl("strong", "", asset.asset_id));
    card.appendChild(makeTextEl("div", "meta-line", asset.original_filename));
    card.appendChild(makeTextEl("div", "meta-line", `${asset.width}x${asset.height}`));
    const r = asset.rights || {};
    card.appendChild(
      makeTextEl(
        "div",
        "meta-line",
        `eval=${Boolean(r.eval_eligible)} ai=${Boolean(r.third_party_ai_processing_eligible)} train=${Boolean(r.training_eligible)}`
      )
    );
    grid.appendChild(card);
  }
  setStatus(`Loaded ${(data.assets || []).length} asset(s)`);
}

async function loadSheets() {
  const list = document.getElementById("sheets-list");
  const data = await apiRequest("/api/sheets");
  clearElement(list);

  for (const sheet of data.sheets || []) {
    const card = document.createElement("article");
    card.className = "sheet-card";
    card.appendChild(makeTextEl("strong", "", `${sheet.sheet_id} (${sheet.grid_size}-tile)`));
    card.appendChild(makeTextEl("div", "meta-line", `seed=${sheet.presentation_seed || ""} sha=${sheet.sheet_sha256}`));
    if (sheet.media_sheet_url) {
      const img = document.createElement("img");
      img.src = sheet.media_sheet_url;
      img.alt = sheet.sheet_id;
      card.appendChild(img);
    }
    list.appendChild(card);
  }
}

async function loadReviews() {
  const list = document.getElementById("reviews-list");
  const data = await apiRequest("/api/reviews");
  clearElement(list);

  for (const sess of data.sessions || []) {
    const row = document.createElement("div");
    row.className = "ledger-item";
    row.appendChild(
      makeTextEl("strong", "", `${sess.session_id} [${sess.import_status}]`)
    );
    row.appendChild(
      makeTextEl(
        "div",
        "meta-line",
        `sheet=${sess.sheet_id} family=${sess.provider_family} model=${sess.observed_model_id} tiles=${sess.tile_count}`
      )
    );
    list.appendChild(row);
  }
}

async function loadManifests() {
  const list = document.getElementById("manifests-list");
  const data = await apiRequest("/api/export-preview");
  clearElement(list);

  for (const m of data.manifests || []) {
    const row = document.createElement("div");
    row.className = "ledger-item";
    row.appendChild(makeTextEl("strong", "", `${m.bundle_id} (valid=${Boolean(m.validation_valid)})`));
    row.appendChild(
      makeTextEl(
        "div",
        "meta-line",
        `human_gold_accepted=${Boolean(m.human_gold_accepted)} path=${m.bundle_path}`
      )
    );
    list.appendChild(row);
  }
}

function wireNavigation() {
  const buttons = document.querySelectorAll(".tab-btn");
  const screens = document.querySelectorAll(".screen");
  for (const btn of buttons) {
    btn.addEventListener("click", () => {
      const target = btn.getAttribute("data-screen");
      for (const b of buttons) {
        b.classList.toggle("active", b === btn);
      }
      for (const s of screens) {
        s.classList.toggle("active", s.id === `screen-${target}`);
      }
    });
  }
}

function wireActions() {
  document.getElementById("btn-refresh-gallery")?.addEventListener("click", () => {
    loadGallery().catch((err) => setStatus(`Error: ${err.message}`));
  });

  document.getElementById("btn-import")?.addEventListener("click", async () => {
    try {
      const folder = document.getElementById("import-folder").value.trim();
      const res = await apiRequest("/api/import", {
        method: "POST",
        body: JSON.stringify({ folder }),
      });
      setStatus(`Imported ${res.ingested_count} image(s)`);
      await loadGallery();
    } catch (err) {
      setStatus(`Import failed: ${err.message}`);
    }
  });

  document.getElementById("btn-rights-all")?.addEventListener("click", async () => {
    try {
      const res = await apiRequest("/api/rights", {
        method: "POST",
        body: JSON.stringify({
          all: true,
          catalogue_eligible: true,
          eval_eligible: document.getElementById("rights-eval").checked,
          third_party_ai_processing_eligible: document.getElementById("rights-ai").checked,
          minors_excluded: document.getElementById("rights-minors").checked,
          license_or_grant_ref: document.getElementById("rights-license").value.trim(),
        }),
      });
      setStatus(`Updated rights for ${res.updated_count} asset(s)`);
      await loadGallery();
    } catch (err) {
      setStatus(`Rights update failed: ${err.message}`);
    }
  });

  document.getElementById("btn-build-sheet")?.addEventListener("click", async () => {
    try {
      const gridSize = Number(document.getElementById("sheet-grid-size").value);
      const seed = document.getElementById("sheet-seed").value.trim();
      const targetHint = document.getElementById("prompt-target").value;
      const sheet = await apiRequest("/api/sheets", {
        method: "POST",
        body: JSON.stringify({ grid_size: gridSize, presentation_seed: seed || null }),
      });
      const prompt = await apiRequest("/api/prompts", {
        method: "POST",
        body: JSON.stringify({ sheet_id: sheet.sheet_id, target_hint: targetHint }),
      });
      document.getElementById("prompt-output").textContent = prompt.prompt_text;
      document.getElementById("review-sheet-id").value = sheet.sheet_id;
      setStatus(`Built sheet ${sheet.sheet_id} + blind prompt`);
      await loadSheets();
    } catch (err) {
      setStatus(`Sheet build failed: ${err.message}`);
    }
  });

  document.getElementById("btn-ingest-review")?.addEventListener("click", async () => {
    try {
      const payload = {
        sheet_id: document.getElementById("review-sheet-id").value.trim(),
        provider_family: document.getElementById("review-family").value,
        observed_model_id: document.getElementById("review-model").value.trim() || "NOT_OBSERVED",
        raw_text: document.getElementById("review-raw-text").value,
        allow_partial_recovery: document.getElementById("review-allow-partial").checked,
      };
      const res = await apiRequest("/api/reviews", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      document.getElementById("review-result").textContent = JSON.stringify(res, null, 2);
      setStatus(`Imported session ${res.session_id} (${res.import_status})`);
      await loadReviews();
    } catch (err) {
      document.getElementById("review-result").textContent = `Error: ${err.message}`;
      setStatus(`Review import failed: ${err.message}`);
    }
  });

  document.getElementById("btn-export-bundle")?.addEventListener("click", async () => {
    try {
      const res = await apiRequest("/api/export-preview", {
        method: "POST",
        body: JSON.stringify({
          bundle_id: document.getElementById("export-bundle-id").value.trim(),
          split_mode: document.getElementById("export-split-mode").value,
          synthetic_only: document.getElementById("export-synthetic").checked,
        }),
      });
      document.getElementById("export-result").textContent = JSON.stringify(res, null, 2);
      setStatus(`Exported bundle ${res.bundle_id} (valid=${res.validation_valid})`);
      await loadManifests();
    } catch (err) {
      document.getElementById("export-result").textContent = `Error: ${err.message}`;
      setStatus(`Export failed: ${err.message}`);
    }
  });
}

async function bootstrap() {
  wireNavigation();
  wireActions();
  try {
    await Promise.all([loadGallery(), loadSheets(), loadReviews(), loadManifests()]);
  } catch (err) {
    setStatus(`Load failed: ${err.message}`);
  }
}

bootstrap();
