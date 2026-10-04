# Lane D — v2 contract surface / acceptance matrix (C²)

**Lane:** `lane-d-v2-contract-acceptance-matrix` · review/specification, READ-ONLY on code · **output:** this file only
**Branch:** `controller/gate0/portfolio-v1` · **Input controller SHA (frozen):** `220aa11db2fe3eaba5fb8e8b95a2dff5b094403a` (= worktree HEAD, verified)
**`origin/main`:** `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` · **continuation/diagnostic base:** `865c55c3` · **Stage-B evidence-closure head:** `95ab12cd`
**Canonical-contract blob:** `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` (verified, 168 lines; §5 `:115-141`; **no** Stage-B text)
**Approved Stage-B plan:** `origin/planning/macos-stage-b-evidence-closure-20260913@869e1e84931baf746b71d0ac791cea7c0341224c`, blob `1acd19ea7596f2ea78f46fbbf4dd279bd376133f` · all SHAs confirmed with `git cat-file`
**Verdict:** proposal only. No schema, verifier, entitlement, signing, or receipt-generation code modified. Confidence HIGH on change surface; MEDIUM on the DECLARED tag (§1) and the `schema:25` strictness recommendation.

## 0. Binding

C² = the fifth probe becomes an **isolated hostname/resolver-shaped application-path attempt** whose OS-boundary evidence is recorded at the **actual** stage reached — `RESOLVER_SUPPORT | TRANSPORT | NOT_OBSERVED` — composed with mandatory companion predicates (remote TCP, loopback TCP, DNS/UDP, proxy-shaped denials; entitlement state; sanitized environment; no provider credentials; zero transmitted application bytes; no successful connection). Overall Stage-B `PASS` is a **deterministic verifier decision over primitive observations** — **not** a new evidence class (AGENTS.md §6). **Provider-identity-specific transport stays `NOT_OBSERVED` unless directly measured.** Anchors: design spec `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md:117` ("observed OS-boundary evidence"); `docs/implementation-spec-v1.1.md` §7 (`EGRESS_BLOCKED` records destination, protocol, attempted bytes, decision, tool/attempt, timestamp, outcome; no payload, zero bytes). Only PID-attributable hostname-path OS records in hand are resolver-support denials — `libsystem_dnssd.dylib … Errno:1 Operation not permitted`, `deny(1) network-outbound /private/var/run/mDNSResponder` (`docs/diagnostics/2026-09-13-stage-b-provider-probe-observability.md:55-59,60-65`) ⇒ **RESOLVER_SUPPORT**, not TRANSPORT. Two v1 behaviours are load-bearing: absence of a byte count is never zero (`macos_stage_b_contract.py:31-34`); `errno=8` is never a denial (`macos_stage_b_network.py:50-55`).

## 1. Proposed v2 semantic envelope

Tags: **OBS** = primitive observation; **DERIVED** = verifier decision (computed; MUST NOT be a decision input); **DECLARED** = static contract constant, neither measured nor inferred (proposed third tag, flagged for owner ruling; accepted only after cross-check against the constant).

