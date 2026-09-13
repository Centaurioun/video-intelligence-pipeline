# Lane A — Contract / Idempotency Facts (Gate 2, READ-ONLY FACTUAL AUDIT)

**Run:** `run-20260913-gate2-wp1` · **Lane:** A · **Gate:** 2 (Reliability / Scale) only
**Mode:** one-shot read-only discovery. No design, no recommendation, no mechanism evaluation.
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate2`
**Controller branch:** `controller/gate2/portfolio-v1` @ `89ae0cf5c1feaaecc7b59434860d7f6f6e11f460` (= worktree HEAD)

## Lane preflight tuple

Verified read-only at the start of this lane with `git rev-parse --abbrev-ref HEAD`,
`git rev-parse HEAD`, `git rev-parse controller/gate2/portfolio-v1`, `git rev-parse --show-toplevel`,
and `pwd -P`:

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-gate2
branch=controller/gate2/portfolio-v1
base_sha=89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
head_sha=89ae0cf5c1feaaecc7b59434860d7f6f6e11f460
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-gate2-wp1/lanes/A-contract-idempotency-facts.md
```

Observed equality: `head_sha == base_sha == 89ae0cf5c1feaaecc7b59434860d7f6f6e11f460`, and
`git rev-parse --abbrev-ref HEAD` returned `controller/gate2/portfolio-v1`; neither condition is a mismatch,
so the lane proceeded (not `BLOCKED`). No repair was performed because none was required.

## 0. Authority verification (read-only)

| Claim | Command | Observed |
| --- | --- | --- |
| `CANONICAL_AUTHORITY_SHA` | `git rev-parse origin/main` | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` ✔ |
| `CONTROLLER_BASE_SHA` | `git rev-parse HEAD` | `89ae0cf5c1feaaecc7b59434860d7f6f6e11f460` ✔ |
| `GATE_EXECUTION_BASE_SHA` | `git cat-file -t`; `git merge-base --is-ancestor` | commit exists; is ancestor of HEAD ✔ |
| `SHARED_CONTRACT_BLOB` | `git rev-parse origin/main:docs/architecture/CANONICAL_CONTRACTS.md`; `git hash-object` working file | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` in **both** ✔ (unmutated) |
| Gate-2 maturity | `docs/gates/gate2/COORDINATOR_STATE.md:13-14` | `M1_CONTRACTED`; deficit/scale outcome `NOT_OBSERVED` |

Working tree status: only pre-existing untracked `.agents/`; no tracked modification. The shared contract
blob hash equals the frozen value, so §A1 contract quotations are against the immutable blob.

**Status vocabulary used in §A1** (exactly one per row): `CONTRACT_STATED_AND_IMPLEMENTED`,
`CONTRACT_STATED_NOT_IMPLEMENTED`, `IMPLEMENTED_NOT_CONTRACT_STATED`, `UNDER_DETERMINED`, `ABSENT`.
"ABSENT" = the token/term does not occur in `docs/architecture/CANONICAL_CONTRACTS.md` at all.
Quotations of the shared contract are verbatim from §1–§6 of that file. `docs/implementation-spec-v1.1.md`
is **not** the shared contract; where cited it is labelled as a separate Gate-0 authority.

---

## A1. Definitions table

