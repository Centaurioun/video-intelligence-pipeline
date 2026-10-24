# Gate 2 Convergence Candidate — DeepSeek Implementation Root (VIP-IMP-D-Gate2)

GOAL_ID: `VIP-IMPL-20261024-D`
INSTANCE_NAME: `VIP-IMP-D-Gate2`
Branch: `implementation/deepseek-pr-closure-20261024-gate2`
Base: `17edacbe64983ae284f09a8386377200bf538ec3` (`origin/main` at run start)

This document records the Gate 2 reliability/provenance convergence candidate
derived from accepted F01/F02/F03 content plus the four non-shared Gate-2 paths
of PR #128. It is an implementation and verification report; it is **not** a
Gate 2 promotion, a production-readiness claim, or an Owner acceptance record.

> **Errata — 2026-10-24 (Goal `VIP-CLOSURE-20261024-GATE2-ERRATA`).** An
> independent Gate 2 final review
> (`docs/agent-runs/2026-10-24-gate2-final-review/FINAL_REPORT.md`) confirmed the
> candidate and required bounded documentation corrections. This revision fixes
> the combined-suite count (R-1), the §3 fail-closed-hardening claim (R-6), the
> rebuild HEAD dependency (R-5), the verifier-failure attributions (R-11/R-12),
> and the D2 acceptance-record wording, and adds a §11 known-limitations
> register for R-2/R-3/R-4/R-5/R-6/R-7/R-8/R-9/R-10/R-11/R-12/R-13/R-14. The
> corrections are documentation-only: no product code, test, schema, evidence
> byte, or shared Root-H file changed. This revision still is **not** a Gate 2
> promotion and makes no new acceptance claim.

## 1. Frozen source generations

| Artifact | SHA | Role |
| --- | --- | --- |
| `origin/main` base | `17edacbe64983ae284f09a8386377200bf538ec3` | current main at run start |
| PR #122 head (frozen) | `5e7a9e13950a487be3aaaf7da8f4283d34631d70` | F01/F02/F03 accepted content + unaccepted D2 repair |
| PR #128 head (frozen) | `152a89bc2b3f11b5d0350c42dffee5e2795f6d3c` | Gate-2 provenance/WP-A subset + shared Root-H verifier |
| F01 accepted head | `345f9526d54f4fbd582c15f4b0f613bc8ab3996e` (tree `daea7e43cfae051a56927daaf51da5e2a221759d`) | measurement + preregistration |
| F02 accepted head | `d8c42ba7c276e8df86991904efaf0dc09ed5fd01` (tree `720459d545f387688bd1eae1c9a5656d39b75aee`) | faults + recovery apparatus |
| F03 accepted head | `a052ee15` | decision/verify/CLI (pre-D2) |
| R6 report | `e6768de9dd6c3da41a568d2b537d8275c1550a52` | convergence analysis |

`main` was verified independently with `git ls-remote` and `gh pr view`; the
frozen PR heads matched `refs/pull/122/head` and `refs/pull/128/head`.

## 2. Component selection and provenance matrix

| Path | Source | Disposition |
| --- | --- | --- |
| `src/gate2/__init__.py` | PR #122 (F01) | retained |
| `src/gate2/measure.py` | PR #122 (F01) | retained, byte-identical to F01 head |
| `src/gate2/preregistration.py` | PR #122 / PR #128 (byte-identical) | retained, single implementation (no duplicate) |
| `schemas/gate2/measurement.json` | PR #122 (F01) | retained |
| `schemas/gate2/preregistration.json` | PR #122 (F01) | retained |
| `schemas/gate2/verification-evidence.v2.json` | PR #128 | retained **with repair** (INFERRED admitted for NOT_OBSERVED) |
| `src/gate2/verify.py` | PR #122 skeleton + PR #128 WP-A | retained **with substantial repair** (see §4) |
| `src/gate2/cli.py` | PR #122 (F03) | retained + `--git-root` plumbing |
| `src/gate2/decision.py` | accepted F03 (pre-D2) | retained; **unaccepted D2 repair NOT applied**; fail-closed hardening only |
| `src/gate2/faults.py`, `src/gate2/recovery.py`, `src/gate2/workload.py` | PR #122 (F02) | retained |
| `tests/gate2/**` (F01/F02/F03 suites) | PR #122 | retained with repairs |
| `tests/gate2/unit/test_verify.py` | PR #128 | rewritten on git-object provenance + v2-only envelope |
| `scripts/verify-workspace.sh` | PR #128 | **not taken** (shared Root-H single-writer lane) |
| `tests/scripts/test_verify_workspace_source_authorization.py` | PR #128 | **not taken** (shared Root-H single-writer lane) |
| `.orchestration/**` PR #122 evidence (`metrics-002`) | PR #122 | **not taken** (stale generation, stale fingerprints, v1 envelope) |

