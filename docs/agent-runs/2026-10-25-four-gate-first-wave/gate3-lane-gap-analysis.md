# Gate-3 Lane Gap Analysis — G3.1.5: No Non-Production End-to-End Preview/QC Entrypoint

- Lane task: `task-1` — "G3.1.5 gap proof: no non-production end-to-end preview/QC entrypoint"
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-editing-qc`
- Branch: `implementation/g3-editing-qc-fvs-20261025`
- Base SHA: `fe2e5352a284f0ce39012eb42f062cd3a47681e2`
- Analysis date: 2026-10-25
- Mode: READ-ONLY (inspected generated synthetic media tooling only via source and test reading; no source edits, no test edits, no model inference, no provider calls, no production export)

## 1. H1 verdict

**CONFIRMED.** The editing+QC chain — real generated-media preview with output stream/timing verification plus an independent technical QC receipt — has **no supported non-production / synthetic product entrypoint**.

Precisely:

| Sub-claim | Verdict | Basis |
|---|---|---|
| **H1a (front half: candidate → sealed ReviewBundle):** there is no non-production path. `prepare_real_source` refuses anything but a non-fake `CheckedLocalSemanticRuntime` + a `PilotAuthorization`-shaped owner grant. | CONFIRMED | `src/vip_fvs/real_source_service.py:451-452` (`REAL_CHECKED_RUNTIME_REQUIRED`), `:134-230` (`_validate_prepare_authorization`) |
| **H1b (decision/plan authority):** no fixture-scoped ACCEPT decision can exist in the `vip_fvs` product path. `create_human_decision` rejects `principal_kind != "human"` **and** any `principal_ref` prefixed `fixture:`/`synthetic:`/`model:`/`tool:`; `from_record` re-applies the same validator. | CONFIRMED | `src/vip_fvs/human_decision.py:62-65`, `:52-98`, `:106-118`, `:130-156`; test contract `tests/vip_fvs/unit/test_human_decision.py:81-85` |
| **H1c (back half: render → verify → technical QC → receipt):** `preview-real` is a genuine non-production entrypoint but is bound to a **REAL** plan + human lifecycle. It cannot accept a `SYNTHETIC_FIXTURE` plan (`load_real_plan` forces `plan_scope="REAL"` on readback) and the receipt hard-requires non-empty human provenance pins. | CONFIRMED | `src/vip_fvs/real_plan.py:227-241`, `:691-780`; `src/vip_fvs/real_preview_receipt.py:218-220`, `:221-255` |
| **H1d (the only synthetic end-to-end CLI):** `vip_fvs.cli run --fake-embedder` renders through `gate3.render_adapter.SyntheticRenderAdapter` (metadata blob, `ADAPTER_ID gate3.synthetic-render.v0`), runs one `render_attribution` "QC" check, and never imports the preview/verifier/QC/receipt modules. | CONFIRMED | `src/vip_fvs/coordinator.py:380-385`, `:401-413`; `grep -n "local_preview\|real_preview" src/vip_fvs/coordinator.py` → exit 1 (no matches) |

Nuance that does not change the verdict but must be recorded: the *capability* exists and is exercised **in tests only**, with two shortcuts unavailable to a product caller — forged human identity and stub tool executables:

- `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py:30-31` uses real `/opt/homebrew/bin/ffmpeg` / `/opt/homebrew/bin/ffprobe`, and at `:342`, `:364` calls `LocalPreviewAdapter().render_preview(...)`. Its decisions are forged: `create_human_decision(..., principal_kind="human", principal_ref="human:test", ...)` at `:134`, `:191`, `:211`, `:318`, `:322`. It never calls `verify_preview`, `TechnicalQC.evaluate`, or the receipt builder.
- `tests/vip_fvs/integration/test_real_preview_cli.py:104-150` runs the **public** `cli.main(["preview-real", ...])` over a `gate3.fixturegen.build_mp4` generated source, but (a) monkeypatches `vip_fvs.real_source_service.retrieve_local_semantic` (`:88-96`), (b) uses a `checked_runtime(..., fake=False, ...)` backed by `fake_semantic_space()` and constant embedders (`:72-76`), (c) forges a human decision (`:120`), and (d) substitutes **stub ffprobe/ffmpeg executables** (`:125-132`) whose digests are then pinned into the authorization.
- The lane's own readiness memo already treats this as open: `docs/agent-runs/2026-10-25-four-gate-first-wave/gate3-readiness.md:11` lists the only CLI entrypoints (`run`, `index-local`, `query-local`, `query-multi`, `prepare-real`, `resume-real`, `preview-real` — none synthetic for editing/QC), and its done-condition says "G3.1.5 and G3.2.1 remain unchecked until **full synthetic entrypoint** and actual pilot input specification are accepted."

Definition used for "supported": exposed by `python -m vip_fvs.cli` dispatch, no test-only monkeypatching, no forged identity, no stub tool, documented as non-production. Under that definition the editing+QC chain has zero supported non-production entrypoints.

## 2. Evidence table (claim → path:line)

### 2.1 CLI product entrypoints and their gating

| Claim | Evidence |
|---|---|
| Real prepare requires an owner `PilotAuthorization` file; failures exit `PREPARE_AUTHORIZATION_INVALID` | `src/vip_fvs/cli.py:388-446` (load `:391-395`, `require_prepare_authorization` `:397-405`, snapshot capture `:406-418`) |
| Real prepare opens **real** model runtime only; docstring: "Open the already-authorized local runtime; never a fake fallback" | `src/vip_fvs/cli.py:368-385` (docstring `:369`; `LocalModelSpec`/`open_local_model` `:371-381`) |
| `run` in real mode demands 13+ explicit inputs (pilot authorization, model root/identity/revision/weights, snapshot root, quotas) | `src/vip_fvs/cli.py:546-559` (`REAL_MODE_EXPLICIT_INPUTS_REQUIRED`) |
| Fake mode is only admitted when **all** real-mode inputs are absent; otherwise `FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS` | `src/vip_fvs/cli.py:282-297` |
| Non-fake path rejects `runtime.fake` and identity mismatch (`REAL_RUNTIME_MUST_NOT_BE_FAKE`, `LOCAL_RUNTIME_IDENTITY_MISMATCH`) | `src/vip_fvs/cli.py:357-364` |
| `preview-real` requires `--plan --authorization --source --output-root --ffprobe-executable --ffmpeg-executable --run-id --attempt-id`, all required; it has **no** fake flag and no model flag | `src/vip_fvs/cli.py:178-187` (dispatch `:481-484`, PASS→0 else 1) |
| `preview-real` pipeline is exactly render → verify → technical QC → receipt | `src/vip_fvs/cli.py:37-83` (render `:52-57`, verify `:58-64`, QC `:66`, receipt `:72-79`, status `:80-83`) |

### 2.2 Front half is model-and-authorization locked

| Claim | Evidence |
|---|---|
| Refuses any runtime that is not a non-fake `CheckedLocalSemanticRuntime` | `src/vip_fvs/real_source_service.py:451-452` |
| Authorization must be `PilotAuthorization` or an exact envelope with valid `record_digest`; then exact field equality for source path/digest/revision, query digest, index root/digest, output root, `local_only=True`, model identity/revision/weights/semantic-space id, stream scope, stage superset `{decode,embed,index,probe,retrieve,refine}` | `src/vip_fvs/real_source_service.py:134-230` (`:142-163`, `:164-165`, `:166-181`, `:184-199`, `:200-206`, `:207-220`, `:221-230`) |
| Retrieval is a real semantic retrieval call against the index | `src/vip_fvs/real_source_service.py:501-511`, `:525-526` |
| The single injection seam (`refinement_adapter`) does **not** bypass the runtime or authorization gates | `src/vip_fvs/real_source_service.py:54-55` (field), `:532` (use), gated earlier at `:451` and `:456` |
| Preparation seals a `ReviewBundle` with `review_status="AWAITING_EDITORIAL_DECISION"` and `decision=None` | `src/vip_fvs/real_source_service.py:650-674` |

### 2.3 Decision/plan authority is human-only

| Claim | Evidence |
|---|---|
| `principal_kind` must be exactly `"human"` → `"only a real human principal is admitted"` | `src/vip_fvs/human_decision.py:62-63` |
| `principal_ref` may not start with `fixture:`, `synthetic:`, `model:`, `tool:` → `"principal_ref must identify a non-fixture human"` | `src/vip_fvs/human_decision.py:64-65` |
| ACCEPT requires `ACCEPTED_FOR_PLAN` + `BUILD_REAL_PLAN` + no modification | `src/vip_fvs/human_decision.py:76-80` |
| Same validator runs on record load, so a hand-written JSON cannot smuggle a synthetic principal | `src/vip_fvs/human_decision.py:106-118` (`:112`) |
| Decision creation requires a currently E01-revalidated bundle | `src/vip_fvs/human_decision.py:137-138` |
| SYNTHETIC_HUMAN rejected by contract test | `tests/vip_fvs/unit/test_human_decision.py:81-85` |
| `build_real_edit_plan` requires `HumanDecisionArtifact` + pin equality; writes `plan_scope="REAL"` | `src/vip_fvs/real_plan.py:276-282`, `:187-206`, `:227-241` (`plan_scope="REAL"` at `:237`) |
| `to_gate3_editorial_decision` hardcodes `principal_kind="human"` | `src/vip_fvs/real_plan.py:217-224` (`:221`) |
| `load_real_plan` re-projects `EditorialDecision` without `fixture_scope`, rebuilds via `_construct_real_plan` (REAL), then demands plan-record equality | `src/vip_fvs/real_plan.py:691-780` (`:766`-region, `:767-775`, `:776`) |
| Gate-3 itself *does* support a fixture scope (`plan_scope ∈ {REAL, SYNTHETIC_FIXTURE}`; fixture plans require `SYNTHETIC_HUMAN` + `SYNTHETIC_FIXTURE`) | `src/gate3/plan.py:66`, `:95-96`; `src/gate3/editorial.py:9-13`, `:28` |
| `vip_fvs.editorial_plan` *is* the sanctioned fixture bridge and is what the synthetic CLI uses | `src/vip_fvs/editorial_plan.py:13-49`, `:52-124` (`:85-89`, `:100-112`) |
| Export eligibility is structurally false in this epoch even for REAL/synthetic plans | `src/gate3/plan.py:138-158` |

### 2.4 Back half is REAL-lifecycle locked

| Claim | Evidence |
|---|---|
| `PreviewAuthorization.scope` must equal `NON_PRODUCTION_PREVIEW`; production/export flags raise | `src/vip_fvs/local_preview.py:230-321` (`:271-272`, `:288-289`) |
| v1 authorization leaves the human provenance pins **optional**, i.e. the seam a fixture path would exploit | `src/vip_fvs/local_preview.py:284-287` |
| Render enforces digest pinning, tool sha256 binding, `-copyts` trim + passthrough timescale, exactly-one-stream/timebase/duration re-probe of the real output | `src/vip_fvs/local_preview.py:794-992` (`:815-836`, `:890-891`, `:900-902`, `:937-941`, `:951-972`) |
| Verifier requires a **different** attempt id than the producer and independently re-probes output streams/timebase/duration | `src/vip_fvs/real_preview_verifier.py:188-477` (`:208-209`, `:440-465`, `:466-477`) |
| Technical QC hardcodes `evidence_class="MEASURED"`, `production_eligible=False`, `export_eligible=False`, lists NOT_OBSERVED items, and blocks on stream-count/timebase/duration contradictions | `src/vip_fvs/real_preview_qc.py:10-28`, `:32-69` |
| Receipt scope is `LOCAL_REAL_NON_PRODUCTION_PREVIEW`; authorization scope must be `NON_PRODUCTION_PREVIEW`; forbidden key scan includes `synthetic`/`synthetic_suite` | `src/vip_fvs/real_preview_receipt.py:20-24`, `:107-170` |
| Receipt builder **hard-requires** human provenance pins on the authorization | `src/vip_fvs/real_preview_receipt.py:218-220` (`PREVIEW_PROVENANCE_REQUIRED:`) |
| Receipt builder re-loads plan, bundle and human decision and enforces full lineage equality | `src/vip_fvs/real_preview_receipt.py:221-255` |
| Receipt records `production_eligible=False`, `export_eligible=False` and NOT_OBSERVED visual/audio/provider authority | `src/vip_fvs/real_preview_receipt.py:316-317` |

### 2.5 The synthetic CLI's actual chain

| Claim | Evidence |
|---|---|
| Synthetic stage order and `LOCAL_SYNTHETIC_ONLY` run scope | `src/vip_fvs/coordinator.py:27`, `:532`, `:569` |
| Generated MP4 is written and its timing measured through Gate-3 tooling | `src/vip_fvs/coordinator.py:339-346` |
| SYNTHETIC_HUMAN fixture decision + `plan_scope="SYNTHETIC_FIXTURE"` + `export_eligible=False` | `src/vip_fvs/coordinator.py:367-374` |
| Render is `SyntheticRenderAdapter().render(...)` + `verify_rendered_output`, `production_renderer_selected=False` | `src/vip_fvs/coordinator.py:380-385` |
| QC is a single `render_attribution` check in a `QCReport`, not `real_preview_qc.TechnicalQC` | `src/vip_fvs/coordinator.py:401-408` |
| Receipt is Gate-3 `verify_verifier_report`, not `real_preview_receipt` | `src/vip_fvs/coordinator.py:409-413` |
| No import of `local_preview` / `real_preview_verifier` / `real_preview_qc` / `real_preview_receipt` anywhere in coordinator | `grep -n "local_preview\|real_preview" src/vip_fvs/coordinator.py` → no matches (exit 1) |

### 2.6 Injection-seam sweep (item 3)

`grep -rn "fixture\|synthetic\|fake"` over the eight product modules returns only:

| Location | What it is | Bypasses a gate? |
|---|---|---|
| `real_source_service.py:54-55` | `refinement_adapter` field, "Optional explicit adapter seam for deterministic generated-fixture tests." | No — runtime gate `:451` and authorization gate `:456` run first |
| `real_source_service.py:451` | explicit rejection of `runtime.fake` | — |
| `real_plan.py:306` | comment "The tests use a synthetic ..." | No |
| `local_preview.py:7` | docstring "synthetic renderer and never grants export or production authority" | No |
| `real_preview_receipt.py:5,24` | docstring + `_FORBIDDEN` keys `synthetic`, `synthetic_suite` | No (and blocks synthetic claims) |
| `human_decision.py:64-65` | explicit rejection of fixture/synthetic principals | — |

`LocalPreviewAdapter(runner=...)` (`local_preview.py:504-505`) and `verify_preview(probe_runner=..., source_probe_runner=...)` are legitimate tool-execution seams used by tests, but they *inject the measuring tool*, not the authority: every digest/attempt/scope gate still runs. **Conclusion: no fixture/synthetic seam exists in the product modules that can carry the chain past either the model-runtime gate or the human-authority gate.**

## 3. Verbatim signatures (required kwargs included)

```python
# src/vip_fvs/real_source_service.py:32
@dataclass(frozen=True)
class RealSourceRequest:
    source_path: Path
    query: str
    authorization: Any
    runtime: CheckedLocalSemanticRuntime
    index_root: Path
    output_root: Path
    run_dir: Path
    source_revision_id: str
    attempt_id: str
    model_root: Path | None = None
    source_snapshot_root: Path | None = None
    max_source_bytes: int | None = None
    max_store_bytes: int | None = None
    preverified_snapshot: VerifiedSourceSnapshot | None = None
    selected_stream_index: int | None = None
    top_k: int = 1
    policy_identity: str = "real-source-local-only"
    probe_executable: Path = Path("/usr/bin/ffprobe")
    probe_runner: Any = None
    refinement_adapter: Any = None   # line 55; comment line 54: "Optional explicit adapter seam for deterministic generated-fixture tests."