| term | what the SHARED CONTRACT states (exact clause, file + section) | what the CURRENT Gate-0 IMPLEMENTATION does (file:line) | status |
| --- | --- | --- | --- |
| logical job identity | No clause defines this term. Nearest clauses: §6 (line 151-155) "A run manifest names exact input revisions, query/gold versions, policy decisions, profiles/configuration digests, tool/runtime observations, attempts, and output artifact digests. The logical idempotency key is separate from the attempt ID and content digests. Failures and omissions are outputs, not absent rows." §1 (line 30) "Stage attempt \| ID, idempotency key, immutable inputs/config, outcomes/errors". The contract names a "run manifest" and a "logical idempotency key" but never defines "logical job identity" or equates it with a run. | `run_id` is a caller-supplied opaque string argument (`src/gate0/cli.py:100` `--run-id`, `:221`); the manifest requires it (`schemas/gate0/run_manifest.json:4,7`); there is **no** run-id derivation function (`git grep 'opaque_id("run'` → no hits). The "logical idempotency key" is implemented stage-scoped, not run-scoped: `src/gate0/repeat.py:13-18` and `src/gate0/failure.py:64-66`. | UNDER_DETERMINED |
| attempt identity | §1 table row (line 30), verbatim: "`Stage attempt \| ID, idempotency key, immutable inputs/config, outcomes/errors \| Retries are new attempts. The current state is a rebuildable projection.`" §6 (line 153-154): "The logical idempotency key is separate from the attempt ID and content digests." | `AttemptRecord` (`src/gate0/failure.py:41-61`) carries attempt_id, run_id, stage, idempotency_key, input_digest, config_digest, tool_environment_digest, target_set_digest, error_class, retry_of, sealed, stage_status, exit_code. Derivation `src/gate0/failure.py:67-68`. Persisted only at `src/gate0/cli.py:189` (repeat only). Caveat: `to_dict` (`src/gate0/failure.py:71`) omits `error_class`, `target_set_digest` and `sealed`, so the stated "outcomes/errors" component is not fully persistable (see C-2). | CONTRACT_STATED_AND_IMPLEMENTED |
| retry | §1 table row (line 30): "Retries are new attempts." That single sentence is the whole shared-contract statement about retry; the contract defines no eligibility rule, no attempt limit, and no retry outcome. | Eligibility predicate `can_retry` at `src/gate0/repeat.py:21-22` (requires `sealed`, `retry_of == previous.attempt_id`, `previous.retry_of is None`, `error_class == "TRANSIENT_IO"`, equal run/stage/input/config/tool-env/target-set). A retry attempt is *constructible* via `retry_of` (`src/gate0/failure.py:63,67-68`) but **no non-test caller exists**: `git grep can_retry src` → definition only; `git grep retry_of src` → only `failure.py` and `repeat.py`, never a call site that mints one. The only live refusal is the ordering gate at `src/gate0/run_state.py:70-71` → `src/gate0/cli.py:233-236`. | CONTRACT_STATED_NOT_IMPLEMENTED |
| resume | **ABSENT.** `grep -i resume docs/architecture/CANONICAL_CONTRACTS.md` → no match (also no match for "recover", "restart", "retry limit"). §6 (line 165-168) speaks only of rebuildable projections: "Projections such as current state, search indexes, cache, UI views, and metric tables are disposable and rebuildable only from retained eligible inputs and recipes." | No `resume` token in `src/` or `schemas/`. The nearest behaviour is a *refusal*: any terminal row for a stage blocks re-entry (`src/gate0/run_state.py:70-71`; C-1). | ABSENT |
| restart | **ABSENT.** No occurrence of "restart" anywhere in the shared contract. | No `restart` token in `src/` or `schemas/`. A new run is only expressible by supplying a different caller-chosen `--run-id` (`src/gate0/cli.py:100`); the shared contract itself contains no "changed input/config/policy → new run" clause (that language is only in `docs/implementation-spec-v1.1.md:406-413`, a separate authority). | ABSENT |
| successful recovery | **ABSENT.** No occurrence of "recover"/"recovery" in the shared contract. | No implementation symbol. Nearest: retention/rollback state machine `src/gate0/failure.py:10,20-38` (`AVAILABLE→QUARANTINED→CLEANUP_PENDING→CLEANED|TOMBSTONED`), which is cleanup, not recovery. | ABSENT |
| failed recovery | **ABSENT.** Same as above; no clause distinguishes successful from failed recovery. | None. `rollback_status` returning the unchanged `CLEANUP_PENDING` on `cleanup_succeeded=False` (`src/gate0/failure.py:33-34`) is the only failure-retention branch; it is not named "recovery". | ABSENT |
| duplicate work | No clause defines this term. Nearest: §6 (line 153-154) "The logical idempotency key is separate from the attempt ID and content digests"; §1 (line 30) "The current state is a rebuildable projection." | Anti-duplication devices exist: idempotency-key derivation `src/gate0/repeat.py:13-18` / `src/gate0/failure.py:64-66`; duplicate transition-id rejection `src/gate0/stages/lifecycle.py:60-61`; duplicate terminal transition rejection `src/gate0/stages/lifecycle.py:57-58`; duplicate target-slot rejection `src/gate0/contracts/validator.py:278-284`; duplicate artifact-envelope id rejection `src/gate0/contracts/validator.py:156-157,236-237`. No symbol or doc defines what counts as duplicate *work*. | UNDER_DETERMINED |
| incomplete work | No clause defines this term. Nearest: §3 (line 75) "`PARTIAL` retains coverage gaps."; §6 (line 154) "Failures and omissions are outputs, not absent rows." | `PARTIAL` is a legal stage status (`src/gate0/run_state.py:10`, `schemas/gate0/run_manifest.json:23`); conservation helper `conserve_targets` `src/gate0/failure.py:111-117`; coverage conservation check `src/gate0/evaluation.py:194`; incomplete-window policy `final_window_policy: "omit_incomplete"` (`src/gate0/config.py:32`; `schemas/gate0/config.json:7`). | UNDER_DETERMINED |
| rebuildable projection | §1 table row (line 30): "The current state is a rebuildable projection." §6 (line 165-168): "Projections such as current state, search indexes, cache, UI views, and metric tables are disposable and rebuildable only from retained eligible inputs and recipes. If policy expires or raw artifacts are deleted, retain the permitted tombstone/provenance and state that exact rebuildability is unavailable." | Narrow partial realization only: stage-order state is recomputed from persisted manifest transitions (`src/gate0/run_state.py:43-74`), and a tombstone carries `rebuildability` typed as `{"rebuildable","not_rebuildable"}` (`src/gate0/failure.py:158,175`) selecting `CLEANED` vs `TOMBSTONED` (`src/gate0/failure.py:35`). No rebuild API, no "recipe" surface, and no projection-rebuild function exists (`git grep -i "rebuild" src` → no functional hit). Search index / cache / UI / metric-table projections named by the clause have no implementation. | CONTRACT_STATED_NOT_IMPLEMENTED |