The historical bundle `.orchestration/remaining-work/runs/H3-F03/measurement/metrics-001/`
(already on `main`) is preserved untouched as historical evidence.

## 3. Unaccepted Owner decisions (explicitly excluded)

PR #122 contains a `src/gate2/decision.py` + `tests/gate2/unit/test_decision.py`
repair (`+133/-4`) for F03-GAP-A (exact repetition coverage) and F03-GAP-B
(derived crossing reproduction). The Gate 2 final review located a **forward-only
Owner acceptance record**: commit
`f50c4b05e77ca8b30b931949d6760cb1e6d2c966` (2026-10-21, branch
`documentation/root-a-g2-d2-d6-governance-20261021`, head `13999c41c…`),
classified `FORWARD_ONLY_OWNER_DECISION` / `OWNER_APPROVED_D2_AB_WITH_LIMITS`,
docs-only, with T3/T4 NOT DONE. That record is **not canonical adoption**: D2 is
not on `main`, PR #122 remains unmerged, and no merge/adoption decision exists.
The candidate therefore still excludes D2, and the review status
`OWNER_LIMITED_ACCEPTANCE_RECORDED (FORWARD-ONLY); NOT_ADOPTED / EXCLUDED`
remains verified at byte and behaviour level.

Therefore the D2 decision-content repair is **not applied**. The protected
behaviour remains as on `main` (BR-1 reachable for un-crossed fully measured
runs; incomplete repetition sets are not rejected by the decision layer alone —
the verifier rejects them at the evidence boundary). This remains an open Owner
decision (see §9).

`src/gate2/decision.py` in this candidate contains **only** fail-closed
hardening unrelated to the D2 content:

* `_MAX_REPETITIONS = 100` bound before repetition-range construction
  (previously `set(range(1, expected_repetitions + 1))` was unbounded);
* `expected_repetitions.get(metric_id)` / `classification.get(metric_id)` are
  guarded against exotic `Mapping` types that raise instead of returning a
  default (`KeyError`/`TypeError`/`AttributeError` → `BR-3 PROTOCOL_INVALID`).

Both changes are fail-closed, but they are **not** universally
disposition-preserving. The repetition bound is a real behaviour change: a
complete, within-bound run that declares 101 repetitions now yields
`BR-3 PROTOCOL_INVALID` instead of the pre-hardening `BR-1` result (the
`_MAX_REPETITIONS = 100` guard rejects the repetition range before decision
content is evaluated). No input can make a bound-crossing run pass, and the
bound is a deliberate fail-closed resource guard, but the accurate statement is
"can only turn a crash or an over-large repetition set into a fail-closed
disposition; it does not change any disposition with at most 100 declared
repetitions" (R-6).

## 4. P1 defect repairs

### P1-1 — v1 evidence downgrade (OPEN-R6-11)

`src/gate2/verify.py` now accepts **only** `f03-evidence.v2`
(`_EVIDENCE_VERSIONS = frozenset({"f03-evidence.v2"})`). A historical v1
envelope is rejected with `unsupported evidence envelope version; only
f03-evidence.v2 with reason provenance is admitted`. The prior behaviour
accepted v1 and then validated no reason provenance at all.

### P1-2 — declaration-only accepted-head binding (OPEN-R6-12)

The accepted dependency heads are no longer trusted as literals. `verify_evidence`
resolves them through `resolve_accepted_heads(git_root)`:

* `git cat-file -t <sha>` must be `commit`;
* `git rev-parse <sha>^{tree}` must equal the declared tree.

`_ACCEPTED_DEPENDENCY_HEADS` remains only as a frozen expectation that the
resolution result is compared against, never as the source of truth. When no
git root can be resolved, verification fails closed
(`git-object provenance unavailable: ...`) and preregistration admission is
refused (`preregistration admission requires resolved git provenance`).

### P1-3 — git-object provenance

`resolve_contract_fingerprints(git_root)` derives all eight F01 consumed-contract
fingerprints from committed git objects only:

* all six path contracts — `src/gate2/measure.py`,
  `schemas/gate2/preregistration.json`, `schemas/gate2/measurement.json`, and the
  three `docs/...` contract documents — are resolved through
  `git rev-parse <accepted-F01>:<path>` and their **committed blob** identity
  (no worktree bytes are consulted, so an edited or dirty checkout cannot
  re-baseline the freeze);
* `gate2_synthetic_candidate` must resolve to a commit object (`88bff2e1…`);
* `gate2_protocol_candidate` must resolve to a blob object
  (`88bff2e1:src/gate2/protocol.py`).

A missing/wrong-type object raises `ProvenanceError` and verification fails
closed. The resource-policy lease semantics are likewise parsed from the
committed `resource-policy-v5.yaml` blob, not from the checked-out file.

### P1-4 — stale fingerprints (OPEN-R6-15)

The pinned stale F01 generation fingerprints
(`gate2_measure_candidate 07588fc7…`, `gate2_preregistration_schema_candidate
3530190e…`, `gate2_measurement_schema_candidate 0bf2b12c…`) are replaced by
derived values (`c8d68e01…`, `559ca4ed…`, `8eaa06b4…`), and the rebuild script
asserts the derived map, so a stale declaration invalidates the freeze.

### P1-5 — INFERRED unreachable (OPEN-R6-03)

`NOT_OBSERVED` rows now admit reason-provenance states `UNAVAILABLE` **and**
`INFERRED` (`_NOT_OBSERVED_PROVENANCE_STATES`), and
`schemas/gate2/verification-evidence.v2.json` admits
`{"enum": ["UNAVAILABLE", "INFERRED"]}` for the `NOT_OBSERVED` branch.
`INFERRED` remains invalid for `MEASURED` rows (both in the schema and in the
runtime check), so an inferred reason can never upgrade a measurement.

### P1-6 — evidence declarations never read (OPEN-R6-04)

Preregistered `evidence_declarations` are now enforced:

* declaration coverage must equal the preregistered metric set exactly
  (`evidence declarations must cover exactly the preregistered metrics;
  missing [...]; undeclared metrics [...]`);
* a `MEASURED` row must carry the declared class
  (`measured evidence class does not match the preregistered declaration for
  {metric}`), and an undeclared measured metric is rejected.

An honestly undeclared/unmeasurable metric remains admissible as
`NOT_OBSERVED`, which the decision layer maps to `BR-7`.

### P1-7 — Attempt-4 carrier parsing

Attempt-4 detection is now `_ATTEMPT_4 = re.compile(r"attempt0*4(?!\d)")`
applied to an alphanumeric-only lowercase token, so
`attempt-4`, `attempt_4`, `ATTEMPT4`, `attempt 4`, `attempt.4`, `attempt#4`,
`attempt04` are all rejected, while `attempt-40`/`attempt-001` are not
misclassified.

### Additional fail-closed repairs

* The evidence envelope is a closed shape: top-level keys must be exactly the
  ten contract fields plus `version` and `observations`
  (`evidence envelope is incomplete or has unknown fields`).
* Carrier records are bound per record: a matched carrier row must carry
  `metric_id` equal to the observing metric for both list and
  `.observations`-shaped carriers, so two same-unit metrics cannot swap
  carriers (`carrier observation metric identity mismatch`).
* The `verify` CLI now **replays the disposition** from the verified evidence
  and rejects a digest that is not reproduced
  (`decision digest mismatch`); a caller can no longer make `verify` succeed by
  writing the same arbitrary digest into evidence and contract.