# src/vip_fvs/real_source_service.py:445
def prepare_real_source(request: RealSourceRequest) -> RealSourcePreparationResult: ...

# src/vip_fvs/real_plan.py:166
@dataclass(frozen=True)
class RealPlanSelection:
    bundle: ReviewBundle
    decision: HumanDecisionArtifact
    track: str = "V1"
    timeline_start_ticks: int = 0
    order_index: int | None = None

# src/vip_fvs/real_plan.py:276
def build_real_edit_plan(bundle: ReviewBundle, decision: HumanDecisionArtifact, *, plan_id: str,
                         plan_revision: int, pinned_evidence_digests: Mapping[str, str] | None = None,
                         policy_decision_ref: str | None = None,
                         prior_revision: EditPlanRevision | None = None) -> RealPlanArtifacts: ...

# src/vip_fvs/real_plan.py:550
def save_real_plan(artifacts: RealPlanArtifacts, path: str | os.PathLike[str]) -> Path: ...

# src/vip_fvs/real_plan.py:691
def load_real_plan(path: str | os.PathLike[str]) -> RealPlanArtifacts: ...

# src/vip_fvs/local_preview.py:230
@dataclass(frozen=True)
class PreviewAuthorization:
    authorization_id: str
    policy_identity: str
    scope: str                      # must == "NON_PRODUCTION_PREVIEW"
    plan_digest: str
    source_revision_id: str
    source_sha256: str
    placement_digest: str
    mapping_digest: str
    output_root: Path
    issued_at: str = ""
    expires_at: str | None = None
    revoked: bool = False
    production_eligible: bool = False   # must remain False
    export_eligible: bool = False       # must remain False
    timeout_seconds: float = 60.0
    max_output_bytes: int = 100_000_000
    ffprobe_tool_digest: str = ""
    ffmpeg_tool_digest: str = ""
    tool_config_digest: str = ""
    review_bundle_record_digest: str = ""      # optional in v1 (:284-287)
    review_bundle_dependency_digest: str = ""
    human_decision_digest: str = ""
    review_bundle_ref: str = ""
    decision_ref: str = ""
    record_digest: str = ""
    schema_version: str = "v1"          # v1 | v2
    placement_set_digest: str = ""
    source_set_digest: str = ""
    composition_digest: str = ""
    ordered_source_pins: tuple = ()
    review_bundle_record_digests: tuple = ()
    review_bundle_dependency_digests: tuple = ()
    human_decision_digests: tuple = ()
    audio_policy: str = "VIDEO_ONLY_DROP_AUDIO_V1"