---

## A2. Exact code citations

All line numbers below were read directly from the working-tree files on the controller base SHA.

1. **Attempt idempotency-key derivation**
   - `src/gate0/repeat.py:13-18` — `idempotency_key(run_id, stage, input_digest, config_digest, tool_environment_digest)`; length-prefixed join then `digest_bytes` (`:17-18`). Comment at `:14-15` states the scope is "independent of target rows (which are compared separately for retries)".
   - `src/gate0/failure.py:64-66` — a **second, duplicated** derivation inline in `AttemptRecord.create`: `parts = (run_id, stage, input_digest, config_digest, tool_environment_digest)` (`:64`), length-prefix join (`:65`), `key = digest_bytes(joined)` (`:66`).
   - Schema typing: `schemas/gate0/run_manifest.json:30` binds `idempotency_key` to `#/$defs/id`, whose pattern is `^[a-z0-9][a-z0-9_-]{0,127}$` (`:20`) — not `#/$defs/digest` (`:21`).

2. **`attempt_id` derivation** (three independent derivations; no single authority)
   - `src/gate0/failure.py:67-68` — `seed = {"key": key, "retry_of": retry_of or "none"}`; `attempt_id or opaque_id("attempt", seed)`.
   - `src/gate0/cli.py:170` — repeat comparison's attempt id: `opaque_id("attempt", {"run_id": args.run_id, "stage": "repeat", "digest": digest})`; then force-fed into the constructor at `src/gate0/cli.py:183` (`attempt_id=comparison["attempt_id"]`).
   - `src/gate0/contracts/types.py:92` — envelope default producer: `producer_attempt_id or opaque_id("attempt", digest)`.
   - Primitive: `src/gate0/identity.py:43-48` (`kind` + `sha256(material)[:32]`).

3. **`retry_of` handling and where a retry is created or refused**
   - Field: `src/gate0/failure.py:52` (`retry_of: str | None = None`); constructor keyword: `src/gate0/failure.py:63`; identity effect: `src/gate0/failure.py:67-68`.
   - Eligibility predicate (no production caller): `src/gate0/repeat.py:21-22`.
   - Only invocations in the repository are tests: `tests/gate0/unit/test_failure_retention.py:19,21,22` (and the import at `:14`). **No Gate-0 CLI or stage path ever creates a retry.**
   - Refusal path: `src/gate0/run_state.py:70-71` returns `STAGE_REENTRY`; `src/gate0/cli.py:230-236` converts that to `{"status":"BLOCKED_PREREQUISITE","reason":...}` with exit `20`.
   - `error_class` needed by `can_retry` is a constructor keyword only (`src/gate0/failure.py:51,63`) and is **not** written by `to_dict` (`src/gate0/failure.py:71`) nor declared in the attempt schema (`schemas/gate0/run_manifest.json:30`, `additionalProperties:false`).

4. **Run-state stage re-entry rule**
   - `src/gate0/run_state.py:11` — `_TERMINAL_STATUSES = {"SUCCEEDED","PARTIAL","FAILED","CANCELLED","BLOCKED"}`.
   - `src/gate0/run_state.py:70-71` — `if any(row["stage"] == stage and row["to_status"] in _TERMINAL_STATUSES for row in parsed): return _blocked(stage, predecessor, "STAGE_REENTRY")`. The predicate is keyed on `stage` only — `attempt_id` is parsed (`:50-53`) but never consulted.
   - `src/gate0/run_state.py:72-73` — predecessor must have a `SUCCEEDED` row, else `STAGE_PREDECESSOR`.
   - `src/gate0/run_state.py:64-68` — `prepare` blocked with `STAGE_HISTORY` if any parsed history exists.
   - Tests: `tests/gate0/unit/test_run_state.py:51-54` (asserts `STAGE_REENTRY`), `:23-27` (`STAGE_HISTORY`), `:35-39` (any non-`SUCCEEDED` predecessor status rejected), `:64-66` (`"repeat"` → `ValueError: unknown stage`).