* `declared_measured_without_observation` is reported by the verifier: a
  preregistered metric declared `MEASURED` that has no measured row is
  disclosed rather than silently counted as covered evidence (the decision
  layer already maps that state to `BR-7`).
* Malformed observation/definition types (non-string metric identity,
  non-string evidence class, unhashable values) are rejected as structured
  verification errors instead of raising.
* Provenance resolution is deliberately uncached: a long-lived process can
  never verify against stale heads or fingerprints after the repository moves.
* `NOT_OBSERVED` is no longer an evidence class (`_EVIDENCE_CLASSES` is exactly
  the five approved classes).
* Duplicate `from pathlib import Path` removed.
* Preregistration read failures are caught as `KeyError` too, so the CLI
  reports a verification failure instead of crashing (`OPEN-R6-08`).
* Resource-policy v5 lease semantics are re-derived from
  `docs/portfolio/portfolio-v1/resource-policy-v5.yaml` (dependency-free
  indentation parser) instead of trusting the hardcoded projection.
* CLI gained `--git-root` on both `decide` and `verify`; default discovery still
  resolves from the evidence directory's repository.

## 5. Synthetic evidence rebuild

Historical bundles are not imported. `experiments/gate2_evidence_rebuild.py`
regenerates evidence from the current tree into a **new** bundle:

`.orchestration/remaining-work/runs/H3-F03/measurement/metrics-003/`

The script:

1. resolves accepted heads and consumed-contract fingerprints from git objects;
2. seals the preregistration **before** taking any observation
   (`recorded_before_observations: true`, `freeze_digest` = sha256 over canonical
   payload bytes, `canonical_bytes_sha256` = sha256 over the sealed file);
3. measures synthetic workload generation, crash-then-resume recovery, and
   idempotent duplicate application with `time.perf_counter_ns()`;
4. records `peak_memory` as `NOT_OBSERVED` with `UNAVAILABLE`
   `SOURCE_UNAVAILABLE` reason provenance (no memory instrumentation exists);
5. produces real fault/refusal evidence by calling `gate2.faults.inject` and the
   real `RecoveryHarness` refusal paths (E05 refused receipt, tampered
   checkpoint, partial checkpoint, unsupported crash point);
6. derives the disposition with the real `decide()` engine, freezes the
   disposition digest into the contract, then **replays both CLI subcommands**
   (`decide` and `verify`) in a subprocess and stores the CLI's own output as the
   receipt decision;
7. records generation metadata (`base_sha`, accepted heads, resolved
   fingerprints, fixture digest, environment, script sha256), and binds the
   fault/refusal evidence by content hash in the receipt
   (`fault_refusal_evidence.sha256`).

Bundle contents: `preregistration.json`, `expected-contract.json`,
`evidence.json` (`f03-evidence.v2`), `<metric>.raw.json` carriers,
`configuration.json`, `workload-identity.json`, `measurement.json` (receipt v3),
`fault-refusal.json`, `generation.json`, `checkpoints/repetition-{1,2}.json`,
`refusal-apparatus/*`.

Observed disposition for the rebuilt bundle: `BR-7`
(`one or more preregistered metric carriers are absent`) because `peak_memory`
is honestly `NOT_OBSERVED`; no bound crossing is observed. Safety flags remain
`production_eligible=false`, `gate_promotion=false`,
`mechanism_adopted=false`.

Regenerate with:

```
PYTHONPATH=src:experiments .venv/bin/python experiments/gate2_evidence_rebuild.py --force
```

The rebuild is **HEAD-coupled** (R-5): `experiments/gate2_evidence_rebuild.py`
reads `git rev-parse HEAD` as `base_sha` (lines ~179-180) and that value feeds
`configuration.json`, `config_digest`, the workload fixture salt,
`workload_digest`, `preregistration_digest`, `freeze_digest`, and
`fixture_digest`. The committed `metrics-003` identity fields are reproducible
only when the generator runs with the candidate tree checked out **while
`git rev-parse HEAD` is the generation base
`17edacbe64983ae284f09a8386377200bf538ec3`** (i.e. the candidate tree
uncommitted, as during generation). Running the documented command at the
shipped candidate commit `af617c2c7` completes but rotates `base_sha`,
`config_digest`, `workload_digest`, `fixture_digest`,
`preregistration_digest`, and `freeze_digest`; only wall-clock observation
values are non-reproducible by design. This is an inherent provenance
condition, not a defect in the committed evidence.