# src/vip_fvs/local_preview.py:507
def render_plan_preview(self, artifacts: RealPlanArtifacts, *, authorization: PreviewAuthorization,
                        source_paths: Mapping[str, str | os.PathLike[str]],
                        selections: tuple[RealPlanSelection, ...] | list[RealPlanSelection] | None = None,
                        output_root: str | os.PathLike[str],
                        ffprobe_executable: str | os.PathLike[str],
                        ffmpeg_executable: str | os.PathLike[str],
                        timeout_seconds: float | None = None,
                        producer_attempt_id: str = "") -> PreviewArtifact: ...

# src/vip_fvs/local_preview.py:504,794
class LocalPreviewAdapter:
    def __init__(self, *, runner: Callable[..., Any] | None = None) -> None: ...
    def render_preview(self, artifacts: RealPlanArtifacts, *, authorization: PreviewAuthorization,
                       source_path: str | os.PathLike[str],
                       output_root: str | os.PathLike[str],
                       ffprobe_executable: str | os.PathLike[str],
                       ffmpeg_executable: str | os.PathLike[str],
                       timeout_seconds: float | None = None,
                       producer_attempt_id: str = "") -> PreviewArtifact: ...

# src/vip_fvs/real_preview_verifier.py:188
def verify_preview(artifact: PreviewArtifact, *, source_path: str | Path, attempt_id: str,
                   expected_plan_digest: str | None = None,
                   expected_placement_digest: str | None = None,
                   expected_mapping_digest: str | None = None,
                   expected_authorization_digest: str | None = None,
                   expected_stream_index: int | None = None,
                   expected_timebase: tuple[int, int] | None = None,
                   measured_source_pts: Sequence[int] | None = None,
                   probe_runner: Any | None = None,
                   plan_artifacts: Any | None = None,
                   authorization: Any | None = None,
                   source_evidence_path: str | Path | None = None,
                   source_probe_runner: Any | None = None,
                   source_paths: Mapping[str, str | Path] | None = None,
                   strict_artifact_digests: bool = True) -> PreviewVerification: ...