5. **Stage lifecycle legality**
   - `src/gate0/stages/lifecycle.py:12` — `LEGAL = {"PLANNED": {"RUNNING"}, "RUNNING": {"SUCCEEDED","PARTIAL","FAILED","BLOCKED","CANCELLED"}}`.
   - `src/gate0/stages/lifecycle.py:66-67` — illegal transition raises `LifecycleError`.
   - `src/gate0/stages/lifecycle.py:57-58` — `StageLifecycle.advance` rejects a second terminal transition scoped by `(run_id, attempt_id, stage)` — i.e. a *different* attempt id is legal here.
   - `src/gate0/stages/lifecycle.py:60-61` — duplicate `transition_id` rejected.
   - `src/gate0/stages/lifecycle.py:16-31` — `STAGE_ORDER` (10 stages) and `STAGE_PREDECESSOR` (linear map); `:14-15` comment: "`repeat` is a read-only operation on a reported run and is intentionally not a stage here."
   - CLI legal command set (`src/gate0/cli.py:209`) has **11** entries including `"repeat"`.

6. **Run manifest / run identity fields**
   - `schemas/gate0/run_manifest.json:4` — required top level: `schema_version, run_id, gate_owner_id, source_revision_ids, config_digest, dependency_lock_digest, policy_decision_ids, thresholds, runtime, sandbox, invocations, blinding, stage_transitions, attempts, artifact_envelopes, representations, repeat_comparisons, status`; `:17` adds optional `stop_reason`.
   - `:6` `schema_version` const `gate0.run_manifest.v1`; `:7` `run_id` → `#/$defs/id`; `:23` run/status enums incl. `REPORTED`.
   - `:30` attempt row (required + closed props; `additionalProperties:false` at the sub-schema).
   - `:3` top-level `additionalProperties:false`.
   - `src/gate0/cli.py:100` `--run-id` (caller-supplied); `:221` run/output path binding `run != output_root / args.run_id` → exit `20`; `:135-136` repeat requires `run_id` match and `status == "REPORTED"`.
   - `src/gate0/failure.py:71` — attempt serialization actually emitted.
   - `src/gate0/contracts/validator.py:315,320-325` — attempts are consumed only to join the preflight sentinel attempt.

7. **Failures/omissions recorded as outcomes rather than absent rows**
   - `src/gate0/failure.py:74-108` — `FailureEvent` + `invalidation_event` (`:97-101`) + `rollback_event` (`:103-108`); serialization `:93-94`.
   - `schemas/gate0/runtime_and_failure_ledger.json:14-33` — closed `event` object; `:19` `event_type` enum includes `FAILURE` and `RETRY`; `:33` conditional `EGRESS_BLOCKED` requirements; `:27-30` `policy_decision_id`, `tool_identity`, `destination`, `protocol`, `attempted_bytes`, `transmitted_bytes`, `payload`.
   - `src/gate0/cli.py:76-88` — the **only** code that appends ledger events, and it writes only `EGRESS_BLOCKED` rows (`:80`) via `_atomic_publish` (`:28-49`, called at `:88`).
   - `src/gate0/cli.py:83-86` — appends to `ledger["events"]`.
   - Omission conservation: `src/gate0/failure.py:111-117` (`conserve_targets`, `planned == succeeded+failed+omitted+quarantined`); `src/gate0/evaluation.py:194` (same identity over `coverage`).
   - `src/gate0/contracts/validator.py:249-275` — ledger event validation, `INVALIDATION`/`ROLLBACK` `affected_refs` must be unique+bytewise sorted (`:260-261`) with a matching `membership_digest` (`:264-265`); `TOMBSTONE` handling `:266-275`.

---

## A3. Contradiction register

Each entry states only what the bytes show. Where a conclusion is a structural inference rather than an
executed observation, that is said explicitly (see also §A4).

### C-1 (task 3a) — `stage_order_decision` returns `STAGE_REENTRY`, structurally preventing retry-as-new-attempt within one run