## 6. Test evidence

Canonical entrypoint (the `experiments` path element is required for the
`persistent_local_index` package under `experiments/`; a plain `PYTHONPATH=src`
Gate-2 run fails at `src/vip_fvs/semantic_index.py:9` with
`ModuleNotFoundError: No module named 'persistent_local_index'` — R-12):

```
PYTHONPATH=src:experiments .venv/bin/python -m pytest tests/gate2 -q
```

Result at this candidate: **815 passed**.

Coverage added or repaired for this candidate:

* `tests/gate2/unit/test_verify.py` — rewritten: git-object fingerprint
  derivation (current-generation values, not stale literals), accepted-head
  resolution, unresolvable/empty git root rejection, v2-only envelope, v1
  downgrade rejection, historical v1 `NOT_OBSERVED` not silently upgraded,
  declaration coverage/class mismatch, `INFERRED` admitted for `NOT_OBSERVED`
  and rejected for `MEASURED`, attempt-4 path variants, forged
  bounds/`deficit_class`, candidate/identity/digest mismatches, carrier
  hash/value/escape/missing-repetition failures, schema-vs-runtime shape checks.
* `tests/gate2/integration/test_fault_refusal_cases.py` — new: real
  `faults.inject` detection for blocked-prerequisite/divergence/illegal
  transition/identity drift/false-success; unsupported classes never `PASS`;
  real crash-then-resume idempotency; refused receipt identity; tampered,
  partial, invalid-measurement and stale-binding checkpoints; unsupported crash
  point leaves the adapter untouched.
* `tests/gate2/integration/test_scale_restart_decision.py` — current-receipt
  assertions rebuilt on `metrics-003` (git-resolved heads/fingerprints, frozen
  preregistration bytes, declaration honesty, v2 provenance identity binding,
  CLI replay equality, rebuilt fault/refusal evidence).
* `tests/gate2/integration/test_cli.py` — `git_root` kwarg compatibility,
  explicit `--git-root`, fail-closed expectations for non-current envelopes, and
  a forged-both-sides decision digest rejection through the replayed `verify`.
* `tests/gate2/unit/test_verify.py` — additionally: every consumed fingerprint
  equals `git rev-parse <accepted-F01>:<path>`; crossed same-unit list carriers
  rejected; unknown top-level envelope fields rejected; duplicate repetition
  indices rejected; declared-`MEASURED`-without-observation disclosure.

Historical `metrics-001` receipt tests are retained unchanged.

## 7. Verification

* `PYTHONPATH=src:experiments pytest tests/gate2 -q` → 815 passed.
* The rebuilt bundle verifies end-to-end through
  `gate2.cli verify` and decides end-to-end through `gate2.cli decide`
  (both exit 0, decision digest matches the frozen contract), with no
  monkeypatching of the verifier.
* Broader suites were compared against the pristine base commit
  `17edacbe64983ae284f09a8386377200bf538ec3` in a separate worktree:
  `tests/gate0` + `tests/gate2` → **1292 passed on this candidate** and
  **576 passed on the pristine base** (the base Gate-2 subset is 99 tests; the
  candidate Gate-2 subset is 815). The earlier statement that this combined
  suite passed "1281 passed on both" was incorrect and is superseded by this
  measured result (R-1); no PYTHONPATH/entrypoint configuration was found that
  reproduces 1281.
