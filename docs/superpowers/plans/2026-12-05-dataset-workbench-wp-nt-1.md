# Dataset Workbench & `FT1-SILVER` (`WP-NT-1A / 1B / 1C`) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended, with dependency-safe parallel tasks after Task 1) or `superpowers:executing-plans` to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. **Do NOT execute any task until the Owner approves this implementation plan.**

**Goal:** Build the local-first Multimodal Dataset Workbench (`WP-NT-1A`, `WP-NT-1B`, `WP-NT-1C`) and exploratory `FT1-SILVER` consensus/curation engine under `experiments/dataset_workbench/` on branch `dataset_workbench_research`, starting with the smallest useful end-to-end synthetic vertical slice and scaling to full visual gallery, adaptive manual AI review, anatomical rules, leakage-safe splitting, MNRL-safe candidate mining, and `DatasetBundle` export—with zero new installs, zero canonical `src/vip_fvs/*` edits, and zero real-media or training activation.

**Architecture:** Option C (Hybrid CLI + Thin Loopback HTTP/HTML5 Visual Workbench) with a single pure-Python shared core (`experiments/dataset_workbench/`), WAL-mode SQLite + FTS5 (`unicode61`) off-Git custody workspace, Pillow-primary image/contact-sheet processing (via existing authorized `vip07-python314` / `vip-embeddinggemma2-mediapipe-spike/.venv` libraries, with `/usr/bin/sips` for `.heic` and `ffmpeg` fallback), optional fail-closed MediaPipe geometry (`mediapipe_boundary.py`), and direct contract reuse of `experiments/eg2_research/*`, `src/gate0/{split,identity}.py`, and `src/gate1/canonical_json.py`.

**Tech Stack:** Python `3.14.9` (`sqlite3` `3.54.1` FTS5, `http.server.ThreadingHTTPServer`, `zlib`/`struct`), `Pillow` (`12.3.0`/`13.0.0` already installed in `vip07-python314` & spike `.venv`), `numpy` (`2.5.4`/`2.5.5`), optional `mediapipe` (`1.2.3` in spike `.venv` only), `/usr/bin/sips`, `/opt/homebrew/bin/ffmpeg` (`9.0.2`), vanilla HTML5/CSS/ES modules, `pytest` (`9.2.0`), headless `/Applications/Google Chrome.app` (`158.0`) for native browser verification.

**Spec:** [`docs/superpowers/specs/2026-12-05-dataset-workbench-and-non-training-eg2-design.md`](../specs/2026-12-05-dataset-workbench-and-non-training-eg2-design.md) (`SPEC_APPROVED` 2026-12-05, amended by Owner clarifications 2026-12-05T19:51Z).

---

## Verified Worktree Reconciliation & Dependency Inventory

- **Worktree & Branch Verification (Completed 2026-12-05):**
  - Worktree `/Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/dataset_workbench_research` on branch `dataset_workbench_research` was fast-forwarded cleanly (`92788977` $\to$ `38fb035e7646756b7d41593994852bee3f7256e5`, tree `4b30f33f6ebef3d6f65155c592137ab687983938`).
  - Existing `/Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/embeddinggemma2_multimodal_research` remains untouched at `38fb035e` with all ignored `outputs/eg2_research/*` (`ft0_local_exec`, `lane_b`, `probes_p1_p2`, etc.) preserved.
  - `main`, `origin/main`, and all `codex/vip07-*` branches remain untouched; zero extra worktrees created.
- **Existing Authorized Python Environments (Zero New Installs):**
  - **Primary Lightweight Workbench Env:** `/Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python` (`Python 3.14.9`, `Pillow 12.3.0`, `numpy 2.5.4`, `pytest 9.2.0`, `sqlite3`; zero `torch`/`transformers`).
  - **Optional MediaPipe Env:** `/Users/yusuf/Repos/vip-embeddinggemma2-mediapipe-spike/.venv/bin/python` (`Python 3.14.9`, `Pillow 13.0.0`, `cv2 5.1.0`, `numpy 2.5.5`, `mediapipe 1.2.3`, `pytest 9.2.0`; `torch`/`transformers` present in venv but **never imported** by Workbench).
  - **System Python Fallback:** `/opt/homebrew/opt/python@3.14/libexec/bin/python3` (`numpy 2.5.4`, `sqlite3 3.54.1`) + `/usr/bin/sips` + `/opt/homebrew/bin/ffmpeg` (`9.0.2`).

---

## Global Constraints

- **Scope & Isolation:** Write ONLY inside `experiments/dataset_workbench/`, `tests/dataset_workbench/`, and minimal additive keyword-only compatibility hooks in `experiments/eg2_research/{contracts,eval_harness}.py`. Zero modifications to `src/`, `apps/`, `codex/*`, `embeddinggemma2_multimodal_research` worktree, or existing `tests/eg2_research/` behavior.
- **No Real Media / No External AI / No Training / No Installs:** All automated tests use deterministic synthetic images generated in temp dirs; zero network calls, zero dependency installs, zero model downloads, zero `torch`/`transformers` imports at Workbench startup.
- **Immutable Sources & Epistemic Firewall:** Never mutate imported source folders; vault copies are `0o444`; `DatasetBundle.human_gold_accepted` is hardcoded `False` for AI-consensus exports; `AI_CONSENSUS_PROVISIONAL` never upgrades to `FT1-GOLD`.
- **Rights Separation:** Keep `catalogue_eligible`, `eval_eligible`, `third_party_ai_processing_eligible`, and `training_eligible` orthogonal; UI toggles alone cannot fabricate `license_or_grant_ref`, `minors_excluded`, or `retention_deletion_ref`.
- **Lineage Preservation:** Preserve original `source_id`, `group_id`, `performer_group_id`, `session_id`, and `derived_from_asset_id` verbatim on `SampleRecord`; add `dup_cluster_id` as an **additional transitive edge axis**, never overwriting original lineage keys.
- **Adaptive AI Intensity & Unvalidated Thresholds:** Default to lightweight `1+1` (`adaptive_1x1_starter`: 1 ChatGPT + 1 Gemini), escalating uncertain/conflicting items optionally to `2+2`/`3+3`/`5+5` or extra families; expose consensus/audit thresholds as configurable research parameters (`unvalidated_config_default=True`).
- **Loopback Web Security:** Bind `127.0.0.1` only; enforce `Host` + `Origin`/`Sec-Fetch-Site` + zero CORS + `X-Workbench-Token` on `/api/*` + `SameSite=Strict` cookie for `/media/*` + `O_NOFOLLOW` + `textContent`-only DOM + strict CSP + `10 MiB` body / `100 MP` pixel caps + resolved absolute `sips`/`ffmpeg` paths with `shell=False`.

## Review Focus

1. **Corrupted, truncated, or `.heic`/symlink-escaping intake images:** Intake must reject symlink escapes outside the import root, reject images exceeding `100 MP`, route `.heic` cleanly via `/usr/bin/sips`, and handle malformed image bytes fail-closed without partial DB commits.
2. **Transitive lineage collapse (`group_id` vs `dup_cluster_id`):** Two photos with the same `performer_group_id` or original `group_id` but *different* `dup_cluster_id`s must remain in the same split component even after deduplication.
3. **Hostile / malformed / hallucinated AI JSON pastes:** Pasted ChatGPT/Gemini replies with markdown fences, duplicate JSON keys (`_unique_object`), `NaN`, hallucinated `T13` on a 6-tile sheet, `FT2_DYNAMIC_VIDEO` concepts (`passe`) marked `present_strict`, or `image_observed=False` marked `absent` must fail closed or recover cleanly via `PARTIAL_RECOVERED` without corrupting valid rows.
4. **Loopback CSRF, path traversal, and XSS via filenames/rationales:** Untrusted filenames (`<img src=x onerror=alert(1)>`) and AI rationales must never execute JS (`textContent`-only + CSP), `/api/*` must reject cross-origin or missing `X-Workbench-Token` requests, and `/media/*` must block `..`/symlink escapes.
5. **MNRL false-negative & `BROAD_ONLY` anchor contamination:** `BROAD_ONLY` items must never enter `TripletRecord.positive_sample_id`, `UNKNOWN`/`UNJUDGED` items must never enter MNRL positives or negatives, and `batch_size >= 2` packed slices must pass `validate_mnrl_batches(..., require_explicit_negative_verified=True)`.