**Observed.** `src/gate0/run_state.py:70-71` blocks a stage whenever *any* parsed transition row for that
stage has `to_status` in `_TERMINAL_STATUSES` (`:11`). The predicate does not include `attempt_id`, even
though `attempt_id` is required and parsed on every row (`:50-53`). `FAILED` is terminal, so a failed stage
is permanently un-re-enterable for a given `run_id`. Corroborated by `tests/gate0/unit/test_run_state.py:51-54`.
By contrast, the lifecycle controller's own duplicate guard is scoped by attempt
(`src/gate0/stages/lifecycle.py:57`), so the refusal comes solely from the ordering gate. Through the CLI
there is no bypass: `src/gate0/cli.py:230-236` returns `BLOCKED_PREREQUISITE` / exit `20` before any attempt
object is created.

**What the shared contract then requires.** §1 table row (line 30): "Retries are new attempts." A new attempt
for the same stage is exactly what the ordering gate refuses for any terminal predecessor status, including
`FAILED`. The shared contract contains no clause that resolves the conflict — it does not define a resume,
restart, or new-run boundary for a failed stage (those terms are `ABSENT` per §A1), and §3 (line 75) only
says a "terminal attempt records execution only. `PARTIAL` retains coverage gaps."

**Contradiction.** The invariant "Retries are new attempts" cannot be executed inside a run whose stage has
already reached a terminal status, and the contract supplies no run-boundary rule that would make it
executable outside one. The narrower "changed input/config/policy → new run; interrupted stage → PARTIAL plus
resumable new attempt" language exists only in `docs/implementation-spec-v1.1.md:406-413`, which is a separate
Gate-0 authority and not the shared contract; and it is not implemented for the `FAILED` case either, because
`run_state.py:70-71` treats `FAILED`, `PARTIAL`, `CANCELLED` and `BLOCKED` identically.

### C-2 (task 3b) — `target_set_digest` is NOT in the idempotency key

**Observed.** `src/gate0/failure.py:64` builds the key from exactly five parts
`(run_id, stage, input_digest, config_digest, tool_environment_digest)`; `target_set_digest` is a dataclass
field (`:50`) and a required positional parameter of `create` (`:63`) but is **not** included in `joined`
(`:65`) or `key` (`:66`). The same five-part scope is declared in `src/gate0/repeat.py:13-18`.

**Implication for two attempts with identical inputs/config/tool environment but different target sets.**
They receive the **same `idempotency_key`**. Because the default `attempt_id` seed is
`{"key": key, "retry_of": retry_of or "none"}` (`src/gate0/failure.py:67-68`), two such attempts with
`retry_of=None` also receive the **same `attempt_id`** — an identity collision under the contract's own §1
requirement that a stage attempt carry an "ID" plus an "idempotency key". Any dedup or "already completed"
decision keyed on the idempotency key will treat a different target set as duplicate work, which the contract
never authorizes (the contract has no definition of "duplicate work", §A1).

**Aggravating observability defect.** `target_set_digest` is omitted from `AttemptRecord.to_dict`
(`src/gate0/failure.py:71`) and is **not** a declared property of the attempt schema
(`schemas/gate0/run_manifest.json:30`, with `additionalProperties:false`); `error_class` and `sealed` are
likewise omitted from `to_dict`. Consequently a persisted attempt row cannot be used to re-evaluate
`can_retry` (`src/gate0/repeat.py:22` compares `previous.target_set_digest` and `error_class`), because those
fields do not survive serialization. Read together with §6 (line 154) "Failures and omissions are outputs,
not absent rows", the target-set distinction that retry eligibility depends on is itself an absent row.

### C-3 (task 3c) — `AttemptRecord` is constructible but has no failure/retry persistence path

**Observed.** `git grep -n AttemptRecord -- src` returns exactly three sites: the import
(`src/gate0/cli.py:13`), the class/constructor (`src/gate0/failure.py:42,63`), and **one** construction
(`src/gate0/cli.py:182`). The only write into `manifest["attempts"]` in the whole `src/` tree is
`src/gate0/cli.py:189`, and that code is inside `_repeat` (`:114-204`), which builds the attempt for stage
`"repeat"` with status `SUCCEEDED`, exit code `0` (`:183`). No stage module constructs or persists an
`AttemptRecord`: `src/gate0/stages/*` only return result objects that carry an `attempt_id` string
(e.g. `src/gate0/stages/prepare.py:18,24,27`; `src/gate0/stages/inventory.py:14,56,60-62`;
`src/gate0/stages/preflight.py:95,104,124`). Every other legal CLI stage prints
`{"status":"NOT_OBSERVED","evidence_state":"NOT_OBSERVED"}` and returns `20`
(`src/gate0/cli.py:241-242`), writing nothing. There is **no deserialization**: `git grep from_dict src/gate0`
→ no hits, so an `AttemptRecord` can never be reconstructed from a persisted manifest row.

