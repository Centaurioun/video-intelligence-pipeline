const tokenMeta = document.querySelector('meta[name="workbench-token"]');
const WORKBENCH_TOKEN = tokenMeta ? tokenMeta.getAttribute("content") || "" : "";

const statusBanner = document.getElementById("status-banner");
const errorSentinel = document.getElementById("js-error-sentinel");

let jsErrorCount = 0;
let selectedAsset = null;
let lastPromptText = "";

function recordJsError(err) {
  jsErrorCount += 1;
  document.body.dataset.jsErrors = String(jsErrorCount);
  if (errorSentinel) {
    errorSentinel.hidden = false;
    errorSentinel.textContent = `JS Error (${jsErrorCount}): ${err && err.message ? err.message : String(err)}`;
  }
}

window.addEventListener("error", (event) => {
  recordJsError(event.error || event.message);
});

window.addEventListener("unhandledrejection", (event) => {
  recordJsError(event.reason);
});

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
  if (!el) {
    return;
  }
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

function activateTab(targetScreen) {
  const buttons = document.querySelectorAll(".tab-btn");
  const screens = document.querySelectorAll(".screen");
  for (const btn of buttons) {
    const isActive = btn.getAttribute("data-screen") === targetScreen;
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-selected", isActive ? "true" : "false");
    btn.setAttribute("tabindex", isActive ? "0" : "-1");
  }
  for (const s of screens) {
    s.classList.toggle("active", s.id === `screen-${targetScreen}`);
  }
}

function openFullresModal(asset) {
  const modal = document.getElementById("fullres-modal");
  const title = document.getElementById("modal-title");
  const meta = document.getElementById("modal-meta");
  const img = document.getElementById("modal-fullres-img");
  const closeBtn = document.getElementById("btn-close-modal");
  if (!modal || !title || !meta || !img) {
    return;
  }
  title.textContent = `${asset.asset_id} — ${asset.original_filename}`;
  meta.textContent = `${asset.width}x${asset.height} | domain=${asset.source_domain} | dup=${asset.dup_cluster_id || "none"} | status=${asset.consensus_status}`;
  img.src = asset.media_fullres_url || asset.media_thumb_url || "";
  img.alt = asset.asset_id;
  modal.hidden = false;
  closeBtn?.focus();
}

function closeFullresModal() {
  const modal = document.getElementById("fullres-modal");
  const img = document.getElementById("modal-fullres-img");
  if (modal) {
    modal.hidden = true;
  }
  if (img) {
    img.removeAttribute("src");
  }
}

function syncRightsFormFromAsset(asset) {
  if (!asset || !asset.rights) {
    return;
  }
  const r = asset.rights;
  document.getElementById("rights-catalogue").checked = Boolean(r.catalogue_eligible);
  document.getElementById("rights-eval").checked = Boolean(r.eval_eligible);
  document.getElementById("rights-ai").checked = Boolean(r.third_party_ai_processing_eligible);
  document.getElementById("rights-training").checked = Boolean(r.training_eligible);
  document.getElementById("rights-minors").checked = Boolean(r.minors_excluded);
  document.getElementById("rights-pii").checked = Boolean(r.pii_redacted);
  document.getElementById("rights-derived-cleared").checked = Boolean(r.derived_artifact_cleared);
  document.getElementById("rights-license").value = r.license_or_grant_ref || "owner_manual_eval_only";
  document.getElementById("rights-retention").value = r.retention_deletion_ref || "";
}