---

## File Map & Dependency-Safe Ownership

| Phase / Block | Owned Files | Responsibility |
|---|---|---|
| **Phase 0 (Vertical Slice)** | `experiments/dataset_workbench/__init__.py`, `schema.py`, `vault.py`, `profiles.py`, `media_io.py`, `contact_sheet.py`, `blind_prompt.py`, `review_ingest.py`, `export_eg2.py`, `cli.py`, `server.py`, `static/{index.html,app.js,styles.css}` | End-to-end MVP vertical slice: intake $\to$ `ballet_v2` profile $\to$ 4/6/9/12 blind sheet + prompt $\to$ `1+1` JSON import $\to$ `eval_only` `DatasetBundle` + minimal loopback UI |
| **Phase 1 (`WP-NT-1A`)** | `experiments/dataset_workbench/dedup.py`, `gallery.py` | 4-tier exact + perceptual (`dHash`/`pHash`) duplicate clustering + FTS5 `unicode61` FR/EN/TR gallery + non-ballet profile validation |
| **Phase 2 (`WP-NT-1B`)** | Extends `contact_sheet.py`, `review_ingest.py`, `followup.py`, `server.py`, `static/*` | Per-session permuted sheets, `PARTIAL_RECOVERED`, watermark/`<256px` guards, blind full-res follow-up exports, hardened loopback server + Screens 1–3 UI (4–5 shell) + headless Chrome check |
| **Phase 3 (`WP-NT-1C`)** | `experiments/dataset_workbench/{consensus,rules_engine,mediapipe_adapter,queue,splitting,curation,stats}.py`, extends `server.py`, `static/*`, `export_eg2.py`, `cli.py` + backward-compat kwargs in `experiments/eg2_research/{contracts,eval_harness}.py` | Family-aware metrics (`PABAK`, $\alpha$, $\kappa_f$, $H_f$), JSON anatomical rules, optional MediaPipe, 5-tier queue + `15–20%` audit + Wilson CI, 7-axis split, MNRL packing + hard negatives, stats, Screens 4–5 UI/API wiring + full E2E & Chrome tests |

**Parallelism Map (for `subagent-driven-development`):**
- Tasks `1` $\to$ `2` $\to$ `3` run sequentially first to land **Phase 0 (Smallest Useful End-to-End Vertical Slice)**.
- Once Task `3` passes, **Tasks `4` (`dedup.py`), `5` (`gallery.py`), and `8` (`consensus.py`)** own disjoint files and can run in **parallel**.
- **Tasks `6` & `7`** (`WP-NT-1B` UI/sheet hardening) run after Task `3` (and alongside Task `8`).
- **Tasks `9`, `10`, `11`** (`WP-NT-1C` rules/queue/split/MNRL/E2E) converge all modules and run full verification.

---

## Phase 0 — Smallest Useful End-to-End Vertical Slice

### Task 1: Workspace SQLite Schema, Immutable Vault Intake & Domain Profile Loader (`WP-NT-1A` Slice)

**Files:**
- Create: `experiments/dataset_workbench/__init__.py`
- Create: `experiments/dataset_workbench/schema.py`
- Create: `experiments/dataset_workbench/media_io.py`
- Create: `experiments/dataset_workbench/vault.py`
- Create: `experiments/dataset_workbench/profiles.py`
- Create: `experiments/dataset_workbench/profiles/ballet_v2_rules.json`
- Test: `tests/dataset_workbench/test_vault_and_profiles.py`

**Interfaces:**
- Consumes: `gate0.identity.opaque_id`, `gate1.canonical_json.sha256_digest`, `eg2_research.contracts.{RightsRecord, ConceptSpec}`, `docs/research/eg2-multimodal-research-2026-12-04/ballet_concept_ontology_v2.json`.
- Produces:
  - `schema.open_workspace_db(workspace_dir: Path) -> sqlite3.Connection` (WAL, `busy_timeout=5000`, `foreign_keys=ON`, `FTS5 unicode61`).
  - `media_io.load_rgb_image(path: Path, *, max_pixels: int = 100_000_000)` (Pillow primary; `.heic`/`.heif` via `/usr/bin/sips -s format png`; optional `ffmpeg` fallback) and `media_io.save_stripped_image(rgb, dest_path, *, fmt="PNG", quality=92)`.
  - `vault.ingest_folder(db: sqlite3.Connection, workspace_dir: Path, source_dir: Path, *, default_source_domain: str = "manual_local") -> IntakeReport` (`ingested_count`, `skipped_existing`, `rejected_symlinks`, `asset_ids`).
  - `vault.update_asset_rights(db: sqlite3.Connection, asset_id: str, *, catalogue_eligible: bool, eval_eligible: bool, third_party_ai_processing_eligible: bool, training_eligible: bool, minors_excluded: bool, license_or_grant_ref: str, derived_artifact_cleared: bool = False, retention_deletion_ref: str | None = None, pii_redacted: bool = True) -> RightsRecord` (enforces `MINORS_EXCLUDED_REQUIRED` for `eval`/`training`, `PII_REDACTED_REQUIRED` for `third_party_ai`, `DERIVED_ARTIFACT_CLEARED_REQUIRED` and `RETENTION_DELETION_REF_REQUIRED` for `training`).
  - `profiles.DomainProfile` dataclass (`profile_id: str`, `profile_version: str`, `profile_sha256: str`, `concepts: tuple[ConceptSpec, ...]`, `concept_scopes: Mapping[str, str]`, `anatomical_cue_schema: Mapping[str, Any]`, `rule_definitions: tuple[Mapping[str, Any], ...]`, method `still_frame_concepts(scope: str | None = None) -> tuple[str, ...]`) and `profiles.load_domain_profile(path_or_id: str | Path) -> DomainProfile` (loads `ballet_concept_ontology_v2.json` converting list fields to `tuple[str, ...]` + `profiles/ballet_v2_rules.json`).

- [ ] **Step 1: Write the failing test (`tests/dataset_workbench/test_vault_and_profiles.py`)**

```python
from pathlib import Path
import stat
import pytest
from PIL import Image
from dataset_workbench.profiles import load_domain_profile
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.vault import ingest_folder, update_asset_rights

def test_intake_vaults_immutable_originals_strips_thumbs_and_enforces_rights(tmp_path: Path):
    src = tmp_path / "candidates"
    src.mkdir()
    img_path = src / "ballet_arabesque_01.jpg"
    Image.new("RGB", (320, 240), (120, 40, 80)).save(img_path, format="JPEG")
    outside = tmp_path / "secret.jpg"
    Image.new("RGB", (64, 64), (10, 10, 10)).save(outside, format="JPEG")
    (src / "escape_link.jpg").symlink_to(outside)

    ws = tmp_path / "ws"
    db = open_workspace_db(ws)
    report = ingest_folder(db, ws, src)
    assert report.ingested_count == 1
    assert report.rejected_symlinks == 1

    row = db.execute("SELECT asset_id, original_relpath_vault, width, height FROM assets").fetchone()
    asset_id, relpath, w, h = row
    assert asset_id.startswith("ast_") and (w, h) == (320, 240)
    vault_file = ws / relpath
    assert stat.S_IMODE(vault_file.stat().st_mode) == 0o444

    # Rights separation: cannot mark training_eligible without derived_artifact_cleared + retention_deletion_ref
    with pytest.raises(ValueError, match="DERIVED_ARTIFACT_CLEARED_REQUIRED"):
        update_asset_rights(
            db, asset_id,
            catalogue_eligible=True, eval_eligible=True,
            third_party_ai_processing_eligible=True, training_eligible=True,
            minors_excluded=True, license_or_grant_ref="owner_manual_test",
            derived_artifact_cleared=False, retention_deletion_ref="ret_01",
        )
    with pytest.raises(ValueError, match="RETENTION_DELETION_REF_REQUIRED"):
        update_asset_rights(
            db, asset_id,
            catalogue_eligible=True, eval_eligible=True,
            third_party_ai_processing_eligible=True, training_eligible=True,
            minors_excluded=True, license_or_grant_ref="owner_manual_test",
            derived_artifact_cleared=True, retention_deletion_ref=None,
        )

    profile = load_domain_profile("ballet_v2")
    assert len(profile.concepts) == 32
    assert len(profile.profile_sha256) == 64
    assert profile.still_frame_concepts("FT1_STATIC_IMAGE") == (
        "arabesque", "attitude_derriere", "retire", "plie", "tendu", "pointe_demi_pointe"
    )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_vault_and_profiles.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'dataset_workbench'`