**Contradiction.** §6 (line 151-155) requires that a run manifest name "attempts" and that "Failures and
omissions are outputs, not absent rows", while the only attempt ever persisted is a *successful read-only
repeat* attempt. A failed attempt — the exact record the contract's "Retries are new attempts" invariant
presupposes — has no persistence path.

### C-4 — `can_retry` is dead code in production

`src/gate0/repeat.py:21-22` defines the sole retry-eligibility rule. `git grep can_retry` finds it referenced
only in `tests/gate0/unit/test_failure_retention.py:14,20,21,23`. Nothing in `src/` calls it. Retry is
therefore *modelled* but neither created nor refused by an executed eligibility check; the only live refusal
is the C-1 ordering gate.

### C-5 — no `FAILURE` and no `RETRY` ledger event is ever emitted

The ledger schema admits `FAILURE` and `RETRY`
(`schemas/gate0/runtime_and_failure_ledger.json:19`), and §6 (line 154) states "Failures and omissions are
outputs, not absent rows." The only writer is `src/gate0/cli.py:76-88`, which appends exclusively
`EGRESS_BLOCKED` rows (`:80`). `git grep '"FAILURE"\|RETRY' -- src` → the only match is the schema file.
Failures are, at present, absent rows in the artifact the contract designates for them.

### C-6 — a successful `repeat` poisons the ordering projection for that run

`src/gate0/cli.py:185-186` calls `advance_stage(..., "repeat", "PLANNED"|"RUNNING", ...)` — `advance_stage`
does not validate the stage name against `STAGE_ORDER` (it only checks transition legality,
`src/gate0/stages/lifecycle.py:66`). The resulting rows are appended to `manifest["stage_transitions"]`
(`src/gate0/cli.py:190`). `stage_order_decision` then rejects **any** manifest containing a non-`STAGE_ORDER`
stage: `src/gate0/run_state.py:54` returns `MALFORMED_TRANSITION`. Since `"repeat"` is deliberately not in
`STAGE_ORDER` (`src/gate0/stages/lifecycle.py:14-15,16-19`), every subsequent ordering decision on that run
is blocked as malformed, including for `prepare` (the parse loop at `:49-62` runs before the `prepare` branch
at `:64`). `stage_order_decision("repeat", ...)` itself raises `ValueError` (`:33-34`; test
`tests/gate0/unit/test_run_state.py:64-66`). This is a structural reading of the bytes; it was not executed
(§A4).

### C-7 — the run manifest schema is closed, but the repeat path requires undeclared keys

`schemas/gate0/run_manifest.json:3` sets `"additionalProperties": false` and `:5-17` declares exactly the
properties listed in §A2.6. `src/gate0/cli.py:137-142` requires `manifest["frozen_input"]` and
`src/gate0/cli.py:147-151` requires `manifest["frozen_input_digests"]` (with fallback to the also-undeclared
`manifest["frozen_input_digest"]`, `:150`); `src/gate0/repeat.py:74` reads `manifest["frozen_input"]`. The
integration fixture supplies them (`tests/gate0/integration/test_cli_repeatability.py:25,29`). None of
`frozen_input`, `frozen_input_digests`, `frozen_input_digest`, `sample_manifest_digest`, `representation_digests`,
`ranking_digest`, `metrics_digest` are declared properties of `run_manifest.json`. So a manifest rich enough
to authorize a repeat is not a schema-valid `run_manifest.json`, and conversely a schema-valid manifest
cannot authorize a repeat. Structural reading; not executed (§A4).

### C-8 — the idempotency key is typed as an opaque id, and is duplicated

`schemas/gate0/run_manifest.json:30` types `idempotency_key` as `#/$defs/id`
(pattern `^[a-z0-9][a-z0-9_-]{0,127}$`, `:20`) while the implementation value is a raw 64-hex SHA-256
(`src/gate0/failure.py:66`). Because all hex characters satisfy the id pattern, the schema cannot enforce the
contract's §6 separation requirement ("The logical idempotency key is separate from the attempt ID and content
digests", `:153-154`): structurally the key is indistinguishable from a content digest at the schema level,
and it *is* a content digest of its identity inputs by construction. Separately, the key is derived in two
places (`src/gate0/repeat.py:13-18` and `src/gate0/failure.py:64-66`) with no shared function, so the
"single authority" discipline that `src/gate0/identity.py:3-5` asserts for identifier syntax does not hold for
the idempotency key.

### C-9 — `attempt_id` derivation has three independent authorities