# src/vip_fvs/real_preview_qc.py:32
class TechnicalQC:
    @staticmethod
    def evaluate(verification: PreviewVerification, *,
                 measured_output_streams: int | None = None,
                 attempt_id: str | None = None) -> TechnicalQCReport: ...

# src/vip_fvs/real_preview_receipt.py:212
def build_real_preview_receipt(*, plan_artifacts: Any, authorization: Any, preview: Any,
                               verifier: Mapping[str, Any], technical_qc: Mapping[str, Any],
                               run_id: str, attempt_id: str,
                               plan_ref: str, verifier_ref: str = "verifier.json",
                               technical_qc_ref: str = "technical-qc.json") -> RealPreviewReceipt: ...

# src/vip_fvs/real_preview_receipt.py:176,200
def save_real_preview_receipt(receipt: RealPreviewReceipt, path: str | os.PathLike[str], *,
                              authorized_output_root: str | os.PathLike[str] | None = None) -> Path: ...
def load_real_preview_receipt(path: str | os.PathLike[str], *,
                              authorized_output_root: str | os.PathLike[str] | None = None) -> RealPreviewReceipt: ...

# src/vip_fvs/review_bundle.py:375,476
class ReviewBundle:
    @classmethod
    def create(cls, payload: Mapping[str, Any], *, run_id: str, bundle_id: str,
               created_at: str) -> "ReviewBundle": ...