function renderAssetInspector(asset) {
  selectedAsset = asset;
  const inspector = document.getElementById("asset-inspector");
  if (!inspector) {
    return;
  }
  clearElement(inspector);
  inspector.appendChild(makeTextEl("h3", "", "Asset & Full-Res Inspector"));
  if (!asset) {
    inspector.appendChild(
      makeTextEl("p", "meta-line", "Select an asset card to inspect full-res media, lineage, and 4-flag rights.")
    );
    return;
  }

  const previewUrl = asset.media_fullres_url || asset.media_thumb_url;
  if (previewUrl) {
    const img = document.createElement("img");
    img.className = "inspector-preview-img";
    img.src = previewUrl;
    img.alt = asset.asset_id;
    inspector.appendChild(img);
  }
  inspector.appendChild(makeTextEl("strong", "", asset.asset_id));
  inspector.appendChild(makeTextEl("div", "meta-line", `filename: ${asset.original_filename}`));
  inspector.appendChild(makeTextEl("div", "meta-line", `dimensions: ${asset.width}x${asset.height} | domain: ${asset.source_domain}`));
  inspector.appendChild(makeTextEl("div", "meta-line", `source_id: ${asset.source_id || ""}`));
  inspector.appendChild(makeTextEl("div", "meta-line", `group_id: ${asset.group_id || ""} | performer_group_id: ${asset.performer_group_id || ""}`));
  inspector.appendChild(makeTextEl("div", "meta-line", `dup_cluster_id: ${asset.dup_cluster_id || "none"}`));
  inspector.appendChild(makeTextEl("div", "meta-line", `consensus: ${asset.consensus_status || "UNJUDGED"}`));
  const conceptsText = (asset.tagged_concepts || []).length ? asset.tagged_concepts.join(", ") : "none";
  inspector.appendChild(makeTextEl("div", "meta-line", `tagged_concepts: ${conceptsText}`));

  const r = asset.rights || {};
  inspector.appendChild(
    makeTextEl(
      "div",
      "meta-line",
      `rights: cat=${Boolean(r.catalogue_eligible)} eval=${Boolean(r.eval_eligible)} ai=${Boolean(r.third_party_ai_processing_eligible)} train=${Boolean(r.training_eligible)} minors=${Boolean(r.minors_excluded)} pii=${Boolean(r.pii_redacted)} derived=${Boolean(r.derived_artifact_cleared)}`
    )
  );

  const actions = document.createElement("div");
  actions.className = "button-row";

  const btnModal = makeTextEl("button", "", "Open Full-Res Modal");
  btnModal.type = "button";
  btnModal.addEventListener("click", () => openFullresModal(asset));
  actions.appendChild(btnModal);

  const btnLoadRights = makeTextEl("button", "", "Load Into Rights Form");
  btnLoadRights.type = "button";
  btnLoadRights.addEventListener("click", () => {
    document.getElementById("rights-target-mode").value = "selected";
    syncRightsFormFromAsset(asset);
    setStatus(`Loaded ${asset.asset_id} into rights editor`);
  });
  actions.appendChild(btnLoadRights);

  const btnFollowup = makeTextEl("button", "", "Send to Follow-Up");
  btnFollowup.type = "button";
  btnFollowup.addEventListener("click", () => {
    const fupInput = document.getElementById("followup-asset-id");
    if (fupInput) {
      fupInput.value = asset.asset_id;
    }
    activateTab("reviews");
    setStatus(`Prepared ${asset.asset_id} for blind full-res follow-up`);
  });
  actions.appendChild(btnFollowup);

  inspector.appendChild(actions);
}

