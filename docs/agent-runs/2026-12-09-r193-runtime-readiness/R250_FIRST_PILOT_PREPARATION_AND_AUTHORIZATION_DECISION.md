# R250 — First Pilot Preparation and Authorization Decision

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R250-FIRST-PILOT-PREPARATION-AND-AUTHORIZATION-DECISION`
**Disposition:** `S07_PREPARATION_COMPLETE / EXPLORATORY_AUTHORITY_ROUTE_RECOMMENDED / STAGE2_HELD`

## 1. Authority and checkpoint

R249 owner decisions selected `R246-S07`, attested that the Owner holds the necessary rights, and authorized limited local content inspection and pilot preparation. The Owner also authorized evaluation of a simpler authorization approach for the isolated local pilot. These decisions do **not** authorize an actual EG2 model load, inference, indexing, retrieval, operational-trust activation, pilot admission, production activation, or Gate promotion. The separate R249 decision that the actual Stage 2 run awaits its own bounded authorization remains in force.

The Architect's R250-C01 ruling retained this Controller and the existing exclusive writer lane at the accepted R249 checkpoint. R250 remains the active task. R250-A01 accepts Controller local visual observation for selecting a provisional exploratory query and source crosswalk; it explicitly keeps independent curator confirmation `NOT_OBSERVED`, exact temporal relevance `NOT_OBSERVED`, and retrieval ground truth `NOT_ESTABLISHED`.

Execution worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
Branch: `codex/vip07-r193-runtime-readiness-20261209`
R250 base HEAD/tree: `3d829e2d3e65fab09447a094d4849f4662de7919` / `de440da2665b9d0b98314bd5a1121fcb28c43714`
Canonical `main` observed separately at `8b726fdb38835b808deddf6a654b22575abb3889`; no integration is authorized.

## 2. Bounded S07 preparation

The exact private source revision was resolved from the R246 source map. Its size, inode, modification time, and SHA-256 matched the preserved R246 identity both before and after R250 preparation. The exact locator and raw source digest remain in restricted local evidence only.

Controller visual review of the existing R246 S07 derivatives and the new ordered derivatives shows a ballet studio/barre exercise. No audio was decoded. No source media or derivative was transmitted. The query recommended by the Architect and frozen for this exploratory workload is:

> Bale barında egzersiz yapan dansçıyı bul.

This query's suitability is `EDITORIAL_INFERENCE`, based on the Controller's `VISUALLY_OBSERVED` samples. It is a provisional source-level crosswalk only. No independent curator judgment, exact per-window temporal judgment, retrieval ground truth, or retrieval-quality result is claimed.

The restricted workload contains three ordered `VIDEO_WINDOW`s, eight frames per window, and 24 retained frame derivatives total. Each window is centered on one of the already recorded 25%, 50%, or 75% source-duration preparation anchors. A deterministic selection chose eight evenly spaced ranks from the 45 source-native PTS records measured in each 1.5-second half-open window. The source stream is index 0 with time base `1/30000`; all exact integer PTS boundaries, selected PTS, source revision digest, frame digests, and source locator remain in the local private manifest.

| Preparation bound | R250 result |
|---|---:|
| Maximum windows / applied | 12 / 3 |
| Maximum retained frames per window / applied | 8 / 8 |
| Maximum retained frames total / applied | 96 / 24 |
| Maximum derivative long edge / observed maximum | 960 px / 960 px |
| Total retained frame derivative bytes | 1,573,654 bytes |
| Source identity before/after | `MATCHED` |
| Workload commitment | `234473059b1cc3332572057ef9acfc1957b971b4b4cd2d314aecd265a6d77df4` |

The workload commitment is over the canonical private manifest under `VIP07:R250:S07:WORKLOAD:v1`. It is a commitment, not a source-rights proof, semantic-quality score, or Stage 2 release. The private preparation bundle is outside Git in an owner-only directory (`0700`) with files set to `0600`. A separate 14-day retention record covers only R250 artifacts and does not extend or alter the R246 deadline. No automatic deletion is configured.

The first bounded interval seek attempt did not return the requested initial PTS interval because the demuxer seek landed at an earlier keyframe. It wrote no media artifacts. Preparation was completed by reading the measured frame-PTS table and using a single local FFmpeg video-stream decode with exact PTS selection. FFmpeg `showinfo` matched all 24 requested PTS exactly. All 24 outputs validated as JPEGs and passed the derivative size bound. The S07 source remained unchanged. The selection used no nominal-FPS frame arithmetic.

The workload and local preparation artifacts do not authorize any additional source read. They authorize no model loading, inference, persistence/indexing, retrieval, provider call, download, trust/key/configuration activity, or media disclosure.

## 3. Workload-derived resource planning

The prospective execution uses one VIDEO_WINDOW embedding input for each of three windows and one text embedding input for the single frozen query: **four encoded inputs** by the existing encoder call contract. It has one physical model load maximum. POINT/image encoding is not part of this query path.

| Ceiling / estimate | R250 planning disposition |
|---|---|
| `max_model_loads` | Proposed exact value: `1`. |
| `max_encoded_inputs` | Proposed exact value: `4` (`3 VIDEO_WINDOW + 1 text query`). |
| `max_wall_clock_seconds` | `NOT_ESTIMATED` for this real-source workload. |
| `max_rss_bytes` | `NOT_ESTIMATED` for this real-source workload. |
| `max_mps_driver_bytes` | `NOT_ESTIMATED` for this real-source workload. |
| `max_temp_bytes` | `NOT_ESTIMATED` for a run; 1,573,654 bytes is the measured prepared-frame set, not a full run bound. |

The closest accepted same-runtime planning evidence is the R213 successful synthetic EG2 attempt: one load, four accounted synthetic inputs, 3.43 seconds maximum sampled wall time, 1,408,876,544 bytes sampled RSS, 2,685,713,408 bytes sampled MPS driver memory, and zero sampled temporary bytes. It used different synthetic inputs and did not retrieve over S07. Its observations are useful only as labeled reference data, not as actual-run ceilings or predictions. The present workload has 24 real-video frames over three windows; the Stage 2 path has not measured its model/runtime memory, time, or temporary storage. Do not copy earlier synthetic ceilings into an operational release.

Before any Stage 2 grant, the Architect must freeze positive workload-specific time, RSS, MPS-driver, and temporary-storage ceilings using an identified host/resource-monitor plan and the exact approved execution route. No model load or “dry run” may be used to estimate them before that grant. The default recommendation is one model load and four encoded inputs, with the other four numerical limits left unfrozen until the exact run plan can justify them.

## 4. Authorization route assessment

| Route | Current evidence and cost | R250 disposition |
|---|---|---|
| Existing independent operational issuer | R249's read-only local check found the fixed trust config, approved digest, status file, helper, and high-water state absent. Repository evidence has no independently approved issuer/key custody, current status/revocation service, or deployed verifier. R248's accepted software path is available, but operational trust is not. Establishing this route requires the full independent issuer/deployment/status chain. | Preserve for production. Not the shortest first local experiment. No deployment or activation authorized. |
| Owner-governed local signing | Could retain the existing operational release and one-shot runner contracts if the Owner separately establishes signer identity, trusted anchor/configuration, private-key custody separated from the Controller, current status/revocation and rollback policy. No such key, configuration, helper, or status deployment was observed; R250 authorizes no key generation or installation. | Keep as a possible minimum-change fallback if its operational prerequisites are already independently available. They are not presently evidenced. |
| Explicit isolated exploratory execution | Avoids production admission/trust activation but cannot use the current model-free route. The current runtime accepts only `MODEL_FREE` (test factory) or `ACTUAL_PILOT` (verified non-test operational release). The frozen delegated loader validator accepts a versioned operational binding under verified one-shot release/status/reservation scope and permanently refuses consumed historical R223 bindings. Direct Owner permission alone does not satisfy that software contract. | **Recommend evaluating this route first**, as R250 directs. It requires a separately authorized implementation of a narrowly classified, one-run local exploratory boundary. Do not bypass the frozen loader or reuse a test-only/consumed R223 proof. |

### Recommended minimum route for a later directive

Keep the production `ACTUAL_PILOT` and R248 operational verification paths unchanged. Add a separate `LOCAL_EXPLORATORY` execution classification that binds this exact source revision, private workload commitment, query, accepted model/runtime/profile identity, current application identity, one attempt, local-only output namespace, `max_model_loads=1`, `max_encoded_inputs=4`, and later approved resource ceilings. It must be one-shot, fail closed on any scope mismatch, and remain visibly distinct from test fixtures and operational production trust.

For the smallest useful result, reuse the already qualified EG2 loader and ordered-window encoder, and the existing video-window scoring rule. Keep exploratory vectors/results local and ephemeral; do not create an `ACTUAL_PILOT` admission receipt or production index. Any implementation must preserve the frozen loader's pre-call verification boundary through a new explicit authorization type and validator branch rather than calling a lower-level loader directly. It must document the accepted cooperative-local-host threat boundary and must not claim protection against an administrator or arbitrary code already running as the Owner.

This is a design recommendation only. The exact shape of the one-run authorization object, runner entrypoint, ephemeral result contract, writable paths, and regression scope must be frozen in a subsequent Architect-issued implementation task. R250 authorizes no code or test changes.

## 5. Six-cycle decision refinement

1. **Need:** produce one useful local search result on one rights-attested video; no archive scale, provider, or production objective is present.
2. **Existing path:** the operational issuer route preserves current controls but depends on deployment and issuer evidence that is absent; the model-free path cannot perform real inference.
3. **Risk boundary:** an exploratory route can omit operational admission only if it is an explicit third classification, never a test-only promotion or bypass of the frozen loader.
4. **Workload:** one source, one query, three ordered windows, eight frames each; exact source-native PTS and manifest commitment are held privately.
5. **Resource control:** one model load and four encoded inputs follow directly from the workload; the other four ceilings need a host-specific bound and cannot be inferred from synthetic measurements.
6. **Decision:** evaluate and, if accepted by the Architect, implement only the isolated exploratory path while leaving production trust/admission unchanged. A separate exact one-run Stage 2 grant remains required before any model execution.

## 6. Remaining decisions and next checkpoint

No additional Owner decision is required to complete R250. The Owner's source selection, rights attestation, and bounded local preparation permission are recorded above. The following evidence/decisions remain for the Architect's next directive:

1. Confirm the isolated `LOCAL_EXPLORATORY` route as the next bounded implementation task, or direct the existing independent-issuer/Owner-signer path instead.
2. If exploratory route is selected, freeze its exact writable code/test paths, authorization artifact, one-shot runner, local output retention, and verification requirements. Do not widen R248 or production trust.
3. Before model execution, issue a separate one-run Stage 2 directive bound to this private workload commitment, exact model/runtime/application identity, local-only result handling, and all six positive ceilings. `max_model_loads=1` and `max_encoded_inputs=4` are the current workload-derived proposals; four resource ceilings remain `NOT_ESTIMATED` pending a defensible host/resource plan.
4. Independent curator confirmation and retrieval ground truth may be obtained during later result evaluation; they are not prerequisites to freezing this provisional exploratory query under R250-A01.

**Holds:** no model load, inference, index persistence/admission, retrieval, operational trust activation, key generation, configuration/helper installation, provider/network transfer, canonical-main integration, production activation, or Gate promotion occurred.

```text
R249_OWNER_DECISIONS_RECORDED = TRUE
R250_S07_PREPARATION_COMPLETE = TRUE
R250_WORKLOAD_FROZEN = TRUE
R250_LOCAL_AUTHORIZATION_ASSESSMENT_COMPLETE = TRUE
LOCAL_EXPLORATORY_ROUTE_RECOMMENDED = TRUE
NEW_EXECUTION_ROUTE_IMPLEMENTATION_AUTHORIZED = FALSE
OPERATIONAL_TRUST_ACTIVATION_AUTHORIZED = FALSE
STAGE2_ACTUAL_EXECUTION_AUTHORIZED = FALSE
R193_GOAL_COMPLETE = FALSE
CONTINUE_EXECUTION = TRUE
END_TURN_AUTHORIZED = FALSE
```