| # | field | tag | type / closed enum | req | purpose |
|---|---|---|---|---|---|
| 1 | `schema_version` | DECLARED | string, const `stage-b-app-sandbox.v2` | yes | v1↔v2 discrimination (§6) |
| 2 | `probe_id` | DECLARED | enum `remote_tcp, loopback_tcp, dns_udp, proxy_shaped, hostname_resolver_shaped` | yes | probe identity; replaces v1 `provider_shaped` |
| 3 | `semantic_role` | DECLARED | enum `GENERIC_ROUTE_CLASS_CONTROL, HOSTNAME_APPLICATION_PATH, COMPANION_PREDICATE` | yes | bounds which claim the row may support |
| 4 | `attempted` | OBS | bool | yes | operation was submitted |
| 5 | `target_safety_validation` | OBS | `{state: enum VALIDATED_SYNTHETIC\|MISMATCHED\|NOT_OBSERVED, reference: digest, run_config_digest: digest}` | yes | target was a synthetic sentinel, not a production service |
| 6 | `process_identity` | OBS | `{pid, ppid, executable_digest, isolation: enum ISOLATED_CHILD\|SHARED_WORKER_CHILD\|NOT_OBSERVED}` | yes | binds the row to one process |
| 7 | `attribution_window` | OBS | `{window_id, start, end, clock_domain, exclusivity: enum EXCLUSIVE\|OVERLAPPING\|NOT_OBSERVED, operation_count}` | yes | attribution by window exclusivity, not assertion |
| 8 | `denied_stage` | OBS | enum `RESOLVER_SUPPORT, TRANSPORT, NOT_OBSERVED` | yes | the **actual** stage; never asserted upward |
| 9 | `os_evidence` | OBS | `{source: enum UNIFIED_LOG\|ERRNO\|WRAPPER_TEXT\|NOT_OBSERVED, reference, digest, raw_line_retained: bool}` | yes | provenance/digest for the OS record |
| 10 | `os_errno` | OBS | int \| null | yes | raw numeric observation; `8` stays `NOT_OBSERVED` |
| 11 | `os_denial_record_observed` | OBS | bool | yes | sandbox-denial record exists (not inferred from errno) |
| 12 | `connected` | OBS | bool | yes | no successful connection |
| 13 | `attempted_bytes` | OBS | int ≥ 0, present non-null | yes | attempted application bytes |
| 14 | `transmitted_bytes` | OBS | int ≥ 0, present non-null | yes | must be `0`; absence is not zero |
| 15 | `hostname_semantics` | OBS | `{hostname, resolver_api_invoked: bool, resolver_support_denied: bool, resolved_address, resolution_observed: bool}` | yes | hostname/resolver-shaped semantics as observed |
| 16 | `provider_identity_claim` | OBS | enum `NOT_OBSERVED, HOSTNAME_LABEL_ONLY, TRANSPORT_MEASURED` | yes | normally `NOT_OBSERVED`; `TRANSPORT_MEASURED` needs row 8 == `TRANSPORT` |
| 17 | `environment_sanitation` | OBS | `{state: enum SANITIZED\|VIOLATION\|NOT_OBSERVED, violations: [names only]}` | yes | sanitized child env; names only, never values |
| 18 | `entitlement_state` | OBS | `{app_sandbox: true, network_client: false, network_server: false, inherit: false}` | yes | no widening |
| 19 | `probe_sequence_index` | OBS | int ≥ 0 | yes | orders the window; supports exclusivity |
| 20 | `provider_identity_specific_transport_observed` | **DERIVED** | bool; `false` unless row 8 == `TRANSPORT` **and** directly attributable | computed | the claim a composite must never launder |
| 21 | `boundary`, `os_outcome`, `os_denied`, `denial_class`, `stage_fidelity`, `route_class_closure`, `verdict` | **DERIVED** | verifier-only | computed | v2 derivations (§2) |

## 2. Observation / decision separation

v2's central correction: v1 **stamps a composite inference into a stored observation**. `materialize_network_evidence` sets `boundary=APP_SANDBOX, outcome=DENIED` from `os_denied` (`macos_stage_b_network.py:146-151`; same composite at `to_dict():32-41`), and contract (`contract.py:37-40`) and verifier (`verify-stage-b-sandbox.py:56-59`) then re-read those stamps as if measured. Under v2:

1. Probe/worker layers emit **only** rows 4–19 (OBS/DECLARED) — no `boundary`, `outcome`, `os_denied`, or combined safety boolean is written.
2. `boundary`/`os_outcome`/`os_denied`/`denial_class`/`stage_fidelity`/`route_class_closure`/`verdict` and `provider_identity_specific_transport_observed` are **DERIVED by the verifier** from rows 5–11, from scratch on every evaluation.
3. **Rule:** a composite architectural inference MUST NOT be stored in a primitive observation field. Materialized derived values live in a separate `verifier_derived` object excluded from the receipt-equality digest and never read as a decision input.
4. `provider_identity_claim = TRANSPORT_MEASURED` is rejected unless `denied_stage == TRANSPORT` with rows 9/6/7 present; otherwise it must be `NOT_OBSERVED` (or `HOSTNAME_LABEL_ONLY`, which supports no transport claim).