function renderGalleryPayload(data) {
  const grid = document.getElementById("gallery-grid");
  const warnBox = document.getElementById("gallery-warnings");
  const assets = data.assets || data.items || [];
  clearElement(grid);

  const warnings = data.ambiguous_term_warnings || [];
  if (warnBox) {
    if (warnings.length > 0) {
      warnBox.hidden = false;
      warnBox.textContent = `Search Notice: ${warnings.join(" | ")}`;
    } else {
      warnBox.hidden = true;
      warnBox.textContent = "";
    }
  }

  for (const asset of assets) {
    const card = document.createElement("article");
    card.className = "asset-card";
    if (selectedAsset && selectedAsset.asset_id === asset.asset_id) {
      card.classList.add("selected");
    }
    card.setAttribute("tabindex", "0");
    card.setAttribute("role", "button");
    card.setAttribute("aria-label", `Inspect asset ${asset.asset_id}`);

    const selectHandler = () => {
      for (const node of grid.querySelectorAll(".asset-card")) {
        node.classList.remove("selected");
      }
      card.classList.add("selected");
      renderAssetInspector(asset);
    };
    card.addEventListener("click", selectHandler);
    card.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        selectHandler();
      }
    });

    if (asset.media_thumb_url) {
      const img = document.createElement("img");
      img.src = asset.media_thumb_url;
      img.alt = asset.asset_id;
      card.appendChild(img);
    }
    card.appendChild(makeTextEl("strong", "", asset.asset_id));
    card.appendChild(makeTextEl("div", "meta-line", asset.original_filename));
    card.appendChild(
      makeTextEl("div", "meta-line", `${asset.width}x${asset.height} | ${asset.consensus_status || "UNJUDGED"}`)
    );
    if (asset.dup_cluster_id) {
      card.appendChild(makeTextEl("div", "meta-line", `cluster=${asset.dup_cluster_id}`));
    }
    const r = asset.rights || {};
    card.appendChild(
      makeTextEl(
        "div",
        "meta-line",
        `cat=${Boolean(r.catalogue_eligible)} eval=${Boolean(r.eval_eligible)} ai=${Boolean(r.third_party_ai_processing_eligible)} train=${Boolean(r.training_eligible)}`
      )
    );
    grid.appendChild(card);
  }
  setStatus(`Loaded ${assets.length} asset(s) (total=${data.total_count ?? assets.length})`);
}

function buildGalleryQuerySuffix() {
  const params = new URLSearchParams();
  const q = (document.getElementById("gallery-search")?.value || "").trim();
  const consensus = (document.getElementById("filter-consensus")?.value || "").trim();
  const rightsFlag = (document.getElementById("filter-rights")?.value || "").trim();
  const dupCluster = (document.getElementById("filter-dup-cluster")?.value || "").trim();
  if (q) {
    params.set("q", q);
  }
  if (consensus) {
    params.set("consensus_status", consensus);
  }
  if (rightsFlag) {
    params.set(rightsFlag, "true");
  }
  if (dupCluster) {
    params.set("dup_cluster_id", dupCluster);
  }
  const str = params.toString();
  return str ? `?${str}` : "";
}

async function loadInitialAssets() {
  const data = await apiRequest("/api/assets");
  renderGalleryPayload(data);
}

async function searchGalleryEndpoint() {
  const suffix = buildGalleryQuerySuffix();
  const data = await apiRequest(`/api/gallery${suffix}`);
  renderGalleryPayload(data);
}

async function loadDedupClusters() {
  const summaryEl = document.getElementById("dedup-summary");
  const listEl = document.getElementById("dedup-clusters-list");
  const data = await apiRequest("/api/dedup");
  if (summaryEl) {
    summaryEl.textContent = `assets=${data.total_assets} | clusters=${data.unique_clusters} | dup_groups=${data.duplicate_clusters} | redundant=${data.redundant_assets}`;
  }
  clearElement(listEl);
  for (const cluster of data.clusters || []) {
    if (!cluster.is_duplicate_cluster && (data.clusters || []).length > 8) {
      continue;
    }
    const row = document.createElement("div");
    row.className = "ledger-item";
    row.appendChild(
      makeTextEl(
        "strong",
        "",
        `${cluster.dup_cluster_id} (${cluster.member_count} item${cluster.member_count === 1 ? "" : "s"})`
      )
    );
    const names = (cluster.members || []).map((m) => `${m.asset_id}: ${m.original_filename}`).join(" | ");
    row.appendChild(makeTextEl("div", "meta-line", names));
    const filterBtn = makeTextEl("button", "", "Filter Gallery");
    filterBtn.type = "button";
    filterBtn.addEventListener("click", () => {
      const inp = document.getElementById("filter-dup-cluster");
      if (inp) {
        inp.value = cluster.dup_cluster_id;
      }
      searchGalleryEndpoint().catch((err) => setStatus(`Error: ${err.message}`));
    });
    row.appendChild(filterBtn);
    listEl.appendChild(row);
  }
}