- [ ] **Step 3: Implement `schema.py`, `media_io.py`, `vault.py`, `profiles.py`, and `profiles/ballet_v2_rules.json`**

Implement:
- `schema.py`: Create tables (`assets`, `asset_rights`, `assets_fts` using `fts5(asset_id UNINDEXED, searchable_text, tokenize='unicode61')`, `domain_profiles`, `contact_sheets`, `contact_sheet_tiles`, `ai_review_sessions`, `ai_tile_observations`, `mediapipe_advisory`, `rule_evaluations`, `human_adjudications`, `dataset_splits`, `dataset_manifests`) with `WAL`, `busy_timeout=5000`, `foreign_keys=ON`.
- `media_io.py`: Pillow-primary loader applying `ImageOps.exif_transpose` and `max_pixels` bomb guard (`<= 100_000_000`), routing `.heic`/`.heif` through `/usr/bin/sips -s format png` first, with `/opt/homebrew/bin/ffmpeg` fallback when `PIL` is absent; `save_stripped_image` strips all EXIF/IPTC/XMP/ICC/PNG text chunks.
- `vault.py`: Idempotent recursive scanner rejecting escaping symlinks (`resolve().relative_to(source_dir.resolve())`), streaming SHA-256 (`1 MiB` chunks), atomic `O_CREAT|O_EXCL` copy into `vault/originals/ast_<32hex>.<ext>` (`0o444`), stripped `384px` gallery thumbnail in `cache/thumbs/`, local-only `metadata_json`, and strict `RightsRecord` non-fabrication validation on `update_asset_rights` (`derived_artifact_cleared` defaults `False`, never fabricated `True`).
- `profiles.py` & `profiles/ballet_v2_rules.json`: `DomainProfile` JSON schema supporting `ballet_v2` (loaded from `ballet_concept_ontology_v2.json` converting `tr_aliases`/`hard_negatives` to `tuple` + `profiles/ballet_v2_rules.json` anatomical cues/rules) and arbitrary custom dance/performing-arts JSON profiles.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_vault_and_profiles.py -v`
Expected: PASS

- [ ] **Step 5: Commit (`WP-NT-1A` foundation slice)**

```bash
git add experiments/dataset_workbench/__init__.py experiments/dataset_workbench/schema.py experiments/dataset_workbench/media_io.py experiments/dataset_workbench/vault.py experiments/dataset_workbench/profiles.py experiments/dataset_workbench/profiles/ballet_v2_rules.json tests/dataset_workbench/test_vault_and_profiles.py
git commit -m "feat(workbench): add SQLite custody schema, immutable vault intake, and domain profiles"
```

---

### Task 2: Numbered `4/6/9/12` Contact Sheets, Blind Prompts & `1+1` Structured JSON Importer (`WP-NT-1B` Slice)

**Files:**
- Create: `experiments/dataset_workbench/contact_sheet.py`
- Create: `experiments/dataset_workbench/blind_prompt.py`
- Create: `experiments/dataset_workbench/review_ingest.py`
- Test: `tests/dataset_workbench/test_sheets_prompts_and_ingest.py`

**Interfaces:**
- Consumes: `schema.py`, `media_io.py`, `profiles.DomainProfile`, `gate0.identity.opaque_id`, `gate1.canonical_json.sha256_digest`, patterns from `experiments/retrieval_quality/ai_panel_review.py` (`_scan_no_leakage`, duplicate-key JSON guard).
- Produces:
  - `contact_sheet.build_contact_sheet(db, workspace_dir, profile, *, asset_ids: Sequence[str] | None = None, grid_size: Literal[4, 6, 9, 12] = 6, presentation_seed: str | None = None, cell_size: int = 640, session_variant_id: str | None = None) -> ContactSheetRecord`
  - `blind_prompt.render_blind_prompt(db, workspace_dir, profile, sheet_id: str, *, target_hint: str = "generic_vlm") -> BlindPromptPacket`
  - `review_ingest.import_review_response(db, workspace_dir, profile, *, sheet_id: str, provider_family: str, raw_text: str, observed_model_id: str = "NOT_OBSERVED", allow_partial_recovery: bool = False, execution_mode: str = "MANUAL_WEB_UI_EXPORT_IMPORT") -> ReviewImportResult`

- [ ] **Step 1: Write the failing test (`tests/dataset_workbench/test_sheets_prompts_and_ingest.py`)**

```python
import json
from pathlib import Path
import pytest
from PIL import Image
from dataset_workbench.blind_prompt import render_blind_prompt
from dataset_workbench.contact_sheet import build_contact_sheet
from dataset_workbench.profiles import load_domain_profile
from dataset_workbench.review_ingest import ReviewValidationError, import_review_response
from dataset_workbench.schema import open_workspace_db
from dataset_workbench.vault import ingest_folder, update_asset_rights

def test_blind_contact_sheet_prompt_and_strict_json_import(tmp_path: Path):
    src = tmp_path / "src"
    src.mkdir()
    for i in range(4):
        Image.new("RGB", (400, 300), (30 * i, 80, 120)).save(src / f"leaked_arabesque_name_{i}.png")
    ws = tmp_path / "ws"
    db = open_workspace_db(ws)
    profile = load_domain_profile("ballet_v2")
    ingest_folder(db, ws, src)
    asset_ids = [r[0] for r in db.execute("SELECT asset_id FROM assets ORDER BY asset_id").fetchall()]

    # Gate: third_party_ai_processing_eligible=False must block contact sheet creation
    with pytest.raises(ValueError, match="THIRD_PARTY_AI_ELIGIBILITY_REQUIRED"):
        build_contact_sheet(db, ws, profile, asset_ids=asset_ids, grid_size=4)

    for aid in asset_ids:
        update_asset_rights(
            db, aid, catalogue_eligible=True, eval_eligible=True,
            third_party_ai_processing_eligible=True, training_eligible=False,
            minors_excluded=True, license_or_grant_ref="owner_eval_01",
        )

    sheet = build_contact_sheet(db, ws, profile, asset_ids=asset_ids, grid_size=4, presentation_seed="seed_1")
    sheet_img = Image.open(ws / sheet.image_relpath)
    assert sheet_img.info == {}  # Metadata stripped
    prompt_pkt = render_blind_prompt(db, ws, profile, sheet.sheet_id)
    assert "leaked_arabesque_name" not in prompt_pkt.prompt_text
    assert "T01" in prompt_pkt.prompt_text and "T04" in prompt_pkt.prompt_text

    # Reject hallucinated tile T05 and FT2 dynamic action inside concepts
    bad_payload = {
        "schema_version": "ft1_silver_panel_response.v1",
        "sheet_id": sheet.sheet_id,
        "profile_sha256": profile.profile_sha256,
        "prompt_sha256": prompt_pkt.prompt_sha256,
        "provider_family": "openai_chatgpt",
        "observed_model_id": "gpt-test",
        "tiles": [{
            "slot_id": "T05", "image_observed": True, "camera_angle": "profile_90",
            "visibility_flags": ["clear_full_body"], "anatomical_observations": {},
            "concepts": {"passe": "present_strict"}, "abstention_reason": "NONE",
            "brief_visual_evidence": "bad",
        }],
    }
    with pytest.raises(ReviewValidationError, match="HALLUCINATED_SLOT_ID|DYNAMIC_CONCEPT_FORBIDDEN"):
        import_review_response(db, ws, profile, sheet_id=sheet.sheet_id, provider_family="openai_chatgpt", raw_text=json.dumps(bad_payload))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_sheets_prompts_and_ingest.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement `contact_sheet.py`, `blind_prompt.py`, `review_ingest.py`**