`src/gate0/failure.py:67-68`, `src/gate0/cli.py:170`, and `src/gate0/contracts/types.py:92` each mint an
`attempt` id from a different seed object, and `src/gate0/cli.py:183` overrides the constructor's derivation
with the CLI-computed value. The contract requires a stage attempt to have an "ID" and an "idempotency key"
(§1, line 30) but states no single derivation rule; the implementation has no single authority either.

### C-10 — two ordered stages have no stage module

`STAGE_ORDER` contains `split` and `label` (`src/gate0/stages/lifecycle.py:16-19`) and the CLI accepts both as
legal commands (`src/gate0/cli.py:209`), but `src/gate0/stages/` contains only `prepare.py`, `inventory.py`,
`preflight.py`, `extract.py`, `embed.py`, `rank.py`, `evaluate.py`, `report.py` — there is **no** `split.py`
and **no** `label.py` (their logic lives in top-level `src/gate0/split.py` and `src/gate0/labels.py`, which are
not stage entry points). Ordering legality is therefore enforced for stages that have no executable stage
boundary.

### C-11 — the `prepare` re-entry guard is unreachable through the CLI

`src/gate0/run_state.py:64-68` blocks `prepare` with `STAGE_HISTORY` when any history exists, and
`tests/gate0/unit/test_run_state.py:23-27` asserts it. But `src/gate0/cli.py:223-228` never loads the manifest
when the command is `prepare` (`manifest` stays `None`), and `src/gate0/run_state.py:36-38` with
`manifest is None` returns `allowed=True` for `prepare`. The durable re-entry refusal for `prepare` is thus not
applied at the CLI boundary; the CLI instead reports `NOT_OBSERVED` and exit `20` (`src/gate0/cli.py:241-242`)
rather than `BLOCKED_PREREQUISITE`/`STAGE_HISTORY`.

### Clean negative results

- **No contradiction found** in the stage lifecycle legality table itself: `LEGAL`
  (`src/gate0/stages/lifecycle.py:12`) matches the §3 `stage_status` namespace
  (`docs/architecture/CANONICAL_CONTRACTS.md:75`) exactly, including `BLOCKED` and `CANCELLED`.
- **No contradiction found** in target conservation: §6's "Failures and omissions are outputs"
  is expressed consistently as an arithmetic identity in both `src/gate0/failure.py:111-117` and
  `src/gate0/evaluation.py:194`.
- **No contradiction found** in invalidation/rollback transition ordering: `src/gate0/failure.py:20-24,104`
  is a closed set that matches `ROLLBACK_STATES` (`:10`) and `AVAILABILITY`
  (`src/gate0/contracts/types.py:22`).
- **No occurrence** of `resume`, `restart`, `recover`, or `recovery` in
  `docs/architecture/CANONICAL_CONTRACTS.md`; and no occurrence in `src/` or `schemas/`. Nothing to
  contradict.

---

## A4. MEASURED vs NOT_OBSERVED boundary

**Verified by reading actual bytes (MEASURED, this lane):**
- The four frozen authority values in §0, including `SHA-256(CANONICAL_CONTRACTS.md) == c0b665d7…ed17b` on
  both `origin/main` and the working tree (byte-identical, unmutated).
- Every verbatim contract quotation in §A1 (read from `docs/architecture/CANONICAL_CONTRACTS.md` lines 1-168).
- Every `file:line` citation in §A2 and §A3, read directly from the working-tree files at the controller base
  SHA (`src/gate0/*.py`, `schemas/gate0/*.json`, `tests/gate0/unit/*.py`,
  `tests/gate0/integration/test_cli_repeatability.py`, `docs/implementation-spec-v1.1.md`,
  `docs/gates/gate2/COORDINATOR_STATE.md`, and `git show origin/main:docs/gate0/implementation-receipt.md`).
- By-construction arithmetic: the five-part key in `src/gate0/failure.py:64-66` vs the field list at
  `:50,63` (C-2); the `attempt_id` seed at `:67-68` (C-2 identity collision); the omission set in `to_dict`
  at `:71`.
- Repository-wide call-site enumeration by read-only `git grep` (`AttemptRecord`, `can_retry`, `retry_of`,
  `target_set_digest`, `error_class`, `"FAILURE"`, `attempts`), which establishes C-3, C-4 and C-5.
- Structural schema reading (`additionalProperties:false`, required/property lists, `$defs` patterns) for
  C-7, C-8 and §A2.6.