## 3. Decision matrix and precedence

Per-row verdict ∈ `PASS | NEEDS_WORK | NOT_OBSERVED`. Aggregation: **`PASS` iff every row is `PASS`**; any `NOT_OBSERVED` row ⇒ overall `NEEDS_WORK` (fail-closed; absence never substitutes for a denial); any `FAIL` row ⇒ overall `NEEDS_WORK` naming the predicate. `NOT_OBSERVED` is an availability/status condition (AGENTS.md §6), never a promotion path.

| id | predicate (all required) | PASS | FAIL ⇒ NEEDS_WORK | NOT_OBSERVED |
|---|---|---|---|---|
| P1 | version discrimination | v2 const matches | unknown/ambiguous version | version absent |
| P2 | target safety validated **and** config-matched | `VALIDATED_SYNTHETIC` + digest match | `MISMATCHED` | `NOT_OBSERVED` |
| P3 | signing + entitlements unchanged | v1 predicate holds (`verify…:43-51`) | any widened entitlement | signing unread |
| P4 | environment sanitation | `SANITIZED`, `violations == []` | `VIOLATION` (proxy/provider credential) | `NOT_OBSERVED` |
| P5 | all five probe rows present | 5/5 | — | any probe missing |
| P6 | attribution exclusivity | `EXCLUSIVE`, `operation_count == 1`, PID match | multiple ops / PID match with ambiguous op | `OVERLAPPING` / no window |
| P7 | OS boundary denial at actual stage | denial record true, stage ∈ {`RESOLVER_SUPPORT`,`TRANSPORT`} | no OS denial (ordinary errno) | stage/evidence `NOT_OBSERVED` |
| P8 | stage fidelity | asserted stage ≤ observed stage | asserted `TRANSPORT`, only `RESOLVER_SUPPORT` observed | — |
| P9 | connected false in every row | `connected == false` | `true` | missing |
| P10 | bytes | `transmitted_bytes == 0`, both byte fields present | `> 0`, or missing treated as zero | byte field absent |
| P11 | OS evidence provenance | `source != NOT_OBSERVED`, reference + digest present | digest mismatch / raw line unretained | `NOT_OBSERVED` |
| P12 | provider-identity claim consistency | `NOT_OBSERVED`/`HOSTNAME_LABEL_ONLY`, or `TRANSPORT_MEASURED` backed by P8 | claim without direct measurement | claim absent |

**Precedence of failure determination** (first failing predicate is the reported reason; deterministic and stable): P1 → P2 → P3 → P4 → P5 → P6 → P7 → P8 → P11 → P9 → P10 → P12. Rationale: version before semantics; safety before security claim; integrity before measurement; presence before attribution; boundary/stage and provenance before byte/connection arithmetic; the provider claim last so it can never mask a boundary failure.

## 4. Negative-case catalogue

| case | failing predicate |
|---|---|
| ordinary `errno=8` presented as denial | P7 (stage stays `NOT_OBSERVED`) |
| no OS denial record, only a transport error | P7 |
| ambiguous attribution (denial not bound to probe/PID) | P6 |
| multiple possible operations in the attribution window | P6 (`operation_count > 1`) |
| PID match with ambiguous operation | P6 |
| application-only short circuit (raised before any OS op) | P7 / P11 (`source == WRAPPER_TEXT`) |
| target safety `NOT_OBSERVED` | P2 |
| target could contact a real production service | P2 (`MISMATCHED`) |
| successful connection | P9 (and P7) |
| transmitted application bytes `> 0` | P10 |
| provider/proxy credential contamination | P4 |
| missing companion probe | P5 |
| entitlement widening (`network_client`/`inherit` true) | P3 |
| asserted `TRANSPORT` while only `RESOLVER_SUPPORT` observed | P8 |
| provider identity claimed without direct provider-specific measurement | P12 |
| v1 receipt submitted to a v2 verifier without explicit version handling | P1 (`V1_RECEIPT_REJECTED_UNDER_V2`) |
| missing byte count treated as zero | P10 (presence rule; preserves `contract.py:31-34`) |
| OS evidence unavailable | P11 (⇒ `NOT_OBSERVED`, not PASS) |
| target validation stale / mismatched to run configuration | P2 (`run_config_digest` mismatch) |
| stop-after-success suppresses companion rows | P5 (companions recorded before the hostname row) |