async function loadSheets() {
  const list = document.getElementById("sheets-list");
  const data = await apiRequest("/api/sheets");
  clearElement(list);

  for (const sheet of data.sheets || []) {
    const card = document.createElement("article");
    card.className = "sheet-card";
    const variantSuffix = sheet.session_variant_id ? ` [${sheet.session_variant_id}]` : "";
    card.appendChild(makeTextEl("strong", "", `${sheet.sheet_id} (${sheet.grid_size}-tile)${variantSuffix}`));
    card.appendChild(
      makeTextEl("div", "meta-line", `seed=${sheet.presentation_seed || ""} sha=${sheet.sheet_sha256}`)
    );
    const tileMap = (sheet.tiles || []).map((t) => `${t.slot_id}=${t.asset_id}`).join(", ");
    card.appendChild(makeTextEl("div", "meta-line", tileMap));

    const useBtn = makeTextEl("button", "", "Use in Screen 3 Review");
    useBtn.type = "button";
    useBtn.addEventListener("click", () => {
      document.getElementById("review-sheet-id").value = sheet.sheet_id;
      activateTab("reviews");
      setStatus(`Selected sheet ${sheet.sheet_id} for AI JSON import`);
    });
    card.appendChild(useBtn);

    if (sheet.media_sheet_url) {
      const img = document.createElement("img");
      img.src = sheet.media_sheet_url;
      img.alt = sheet.sheet_id;
      card.appendChild(img);
    }
    list.appendChild(card);
  }
}

function renderTileBreakdown(tiles) {
  const container = document.getElementById("review-tile-breakdown");
  clearElement(container);
  for (const tile of tiles || []) {
    const row = document.createElement("div");
    row.className = "ledger-item";
    row.appendChild(
      makeTextEl("strong", "", `${tile.slot_id} -> ${tile.asset_id} [${tile.status}]`)
    );
    row.appendChild(
      makeTextEl(
        "div",
        "meta-line",
        `observed=${Boolean(tile.image_observed)} abstention=${tile.abstention_reason} concepts=${JSON.stringify(tile.concepts || {})}`
      )
    );
    if (tile.brief_visual_evidence) {
      row.appendChild(makeTextEl("div", "meta-line", `evidence: ${tile.brief_visual_evidence}`));
    }
    container.appendChild(row);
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
        `sheet=${sess.sheet_id} family=${sess.provider_family} model=${sess.observed_model_id} committed=${sess.committed_count ?? sess.tile_count} unjudged=${sess.unjudged_count ?? 0}`
      )
    );
    list.appendChild(row);
  }
}

async function loadFollowups() {
  const list = document.getElementById("followup-list");
  const data = await apiRequest("/api/followup");
  clearElement(list);

  for (const pkt of data.followups || []) {
    const row = document.createElement("div");
    row.className = "ledger-item";
    row.appendChild(makeTextEl("strong", "", pkt.followup_id));
    row.appendChild(
      makeTextEl("div", "meta-line", `img_sha=${pkt.image_sha256} prompt_sha=${pkt.prompt_sha256}`)
    );
    if (pkt.media_followup_url) {
      const btn = makeTextEl("button", "", "Preview Packet");
      btn.type = "button";
      btn.addEventListener("click", () => {
        showFollowupPreview(pkt);
      });
      row.appendChild(btn);
    }
    list.appendChild(row);
  }
}