Implement:
- `contact_sheet.py`: Enforce `third_party_ai_processing_eligible=True` for every tile; support exact `grid_size in (4, 6, 9, 12)` (`2x2`, `3x2`, `3x3`, `4x3`); seeded permutation (`presentation_seed` + optional `session_variant_id`); neutral `#808080` matte with aspect-preserving letterbox (**zero cropping**); high-contrast corner `T01..T12` badge via `PIL.ImageDraw` (with `numpy` bitmap fallback if `PIL` absent); strip all metadata on save; flag `<256px` short-side tiles as `LOW_SOURCE_RESOLUTION` without upscaling.
- `blind_prompt.py`: Build ontology-grounded prompt listing only `still_frame_sufficient=True` (`FT1_STATIC_IMAGE` + `FT1_CONTROL`) concepts + observable anatomical cue checklist + explicit `UNKNOWN` / `not_visible_occluded` rule; pin `sheet_id`, `profile_sha256`, `sheet_sha256`, `prompt_sha256`; scan prompt against forbidden leakage tokens (`_scan_no_leakage` + all workspace filenames/paths/domains).
- `review_ingest.py`: Persist raw response bytes append-only in `reviews/raw/`; auto-strip markdown ````json` fences; parse with `_unique_object` duplicate-key rejection & `parse_constant` NaN/Inf rejection; reject mismatched `sheet_id`/`profile_sha256`, hallucinated/duplicate `slot_id`s, `FT2` concepts in `concepts`, `image_observed=False` with `absent`; support `allow_partial_recovery=True` (`PARTIAL_RECOVERED` marking valid tiles and leaving invalid/omitted tiles `UNJUDGED`).

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_sheets_prompts_and_ingest.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add experiments/dataset_workbench/contact_sheet.py experiments/dataset_workbench/blind_prompt.py experiments/dataset_workbench/review_ingest.py tests/dataset_workbench/test_sheets_prompts_and_ingest.py
git commit -m "feat(workbench): add blind 4/6/9/12 contact sheets, prompts, and strict JSON review importer"
```

---

### Task 3: End-to-End Vertical Slice CLI, Minimal `1+1` Export & Loopback UI Smoke (`Phase 0` Closeout)

**Files:**
- Create: `experiments/dataset_workbench/export_eg2.py`
- Create: `experiments/dataset_workbench/cli.py`
- Create: `experiments/dataset_workbench/server.py`
- Create: `experiments/dataset_workbench/static/index.html`
- Create: `experiments/dataset_workbench/static/styles.css`
- Create: `experiments/dataset_workbench/static/app.js`
- Test: `tests/dataset_workbench/test_vertical_slice_e2e.py`

**Interfaces:**
- Consumes: Tasks 1–2 + `eg2_research.contracts.{SampleRecord, QuerySpec, JudgmentRecord, DatasetBundle, validate_group_disjoint_splits}` + `gate0.identity.opaque_id`.
- Produces:
  - `export_eg2.ExportPreview` dataclass (`bundle_id`, `bundle_path`, `validation_valid`, `human_gold_accepted`, `dataset_digest`, `split_digest`, `split_counts`, `errors`) and `export_eg2.export_silver_bundle(db, workspace_dir, profile, *, bundle_id: str, split_mode: Literal["eval_only", "three_split"] = "eval_only", synthetic_only: bool = False) -> ExportPreview` (enforces `human_gold_accepted=False`, 1 aggregated `JudgmentRecord` per `(query_id, sample_id)`, populated `QuerySpec.concept_id`; validates Phase 0 `eval_only` splits directly via `validate_group_disjoint_splits(..., required_splits=frozenset({"test"}))`; sets `evidence_class="EDITORIAL_INFERENCE"` for AI consensus and `"VISUALLY_OBSERVED"` for human adjudications when `synthetic_only=False`, or `"EDITORIAL_INFERENCE"` / `evidence_status="SYNTHETIC_FIXTURE"` when `synthetic_only=True`).
  - `cli.main(argv: Sequence[str] | None = None) -> int` supporting exact subcommands & flags:
    - `init --workspace <dir> --profile <id_or_path>`
    - `import --workspace <dir> --folder <dir>`
    - `set-rights --workspace <dir> (--all | --asset-id <id>) --eval-eligible <bool> --third-party-ai <bool> --minors-excluded <bool> --license-ref <str> [--training-eligible <bool>] [--derived-artifact-cleared <bool>] [--retention-ref <str>]`
    - `sheet --workspace <dir> --grid <4|6|9|12> --seed <str>`
    - `prompt --workspace <dir> --sheet-id <id> [--target <str>]`
    - `ingest-review --workspace <dir> --sheet-id <id> --provider-family <str> --response-file <path> [--model-id <str>] [--allow-partial]`
    - `export-eg2 --workspace <dir> --bundle-id <id> [--split-mode <eval_only|three_split>] [--synthetic-only]`
    - `serve --workspace <dir> [--host 127.0.0.1] [--port 0]`
  - `server.create_workbench_server(workspace_dir: Path, *, host: str = "127.0.0.1", port: int = 0) -> WorkbenchHTTPServer` (serving `GET /` with `Set-Cookie: wb_session=<token>; HttpOnly; SameSite=Strict; Path=/media/` and `<meta name="workbench-token" content="...">` in HTML, plus `/api/health`, `/api/assets`, `/api/rights`, `/api/sheets`, `/api/prompts`, `/api/reviews`, `/api/export-preview`, `/media/*`).

- [ ] **Step 1: Write the failing vertical-slice E2E test (`tests/dataset_workbench/test_vertical_slice_e2e.py`)**

```python
import io, json
from contextlib import redirect_stdout
from pathlib import Path
from PIL import Image
from dataset_workbench.cli import main as workbench_cli

def test_smallest_useful_vertical_slice_cli_1plus1_to_eg2_bundle(tmp_path: Path):
    src = tmp_path / "ballet_imgs"
    src.mkdir()
    for i in range(4):
        Image.new("RGB", (360, 360), (40 * i, 90, 140)).save(src / f"img_{i}.png")
    ws = tmp_path / "ws"
    assert workbench_cli(["init", "--workspace", str(ws), "--profile", "ballet_v2"]) == 0
    assert workbench_cli(["import", "--workspace", str(ws), "--folder", str(src)]) == 0
    assert workbench_cli([
        "set-rights", "--workspace", str(ws), "--all",
        "--eval-eligible", "true", "--third-party-ai", "true",
        "--minors-excluded", "true", "--license-ref", "owner_pilot_01",
    ]) == 0

    buf = io.StringIO()
    with redirect_stdout(buf):
        assert workbench_cli(["sheet", "--workspace", str(ws), "--grid", "4", "--seed", "s1"]) == 0
    sheet_id = json.loads(buf.getvalue())["sheet_id"]

    buf = io.StringIO()
    with redirect_stdout(buf):
        assert workbench_cli(["prompt", "--workspace", str(ws), "--sheet-id", sheet_id]) == 0
    prompt_pkt = json.loads(buf.getvalue())

    for family, model_id in (("openai_chatgpt", "gpt-test"), ("google_gemini", "gemini-test")):
        resp = {
            "schema_version": "ft1_silver_panel_response.v1",
            "sheet_id": sheet_id,
            "profile_sha256": prompt_pkt["profile_sha256"],
            "prompt_sha256": prompt_pkt["prompt_sha256"],
            "provider_family": family,
            "observed_model_id": model_id,
            "tiles": [
                {
                    "slot_id": f"T0{idx}", "image_observed": True, "camera_angle": "profile_90",
                    "visibility_flags": ["clear_full_body"], "anatomical_observations": {},
                    "concepts": {"arabesque": "present_strict" if idx == 1 else "absent"},
                    "abstention_reason": "NONE", "brief_visual_evidence": "synthetic fixture",
                }
                for idx in range(1, 5)
            ],
        }
        resp_path = tmp_path / f"{family}.json"
        resp_path.write_text(json.dumps(resp), encoding="utf-8")
        assert workbench_cli([
            "ingest-review", "--workspace", str(ws), "--sheet-id", sheet_id,
            "--provider-family", family, "--model-id", model_id, "--response-file", str(resp_path),
        ]) == 0

    buf = io.StringIO()
    with redirect_stdout(buf):
        assert workbench_cli(["export-eg2", "--workspace", str(ws), "--bundle-id", "ft1-silver-slice-v1", "--split-mode", "eval_only"]) == 0
    export_receipt = json.loads(buf.getvalue())
    bundle_data = json.loads((ws / export_receipt["bundle_path"]).read_text(encoding="utf-8"))
    assert export_receipt["validation_valid"] is True
    assert bundle_data["human_gold_accepted"] is False
    assert export_receipt["split_counts"] == {"test": 4, "train": 0, "val": 0}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_vertical_slice_e2e.py -v`