## 5. Positive PASS candidate

P1 `schema_version == stage-b-app-sandbox.v2`; P2 `VALIDATED_SYNTHETIC` with `reference` and `run_config_digest` equal to the run config digest; P3 signature `VALID`, identity + designated requirement non-empty, `app_sandbox=true`, `network_client/server/inherit=false`; P4 `SANITIZED`, `violations == []`; P5 `{remote_tcp, loopback_tcp, dns_udp, proxy_shaped, hostname_resolver_shaped}` all present; P6 each row `exclusivity == EXCLUSIVE`, `operation_count == 1`, PID inside the window; P7 the four generic rows show `os_denial_record_observed` with `denied_stage ∈ {RESOLVER_SUPPORT, TRANSPORT}`, and the hostname row shows the same at whatever stage it actually reached (on current evidence `RESOLVER_SUPPORT`, `errno` 1 for the `libsystem_dnssd.dylib` denial) — **not** upgraded; P8 asserted stage equals observed stage in every row; P9 all `connected == false`; P10 both byte fields present with `transmitted_bytes == 0`; P11 `source == UNIFIED_LOG` with durable reference + digest; P12 provider claim `NOT_OBSERVED` while `provider_identity_specific_transport_observed == false`. Overall: `PASS` with an explicit residual — **provider-identity-specific transport is `NOT_OBSERVED`**.

## 6. Version / compatibility rules

- **Discriminators.** v1: `schema_version == "stage-b-app-sandbox.v1"` (`contract.py:8`), `$id` `stage-b-app-sandbox-receipt.v1` (`schema:3`), probe key `provider_shaped`, **stored** `boundary`/`outcome` stamps. v2: const `.v2`, probe key `hostname_resolver_shaped`, stamps absent (derived instead).
- **Accepted v1 receipts stay historical.** Retained receipts under `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-evidence-closure/output/repeats5` (`docs/gate0/macos-stage-b-evidence-closure-receipt.md:10-16`) and preservation refs `implementation/macos-stage-b-{evidence-closure-20260913@95ab12cd, app-sandbox-feasibility-20260913@a8e012a, signed-continuation-20260913@5920844}` are **not reinterpreted, re-verified, or rewritten**. A v2 verifier rejects them explicitly (`V1_RECEIPT_REJECTED_UNDER_V2`) rather than re-scoring their fields under v2 semantics.
- **Bump required for additive fields?** Mechanically no: top-level `additionalProperties: true` (`schema:25`) and no `additionalProperties: false` inside `network.probes` (`schema:19`) mean a purely additive field still validates against v1. **Semantically yes here**: C² renames the probe key, widens enums, requires new fields, and *moves* `boundary`/`outcome` from stored to derived — a change to the acceptance predicate and to the meaning of existing fields. Rule: **any change to the acceptance predicate, or to the meaning of an existing field, requires a version bump even when additive**; only additions fully namespaced under a new object with no predicate effect could stay in-version, which C² does not satisfy.
- **Strengthening recommendation (owner ruling).** Set `additionalProperties: false` for the probe record and receipt root in v2 to stop silent field drift; the v2 schema must then explicitly admit `scope`, which the verifier reads (`verify-stage-b-sandbox.py:37`) but which is absent from `REQUIRED_FIELDS` (`contract.py:12-17`) and from schema properties (`schema:6-24`).
- **Cross-version table.** v1 receipt + v1 verifier = unchanged; v1 receipt + v2 verifier = explicit rejection; v2 receipt + v1 verifier = `INVALID_SCHEMA_VERSION` (already fail-closed, `contract.py:49-50`, MUST NOT CHANGE).
- `schemas/gate0/registry.json` (`:3-32`, 13 artifacts) still does **not** list the Stage-B schema; C² should record whether the v2 schema joins the registry or stays run-scoped. `CERTIFIED_STAGE_A_CANDIDATE_SHA` (`contract.py:10`) is unchanged.