function showFollowupPreview(pkt) {
  const box = document.getElementById("followup-preview-box");
  const img = document.getElementById("followup-img-preview");
  const promptPre = document.getElementById("followup-prompt-preview");
  if (box && img && promptPre) {
    box.hidden = false;
    img.src = pkt.media_followup_url || "";
    img.alt = pkt.followup_id;
    promptPre.textContent = pkt.prompt_text || "";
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
  const buttons = Array.from(document.querySelectorAll(".tab-btn"));
  for (const btn of buttons) {
    btn.addEventListener("click", () => {
      const target = btn.getAttribute("data-screen");
      if (target) {
        activateTab(target);
      }
    });
    btn.addEventListener("keydown", (ev) => {
      const idx = buttons.indexOf(btn);
      if (ev.key === "ArrowRight") {
        ev.preventDefault();
        const nextBtn = buttons[(idx + 1) % buttons.length];
        nextBtn.focus();
        activateTab(nextBtn.getAttribute("data-screen"));
      } else if (ev.key === "ArrowLeft") {
        ev.preventDefault();
        const prevBtn = buttons[(idx - 1 + buttons.length) % buttons.length];
        prevBtn.focus();
        activateTab(prevBtn.getAttribute("data-screen"));
      }
    });
  }
}

function wireActions() {
  document.getElementById("btn-close-modal")?.addEventListener("click", closeFullresModal);
  document.getElementById("fullres-modal")?.addEventListener("click", (ev) => {
    if (ev.target && ev.target.id === "fullres-modal") {
      closeFullresModal();
    }
  });
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape") {
      closeFullresModal();
    }
  });

  document.getElementById("btn-search-gallery")?.addEventListener("click", () => {
    searchGalleryEndpoint().catch((err) => setStatus(`Search error: ${err.message}`));
  });
  document.getElementById("gallery-search")?.addEventListener("keydown", (ev) => {
    if (ev.key === "Enter") {
      ev.preventDefault();
      searchGalleryEndpoint().catch((err) => setStatus(`Search error: ${err.message}`));
    }
  });
  document.getElementById("btn-refresh-gallery")?.addEventListener("click", () => {
    document.getElementById("gallery-search").value = "";
    document.getElementById("filter-consensus").value = "";
    document.getElementById("filter-rights").value = "";
    document.getElementById("filter-dup-cluster").value = "";
    loadInitialAssets().catch((err) => setStatus(`Error: ${err.message}`));
  });

  document.getElementById("btn-run-dedup")?.addEventListener("click", async () => {
    try {
      const res = await apiRequest("/api/dedup", { method: "POST", body: JSON.stringify({}) });
      setStatus(`Dedup: ${res.duplicate_clusters} duplicate cluster(s), ${res.redundant_assets} redundant asset(s)`);
      await Promise.all([searchGalleryEndpoint(), loadDedupClusters()]);
    } catch (err) {
      setStatus(`Dedup failed: ${err.message}`);
    }
  });

  document.getElementById("btn-import")?.addEventListener("click", async () => {
    try {
      const folder = document.getElementById("import-folder").value.trim();
      const sourceDomain = document.getElementById("import-source-domain").value.trim() || "manual_local";
      const res = await apiRequest("/api/import", {
        method: "POST",
        body: JSON.stringify({ folder, source_domain: sourceDomain }),
      });
      setStatus(`Imported ${res.ingested_count} image(s) (skipped=${res.skipped_existing}, symlinks_rejected=${res.rejected_symlinks})`);
      await Promise.all([loadInitialAssets(), loadDedupClusters()]);
    } catch (err) {
      setStatus(`Import failed: ${err.message}`);
    }
  });

  document.getElementById("btn-rights-apply")?.addEventListener("click", async () => {
    try {
      const targetMode = document.getElementById("rights-target-mode").value;
      const retentionRaw = document.getElementById("rights-retention").value.trim();
      const body = {
        catalogue_eligible: document.getElementById("rights-catalogue").checked,
        eval_eligible: document.getElementById("rights-eval").checked,
        third_party_ai_processing_eligible: document.getElementById("rights-ai").checked,
        training_eligible: document.getElementById("rights-training").checked,
        minors_excluded: document.getElementById("rights-minors").checked,
        pii_redacted: document.getElementById("rights-pii").checked,
        derived_artifact_cleared: document.getElementById("rights-derived-cleared").checked,
        license_or_grant_ref: document.getElementById("rights-license").value.trim(),
        retention_deletion_ref: retentionRaw || null,
      };
      if (targetMode === "selected") {
        if (!selectedAsset) {
          throw new Error("Select an asset card in the gallery first");
        }
        body.asset_id = selectedAsset.asset_id;
      } else {
        body.all = true;
      }
      const res = await apiRequest("/api/rights", {
        method: "POST",
        body: JSON.stringify(body),
      });
      setStatus(`Updated rights for ${res.updated_count} asset(s)`);
      await searchGalleryEndpoint();
    } catch (err) {
      setStatus(`Rights update failed: ${err.message}`);
    }
  });

  document.getElementById("btn-build-sheet")?.addEventListener("click", async () => {
    try {
      const gridSize = Number(document.getElementById("sheet-grid-size").value);
      const mode = document.getElementById("sheet-mode").value;
      const intensity = document.getElementById("sheet-intensity").value;
      const sessionCount = Number(document.getElementById("sheet-session-count").value || "2");
      const seed = document.getElementById("sheet-seed").value.trim();
      const targetHint = document.getElementById("prompt-target").value;
      const sheet = await apiRequest("/api/sheets", {
        method: "POST",
        body: JSON.stringify({
          grid_size: gridSize,
          mode,
          intensity,
          session_count: sessionCount,
          presentation_seed: seed || null,
        }),
      });
      const prompt = await apiRequest("/api/prompts", {
        method: "POST",
        body: JSON.stringify({ sheet_id: sheet.sheet_id, target_hint: targetHint }),
      });
      lastPromptText = prompt.prompt_text;
      document.getElementById("prompt-output").textContent = prompt.prompt_text;
      document.getElementById("review-sheet-id").value = sheet.sheet_id;
      const count = (sheet.sheets || []).length || 1;
      setStatus(`Built ${count} sheet(s) (${mode}, ${intensity}) + blind prompt for ${sheet.sheet_id}`);
      await loadSheets();
    } catch (err) {
      setStatus(`Sheet build failed: ${err.message}`);
    }
  });

  document.getElementById("btn-copy-prompt")?.addEventListener("click", async () => {
    const text = lastPromptText || document.getElementById("prompt-output")?.textContent || "";
    if (!text) {
      setStatus("Generate a blind prompt first");
      return;
    }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
        setStatus("Copied blind prompt to clipboard");
      } else {
        setStatus("Clipboard API unavailable in this context");
      }
    } catch (err) {
      setStatus(`Copy failed: ${err.message}`);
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
      renderTileBreakdown(res.tile_breakdown || []);
      setStatus(`Imported session ${res.session_id} (${res.import_status})`);
      await Promise.all([loadReviews(), searchGalleryEndpoint()]);
    } catch (err) {
      document.getElementById("review-result").textContent = `Error: ${err.message}`;
      clearElement(document.getElementById("review-tile-breakdown"));
      setStatus(`Review import failed: ${err.message}`);
    }
  });

  document.getElementById("btn-export-followup")?.addEventListener("click", async () => {
    try {
      const assetId = document.getElementById("followup-asset-id").value.trim();
      const targetHint = document.getElementById("followup-target-hint").value;
      const pkt = await apiRequest("/api/followup", {
        method: "POST",
        body: JSON.stringify({ asset_id: assetId, target_hint: targetHint }),
      });
      document.getElementById("followup-result").textContent = JSON.stringify(pkt, null, 2);
      showFollowupPreview(pkt);
      setStatus(`Exported blind follow-up ${pkt.followup_id}`);
      await loadFollowups();
    } catch (err) {
      document.getElementById("followup-result").textContent = `Error: ${err.message}`;
      setStatus(`Follow-up export failed: ${err.message}`);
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
    await Promise.all([
      loadInitialAssets(),
      loadDedupClusters(),
      loadSheets(),
      loadReviews(),
      loadFollowups(),
      loadManifests(),
    ]);
  } catch (err) {
    recordJsError(err);
    setStatus(`Load failed: ${err.message}`);
  } finally {
    document.body.dataset.workbenchReady = "true";
  }
}

bootstrap();