* For `tests/gate1 tests/gate3 tests/scripts tests/vip_fvs` (run with the
  canonical broad entrypoint `PYTHONPATH=src:scripts:experiments`) the failing
  test set is **byte-identical to base** (34 inherited `tests/scripts`
  failures, same names, same worktree-local causes), so this candidate
  introduces no new failure outside the Gate-2 suites it repairs. The broad
  suite requires both extra path elements: with `PYTHONPATH=src` collection
  stops with `ModuleNotFoundError: No module named 'persistent_local_index'`
  (`src/vip_fvs/semantic_index.py:9`; that package lives at
  `experiments/persistent_local_index/`, not in an F02 fixture package — the
  earlier "F02 fixture package" wording was imprecise), and without `scripts`
  on the path `tests/scripts/test_remaining_work_contracts.py` fails to import
  `remaining_work_contracts` (R-12).
* `scripts/verify-workspace.sh` on this candidate reports
  `SOURCE-AUTH unauthorized-count=0`; every Gate-2 `src/` path (including the
  new `__init__.py`, `measure.py`, `preregistration.py`) resolves as
  `AUTHORIZED_HISTORICAL` without any edit to the shared verifier, so this
  candidate does **not** widen source authority.
* The same verifier run reports 5 failures that are all inherited from the base
  tree/local environment and are unrelated to this candidate's paths:
  `local branch is not main` (feature-branch worktree by design),
  `Python bootstrap or curation script does not compile` — environment-level,
  inherited: `scripts/verify-workspace.sh` compiles
  `scripts/bootstrap-references.py` / `scripts/build-reference-pack.py` with the
  system `python3` (`/usr/bin/python3`, 3.9.6, Apple framework build), and its
  `py_compile` cache write under `sys.pycache_prefix`
  (`~/Library/Caches/com.apple.python`) raises
  `PermissionError: [Errno 1] Operation not permitted`. Both scripts are
  unchanged from base and the failure reproduces on the base tree, so it is not
  a candidate regression (R-11),
  `reference-pack source/map integrity check failed`,
  `prototype .env.local is absent or not ignored` (local untracked file state),
  and a high-confidence secret-scan match in the pre-existing tracked file
  `docs/audits/2026-10-08-branch-preservation-recovery-certification.json`.
  None of the five involves a path changed by this candidate; see
  `ROOT_H_INTERFACE_REQUIREMENTS.md`.
* No `scripts/verify-workspace.sh` or
  `tests/scripts/test_verify_workspace_source_authorization.py` changes are
  included.

## 8. Independent audit

A read-only independent audit (fresh context) probed the candidate for
false-success bypasses, provenance fallbacks, bundle staleness, authority
widening, weak assertions, and accidental inclusion of the unaccepted D2 repair.
Its P1 findings were repaired in this candidate:

1. cross-metric list-carrier substitution (carrier `metric_id` ignored) — fixed
   by per-record `metric_id` binding;
2. docs fingerprints derived from worktree bytes instead of committed objects —
   fixed by resolving all eight contracts from the accepted F01 commit;
3. arbitrary `decision_digest` accepted by the standalone `verify` path — fixed
   by disposition replay in `verify`.

P2 findings also addressed: closed envelope shape, malformed-type rejection,
provenance cache removal, hash-bound fault evidence, and stronger tests. The
remaining disclosed P2 is a semantics question, not a bypass: whether a metric
declared `MEASURED` at preregistration time may end up observed as
`NOT_OBSERVED` (the candidate discloses this condition and the decision layer
returns `BR-7`; see §9 decision 5).

## 9. Open decisions (Owner)

1. **D2 decision repair** — accept or reject the PR #122 F03-GAP-A/GAP-B repair.
   A forward-only Owner limited acceptance is recorded
   (`f50c4b05e77ca8b30b931949d6760cb1e6d2c966`), but it is explicitly not
   canonical adoption and PR #122 is unmerged. Until a canonical Owner
   disposition exists, the protected decision behaviour stays unmodified in this
   candidate and D2 stays excluded from PR #137.
2. **Historical evidence disposition** — permission to keep
   `metrics-001`/PR #122 `metrics-002` as historical evidence only (they are not
   imported, and are superseded by `metrics-003`).
3. **Root-H shared verifier routing** — how the Gate-2 convergence write domain
   is added to the source-authorization authority manifest.