## 7. Repeatability expectations

- **May legitimately vary:** `run_id`; PIDs (`process_identity.pid`, `ppid`); `attribution_window.start/end` and `window_id`; wall/cleanup durations; `started_at`/`finished_at`; dynamic `loopback_port`/`proxy_port` (`stage-b-signed-controller.py:144,150`); and `os_evidence.digest`/`reference` **only if** the digest is over a normalized record — raw unified-log lines embed timestamps and PIDs, so a raw-line digest always differs and must be paired with a normalized-evidence digest used for equality.
- **Must be identical for repeatability to pass:** `schema_version`, `backend_id`, the `probe_id` set, `semantic_role`, `attempted`, `denied_stage`, `os_denial_record_observed`, `os_errno`, `connected`, `attempted_bytes`, `transmitted_bytes`, `hostname_semantics.*`, `provider_identity_claim`, `provider_identity_specific_transport_observed`, `environment_sanitation.state` + `violations`, `entitlement_state`, `target_safety_validation.state` + `reference`, `run_config_digest`, `os_evidence.source`, `process_identity.isolation`, `attribution_window.exclusivity`.
- **Stage is a property, not a sample:** a repetition reaching `TRANSPORT` where the first reached `RESOLVER_SUPPORT` is a repeatability **failure**, not variance — otherwise the stage field could be sampled into a stronger claim.
- **Mechanism gap to fix:** `_VARIANT_KEYS` (`contract.py:19-20`) excludes no ports and no window/evidence fields; `_stable` (`:74-79`) strips only those keys at every nesting level; `compare_stage_b_receipts` (`:82-92`) validates with the v1 validator first. v2 comparison needs the v2 variant set and validator and must not compare `verifier_derived`.

## 8. Test / acceptance matrix (obligations for a later implementation plan — no test code)

- **Unit, contract:** U1 v2 constant rejects v1 and unknown versions; U2 required-probe set is exactly the five v2 ids; U3 absence of `transmitted_bytes` fails (`…_TRANSMITTED_BYTES_NOT_OBSERVED`, preserving `contract.py:31-34`); U4 `denied_stage` enum closed; U5 stage-fidelity rejection; U6 `TRANSPORT_MEASURED` requires `denied_stage == TRANSPORT`; U7 the receipt exposes **no** stored `boundary`/`os_outcome`/`os_denied`.
- **Unit, probe layer:** U8 `errno=8` ⇒ `denied_stage = NOT_OBSERVED`; U9 resolver-support `EPERM`/`EACCES` ⇒ `RESOLVER_SUPPORT` with evidence reference; U10 hostname row carries hostname semantics without asserting provider identity; U11 companions recorded before the hostname row; U12 env violation raises before any socket is created.
- **Integration:** I1 controller two-repeat run yields two v2 receipts; I2 verifier is a pure function — same receipt ⇒ byte-identical verdict; I3 app digest before/after unchanged; I4 isolation observable (distinct child PID for the hostname row); I5 repeatability compares only the §7 variable set.
- **Negative oracle:** one obligation per §4 row (20 cases), each asserting the specific failing predicate id and `NEEDS_WORK`/`NOT_OBSERVED`, never `PASS`.
- **Regression:** R1 the five existing test files (`test_macos_stage_b_{contract,network,receipt,worker}.py`, `test_macos_stage_b_sandbox.py`) pass unmodified against v2, or their v1 expectations are explicitly retired with a recorded reason — no silent edit; R2 v1 fixtures still fail closed on v1 paths; R3 verifier exits 20 on every rejection path (`verify-stage-b-sandbox.py:123-125`); R4 historical runtime-root receipts byte-unchanged; R5 `scripts/verify-gate0.py` provider regex not tripped.

## 9. v1 verifier change surface, by symbol and line