Expected: FAIL with `ModuleNotFoundError`

- [ ] **Step 3: Implement `export_eg2.py`, `cli.py`, minimal `server.py` + `static/*`**

Implement the smallest end-to-end vertical slice:
- `export_eg2.py`: Aggregates `1+1` (or `N+M`) AI judgments into 1 `JudgmentRecord` per `(query_id, sample_id)` (`human_gold_accepted=False` hardcoded; when `synthetic_only=False` sets `evidence_class="EDITORIAL_INFERENCE"` for AI consensus and `"VISUALLY_OBSERVED"` for human adjudications; when `synthetic_only=True` sets `evidence_class="EDITORIAL_INFERENCE"` and `evidence_status="SYNTHETIC_FIXTURE"`), validates `eval_only` via `validate_group_disjoint_splits(..., required_splits=frozenset({"test"}))`, writes versioned `DatasetBundle` JSON + `dataset_manifests` row.
- `cli.py`: Deterministic `argparse` subcommands printing JSON receipts to stdout (runnable via `PYTHONPATH=experiments:src python -m dataset_workbench.cli ...`).
- `server.py` + `static/*`: Minimal `ThreadingHTTPServer` (`127.0.0.1`, per-request SQLite conn + write lock, `Host`/`Origin` check, `GET /` setting `SameSite=Strict` `HttpOnly` cookie on `/media/` + `<meta name="workbench-token">` in HTML, `X-Workbench-Token` on `/api/*`, `O_NOFOLLOW`) serving working gallery + contact-sheet + JSON-paste + export-preview HTML5 UI.

- [ ] **Step 4: Run vertical-slice test to verify it passes**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_vertical_slice_e2e.py -v`
Expected: PASS

- [ ] **Step 5: Commit (`Phase 0` working vertical slice)**

```bash
git add experiments/dataset_workbench/export_eg2.py experiments/dataset_workbench/cli.py experiments/dataset_workbench/server.py experiments/dataset_workbench/static/ tests/dataset_workbench/test_vertical_slice_e2e.py
git commit -m "feat(workbench): complete Phase 0 end-to-end vertical slice (CLI + minimal UI + EG2 export)"
```

---

## Phase 1 — `WP-NT-1A` Full Foundation (Parallelizable: Tasks 4 & 5)

### Task 4: 4-Tier Exact & Perceptual Duplicate Clustering Preserving Original Lineage

**Files:**
- Create: `experiments/dataset_workbench/dedup.py`
- Modify: `experiments/dataset_workbench/vault.py` (hook `dedup.compute_image_fingerprints` + `cluster_duplicates` on intake)
- Test: `tests/dataset_workbench/test_dedup_and_lineage.py`

**Interfaces:**
- Consumes: `media_io.load_rgb_image`, `gate0.split.relation_components`, `numpy`.
- Produces:
  - `dedup.compute_image_fingerprints(rgb: np.ndarray) -> ImageFingerprints` (`canonical_pixel_sha256`, `dhash_hex`, `phash_hex` 32×32 DCT in `numpy`, `ahash_hex`).
  - `dedup.cluster_duplicates(db: sqlite3.Connection, *, phash_threshold: int = 8, dhash_threshold: int = 10) -> DedupSummary` (updates `assets.dup_cluster_id` ONLY—**never overwrites `source_id`, `group_id`, `performer_group_id`, or `session_id`**).

- [ ] **Step 1: Write the failing test (`tests/dataset_workbench/test_dedup_and_lineage.py`)**

Assert: (a) recompressed JPEG with altered EXIF shares identical `canonical_pixel_sha256` and lands in same `dup_cluster_id`; (b) slightly cropped/brightened near-duplicate clusters within `Hamming(pHash)<=8`; (c) original `group_id` and `performer_group_id` remain untouched (`!= dup_cluster_id`) after clustering.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_dedup_and_lineage.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `dedup.py` and hook into `vault.py`**

Compute `canonical_pixel_sha256` over EXIF-transposed RGB bytes, 64-bit `dHash` (9×8 grayscale gradient), 64-bit `pHash` (32×32 DCT low-frequency 8×8 via `numpy`), and 64-bit `aHash`; cluster via `gate0.split.relation_components`; store `dup_cluster_id` separately from `group_id`.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_dedup_and_lineage.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add experiments/dataset_workbench/dedup.py experiments/dataset_workbench/vault.py tests/dataset_workbench/test_dedup_and_lineage.py
git commit -m "feat(workbench): add 4-tier perceptual deduplication preserving original lineage"
```

---

### Task 5: FTS5 Multilingual Gallery Search & Multi-Domain Profile Configurability

**Files:**
- Create: `experiments/dataset_workbench/gallery.py`
- Modify: `experiments/dataset_workbench/profiles.py` (add generic performing-arts schema validator + custom profile registration)
- Test: `tests/dataset_workbench/test_gallery_and_custom_profiles.py`

**Interfaces:**
- Consumes: `eg2_research.baselines.{normalize_lookup_text, _sanitize_fts5_query, BALLET_ALIAS_TABLE}`, `schema.py`, `profiles.py`.
- Produces:
  - `gallery.rebuild_fts_index(db: sqlite3.Connection, profile: DomainProfile) -> int`
  - `gallery.search_gallery(db: sqlite3.Connection, profile: DomainProfile, *, query: str = "", consensus_status: str | None = None, rights_filter: Mapping[str, bool] | None = None, dup_cluster_id: str | None = None, split: str | None = None, limit: int = 50, offset: int = 0) -> GalleryPage` (returns `ambiguous_term_warnings` e.g. `"arabesk"`).

- [ ] **Step 1: Write the failing test (`tests/dataset_workbench/test_gallery_and_custom_profiles.py`)**

Assert: (a) Turkish `"arabesk"` & `"atitüd"` / `"atitud"` and French `"plié"`/`"plie"` find tagged assets via FTS5 `unicode61` and emit `AMBIGUOUS_TERM` warning for `"arabesk"`; (b) FTS5 operators (`NEAR`, `OR`, quotes, `*`) are sanitized safely; (c) loading a custom non-ballet profile JSON (e.g. `flamenco_test_v1` with 2 static poses and custom anatomical cues) works with zero code changes.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_gallery_and_custom_profiles.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `gallery.py` and extend `profiles.py`**