4. **Gate 2 promotion** — explicitly out of scope for this candidate.
5. **Declared-but-observed-absent metrics** — confirm that a preregistered
   `MEASURED` declaration whose observations are honestly `NOT_OBSERVED`
   remains admissible (currently disclosed via
   `declared_measured_without_observation` and disposed as `BR-7`), or require
   preregistration to declare each metric's expected availability up front.

## 10. Verification prerequisite

Git-object provenance intentionally requires the accepted generation commits to
exist in the verifying repository. **None** of the accepted generation commits
is an ancestor of `main`, and none is an ancestor of the frozen PR #122 head:
a fresh `main` clone therefore has none of them, and verification fails closed
with `git-object provenance unavailable: accepted F01 commit cannot be
resolved` / `preregistration admission requires resolved git provenance`.

Required objects and an origin ref that carries each (R-14):

| Role | Object | Type | Carried by (example origin ref) |
| --- | --- | --- | --- |
| F01 accepted | `345f9526d54f4fbd582c15f4b0f613bc8ab3996e` (tree `daea7e43…`) | commit | `codex/f03-projection-design-20261017` |
| F02 accepted | `d8c42ba7c276e8df86991904efaf0dc09ed5fd01` (tree `720459d5…`) | commit | `codex/h3-f02-refusal-receipt-linkage-20261016` |
| F03 accepted | `a052ee15f6df7b4612e3019d367a44103456aa8f` | commit | `codex/g03-successor-entry-ledger-20261018`, `execution/h3-g01-convergence-20261017` |
| synthetic candidate | `88bff2e1be00bf3717a48c00a3529cabce3d16b5`, blob `88bff2e1:src/gate2/protocol.py` | commit + blob | `archive/history/branch-preservation-v3-20261008` |
| frozen PR heads | `refs/pull/122/head` = `5e7a9e13…`, `refs/pull/128/head` = `152a89bc…` | commit | fetch refs |

Fetch the required history explicitly before verifying (fetching all remote
branches is the simplest reliable form):

```
git fetch origin
# or minimally:
git fetch origin codex/f03-projection-design-20261017 \
  codex/h3-f02-refusal-receipt-linkage-20261016 \
  codex/g03-successor-entry-ledger-20261018 \
  archive/history/branch-preservation-v3-20261008
git fetch origin pull/122/head pull/128/head
```

`git fetch origin pull/122/head pull/128/head` alone does **not** guarantee the
accepted generation objects (they are carried by the branches above). When any
required object is absent, verification fails closed rather than passing on
declarations; the evidence bundle is not portable on its own.

## 11. Known limitations and errata register (documentation-only)

The Gate 2 final review
(`docs/agent-runs/2026-10-24-gate2-final-review/FINAL_REPORT.md`, review head
`7a07289a618aac4cf8e40450b7d65ae53f223da8`) confirmed the candidate and required
documentation corrections only. The findings below are disclosed, not repaired:
each would require a product/test/schema change, which is outside this errata's
authorization. Severity labels are the review's.