def load_review_bundle(path: str | os.PathLike[str]) -> ReviewBundle: ...

# src/vip_fvs/human_decision.py:130
def create_human_decision(*, bundle: ReviewBundle, decision_id: str, principal_kind: str,
                          principal_ref: str, decision_class: str, rationale: str,
                          target_plan_revision: int, requested_modification: str | None = None,
                          accepted_sub_interval_ref: str | None = None,
                          supersedes: str | None = None) -> HumanDecisionArtifact: ...

# src/vip_fvs/human_decision.py:263
def load_human_decision(path: str | os.PathLike[str], *,
                        bundle_path: str | os.PathLike[str] | None = None) -> HumanDecisionArtifact: ...

# src/vip_fvs/editorial_plan.py:13,52  (the sanctioned fixture bridge the synthetic CLI uses)
def editorial_decision(*, decision_id: str, principal_kind: str, principal_ref: str,
                       refinement_id: str, plan_revision: int, decision_class: str = "ACCEPT",
                       rationale: str, options_considered: Iterable[Any] = (),
                       fixture_scope: str | None = None,
                       presentation_manifest_ref: str | None = None) -> Any: ...
def build_edit_plan(*, plan_id: str, plan_revision: int, refinement: Mapping[str, Any],
                    decision: Any, placements: Iterable[Any], source_revision_ids: Iterable[str],
                    policy_decision_ref: str | None = None,
                    plan_scope: str = "SYNTHETIC_FIXTURE",
                    pinned_source_digest: str | None = None) -> EditPlanRevision: ...
