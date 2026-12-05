const tokenMeta = document.querySelector('meta[name="workbench-token"]');
const WORKBENCH_TOKEN = tokenMeta ? tokenMeta.getAttribute("content") || "" : "";

const statusBanner = document.getElementById("status-banner");
const errorSentinel = document.getElementById("js-error-sentinel");

let jsErrorCount = 0;
let selectedAsset = null;
let lastPromptText = "";
let activeScreen = "gallery";
let queueItems = [];
let selectedQueueItem = null;
let queueZoomMode = "fit";
const selectedSheetAssetIds = new Set();

function updateSheetSelectionSummary() {
  const count = selectedSheetAssetIds.size;
  const statusEl = document.getElementById("sheet-selection-status");
  if (statusEl) {
    statusEl.textContent = `${count} selected for sheet`;
  }
  const bannerEl = document.getElementById("sheet-selection-banner");
  const offsetVal = document.getElementById("sheet-offset")?.value || "0";
  if (bannerEl) {
    bannerEl.textContent = count > 0
      ? `Using ${count} selected asset(s) from Screen 1 gallery`
      : `Using batch offset=${offsetVal} (no explicit gallery selection)`;
  }
}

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
  activeScreen = targetScreen;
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

    const selLabel = document.createElement("label");
    selLabel.className = "meta-line";
    const selCb = document.createElement("input");
    selCb.type = "checkbox";
    selCb.className = "sheet-select-cb";
    selCb.checked = selectedSheetAssetIds.has(asset.asset_id);
    selCb.addEventListener("click", (ev) => {
      ev.stopPropagation();
    });
    selCb.addEventListener("change", (ev) => {
      ev.stopPropagation();
      if (selCb.checked) {
        selectedSheetAssetIds.add(asset.asset_id);
      } else {
        selectedSheetAssetIds.delete(asset.asset_id);
      }
      updateSheetSelectionSummary();
    });
    selLabel.addEventListener("click", (ev) => {
      ev.stopPropagation();
    });
    selLabel.appendChild(selCb);
    selLabel.appendChild(document.createTextNode(" Select for Sheet"));
    card.appendChild(selLabel);

    grid.appendChild(card);
  }
  updateSheetSelectionSummary();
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

    const actionRow = document.createElement("div");
    actionRow.className = "button-row";

    const promptBtn = makeTextEl("button", "", "Generate / Copy Prompt");
    promptBtn.type = "button";
    promptBtn.addEventListener("click", async () => {
      try {
        const targetHint = document.getElementById("prompt-target")?.value || "generic_vlm";
        const prompt = await apiRequest("/api/prompts", {
          method: "POST",
          body: JSON.stringify({ sheet_id: sheet.sheet_id, target_hint: targetHint }),
        });
        lastPromptText = prompt.prompt_text;
        const promptOut = document.getElementById("prompt-output");
        if (promptOut) {
          promptOut.textContent = prompt.prompt_text;
        }
        const sheetInput = document.getElementById("review-sheet-id");
        if (sheetInput) {
          sheetInput.value = sheet.sheet_id;
        }
        const modeSelect = document.getElementById("review-target-mode");
        if (modeSelect) {
          modeSelect.value = "sheet";
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(prompt.prompt_text);
          setStatus(`Generated & copied blind prompt for ${sheet.sheet_id}`);
        } else {
          setStatus(`Generated blind prompt for ${sheet.sheet_id}`);
        }
      } catch (err) {
        setStatus(`Prompt generation failed: ${err.message}`);
      }
    });
    actionRow.appendChild(promptBtn);

    const useBtn = makeTextEl("button", "", "Use in Screen 3 Review");
    useBtn.type = "button";
    useBtn.addEventListener("click", () => {
      document.getElementById("review-sheet-id").value = sheet.sheet_id;
      const modeSelect = document.getElementById("review-target-mode");
      if (modeSelect) {
        modeSelect.value = "sheet";
      }
      activateTab("reviews");
      setStatus(`Selected sheet ${sheet.sheet_id} for AI JSON import`);
    });
    actionRow.appendChild(useBtn);
    card.appendChild(actionRow);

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
    const targetStr = sess.followup_id ? `followup=${sess.followup_id}` : `sheet=${sess.sheet_id}`;
    row.appendChild(
      makeTextEl(
        "div",
        "meta-line",
        `${targetStr} family=${sess.provider_family} model=${sess.observed_model_id} committed=${sess.committed_count ?? sess.tile_count} unjudged=${sess.unjudged_count ?? 0}`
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
    const fupActions = document.createElement("div");
    fupActions.className = "button-row";
    if (pkt.media_followup_url) {
      const btn = makeTextEl("button", "", "Preview Packet");
      btn.type = "button";
      btn.addEventListener("click", () => {
        showFollowupPreview(pkt);
      });
      fupActions.appendChild(btn);
    }
    const useFupBtn = makeTextEl("button", "", "Use in Follow-Up Review");
    useFupBtn.type = "button";
    useFupBtn.addEventListener("click", () => {
      const fupIdEl = document.getElementById("review-followup-id");
      if (fupIdEl) {
        fupIdEl.value = pkt.followup_id;
      }
      const modeEl = document.getElementById("review-target-mode");
      if (modeEl) {
        modeEl.value = "followup";
      }
      setStatus(`Selected follow-up ${pkt.followup_id} for JSON import`);
    });
    fupActions.appendChild(useFupBtn);
    row.appendChild(fupActions);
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
  const fupIdEl = document.getElementById("review-followup-id");
  if (fupIdEl && pkt.followup_id) {
    fupIdEl.value = pkt.followup_id;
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
        `human_gold_accepted=${Boolean(m.human_gold_accepted)} | path=${m.bundle_path}`
      )
    );
    if (m.manifest_path) {
      row.appendChild(makeTextEl("div", "meta-line", `manifest=${m.manifest_path}`));
    }
    const sidecars = m.sidecars || {};
    const sidecarNames = Object.keys(sidecars).sort();
    if (sidecarNames.length > 0) {
      row.appendChild(
        makeTextEl("div", "meta-line", `sidecars (${sidecarNames.length}): ${sidecarNames.join(", ")}`)
      );
    }
    list.appendChild(row);
  }
}