| ID | Sev | Status | Limitation |
| --- | --- | --- | --- |
| R-1 | MEDIUM | **Corrected here** | The §7 combined-suite count "1281 passed on both" was not reproducible; the measured result is now recorded as 1292 (candidate) / 576 (pristine base). |
| R-2 | P2 | Disclosed | Verification proves internal consistency plus git-object contract provenance, not observation authenticity. A fully self-consistent rewrite of in-bound carrier values (with recomputed `carrier_sha256` and mirrored `reason_provenance`) still verifies `true`, because `src/gate2/verify.py` never binds the numbers to an external anchor. Treat the bundle as tamper-detecting only against inconsistent edits; external anchoring (signed run log / trusted timestamp) is required before treating values as evidence of observation. Inherited/design. |
| R-3 | P2 | Disclosed | Only the declared `max` bound is enforced. `src/gate2/verify.py:317-319,381-382` parse/project `min`, and `src/gate2/decision.py:261` compares values only against the maximum (`all(value <= bound …)`), so negative/degenerate measured values verify as within-bound and even yield `BR-1` when no maximum is crossed. The declared `min` is currently decorative. Inherited/design. |
| R-4 | P2 | Disclosed | `measurement.json.fault_refusal_evidence.sha256` is bound by the generator and asserted by `tests/gate2/integration/test_scale_restart_decision.py`, but no production code reads it and `gate2.cli verify` never consumes `measurement.json`, so a tampered receipt/fault-refusal pair still verifies. Fault-refusal receipt integrity is **test-enforced only**, outside the `gate2.cli` verify scope. Inherited/design. |
| R-5 | LOW | **Corrected here** | The rebuild command is HEAD-coupled: the committed `metrics-003` identity fields are reproducible only with the candidate tree checked out while `git rev-parse HEAD` is the generation base `17edacbe6`; other HEADs rotate `base_sha`/`config_digest`/`workload_digest`/`fixture_digest`/`preregistration_digest`/`freeze_digest`. |
| R-6 | LOW | **Corrected here** | §3's "never changes a defined outcome" was overbroad: `_MAX_REPETITIONS = 100` (`src/gate2/decision.py:17`) turns a complete 101-repetition within-bound run from `BR-1` into `BR-3 PROTOCOL_INVALID`. Fail-closed and resource-motivated, but a real behaviour change for runs declaring >100 repetitions. |
| R-7 | INFO | Disclosed | The library `verify_evidence()` does not replay the disposition digest; only `gate2.cli verify` does (`src/gate2/verify.py:575`, `src/gate2/cli.py:125,151-157`). A caller using the library directly gets consistency checking without digest replay. |
| R-8 | P3 | Disclosed | Runtime admits a `NOT_OBSERVED` row without the schema-required null keys (`schemas/gate2/verification-evidence.v2.json:73,78` vs `src/gate2/verify.py:483-498`): schema-vs-runtime shape is enforced in tests, not uniformly at runtime. |
| R-9 | P3 | Disclosed | Stale-generation and resource-policy failures are collapsed into the generic `preregistration unavailable or invalid JSON` message (`src/gate2/verify.py:388`), which hides the specific cause from the operator. |
| R-10 | P3 | Disclosed | `declared_measured_without_observation` is reported by the verifier (`src/gate2/verify.py:592`) and embedded in the receipt, but dropped from `decide` output and from the BR-7 rationale, which does not name the metric (`src/gate2/cli.py:98-137`). The declared-`MEASURED`/observed-`NOT_OBSERVED` condition is disclosed but not carried into the decision record. |
| R-11 | LOW | **Corrected here** | The inherited verifier failure `Python bootstrap or curation script does not compile` is environment-level: the referenced scripts are unchanged from base, and under `/usr/bin/python3` 3.9.6 the `py_compile` cache write raises `PermissionError`. It is not a candidate regression. |
| R-12 | LOW | **Corrected here** | Test-entrypoint wording corrected: the Gate-2 suite needs `experiments` on `PYTHONPATH` (for the `persistent_local_index` package; a plain `PYTHONPATH=src` run fails at `src/vip_fvs/semantic_index.py:9` with `ModuleNotFoundError: No module named 'persistent_local_index'`, not an F02-fixture issue); the broad `tests/gate1 tests/gate3 tests/scripts tests/vip_fvs` run additionally needs `scripts` (for `remaining_work_contracts`), i.e. `PYTHONPATH=src:scripts:experiments`. |
| R-13 | INFO | Disclosed | Wall-time variation in the synthetic measurements is not statistically characterised (no repeated-run confidence interval). |
| R-14 | INFO | **Corrected here** | Accepted generation commits are not ancestors of `main`; verification requires the exact object set in §10 and fails closed when absent, so the committed evidence is not self-contained/portable. |

Preservation statement for this errata: D2 remains excluded from PR #137
(forward-only Owner acceptance `f50c4b05e…` exists but is not canonical
adoption); the declared-`MEASURED`/observed-`NOT_OBSERVED` admissibility question
remains an open Owner decision; all safety flags remain `false`
(`production_eligible=false`, `gate_promotion=false`, `mechanism_adopted=false`);
and this errata performs no Gate 2 promotion.