Implement `normalize_lookup_text`-backed FTS5 indexing/querying, facet filters, and domain-agnostic JSON profile validation.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_gallery_and_custom_profiles.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add experiments/dataset_workbench/gallery.py experiments/dataset_workbench/profiles.py tests/dataset_workbench/test_gallery_and_custom_profiles.py
git commit -m "feat(workbench): add FTS5 multilingual gallery search and custom performing-arts profiles"
```

---

## Phase 2 — `WP-NT-1B` Annotation Ergonomics, Security & Browser Verification

### Task 6: Per-Session Sheet Permutation, Partial JSON Recovery, Watermark Guards & Full-Res Follow-Up Packets

**Files:**
- Modify: `experiments/dataset_workbench/contact_sheet.py`
- Modify: `experiments/dataset_workbench/review_ingest.py`
- Create: `experiments/dataset_workbench/followup.py`
- Test: `tests/dataset_workbench/test_followup_and_recovery.py`

**Interfaces:**
- Produces:
  - `contact_sheet.build_session_permuted_sheets(db, workspace_dir, profile, *, batch_asset_ids: Sequence[str], grid_size: Literal[4, 6, 9, 12], session_ids: Sequence[str]) -> list[ContactSheetRecord]` (deterministic `seed_{batch,session}`).
  - `followup.FullResFollowupPacket` dataclass (`followup_id`, `asset_id`, `image_relpath`, `image_sha256`, `prompt_text`, `prompt_sha256`) and `followup.export_blind_fullres_followup(db, workspace_dir, profile, asset_id: str) -> FullResFollowupPacket` (`followup_<hash12>.png`, metadata-stripped, zero prior AI rationales).
  - Partial recovery in `review_ingest.import_review_response(..., allow_partial_recovery=True)` returning `ReviewImportResult` (`session_id`, `import_status`, `committed_tiles`, `rejected_tiles`, `errors`) with valid tiles committed and invalid/missing tiles marked `UNJUDGED` (`NOT_OBSERVED`).

- [ ] **Step 1: Write the failing test (`tests/dataset_workbench/test_followup_and_recovery.py`)**

Assert: (a) two sessions for the same 6 images receive different deterministic tile orders (`T01..T06`); (b) pasting a markdown-fenced ChatGPT reply with 5 valid tiles + 1 invalid `passe` tile and `allow_partial_recovery=True` commits the 5 valid tiles (`PARTIAL_RECOVERED`) and preserves raw bytes + SHA-256; (c) `export_blind_fullres_followup` strips EXIF and emits zero source filenames/votes; (d) assets flagged `has_burned_in_text_overlay=True` carry `TEXT_OVERLAY_LEAKAGE_RISK` metadata.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_followup_and_recovery.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `followup.py` and extend `contact_sheet.py` / `review_ingest.py`**

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_followup_and_recovery.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add experiments/dataset_workbench/followup.py experiments/dataset_workbench/contact_sheet.py experiments/dataset_workbench/review_ingest.py tests/dataset_workbench/test_followup_and_recovery.py
git commit -m "feat(workbench): add per-session sheet permutation, partial JSON recovery, and blind full-res follow-up"
```

---

### Task 7: Hardened Loopback Server, Screens 1–3 UI & Headless Browser Verification (`WP-NT-1B`)

**Files:**
- Modify: `experiments/dataset_workbench/server.py`
- Modify: `experiments/dataset_workbench/static/index.html`
- Modify: `experiments/dataset_workbench/static/styles.css`
- Modify: `experiments/dataset_workbench/static/app.js`
- Test: `tests/dataset_workbench/test_server_security_and_browser_ui.py`

**Interfaces:**
- Consumes: Phases 0–1 + Task 6 (`vault`, `profiles`, `dedup`, `gallery`, `contact_sheet`, `blind_prompt`, `review_ingest`, `followup`, `export_eg2`).
- Produces: Hardened loopback HTTP server (`GET /` sets `Set-Cookie: wb_session=<token>; HttpOnly; SameSite=Strict; Path=/media/` and embeds `<meta name="workbench-token">` in HTML; `/api/*` requires `X-Workbench-Token`; `/media/*` requires `wb_session` cookie + `O_NOFOLLOW`) + working UI for Screens 1–3 (`Gallery & Import`, `Contact Sheets & Prompts`, `AI JSON Import & Follow-Up`) + UI shell/tabs for Screens 4–5 (wired to live Phase 3 APIs in Task 11), with keyboard-accessible controls and adaptive intensity selector (`1+1 Starter` / `3+3` / `5+5` / `Custom`).

- [ ] **Step 1: Write the failing test (`tests/dataset_workbench/test_server_security_and_browser_ui.py`)**

Assert:
1. HTTP security: (a) rejects `Host: evil.example` (`403`); (b) rejects `/api/assets` without `X-Workbench-Token` (`403`); (c) emits zero `Access-Control-Allow-Origin` headers; (d) sets `Content-Security-Policy: default-src 'self'; script-src 'self'; img-src 'self'`; (e) rejects `> 10 MiB` POST body (`413`); (f) blocks `/media/../secret` traversal & symlinks (`403`/`404`).
2. XSS safety: asset with filename `<img src=x onerror=window.__xss=1>` rendered cleanly via `textContent`.
3. Native headless Chrome usability check (when `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome` exists): run `--headless --dump-dom --virtual-time-budget=2500 http://127.0.0.1:<port>/` and assert: (a) rendered DOM contains hydrated `ast_*` asset cards + all 5 nav tabs, (b) server request log recorded `200` on `GET /`, `GET /api/assets` (with `X-Workbench-Token`), and `GET /media/thumbs/...` (with `wb_session` cookie), and (c) zero JS error sentinel in rendered DOM.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_server_security_and_browser_ui.py -v`
Expected: FAIL

- [ ] **Step 3: Harden `server.py` and build Screens 1–3 (+ 4–5 shell) in `static/{index.html,styles.css,app.js}`**

Ensure all DOM text insertion uses `element.textContent = ...` (zero `innerHTML` with untrusted strings), full keyboard accessibility (`tabindex`, `:focus-visible`, ARIA labels), and zero imports of unbuilt Phase 3 modules.

- [ ] **Step 4: Run test (including headless Chrome verification) to verify it passes**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_server_security_and_browser_ui.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add experiments/dataset_workbench/server.py experiments/dataset_workbench/static/ tests/dataset_workbench/test_server_security_and_browser_ui.py
git commit -m "feat(workbench): harden loopback server security and complete 5-screen visual UI"
```

---

## Phase 3 — `WP-NT-1C` Dataset Intelligence, Silver Protocol & Integration

### Task 8: Model-Family-Aware Consensus & Sparse-Label Agreement Statistics

**Files:**
- Create: `experiments/dataset_workbench/consensus.py`
- Test: `tests/dataset_workbench/test_consensus_metrics.py`