function setAdjudicationChoice(relState) {
  const sel = document.getElementById("adj-relevance");
  if (sel) {
    sel.value = relState;
  }
  for (const btn of document.querySelectorAll(".adj-choice-btn")) {
    btn.classList.toggle("active", btn.getAttribute("data-rel") === relState);
  }
}

function applyQueueZoom(mode) {
  queueZoomMode = mode;
  const img = document.getElementById("queue-viewer-img");
  if (!img) {
    return;
  }
  if (mode === "fit") {
    img.classList.add("zoom-fit");
    img.style.width = "";
    img.style.maxWidth = "";
  } else {
    img.classList.remove("zoom-fit");
    img.style.maxWidth = "none";
    const pct = Number(mode);
    if (Number.isFinite(pct) && pct > 0 && img.naturalWidth > 0) {
      img.style.width = `${Math.round((img.naturalWidth * pct) / 100)}px`;
    } else {
      img.style.width = `${pct}%`;
    }
  }
}

function renderQueueViewer(item) {
  selectedQueueItem = item;
  const metaEl = document.getElementById("queue-selected-meta");
  const imgEl = document.getElementById("queue-viewer-img");
  const badgesEl = document.getElementById("queue-advisory-badges");
  const aiBox = document.getElementById("queue-ai-votes");
  const blindChecked = Boolean(document.getElementById("queue-blind-mode")?.checked);
  const isSaved = item && item.human_review_state === "HUMAN_ADJUDICATED";
  const hideAi = Boolean(blindChecked && !isSaved);

  clearElement(badgesEl);
  if (!item) {
    if (metaEl) {
      metaEl.textContent = "Select a queue item on the left to inspect full resolution and adjudicate.";
    }
    if (imgEl) {
      imgEl.hidden = true;
      imgEl.removeAttribute("src");
    }
    if (aiBox) {
      aiBox.textContent = "No queue item selected.";
    }
    return;
  }

  if (metaEl) {
    const fnamePart = hideAi ? "[blind-filename-hidden]" : item.original_filename;
    metaEl.textContent = `P${item.tier} ${item.tier_label} | ${item.asset_id} | concept=${item.concept_id} | ${item.width}x${item.height} | state=${item.human_review_state} | ${fnamePart}`;
  }
  if (imgEl) {
    const srcUrl = item.media_fullres_url || item.media_thumb_url || "";
    if (srcUrl) {
      imgEl.hidden = false;
      imgEl.src = srcUrl;
      imgEl.alt = item.asset_id;
      imgEl.onload = () => applyQueueZoom(queueZoomMode);
      applyQueueZoom(queueZoomMode);
    } else {
      imgEl.hidden = true;
    }
  }

  if (badgesEl) {
    badgesEl.appendChild(makeTextEl("span", "badge badge-warn", `P${item.tier}: ${item.tier_label}`));
    if (item.rule_evaluation) {
      const cls = item.rule_evaluation.rule_outcome === "RULE_CONFLICT" ? "badge badge-danger" : "badge";
      badgesEl.appendChild(
        makeTextEl("span", cls, `Rule: ${item.rule_evaluation.rule_outcome}`)
      );
    }
    if (item.mediapipe_advisory) {
      const mp = item.mediapipe_advisory;
      const visText = mp.lower_body_visibility !== null && mp.lower_body_visibility !== undefined
        ? ` lower_vis=${mp.lower_body_visibility}`
        : "";
      badgesEl.appendChild(
        makeTextEl("span", "badge", `MediaPipe: ${mp.detection_status}${visText}`)
      );
    }
    for (const flag of item.advisory_flags || []) {
      badgesEl.appendChild(makeTextEl("span", "badge badge-warn", flag));
    }
  }

  if (aiBox) {
    if (hideAi) {
      aiBox.textContent = "Blind Mode active: AI panel votes & consensus hidden until adjudication is saved or Blind Mode is toggled off.";
    } else {
      aiBox.textContent = JSON.stringify(
        {
          consensus_status: item.consensus_status,
          consensus_relevance: item.consensus_relevance,
          queue_reasons: item.queue_reasons,
          ai_votes: item.ai_votes,
          human_adjudication: item.human_adjudication,
        },
        null,
        2
      );
    }
  }

  if (item.human_adjudication && item.human_adjudication.relevance_state) {
    setAdjudicationChoice(item.human_adjudication.relevance_state);
  }
}