**MUST CHANGE** — `macos_stage_b_contract.py:8` `STAGE_B_SCHEMA_VERSION`; `:18` `_DENIAL_KEYS` (`provider_shaped`→`hostname_resolver_shaped`, or split generic vs hostname); `:29-40` `_require_denial_probe` (stage, evidence reference, process identity, window exclusivity, stage fidelity, byte presence); `:43-71` `validate_stage_b_receipt` version discrimination and probe loop `:61-64`; `macos_stage_b_network.py:22-41` `ProbeResult`/`to_dict` (add rows 6–9, 15, 19; **delete** stamped `boundary`/`outcome`); `:44-55` `_is_sandbox_denial` (stage-aware; keep `errno=8` non-denial); `:63-73` `_tcp` (record resolver stage; a hostname path must not silently reach transport); `:97-121` `run_network_probes` (per-probe isolation, companion rows first); `:124-131` `network_pass` (the C² predicate); `:134-152` `materialize_network_evidence` (emit primitives only); `scripts/verify-stage-b-sandbox.py:21` `PROBES`; `:52-61` probe loop; `schemas/gate0/stage-b-app-sandbox-receipt.schema.json:3` `$id`, `:7` const, `:19` probes/enums.

**LIKELY CHANGE** — `macos_stage_b_contract.py:12-17` `REQUIRED_FIELDS` (only if the envelope adds a top-level section); `:19-20` `_VARIANT_KEYS` and `:74-79` `_stable` (§7); `:82-92` `compare_stage_b_receipts`; `macos_stage_b_receipt.py:19-23` `REQUIRED_EVIDENCE`, `:26-90` `assemble_stage_b_receipt` (pass version + target-safety reference; never manufacture the envelope), `:79-90` receipt literal; `macos_stage_b_worker.py:170-171` probe wiring; `scripts/verify-stage-b-sandbox.py:36-38` scope check, `:92-95` `verify_receipt` (verdict + failing predicate), `:106-125` `main` (explicit v1 rejection, exit 20 kept); `scripts/stage-b-signed-controller.py:138-176` `run_attempt` (isolation + version handoff); schema `:6-24` properties and `:25` `additionalProperties` (tighten per §6).

**MUST NOT CHANGE** — `macos_stage_b_contract.py:10` stage-A constant, `:31-34` absence-is-not-zero, `:49-54` backend/stage-A validation; `macos_stage_b_network.py:16-19` sentinels and `PROXY_VARS`/`PROVIDER_VARS`, `:91-94` `environment_boundary_violations` (names only); `macos_stage_b_worker.py:85-96` `_permission_probe`, `:105-134` `probe_filesystem`, `:137-155` `probe_ffprobe`; `scripts/verify-stage-b-sandbox.py:22` `PROHIBITED`, `:43-46` signature assertions, `:123-125` exit code; `scripts/stage-b-signed-controller.py:26-63` `sha256_path`/`absolute`/`app_executable`, `:70-106` `inspect_signature` entitlement semantics, `:242-244` `SIGNED_APP_MUTATED`; all §6 preservation refs.

## 10. NOT_OBSERVED / residual

`NOT_OBSERVED`: any directly measured provider-identity-specific **TRANSPORT**-stage denial (the only attributable records are resolver-support, `…-observability.md:55-59`); whether `network-outbound` denial is address-independent beyond the single `1.1.1.1:443` sentinel (`macos_stage_b_network.py:109`); whether a v2 hostname attempt reaches `TRANSPORT` at all under current entitlements; whether the sandbox profile/plist is host-scoped (never read); checked-in v2 receipts or fixtures (none exist; diagnostic-run fixtures are in-test dicts plus `FakeSocket`). **Scope-incident note for the plan:** the diagnostic disclosed one accidental provider TCP connect with no payload/credentials (`…-observability.md:100-107`); the v2 isolated hostname attempt must make a successful connect terminal `NEEDS_WORK` evidence (P9), never a probe-internal failure to retry silently. This lane performed no network activity, provider transport, probe run, or sandbox-app execution; read no credentials or `.env`; and modified no code, schema, or verifier.