**Interfaces:**
- Produces:
  - `ConsensusConfig` dataclass (`min_families=2`, `min_sessions_per_family=1` for `adaptive_1x1_starter` or `3`/`5` for research protocols, `modal_share_threshold=0.80`, `escalation_entropy_threshold=0.50`, `audit_rate=0.20`, `min_audit_items=10`, `stop_trigger_overall_error=0.10`, `stop_trigger_concept_error=0.15`, **`thresholds_validated_on_human_gold: bool = False`**).
  - `ConsensusReport` dataclass (`panel_profile_id`, `cells: tuple[CellConsensus, ...]`, `within_family_metrics: Mapping[str, Any]`, `cross_family_metrics: Mapping[str, Any]`, `config_snapshot: Mapping[str, Any]`) and `consensus.compute_panel_consensus(db, profile, *, config: ConsensusConfig) -> ConsensusReport` (computes within-family $p_{f,\text{modal}}, H_f, \kappa_f, u_f, \text{missing\_rate}$ and cross-family $p_o$, pairwise $\kappa$, nominal/ordinal Krippendorff's $\alpha$, **PABAK + PI + BI**, label-wise Jaccard/$F_1$, polarized conflict rate; ties break to `UNKNOWN`, never `STRICT`; outputs `AI_CONSENSUS_PROVISIONAL`, `ESCALATED_PENDING_REVIEW`, or `UNKNOWN`).

- [ ] **Step 1: Write the failing test (`tests/dataset_workbench/test_consensus_metrics.py`)**

Assert: (a) `1+1` starter agreement produces `AI_CONSENSUS_PROVISIONAL` (`human_gold_accepted=False`) while `1+1` disagreement escalates (`ESCALATED_PENDING_REVIEW`); (b) `5` ChatGPT `present_strict` vs `5` Gemini `absent` does NOT count as 10 independent raters — yields high $\kappa_f=1.0$ within-family, `CRITICAL_CROSS_FAMILY_CONFLICT`, and negative cross-family $\kappa$; (c) sparse-label regime (10% prevalence, 92% agreement) reports `PABAK`, `PI`, `BI`, and positive `Jaccard`/`F1` together; (d) tie-breaking always favors `uncertain`/`UNKNOWN`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_consensus_metrics.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `consensus.py`**

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_consensus_metrics.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add experiments/dataset_workbench/consensus.py tests/dataset_workbench/test_consensus_metrics.py
git commit -m "feat(workbench): add model-family-aware consensus, PABAK/alpha stats, and adaptive intensity config"
```

---

### Task 9: Anatomical Rules Engine, Optional Fail-Closed MediaPipe Adapter, 5-Tier Queue & Stratified Random Audit

**Files:**
- Create: `experiments/dataset_workbench/rules_engine.py`
- Create: `experiments/dataset_workbench/mediapipe_adapter.py`
- Create: `experiments/dataset_workbench/queue.py`
- Test: `tests/dataset_workbench/test_rules_mediapipe_and_audit.py`

**Interfaces:**
- Consumes: `eg2_research.mediapipe_boundary.{CropTransform, PoseObservation}`, `consensus.ConsensusReport`, `profiles.DomainProfile`.
- Produces:
  - `rules_engine.RuleEvaluation` dataclass (`asset_id`, `concept_id`, `rule_outcome`, `triggered_checks`, `advisory_flags`) and `rules_engine.evaluate_anatomical_rules(db, profile, asset_id: str) -> list[RuleEvaluation]` (evaluates configurable domain JSON predicates over AI-observed anatomical cues + optional MediaPipe geometry, e.g. `arabesque` + `rear_knee_bent` $\to$ `RULE_CONFLICT`, `feet_visible=False` + `tendu` $\to$ `INDETERMINATE`).
  - `mediapipe_adapter.GeometryAdvisoryResult` dataclass (`asset_id`, `pose_observation: PoseObservation`, `advisory_flags: tuple[str, ...]`, `lower_body_visibility: float | None`, `knee_angles_deg: Mapping[str, float]`) and `mediapipe_adapter.run_optional_geometry_advisory(rgb: np.ndarray, *, asset_id: str, model_path: Path | None = None, frame_pts: int = 0, timebase_num: int = 1, timebase_den: int = 1) -> GeometryAdvisoryResult` (never imports `mediapipe` at module load; returns `detection_status="NOT_OBSERVED"` when unavailable or unconfigured; pins still-image `frame_pts=0`, `timebase_num=1`, `timebase_den=1` on `CropTransform`/`PoseObservation`; enforces `performer_identity_established=False` and `absence_claim_permitted=False`).
  - `queue.FollowupQueueReport` dataclass (`items: tuple[QueueItem, ...]`, `audit_sample_ids: tuple[str, ...]`, `unanimous_error_rate: float | None`, `wilson_ci_95: tuple[float, float] | None`, `recalibration_required: bool`) and `queue.build_followup_and_audit_queue(db, profile, *, audit_seed: str, config: ConsensusConfig) -> FollowupQueueReport` (5-tier queue + seeded `15–20%` stratified random audit + Wilson 95% CI + `>10%`/`>15%` stop trigger).

- [ ] **Step 1: Write the failing test (`tests/dataset_workbench/test_rules_mediapipe_and_audit.py`)**

Assert: (a) importing `mediapipe_adapter` and running with `mediapipe` absent returns `detection_status="NOT_OBSERVED"` cleanly without error; (b) `arabesque` vote + `working_leg_knee_state="visibly_bent"` triggers `RULE_CONFLICT` and P2 queue escalation; (c) seeded `20%` random audit draws from `AI_CONSENSUS_PROVISIONAL`, computes Wilson 95% CI, and trips `RECALIBRATION_REQUIRED` stop trigger when empirical error exceeds `0.10`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_rules_mediapipe_and_audit.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `rules_engine.py`, `mediapipe_adapter.py`, `queue.py`**

- [ ] **Step 4: Run test (in both `vip07-python314` without MediaPipe and spike `.venv` with MediaPipe) to verify it passes**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_rules_mediapipe_and_audit.py -v && PYTHONPATH=experiments:src /Users/yusuf/Repos/vip-embeddinggemma2-mediapipe-spike/.venv/bin/python -m pytest tests/dataset_workbench/test_rules_mediapipe_and_audit.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add experiments/dataset_workbench/rules_engine.py experiments/dataset_workbench/mediapipe_adapter.py experiments/dataset_workbench/queue.py tests/dataset_workbench/test_rules_mediapipe_and_audit.py
git commit -m "feat(workbench): add anatomical rules, optional MediaPipe advisory, 5-tier queue, and random audit"
```

---

### Task 10: Lineage-Preserving 7-Axis Split, MNRL-Safe Triplet Mining & `contracts.py` Compatibility Hooks

**Files:**
- Modify: `experiments/eg2_research/contracts.py` (additive optional keyword-only kwargs: `required_splits: frozenset[str] = SPLIT_NAMES`, `extra_group_axes: Mapping[str, Mapping[str, str]] | None = None` on `validate_group_disjoint_splits` & `validate_dataset_bundle`, forwarding BOTH into `validate_group_disjoint_splits` — zero change to existing defaults!)
- Modify: `experiments/eg2_research/eval_harness.py` (additive optional `required_splits: frozenset[str] = SPLIT_NAMES` and `extra_group_axes: Mapping[str, Mapping[str, str]] | None = None` on `evaluate_arm_rankings`, forwarding BOTH into `validate_dataset_bundle`)
- Create: `experiments/dataset_workbench/splitting.py`
- Create: `experiments/dataset_workbench/curation.py`
- Test: `tests/dataset_workbench/test_splitting_and_mnrl_curation.py`

**Interfaces:**
- Consumes: `gate0.split.relation_components`, `eg2_research.contracts.*`, `eg2_research.ft0_package.{build_sample_concept_maps, validate_mnrl_batches}`.
- Produces:
  - `splitting.SplitAssignment` dataclass (`split_version`, `split_by_sample_id`, `component_by_sample_id`, `dup_cluster_by_sample_id`, `split_digest`) and `splitting.compute_source_aware_split(db, *, split_mode: Literal["eval_only", "three_split"], seed: str, gold_exclusion_bundle: DatasetBundle | None = None) -> SplitAssignment` (preserves original `source_id`, `group_id`, `performer_group_id`, `session_id`, `derived_from_asset_id` verbatim and computes transitive closure including `dup_cluster_id`; blocks any `FT1-SILVER ∩ FT1-GOLD` SHA/pHash/source/performer overlap).
  - `curation.CuratedTripletPlan` dataclass (`triplets: tuple[TripletRecord, ...]`, `packed_batches: Mapping[int, list[list[TripletRecord]]]`, `positive_count`, `easy_negative_count`, `hard_negative_count`) and `curation.generate_mnrl_candidates(db, profile, split_assignment: SplitAssignment, *, mnrl_batch_size: int = 4) -> CuratedTripletPlan` (filters `BROAD_ONLY` out of positives; excludes `UNKNOWN`/`UNJUDGED` from both positives and negatives; mines `train`-only Positives, Easy Negatives, and 3-tier verified `IRRELEVANT` Hard Negatives; packs conflict-free sequential batches and verifies `validate_mnrl_batches(..., require_explicit_negative_verified=True)` at `batch_size=1` and `mnrl_batch_size`).

- [ ] **Step 1: Write the failing test (`tests/dataset_workbench/test_splitting_and_mnrl_curation.py`)**

Assert:
1. Two samples sharing original `group_id="studio_A"` with *different* `dup_cluster_id`s stay in the same split (`Review Focus #2`: no transitive lineage loss).
2. `eval_only` `validate_dataset_bundle(bundle, required_splits=frozenset({"test"}), extra_group_axes={"dup_cluster_id": ...})` passes without `EMPTY_REQUIRED_SPLITS`.
3. `BROAD_ONLY` sample is never selected as `TripletRecord.positive_sample_id`; `UNKNOWN` sample is excluded from both positives and negatives; packed `batch_size >= 2` slices pass `validate_mnrl_batches(..., require_explicit_negative_verified=True)`.
4. Cross-tier gold exclusion rejects any sample matching a `gold_exclusion_bundle` SHA-256, `pHash`, `source_id`, or `performer_group_id`.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_splitting_and_mnrl_curation.py -v`
Expected: FAIL

- [ ] **Step 3: Implement additive kwargs in `contracts.py` / `eval_harness.py`, plus `splitting.py` and `curation.py`**

- [ ] **Step 4: Run new test + full existing `tests/eg2_research` non-regression suite**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_splitting_and_mnrl_curation.py -v && PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m unittest discover -s tests/eg2_research -p "test_*.py"`
Expected: ALL PASS (including all 174 existing `tests/eg2_research` tests)

- [ ] **Step 5: Commit**

```bash
git add experiments/eg2_research/contracts.py experiments/eg2_research/eval_harness.py experiments/dataset_workbench/splitting.py experiments/dataset_workbench/curation.py tests/dataset_workbench/test_splitting_and_mnrl_curation.py
git commit -m "feat(workbench): add 7-axis lineage-safe splits, MNRL-packed curation, and gold firewall"
```

---

### Task 11: Dataset Statistics, Full Silver Sidecars, Phase 3 UI/API Wiring & End-to-End Verification (`WP-NT-1C`)

**Files:**
- Create: `experiments/dataset_workbench/stats.py`
- Modify: `experiments/dataset_workbench/export_eg2.py` (emit all 6 typed silver sidecars + `stats.py` summary + `three_split` MNRL triplets + `validate_dataset_bundle(..., extra_group_axes=...)` + `eval_harness` firewall check)
- Modify: `experiments/dataset_workbench/cli.py` (wire Phase 3 subcommands with exact flags: `dedup`, `gallery --query ...`, `consensus [--panel-profile adaptive_1x1_starter|silver_3x2|silver_5x2]`, `rules [--mediapipe]`, `queue --audit-seed ...`, `mine-triplets --batch-size 4`, `split --split-mode <eval_only|three_split> --seed ...`, `stats`)
- Modify: `experiments/dataset_workbench/server.py` & `experiments/dataset_workbench/static/{index.html,app.js}` (wire Phase 1/3 APIs `/api/dedup`, `/api/gallery`, `/api/consensus`, `/api/rules`, `/api/queue`, `/api/adjudicate`, `/api/split`, `/api/curation`, `/api/stats` into Screens 1, 4, and 5)
- Modify: `tests/dataset_workbench/test_server_security_and_browser_ui.py` (add Screen 4–5 API & headless Chrome check across all 5 active tabs)
- Test: `tests/dataset_workbench/test_e2e_synthetic_workbench.py`

**Interfaces:**
- Produces:
  - `stats.WorkbenchStats` dataclass (`total_assets`, `unique_dup_clusters`, `rights_funnel`, `concept_counts`, `valid_coverage_rate`, `epistemic_abstention_rate`, `within_family_metrics`, `cross_family_metrics`, `audit_summary`, `rule_conflict_rate`, `power_assessment`) and `stats.compute_workbench_stats(db, profile, *, split_assignment: SplitAssignment | None = None) -> WorkbenchStats`.
  - Complete 6 sidecars exported alongside `DatasetBundle` (`silver_rights_ledger.json`, `silver_dedup_clusters.json`, `silver_contact_sheets.json`, `silver_ai_sessions.jsonl`, `silver_consensus_and_metrics.json`, `silver_mediapipe_advisories.jsonl`).

- [ ] **Step 1: Write the failing full E2E integration test (`tests/dataset_workbench/test_e2e_synthetic_workbench.py`)**

Simulate a full **60-image synthetic corpus** across 12 source groups (including exact & near-duplicates, `.heic`/`.jpg`/`.png`, restricted `eval_only` vs `training_eligible` items, `1+1` starter + `3+3` escalated batches, disagreements, `RULE_CONFLICT`, `20%` random audit, `3-split` `train/val/test`, MNRL triplets, 6 sidecars, and `eval_harness.compare_arms(..., predeclared_thresholds=PredeclaredThresholds(..., require_complete_predicate_matrix=False))` with `delta_p_at_5 > min_strict_p_at_5_gain` verifying `accepted_efficacy_claim=False` specifically due to `human_gold_accepted=False`).

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/test_e2e_synthetic_workbench.py -v`
Expected: FAIL

- [ ] **Step 3: Implement `stats.py`, complete `export_eg2.py` + `cli.py`, and wire Phase 1/3 APIs into `server.py` + `static/*`**

- [ ] **Step 4: Run full verification suite across both existing environments + headless Chrome**

Run:
1. `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m pytest tests/dataset_workbench/ -v`
2. `PYTHONPATH=experiments:src /Users/yusuf/Repos/vip-embeddinggemma2-mediapipe-spike/.venv/bin/python -m pytest tests/dataset_workbench/ -v`
3. `PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python -m unittest discover -s tests/eg2_research -p "test_*.py"`
Expected: 100% PASS across all suites (including all 174 `eg2_research` tests and native headless Chrome 5-screen hydration check), zero `torch`/`transformers` imports during Workbench runs, zero modifications to `src/vip_fvs/*` or `embeddinggemma2_multimodal_research`.

- [ ] **Step 5: Commit**

```bash
git add experiments/dataset_workbench/stats.py experiments/dataset_workbench/export_eg2.py experiments/dataset_workbench/cli.py experiments/dataset_workbench/server.py experiments/dataset_workbench/static/ tests/dataset_workbench/test_server_security_and_browser_ui.py tests/dataset_workbench/test_e2e_synthetic_workbench.py
git commit -m "feat(workbench): complete stats, 6 silver sidecars, full 5-screen UI wiring, and 60-image E2E suite"
```

---

## Plan Self-Review Checklist

1. **Spec Coverage:** Covers all 18 MVP capabilities, adaptive `1+1` starter + `3+3`/`5+5` intensity, `FT1-SILVER` protocol & `GOLD_ACCEPTED=false` firewall, 4-flag rights separation, Pillow-first reuse of existing `vip07-python314` / spike venvs, optional MediaPipe, 7-axis lineage-safe splits, MNRL packing, loopback security, and headless browser check.
2. **Type & Interface Consistency:** `open_workspace_db`, `ingest_folder`, `update_asset_rights`, `load_domain_profile`, `build_contact_sheet`, `render_blind_prompt`, `import_review_response`, `export_silver_bundle`, `compute_panel_consensus`, `evaluate_anatomical_rules`, `run_optional_geometry_advisory`, `build_followup_and_audit_queue`, `compute_source_aware_split`, `generate_mnrl_candidates`, and `compute_workbench_stats` match across every task `Interfaces` block.
3. **Proportion & Scope:** Builds the smallest end-to-end vertical slice first (Tasks 1–3), unlocks parallel `WP-NT-1A`/`1B`/`1C` tasks (Tasks 4–11), and stays strictly inside `experiments/dataset_workbench/`, `tests/dataset_workbench/`, and minimal backward-compatible kwargs in `experiments/eg2_research/{contracts,eval_harness}.py`.