function renderQueueList(data) {
  const listEl = document.getElementById("queue-list");
  const countEl = document.getElementById("queue-count");
  const auditBanner = document.getElementById("queue-audit-banner");
  const tierFilter = (document.getElementById("queue-tier-filter")?.value || "").trim();

  const allItems = data.items || [];
  queueItems = tierFilter
    ? allItems.filter((it) => String(it.tier) === tierFilter)
    : allItems;

  if (countEl) {
    countEl.textContent = String(queueItems.length);
  }
  if (auditBanner) {
    const s = data.audit_summary || {};
    const ci = s.wilson_ci_95 ? `[${s.wilson_ci_95[0]}, ${s.wilson_ci_95[1]}]` : "N/A";
    const errText = s.unanimous_error_rate !== null && s.unanimous_error_rate !== undefined
      ? String(s.unanimous_error_rate)
      : "N/A";
    auditBanner.textContent = `Random Audit (seed=${s.audit_seed || "audit_v1"}): eligible=${s.eligible_count ?? 0} | sampled=${s.sampled_count ?? 0} | audited=${s.audited_count ?? 0} | error_rate=${errText} | Wilson_95CI=${ci} | recalibration_required=${Boolean(s.recalibration_required)}`;
  }

  clearElement(listEl);
  for (const item of queueItems) {
    const row = document.createElement("div");
    row.className = "ledger-item queue-item";
    row.setAttribute("tabindex", "0");
    row.setAttribute("role", "button");
    if (
      selectedQueueItem &&
      selectedQueueItem.asset_id === item.asset_id &&
      selectedQueueItem.concept_id === item.concept_id
    ) {
      row.classList.add("selected");
    }
    const selectFn = () => {
      for (const n of listEl.querySelectorAll(".queue-item")) {
        n.classList.remove("selected");
      }
      row.classList.add("selected");
      renderQueueViewer(item);
    };
    row.addEventListener("click", selectFn);
    row.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        selectFn();
      }
    });
    row.appendChild(
      makeTextEl("strong", "", `P${item.tier} | ${item.asset_id} | ${item.concept_id}`)
    );
    row.appendChild(
      makeTextEl(
        "div",
        "meta-line",
        `${item.tier_label} | state=${item.human_review_state} | severity=${item.severity_score}`
      )
    );
    listEl.appendChild(row);
  }

  if (queueItems.length > 0) {
    const match = selectedQueueItem
      ? queueItems.find(
          (it) =>
            it.asset_id === selectedQueueItem.asset_id &&
            it.concept_id === selectedQueueItem.concept_id
        )
      : null;
    renderQueueViewer(match || queueItems[0]);
  } else {
    renderQueueViewer(null);
  }
}