```

## 4. Why the gap exists (mechanism)

Two independent locks, either of which alone is sufficient to block a non-production end-to-end chain:

1. **Upstream lock — measurement supply.** The only producer of a sealed, E01-bound `ReviewBundle` is `prepare_real_source`, which requires a *non-fake* `CheckedLocalSemanticRuntime`, a `PilotAuthorization`-envelope grant, real semantic retrieval, real probing, real snapshot stores and quotas (`real_source_service.py:445-675`). A generated MP4 with real measured PTS satisfies none of the authorization envelope fields, so even the front half cannot be produced without owner grant + model runtime.
2. **Authority lock — decision supply.** `HumanDecisionArtifact` admits only a real human principal (`human_decision.py:62-65`). The synthetic CLI sidesteps this by not using `HumanDecisionArtifact` at all: it uses `gate3.editorial.EditorialDecision` with `principal_kind="SYNTHETIC_HUMAN", fixture_scope="SYNTHETIC_FIXTURE"` (`editorial_plan.py`), which `real_plan.build_real_edit_plan` cannot accept (it requires `HumanDecisionArtifact`), and which `real_preview_receipt` cannot pin (it requires `authorization.review_bundle_record_digest`/`human_decision_digest` and re-loads them via `load_review_bundle`/`load_human_decision`).

Consequence: the *back half* is productized (`preview-real`) but only for a real-model/real-human lineage; the *front half* + synthetic authority are productized (`run`) but only to a metadata-blob renderer with a one-check QC. The intersection — real FFmpeg render of generated media + real PTS verification + independent technical QC + sealed receipt — is exactly the missing G3.1.5 entrypoint, and exists today only inside tests that forge human identity and stub the FFmpeg executables.

## 5. Minimal patch point recommendation

**Recommended shape: one new non-production entrypoint that reuses the measurement modules unchanged and adds a fixture-scoped lifecycle path — do not relax any existing refusal.**

Files and exact anchors (3 files, lowest-risk partition):

1. **`src/vip_fvs/real_plan.py` — new fixture plan builder + fixture-safe readback (patch point A).**
   - Add `build_fixture_plan_artifacts(*, refinement_record: Mapping[str, Any], decision: Any, plan_id: str, plan_revision: int, source_revision_ids, ...) -> RealPlanArtifacts` (≈40-60 lines) that: validates `decision.principal_kind == "SYNTHETIC_HUMAN"` and `decision.fixture_scope == "SYNTHETIC_FIXTURE"`, re-runs the same authoritative-refinement revalidation currently in `_load_authoritative_refinement` (`real_plan.py:244-273`) against the measured generated-media refinement artifact, builds `SourceTimelineMapping` + `TimelinePlacement` as at `:323-335`, and projects the decision **without** `to_gate3_editorial_decision` (which hardcodes `principal_kind="human"` at `:221`).
   - Parameterize `_construct_real_plan(...)` (`:227-241`) with `plan_scope: str = "REAL"` and pass the fixture scope; update the two call sites (`:337-357`, `:767-775`) so REAL remains byte-identical.
   - Fix `load_real_plan` readback (`:766`-region) to carry `fixture_scope` (and `principal_kind`) through the `EditorialDecision` reconstruction, so a sealed fixture plan round-trips; keep `if plan.to_record() != record["plan"]` (`:776`) as the guard.
   - *Why here:* `save_real_plan`/`load_real_plan` sealing and digest semantics are already correct and are what the receipt needs (`real_preview_receipt.py:227-231`).

2. **`src/vip_fvs/real_preview_receipt.py` — fixture-scope lifecycle branch (patch point B).**
   - Add a sibling `build_fixture_preview_receipt(*, plan_artifacts, authorization, preview, verifier, technical_qc, run_id, attempt_id, plan_ref, verifier_ref="verifier.json", technical_qc_ref="technical-qc.json")` rather than modifying `build_real_preview_receipt`. It must reuse: `_success_artifact_boundary` (`:51-96`), canonical save/load (`:176-209`), the `_scan` forbidden-key check (`:99-107`) — note `fixture_scope` and `SYNTHETIC_FIXTURE` *values* pass today; only forbidden **keys** are rejected.
   - Emit a distinct record scope/schema, e.g. `SCHEMA="vip_fvs.fixture_preview_receipt.v1"`, `SCOPE="LOCAL_FIXTURE_NON_PRODUCTION_PREVIEW"` (mirroring `:20-21`) so a fixture receipt can never be accepted as `LOCAL_REAL_NON_PRODUCTION_PREVIEW` by `RealPreviewReceipt.create` (`:107-170`) or `load_real_preview_receipt`.
   - Lifecycle block pins the fixture decision identity (decision_id, principal SYNTHETIC_HUMAN, fixture_scope, refinement_id, refinement evidence_digest, plan_scope) instead of `review_bundle_*`/`human_decision_digest`; keep `NOT_OBSERVED` including `"human editorial authority"`, `"VISUALLY_OBSERVED"`, `"AUDIO_OBSERVED"`, `"provider/cloud inference"`, `"production/export authority"` (`:316-317` pattern).
   - Keep `production_eligible=False`, `export_eligible=False`, `evidence_class="MEASURED"` for verifier/QC blocks only.

3. **`src/vip_fvs/cli.py` — new `preview-fixture` subcommand (patch point C).**
   - Parser entry modeled on `preview-real` (`:178-187`) but with **no** model/pilot/model-root flags and a mandatory `--fixture-scope SYNTHETIC_FIXTURE` (or hardcoded scope + explicit `--generated-media-only` acknowledgment). Dispatch next to `:481-484`.
   - Handler: measure source PTS with `ffprobe` (real tool, generated media only) → build/refresh the Gate-3 refinement artifact locally (reuse the coordinator's proven recipe `coordinator.py:339-346`: `gate3.fixturegen.build_mp4` is for creating media; `gate3.container.parse_iso_bmff_timing` + `vip_fvs.refinement_adapter.refine_retrieval_candidate` for measuring) → `editorial_plan.editorial_decision(principal_kind="SYNTHETIC_HUMAN", fixture_scope="SYNTHETIC_FIXTURE")` + `build_edit_plan`/`build_fixture_plan_artifacts` → write `plan.json` → build v1 `PreviewAuthorization` with empty human pins (legal per `local_preview.py:284-287`) and real tool digests → `LocalPreviewAdapter().render_preview(...)` → `verify_preview(..., producer attempt differs, real probe_runner)` → `TechnicalQC.evaluate` → write `verifier.json`/`technical-qc.json` → `build_fixture_preview_receipt` → save.
   - Do **not** touch `_prepare_real` (`:388-446`), `_real_runtime` (`:368-385`), the `run` real-mode gate (`:546-559`), or add any "fake" flag to real mode. Fake/real ambiguity already has a precedent refusal (`:282-297`); keep the new command's inputs disjoint from it.

**Alternative smaller-but-dishonest patch (rejected):** inject a fake `CheckedLocalSemanticRuntime` or a `PilotAuthorization` envelope in a fixture module and reuse `prepare_real_source` + `preview-real` unchanged. Rejected because it would require forging an owner grant (`real_source_service.py:134-230` checks exact digests/model identity) or weakening `:451-452`; both erode the authority boundary the gap exists to protect.

### Gates/refusals the fixture path MUST still honor (checklist for the implementer)

1. **Non-production scope:** `authorization.scope == "NON_PRODUCTION_PREVIEW"` (`local_preview.py:271-272`), `preview.production_eligible/export_eligible is False` (`:288-289`, `:813-814`), verifier `INVALID_SCOPE` (`real_preview_verifier.py:427-428`), QC `INVALID_SCOPE` (`real_preview_qc.py:46-47`), fixture receipt `production_eligible=False, export_eligible=False`.
2. **No silent evidence-class upgrade:** refinement stays exactly `MEASURED` as measured (`real_source_service.py:557-559` semantics); technical QC stays `MEASURED` for technical facts only (`real_preview_qc.py:10-28`); visual/audio/editorial suitability remain `NOT_OBSERVED` (`real_preview_qc.py:24-28`, receipt `:316-317`); no `VISUALLY_OBSERVED`/`AUDIO_OBSERVED` labels anywhere.
3. **No fabricated editorial authority:** decision is `SYNTHETIC_HUMAN` + `SYNTHETIC_FIXTURE` only (`editorial_plan.py:85-89`, `gate3/plan.py:95-96`); the receipt and memo must state human editorial authority `NOT_OBSERVED`; fixture plan is never projected as `principal_kind="human"` (`real_plan.py:221`).
4. **`production_eligible`/`export_eligible` false at every layer:** authorization, preview artifact, verifier, QC report, plan (`gate3/plan.py:138-158` structurally false this epoch), fixture receipt.
5. **Attempt identity:** producer attempt ≠ verifier attempt (`real_preview_verifier.py:208-209`), e.g. `f"{attempt_id}:producer"` vs `attempt_id` as `cli.py:52-58` already does; QC bound attempt must equal verification attempt (`real_preview_qc.py:39-41`); receipt attempt equality (`real_preview_receipt.py:153-155`, `:256-258`).
6. **Source identity binding:** `source_sha256` pinned in authorization, refinement and receipt; re-hash before/after render (`local_preview.py:973-975`), `SOURCE_DIGEST_MISMATCH` (`:900-902`), probe identity equality (`real_preview_verifier.py:346-347`), and — if a bundle is used — snapshot evidence byte binding (`review_bundle.py:346-352`).
7. **Digest pinning:** plan/placement/mapping/authorization digest equality (`real_preview_verifier.py:334-345`), tool sha256 + tool config binding (`local_preview.py:831-836`, verifier `:407-416`), sealed canonical JSON with non-overwrite publish (`os.link`) for authorization, plan, verifier, QC and receipt.
8. **Path containment:** output under authorized root (`local_preview.py:823-824`, receipt `_success_artifact_boundary` `:51-96`), source outside output root (`:826-827`), no symlink escapes.
9. **Generated media only / no side effects:** no model root, no pilot authorization, no provider call, no authentic media, no export. Add an explicit refusal if `--source` is not created by the fixture generator (e.g. require a sibling `.generated.json` provenance marker) to prevent accidental use on real archive media.
10. **No cross-acceptance:** a fixture receipt must be unloadable as a real preview receipt (different schema/scope constants), and a fixture plan must be unloadable by `load_real_plan`-as-REAL (keep the `plan.to_record()` equality guard) — tests must assert both directions.

### Risks

- **R1 — authority creep.** The tempting shortcut is to let `render_preview`/`verify_preview`/`TechnicalQC` accept fixture plans *and* keep the REAL receipt path; if the fixture branch is added inside `build_real_preview_receipt` carelessly, a fixture lineage could satisfy `PREVIEW_PROVENANCE_REQUIRED` with fabricated pins. Mitigation: sibling builder + distinct scope constant + adversarial test that a fixture authorization is rejected by `build_real_preview_receipt` and vice-versa.
- **R2 — REAL regression from `load_real_plan` changes.** `real_plan.py:691-780` readback equality is strict; parameterizing `_construct_real_plan` risks byte-level drift. Mitigation: keep default `plan_scope="REAL"`, run `tests/vip_fvs` + `tests/gate3` (baseline 1020 passed) before/after, and add a fixture round-trip test.
- **R3 — forged-human drift.** Implementers may "simplify" by letting `create_human_decision` accept `SYNTHETIC_HUMAN` (which tests already parametrize as a rejection at `tests/vip_fvs/unit/test_human_decision.py:81-85`). That must remain forbidden; the fixture path must not depend on `human_decision.py` at all.
- **R4 — receipt key scan.** `_FORBIDDEN` includes `synthetic`/`synthetic_suite` (`real_preview_receipt.py:24`); a fixture receipt that reuses `RealPreviewReceipt.create` would need a new `_FORBIDDEN` set, or use a separate class. Do not just add `"fixture"` exemptions to the REAL class.
- **R5 — evidence-class laundering via values.** `fixture_scope: "SYNTHETIC_FIXTURE"` is currently a legal *value*; ensure reviewers do not read a MEASURED technical QC block as editorial evidence. Keep the memo/readiness row explicit and add the NOT_OBSERVED human-authority entry.
- **R6 — real-tool nondeterminism.** The fixture path uses real FFmpeg; duration/timescale must be derived from measured PTS (as `local_preview.py:974-979` does with `-copyts` trim + passthrough), never assumed from the recipe. Pin tool digests in the authorization so a swapped FFmpeg is refused (`:831-834`).

## 6. Review bundle + ACCEPT from MEASURED generated-media PTS without a real model (item 6)

**What is possible without a model**

- **Refinement artifact:** yes. Generate a real MP4 with `gate3.fixturegen.build_mp4`, measure it with `gate3.container.parse_iso_bmff_timing` and `vip_fvs.refinement_adapter.refine_retrieval_candidate` — the same recipe the synthetic CLI already runs (`src/vip_fvs/coordinator.py:339-358`). This yields a canonical, Gate-3 evidence-digest-bound refinement record with genuinely measured source PTS.
- **`ReviewBundle`:** mechanically possible — `ReviewBundle.create(payload, *, run_id, bundle_id, created_at)` (`src/vip_fvs/review_bundle.py:375-397`) only requires a persisted canonical refinement artifact that passes `gate3.authority.assert_evidence_digest` + `gate3.refinement.is_binding_eligible` + (when a snapshot is present) snapshot byte binding (`:337-352`), plus a schema-valid payload. Nothing in that path requires a model, an index, or a `PilotAuthorization`. But note that `vip_fvs` has **no** product function that builds such a fixture payload: `prepare_real_source` is the only bundle producer and it is model/authorization-gated (`real_source_service.py:445-675`). A new builder would have to construct the payload itself.
- **ACCEPT decision:** **not possible through the product authority path.** `create_human_decision` and `HumanDecisionArtifact.from_record` both reject any non-human principal (`human_decision.py:62-65`, `:112`); `tests/vip_fvs/unit/test_human_decision.py:81-85` freezes SYNTHETIC_HUMAN as a rejection. The only sanctioned synthetic ACCEPT is `vip_fvs.editorial_plan.editorial_decision(principal_kind="SYNTHETIC_HUMAN", fixture_scope="SYNTHETIC_FIXTURE")` (`editorial_plan.py:13-49`) plus `build_edit_plan(..., plan_scope="SYNTHETIC_FIXTURE")` (`:52-124`), producing a Gate-3 `EditPlanRevision` — a *different type* from `HumanDecisionArtifact`.
- **`build_real_edit_plan` with a SYNTHETIC_HUMAN/fixture-scoped decision:** **No.** (i) Its `decision` parameter is typed `HumanDecisionArtifact` (`real_plan.py:276-282`) and `_validate_pins` reads `decision.payload` fields (`:187-206`); (ii) no `HumanDecisionArtifact` with `principal_kind != "human"` can be constructed or loaded; (iii) `to_gate3_editorial_decision` hardcodes `principal_kind="human"` (`:217-224`). Conclusion: reaching `build_real_edit_plan` from measured generated-media PTS without a real model requires **impersonating a human principal** — precisely what every current end-to-end test does (`principal_ref="human:test"` at `tests/vip_fvs/integration/test_local_preview_real_tools_generated.py:134,191,211,318,322`; `tests/vip_fvs/integration/test_real_preview_cli.py:120`) — and what a product entrypoint must not do.

**Therefore:** a fixture-scoped ReviewBundle is technically constructible but has no consumer: no receive/decision/plan/receipt function accepts a fixture-scoped decision. The minimal path is the recommended new `preview-fixture` entrypoint with a *fixture decision artifact* (or direct Gate-3 decision) rather than a `ReviewBundle`/`HumanDecisionArtifact` pair — and an explicit receipt `NOT_OBSERVED: human editorial authority`.

## 7. Open questions

1. **Scope of G3.1.5's "full synthetic entrypoint":** is the expected deliverable the *whole* chain (including a fixture editorial decision) or only render+verify+technical-QC+receipt on an already-supplied fixture plan? This determines whether patch point A (fixture plan builder) is in scope or whether a fixture plan may be supplied as an input file. `gate3-readiness.md` names "full synthetic entrypoint" without further decomposition.
2. **Receipt schema:** new `vip_fvs.fixture_preview_receipt.v1` (recommended: no cross-acceptance risk) versus extending `LocalPreviewReceipt` scope vocabulary. Owner preference needed before implementation.
3. **Should the fixture chain be required to emit a `ReviewBundle` at all?** Current analysis says it adds risk with no consumer; but the G3 lifecycle narrative may want bundle → decision → plan visible end-to-end even for fixtures.
4. **Fixture decision artifact:** should there be a durable `FixtureDecisionArtifact` (typed, sealed, `SYNTHETIC_HUMAN` + `SYNTHETIC_FIXTURE`) rather than reusing the in-memory `gate3.editorial.EditorialDecision`? A sealed artifact makes the receipt's lifecycle block verifiable and reusable by later G3 work.
5. **CLI naming/refusal policy:** `preview-fixture` vs `preview-synthetic`; and should it refuse unless the source is attested as generated (provenance marker), to keep it categorically non-authentic-media?
6. **Owner grant interplay:** does the eventual REAL G3.4 path need `preview-real` unchanged (recommended) and the fixture path never export-eligible? Confirmed structurally by `gate3/plan.py:138-158` but worth an explicit decision note.
7. **Resource policy:** real-FFmpeg runs in the new entrypoint are HEAVY_CPU/FFMPEG work; confirm the lease class and that fixture runs are allowed under v5 without a pilot authorization.