**NOT_OBSERVED — no runtime evidence exists in this lane or in the receipt:**
- No test, verifier, or CLI invocation was executed in this lane. `pytest`, the workspace verifier, and
  `scripts/verify-gate0.py` were deliberately **not** run (prohibited by the lane's write mode). Therefore the
  *behavioural* consequences asserted in C-1, C-6, C-7, C-10 and C-11 are structural inferences from source
  bytes, not executed observations. They are falsifiable by running the cited tests, which this lane did not do.
- `git show origin/main:docs/gate0/implementation-receipt.md` records synthetic-only verification
  (`143 passed` at `071b5d9`, then `179 passed` at `CERTIFIED_CANDIDATE_SHA = e9a51b955900e8a2d0bc4bd9d28c95cadda8a45b`,
  lines 43, 81). Those numbers are **read from the receipt**, not re-observed here; the receipt itself states
  host bwrap/Python process-boundary execution, model/provider feasibility, and real archive/media execution
  remain `NOT_OBSERVED` (lines 61-62, 91-95).
- No reliability-deficit, capacity, fault-injection, recovery, or scale measurement exists anywhere in the
  inspected bytes. `docs/gates/gate2/COORDINATOR_STATE.md:14` states the evidence state for a reliability
  deficit or scale outcome is `NOT_OBSERVED`, and the receipt's scope section excludes real-archive runs
  (`origin/main:docs/gate0/implementation-receipt.md:5-10`).
- Attempt/retry/resume behaviour under any real failure has never produced a persisted artifact: no fixture,
  receipt entry, or checked-in manifest exhibits a `FAILED` attempt row, a `RETRY` event, or a `retry_of`
  value (C-3, C-5). Per AGENTS.md §13 this is `NOT_OBSERVED`, not a negative result.
- This lane read no `origin/main` revision of `src/`; all implementation citations are from the controller
  worktree at `89ae0cf5…`. Whether the same lines hold on `origin/main` was not checked.

---

## A5. Non-mutation statement

I did not mutate the shared contract. `docs/architecture/CANONICAL_CONTRACTS.md` was opened read-only; its
working-tree blob is `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, identical to the frozen
`SHARED_CONTRACT_BLOB` and to `origin/main:docs/architecture/CANONICAL_CONTRACTS.md`. No edit, no rename, no
redefinition, and no proposal to change it appears in this memo.

I ran no mutating command. No `git add`, `commit`, `branch`, `checkout`, `switch`, `stash`, `worktree`, `push`,
`clean`, or `reset` was executed; only `git rev-parse`, `git cat-file`, `git hash-object`, `git merge-base`,
`git show`, `git grep`, `git log`, `ls`, `wc`, `grep`, `sed`, and `cat` (all read-only) were used. No package
was installed, no network call was made, and `pytest`, the workspace verifier, and any Python interpreter were
not run, so no bytecode or cache was written. I created no file other than this memo; the only filesystem
mutation outside it was `mkdir -p` of the containing lane directory
`docs/agent-runs/run-20260913-gate2-wp1/lanes/`.

**Files read (complete list):**
`docs/architecture/CANONICAL_CONTRACTS.md`;
`docs/architecture/ASTRA_DECISION_REGISTER.md`;
`docs/gates/gate2/COORDINATOR_STATE.md`;
`docs/implementation-spec-v1.1.md` (lines 200-220, 400-420);
`docs/agent-runs/run-20260912-issue12/lanes/t09-review.md`, `t10-review.md`, `t10-rereview.md` (git grep context only);
`docs/agent-runs/run-20260912-issue13-residual/lanes/i1-cli.md`, `r2-order.md` (git grep context only);
`docs/agent-runs/run-20260912-gate0-plan/lanes/*.md` (git grep context only);
`docs/agent-runs/run-20260912-issue9-recovery/lanes/t01-schema-matrix.md`, `t01-test-oracles.md` (git grep context only);
`docs/plans/2026-09-12-gate0-implementation.md` (git grep context only);
`src/gate0/identity.py`, `failure.py`, `run_state.py`, `cli.py`, `repeat.py`, `config.py`,
`contracts/types.py`, `contracts/validator.py`, `evaluation.py`, `stages/lifecycle.py`,
`stages/prepare.py`, `stages/inventory.py`, `stages/preflight.py`;
`schemas/gate0/run_manifest.json`, `schemas/gate0/runtime_and_failure_ledger.json`, `schemas/gate0/config.json`;
`tests/gate0/unit/test_run_state.py`, `tests/gate0/unit/test_failure_retention.py` (grep context),
`tests/gate0/integration/test_cli_repeatability.py` (grep context);
`origin/main:docs/gate0/implementation-receipt.md`;
`AGENTS.md` (workspace instructions).