async function loadQueue() {
  const panelProfile = document.getElementById("queue-panel-profile")?.value || "adaptive_1x1_starter";
  const auditSeed = (document.getElementById("queue-audit-seed")?.value || "audit_v1").trim() || "audit_v1";
  const params = new URLSearchParams({ panel_profile: panelProfile, audit_seed: auditSeed });
  const data = await apiRequest(`/api/queue?${params.toString()}`);
  renderQueueList(data);
}

async function saveCurrentAdjudication() {
  if (!selectedQueueItem) {
    setStatus("Select a queue item first before adjudicating");
    return;
  }
  const rel = document.getElementById("adj-relevance")?.value || "UNKNOWN";
  const notes = document.getElementById("adj-notes")?.value.trim() || null;
  const blindMode = Boolean(document.getElementById("queue-blind-mode")?.checked);
  const res = await apiRequest("/api/adjudicate", {
    method: "POST",
    body: JSON.stringify({
      asset_id: selectedQueueItem.asset_id,
      concept_id: selectedQueueItem.concept_id,
      relevance_state: rel,
      queue_origin: `P${selectedQueueItem.tier}`,
      blind_mode: blindMode,
      notes,
    }),
  });
  const adjStatus = document.getElementById("adj-status");
  if (adjStatus) {
    adjStatus.textContent = `Saved ${res.adjudication_id}: ${res.asset_id} / ${res.concept_id} -> ${res.relevance_state}`;
  }
  setStatus(`Adjudicated ${res.asset_id} (${res.concept_id}) = ${res.relevance_state}`);
  await Promise.all([loadQueue(), loadStats(), searchGalleryEndpoint()]);
}

function renderStats(data) {
  const panel = document.getElementById("stats-panel");
  const detail = document.getElementById("stats-detail");
  clearElement(panel);

  const cross = data.cross_family_metrics || {};
  const audit = data.audit_summary || {};
  const power = data.power_assessment || {};
  const splits = data.split_counts || {};
  const tiles = [
    ["Total Assets", String(data.total_assets ?? 0)],
    ["Unique Dup Clusters", String(data.unique_dup_clusters ?? 0)],
    ["Valid Coverage", String(data.valid_coverage_rate ?? 0)],
    ["Epistemic Abstention", String(data.epistemic_abstention_rate ?? 0)],
    ["PABAK (Cross-Family)", cross.pabak !== null && cross.pabak !== undefined ? Number(cross.pabak).toFixed(4) : "N/A"],
    ["Krippendorff α (Nom)", cross.krippendorff_alpha_nominal !== null && cross.krippendorff_alpha_nominal !== undefined ? Number(cross.krippendorff_alpha_nominal).toFixed(4) : "N/A"],
    ["Rule Conflict Rate", String(data.rule_conflict_rate ?? 0)],
    ["Audit Error / Wilson CI", `${audit.unanimous_error_rate ?? "N/A"} (${audit.wilson_ci_95 ? audit.wilson_ci_95.join("..") : "N/A"})`],
    ["Splits (tr/val/te)", `${splits.train ?? 0}/${splits.val ?? 0}/${splits.test ?? 0}`],
    ["Power Status", `${power.power_status || "UNVERIFIED"} (groups=${power.observed_groups ?? 0})`],
    ["GOLD_ACCEPTED", String(Boolean(data.human_gold_accepted))],
  ];
  for (const [label, val] of tiles) {
    const card = document.createElement("div");
    card.className = "stat-tile";
    card.appendChild(makeTextEl("div", "meta-line", label));
    card.appendChild(makeTextEl("div", "stat-value", val));
    panel.appendChild(card);
  }
  if (detail) {
    detail.textContent = JSON.stringify(
      {
        rights_funnel: data.rights_funnel,
        concept_counts: data.concept_counts,
        within_family_metrics: data.within_family_metrics,
        cross_family_summary: {
          exact_modal_match_rate: cross.exact_modal_match_rate,
          pabak: cross.pabak,
          pi: cross.pi,
          bi: cross.bi,
          krippendorff_alpha_nominal: cross.krippendorff_alpha_nominal,
          krippendorff_alpha_ordinal: cross.krippendorff_alpha_ordinal,
          polarized_conflict_rate: cross.polarized_conflict_rate,
        },
        audit_summary: audit,
        power_assessment: power,
      },
      null,
      2
    );
  }
}

async function loadStats() {
  const panelProfile = document.getElementById("queue-panel-profile")?.value || "adaptive_1x1_starter";
  const auditSeed = (document.getElementById("queue-audit-seed")?.value || "audit_v1").trim() || "audit_v1";
  const params = new URLSearchParams({ panel_profile: panelProfile, audit_seed: auditSeed });
  const data = await apiRequest(`/api/stats?${params.toString()}`);
  renderStats(data);
}

function renderCurationPreview(data) {
  const sumEl = document.getElementById("curation-summary");
  const listEl = document.getElementById("curation-preview-list");
  if (sumEl) {
    const haltNote = data.recalibration_halted
      ? ` | RECALIBRATION_HALTED=[${(data.halted_concepts || []).join(", ")}]`
      : "";
    sumEl.textContent = data.notice
      ? String(data.notice)
      : `triplets=${data.triplet_count ?? 0} | STRICT_pos=${data.positive_count ?? 0} | easy_neg=${data.easy_negative_count ?? 0} | hard_neg=${data.hard_negative_count ?? 0} | packed=${JSON.stringify(data.packed_batch_counts || {})}${haltNote}`;
  }
  clearElement(listEl);
  for (const t of (data.triplets || []).slice(0, 15)) {
    const row = document.createElement("div");
    row.className = "ledger-item";
    row.appendChild(
      makeTextEl("strong", "", `${t.concept_id} ("${t.anchor_query}") [${t.hard_negative_type}]`)
    );
    row.appendChild(
      makeTextEl(
        "div",
        "meta-line",
        `pos=${t.positive_sample_id} | neg=${t.negative_sample_id} | split=${t.split}`
      )
    );
    listEl.appendChild(row);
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
      if (!folder) {
        throw new Error("FOLDER_PATH_REQUIRED");
      }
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

  document.getElementById("btn-clear-sheet-selection")?.addEventListener("click", () => {
    selectedSheetAssetIds.clear();
    for (const cb of document.querySelectorAll(".sheet-select-cb")) {
      cb.checked = false;
    }
    updateSheetSelectionSummary();
    setStatus("Cleared gallery sheet selection");
  });

  document.getElementById("sheet-offset")?.addEventListener("change", updateSheetSelectionSummary);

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
      const offset = Number(document.getElementById("sheet-offset")?.value || "0");
      const targetHint = document.getElementById("prompt-target").value;
      const reqBody = {
        grid_size: gridSize,
        mode,
        intensity,
        session_count: sessionCount,
        presentation_seed: seed || null,
        offset,
      };
      if (selectedSheetAssetIds.size > 0) {
        reqBody.asset_ids = Array.from(selectedSheetAssetIds);
      }
      const sheet = await apiRequest("/api/sheets", {
        method: "POST",
        body: JSON.stringify(reqBody),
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
      const targetMode = document.getElementById("review-target-mode")?.value || "sheet";
      const providerFamily = document.getElementById("review-family").value;
      const observedModelId = document.getElementById("review-model").value.trim() || "NOT_OBSERVED";
      const rawText = document.getElementById("review-raw-text").value;
      let res;
      if (targetMode === "followup") {
        res = await apiRequest("/api/followup-review", {
          method: "POST",
          body: JSON.stringify({
            followup_id: document.getElementById("review-followup-id")?.value.trim() || "",
            provider_family: providerFamily,
            observed_model_id: observedModelId,
            raw_text: rawText,
          }),
        });
      } else {
        res = await apiRequest("/api/reviews", {
          method: "POST",
          body: JSON.stringify({
            sheet_id: document.getElementById("review-sheet-id").value.trim(),
            provider_family: providerFamily,
            observed_model_id: observedModelId,
            raw_text: rawText,
            allow_partial_recovery: document.getElementById("review-allow-partial").checked,
          }),
        });
      }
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
      const modeEl = document.getElementById("review-target-mode");
      if (modeEl) {
        modeEl.value = "followup";
      }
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
          require_training_rights: Boolean(
            document.getElementById("export-require-training-rights")?.checked
          ),
          split_seed: document.getElementById("split-seed-input")?.value.trim() || "split_v1",
          mnrl_batch_size: Number(document.getElementById("mnrl-batch-size")?.value || "4"),
          audit_seed: document.getElementById("queue-audit-seed")?.value.trim() || "audit_v1",
          panel_profile: document.getElementById("queue-panel-profile")?.value || "adaptive_1x1_starter",
        }),
      });
      document.getElementById("export-result").textContent = JSON.stringify(res, null, 2);
      setStatus(`Exported bundle ${res.bundle_id} (valid=${res.validation_valid}, gold_accepted=${res.human_gold_accepted})`);
      await Promise.all([loadManifests(), loadStats()]);
    } catch (err) {
      document.getElementById("export-result").textContent = `Error: ${err.message}`;
      setStatus(`Export failed: ${err.message}`);
    }
  });

  // Screen 4: Queue, Rules, MediaPipe, Blind Mode, Zoom & Adjudication Hotkeys
  document.getElementById("btn-run-consensus-rules")?.addEventListener("click", async () => {
    try {
      const panelProfile = document.getElementById("queue-panel-profile").value;
      await apiRequest("/api/consensus", {
        method: "POST",
        body: JSON.stringify({ panel_profile: panelProfile }),
      });
      await apiRequest("/api/rules", {
        method: "POST",
        body: JSON.stringify({ run_mediapipe: false }),
      });
      await Promise.all([loadQueue(), loadStats(), searchGalleryEndpoint()]);
      setStatus("Computed consensus + anatomical rules");
    } catch (err) {
      setStatus(`Consensus/Rules failed: ${err.message}`);
    }
  });

  document.getElementById("btn-run-rules-mp")?.addEventListener("click", async () => {
    try {
      const res = await apiRequest("/api/rules", {
        method: "POST",
        body: JSON.stringify({ run_mediapipe: true }),
      });
      await Promise.all([loadQueue(), loadStats()]);
      setStatus(`Evaluated rules + optional MediaPipe across ${res.evaluated_assets} asset(s)`);
    } catch (err) {
      setStatus(`Rules/MediaPipe failed: ${err.message}`);
    }
  });

  document.getElementById("btn-refresh-queue")?.addEventListener("click", () => {
    loadQueue().catch((err) => setStatus(`Queue refresh failed: ${err.message}`));
  });
  document.getElementById("queue-tier-filter")?.addEventListener("change", () => {
    loadQueue().catch((err) => setStatus(`Queue filter failed: ${err.message}`));
  });
  document.getElementById("queue-blind-mode")?.addEventListener("change", () => {
    renderQueueViewer(selectedQueueItem);
  });

  for (const zoomId of ["btn-zoom-fit", "btn-zoom-100", "btn-zoom-150", "btn-zoom-200"]) {
    document.getElementById(zoomId)?.addEventListener("click", (ev) => {
      const mode = ev.currentTarget.getAttribute("data-zoom") || "fit";
      applyQueueZoom(mode);
    });
  }

  for (const btn of document.querySelectorAll(".adj-choice-btn")) {
    btn.addEventListener("click", () => {
      const rel = btn.getAttribute("data-rel");
      if (rel) {
        setAdjudicationChoice(rel);
      }
    });
  }
  document.getElementById("adj-relevance")?.addEventListener("change", (ev) => {
    setAdjudicationChoice(ev.target.value);
  });
  document.getElementById("btn-save-adjudication")?.addEventListener("click", () => {
    saveCurrentAdjudication().catch((err) => setStatus(`Adjudication failed: ${err.message}`));
  });

  document.addEventListener("keydown", (ev) => {
    if (activeScreen !== "queue") {
      return;
    }
    const tag = ev.target && ev.target.tagName ? ev.target.tagName.toLowerCase() : "";
    if (tag === "input" || tag === "textarea" || tag === "select") {
      return;
    }
    const key = ev.key.toLowerCase();
    if (key === "s") {
      ev.preventDefault();
      setAdjudicationChoice("STRICT");
    } else if (key === "b") {
      ev.preventDefault();
      setAdjudicationChoice("BROAD_ONLY");
    } else if (key === "i") {
      ev.preventDefault();
      setAdjudicationChoice("IRRELEVANT");
    } else if (key === "u") {
      ev.preventDefault();
      setAdjudicationChoice("UNKNOWN");
    } else if (ev.key === "Enter" && selectedQueueItem) {
      ev.preventDefault();
      saveCurrentAdjudication().catch((err) => setStatus(`Adjudication failed: ${err.message}`));
    }
  });

  // Screen 5: Stats, 7-Axis Split & MNRL Curation
  document.getElementById("btn-refresh-stats")?.addEventListener("click", () => {
    loadStats().catch((err) => setStatus(`Stats error: ${err.message}`));
  });

  document.getElementById("btn-run-split")?.addEventListener("click", async () => {
    try {
      const splitMode = document.getElementById("split-mode-input").value;
      const seed = document.getElementById("split-seed-input").value.trim() || "split_v1";
      const res = await apiRequest("/api/split", {
        method: "POST",
        body: JSON.stringify({ split_mode: splitMode, seed }),
      });
      document.getElementById("split-result").textContent = JSON.stringify(res, null, 2);
      setStatus(`Split ${res.split_version}: leakage_verified=${res.leakage_verified}`);
      await Promise.all([loadStats(), searchGalleryEndpoint()]);
    } catch (err) {
      document.getElementById("split-result").textContent = `Error: ${err.message}`;
      setStatus(`Split failed: ${err.message}`);
    }
  });

  document.getElementById("btn-mine-triplets")?.addEventListener("click", async () => {
    try {
      const batchSize = Number(document.getElementById("mnrl-batch-size").value || "4");
      const splitMode = document.getElementById("split-mode-input").value;
      const seed = document.getElementById("split-seed-input").value.trim() || "split_v1";
      const reqRights = document.getElementById("mnrl-require-rights").value === "true";
      const panelProfile = document.getElementById("queue-panel-profile").value;
      const auditSeed = document.getElementById("queue-audit-seed")?.value.trim() || "audit_v1";
      const res = await apiRequest("/api/curation", {
        method: "POST",
        body: JSON.stringify({
          mnrl_batch_size: batchSize,
          split_mode: splitMode,
          seed,
          audit_seed: auditSeed,
          panel_profile: panelProfile,
          require_training_rights: reqRights,
        }),
      });
      renderCurationPreview(res);
      setStatus(`Mined ${res.triplet_count} MNRL triplet(s) (pos=${res.positive_count}, hard_neg=${res.hard_negative_count})`);
    } catch (err) {
      document.getElementById("curation-summary").textContent = `Error: ${err.message}`;
      setStatus(`MNRL mining failed: ${err.message}`);
    }
  });
}

async function bootstrap() {
  wireNavigation();
  wireActions();
  setAdjudicationChoice("STRICT");
  try {
    await Promise.all([
      loadInitialAssets(),
      loadDedupClusters(),
      loadSheets(),
      loadReviews(),
      loadFollowups(),
      loadQueue(),
      loadStats(),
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
