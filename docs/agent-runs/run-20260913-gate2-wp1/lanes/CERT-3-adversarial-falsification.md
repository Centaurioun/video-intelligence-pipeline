# CERT-3 — Independent Adversarial Falsification Memo (Gate 2 only)

**Lane:** CERT-3 (adversarial falsification / over-reach hunt)
**Mode:** REVIEW_ONLY — exactly one written file (this memo). No design edit, no commit, no gate promotion.
**Date:** 2026-09-13
**Certifies exactly one frozen target; no later state was reviewed.**

---

## 0. Mandatory lane preflight tuple (each field verified with a real read-only command)

| Field | Declared | Observed | Command |
| --- | --- | --- | --- |
| repository_root | /Users/yusuf/Repos/video-intelligence-pipeline-gate2 | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` |
| worktree_path | /Users/yusuf/Repos/video-intelligence-pipeline-gate2 | same (`git rev-parse --show-toplevel` -> same path) | `git rev-parse --show-toplevel` |
| branch | controller/gate2/portfolio-v1 | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` |
| base_sha | 082a195e648f8fa6f1fdcf01ef8434139fa9c49d | `082a195e648f8fa6f1fdcf01ef8434139fa9c49d` | `git rev-parse HEAD` |
| head_sha | (observed) | `082a195e648f8fa6f1fdcf01ef8434139fa9c49d` — **equals base_sha** | `git rev-parse HEAD` |
| write_mode | REVIEW_ONLY | REVIEW_ONLY | this memo only |
| allowed_write_paths | docs/agent-runs/run-20260913-gate2-wp1/lanes/CERT-3-adversarial-falsification.md | same, created by this lane | `write` |

`head_sha == base_sha` -> preflight PASSES; not BLOCKED.

Pre-existing working-tree state observed and left untouched: `M docs/agent-runs/run-20260913-gate2-wp1/ledger.md` and untracked `.agents/`. Unrelated to this lane; no mutating git command was run.

### Frozen target verification

```
$ git rev-parse 082a195:docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md
433ae434626b17112ad635688c339923a80daa09        # == CERTIFIED_DESIGN_BLOB
$ git show 082a195:docs/superpowers/specs/...design.md | wc -l
779
```

All `git show`/`git diff` reads below are pinned to `082a195` (controller HEAD) and `b7ded2ee` (origin/main). No network, no installs, no pytest, no workspace verifier.

---

## 1. CODE-CITATION SPOT-CHECK

### (a) "Every non-`repeat`, non-`preflight` stage emits `{"status":"NOT_OBSERVED"}` and exits 20; no stage body runs" — design cites `src/gate0/cli.py:241-242`

**Verdict: FALSIFIED as stated (the citation is literally correct; the universal quantifier is not).**

The cited lines are exactly the fall-through branch:

```
$ git show 082a195:src/gate0/cli.py | sed -n '241,242p'
        print(json.dumps({"command": values[0], "status": "NOT_OBSERVED", "evidence_state": "NOT_OBSERVED"}, sort_keys=True))
        return 20
```

But it is reached only when the ordering decision allows. Lines 233-236 return first, with a *different* status, when it does not:

```
$ git show 082a195:src/gate0/cli.py | sed -n '233,236p'
        if not decision.allowed:
            print(json.dumps({"command": values[0], "status": "BLOCKED_PREREQUISITE",
                              "reason": decision.reason, "predecessor": decision.predecessor}, sort_keys=True))
            return 20
```

Observed by executing the real CLI (probe written only under `/tmp`, repo untouched). Fixture `run_X` contains one transition `prepare:SUCCEEDED` and `attempts: []`:

```
$ PYTHONPATH=src python3 src/gate0/cli.py inventory --run /tmp/cert3-probe/out/run_X --config config/gate0/default.json --input-root /tmp/cert3-probe --output-root /tmp/cert3-probe/out --run-id run_X
{"command": "inventory", "evidence_state": "NOT_OBSERVED", "status": "NOT_OBSERVED"}
exit=20
$ PYTHONPATH=src python3 src/gate0/cli.py split --run /tmp/cert3-probe/out/run_X --config config/gate0/default.json --input-root /tmp/cert3-probe --output-root /tmp/cert3-probe/out --run-id run_X
{"command": "split", "predecessor": "inventory", "reason": "STAGE_PREDECESSOR", "status": "BLOCKED_PREREQUISITE"}
exit=20
```

Real behaviour: *some* non-`repeat`, non-`preflight` stages emit `BLOCKED_PREREQUISITE`, not `NOT_OBSERVED`. The design's §2.2 table row is an unconditional universal and is contradicted by the design's own §4 class (a) ("Exit `20`, `status=BLOCKED_PREREQUISITE`, reasoned"), so this is also an internal contradiction against §18's "Internal consistency … PASS".

The load-bearing residues do hold: **no stage body runs** (cli.py never calls any `gate0.stages.*` body; the only `gate0.stages` import is `lifecycle.advance_stage`), and **every reachable path exits 20** for these stages. So the conclusion "B0 is not executable end-to-end" stands; the quantification and the printed status do not.

### (b) Ordering decision blocks any stage with a terminal transition row for the same run, keyed on stage and NOT attempt_id — design cites `src/gate0/run_state.py:70-71`

**Verdict: CONFIRMED for the predicate itself; FALSIFIED as an account of the executable first-stage behaviour (see defect B-3).**

```
$ git show 082a195:src/gate0/run_state.py | sed -n '70,71p'
    if any(row["stage"] == stage and row["to_status"] in _TERMINAL_STATUSES for row in parsed):
        return _blocked(stage, predecessor, "STAGE_REENTRY")
```

`_TERMINAL_STATUSES = {"SUCCEEDED","PARTIAL","FAILED","CANCELLED","BLOCKED"}` (line 11). `attempt_id` appears only in `_TRANSITION_FIELDS` (line 12) and is validated for presence/non-empty-string (lines 50-53); **it is never consulted in any decision**. Keyed on stage, per run — as the design states.

Two operator caveats the design omits:

1. **`prepare` never reaches this predicate.** `cli.py` sets `manifest = None` and skips loading `run_manifest.json` when the stage is `prepare`:
   ```
   $ git show 082a195:src/gate0/cli.py | sed -n '223,229p'
           manifest = None
           if values[0] != "prepare":
               try:
                   manifest = _load_json(run / "run_manifest.json")
               except ValueError:
                   return 20
   ```
   Observed: a run whose manifest already holds `prepare:SUCCEEDED` still returns the allowed-stage output, not the re-entry block:
   ```
   $ PYTHONPATH=src python3 src/gate0/cli.py prepare --run /tmp/cert3-probe/out/run_X ... --run-id run_X
   {"command": "prepare", "evidence_state": "NOT_OBSERVED", "status": "NOT_OBSERVED"}
   exit=20
   ```
   Therefore the `run_state.py:64-68` `STAGE_HISTORY` branch is **unreachable from the CLI**, and design §3 row 6 ("Restart … the ordering decision for the first stage is `allowed=True`, which requires zero valid transition rows") does not describe the executable surface: the CLI's first-stage decision is computed as if no state existed at all.
2. Consequence for §4 class (i) below (blocker B-3).

### (c) Idempotency key derived from exactly five parts, `target_set_digest` excluded — design cites `src/gate0/failure.py:64-66`; plus `to_dict` survival

**Verdict: CONFIRMED — and the serialization loss is larger than the design reports.**

```
$ git show 082a195:src/gate0/failure.py | sed -n '64,66p'
        parts = (run_id, stage, input_digest, config_digest, tool_environment_digest)
        joined = b"".join(len(part.encode("utf-8")).to_bytes(8, "big") + part.encode("utf-8") for part in parts)
        key = digest_bytes(joined)
```

Exactly five parts; `target_set_digest` is a separate constructor argument and is excluded from the key. Identical logic in `src/gate0/repeat.py:13-18` (`idempotency_key`, same five parts).

`to_dict` (line 71) emits: `attempt_id, run_id, stage, idempotency_key, input_digest, config_digest, policy_decision_id, started_at, ended_at, exit_code, stage_status, output_artifact_refs, retry_of, failure_refs, tool_environment_digest`.

- `target_set_digest` — **does not survive**. Design §15 DEP-3 is correct.
- `error_class` — **also does not survive**. The design never says this, yet its own §3 row 4 retry-eligibility predicate requires "error class is the single transient class", and `can_retry` (`repeat.py:22`) tests `previous.error_class == "TRANSIENT_IO"` and `candidate.error_class == previous.error_class`. So DEP-3 under-reports the persistence loss by one field: both inputs the design's own retry predicate needs are absent from the serialized record.

### (d) `_RUNTIME_ONLY` in `src/gate0/repeat.py:25` — design cites repeat.py:25

**Verdict: CONFIRMED, exact quote.**

```
$ git show 082a195:src/gate0/repeat.py | sed -n '25p'
_RUNTIME_ONLY = frozenset({"runtime", "host", "rss", "timing", "timing_ms", "thermal", "temperature"})
```

The design's render `{runtime, host, rss, timing, timing_ms, thermal, temperature}` is exact. `repeat_projection` (line 31) drops these keys recursively at every mapping level before comparison. The design's description (strip runtime/host/rss/timing/thermal observations from replay identity) is accurate.

### (e) `config/gate0/default.json` has no seed/concurrency/repetition/warm/cold/timeout/deadline field

**Verdict: CONFIRMED.**

```
$ git show 082a195:config/gate0/default.json | grep -nEi 'seed|concurren|repetition|warm|cold|timeout|deadline'
NO MATCH
```

Key set is `corpus, windows, sampling, thresholds, model, runtime, policy, retention, tie_rules, sandbox, blinding`. The companion design claim about the schema also holds:
```
$ git show 082a195:schemas/gate0/run_manifest.json | grep -nEi 'seed|concurren|repetition|elapsed|warm|cold|timeout|deadline'
NO MATCH
```
Nuance (not a falsification): `runtime.blas_thread_count: 1` is a thread-count control, but it is not a field named concurrency and does not carry the design's claimed semantics.

### (f) `src/`, `schemas/`, `tests/`, `config/`, `requirements/`, `scripts/` byte-identical between controller HEAD and origin/main

**Verdict: CONFIRMED.**

```
$ git diff --stat 082a195 b7ded2ee -- src/ schemas/ tests/ config/ requirements/ scripts/
(empty output)
$ git diff 082a195 b7ded2ee -- src/ schemas/ tests/ config/ requirements/ scripts/ | wc -l
0
$ for d in src schemas tests config requirements scripts; do diff <(git ls-tree -r 082a195 -- $d | awk '{print $3, $4}') <(git ls-tree -r b7ded2ee -- $d | awk '{print $3, $4}') >/dev/null && echo "$d IDENTICAL"; done
src IDENTICAL
schemas IDENTICAL
tests IDENTICAL
config IDENTICAL
requirements IDENTICAL
scripts IDENTICAL
```

Blob-level per-file equality, not merely diff-of-stats. The B0 code-identity premise is sound.

---

## 2. THE GATE-2 BRANCH/WORKTREE AUTHORITY HAZARD

**Rule G2-A1 ("bind the origin/main resource-policy blob, never the worktree path"): CONFIRMED.**

```
$ git merge-base --is-ancestor 89ae0cf5c1feaaecc7b59434860d7f6f6e11f460 b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4; echo "exit=$?"
exit=1                      # not an ancestor; reverse also exit=1 -> genuinely diverged
$ git merge-base 89ae0cf5... b7ded2ee...
2d9981c1de62b77df6b095aadbc72439a86356a3     # == design's GATE_EXECUTION_BASE_SHA
$ git rev-list --left-right --count 89ae0cf5...b7ded2ee
2	10                                          # == design's "2 absent / 10 absent"
$ git rev-parse origin/controller/gate2/portfolio-v1
89ae0cf5c1feaaecc7b59434860d7f6f6e11f460     # == CONTROLLER_START_SHA
```

Path existence at the controller branch HEAD (`082a195`):

```
$ git ls-tree -r --name-only 082a195 -- docs/portfolio        -> (0 files)
$ git ls-tree -r --name-only b7ded2ee -- docs/portfolio
docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md
docs/portfolio/portfolio-v1/resource-policy-v2.yaml
$ git ls-tree -r --name-only 082a195 -- docs/superpowers
docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md
$ git ls-tree -r --name-only b7ded2ee -- docs/superpowers
docs/superpowers/plans/2026-09-13-deepseek-harness-four-gate-activation.md
docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md
$ git ls-tree -r --name-only 082a195 | grep -i 'resource-policy\|portfolio'   -> (no match)
```

Resource policy is **only** at origin/main: `docs/portfolio/portfolio-v1/resource-policy-v2.yaml`, blob `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c`. The executor amendment (`…four-gate-executor-amendment.md`) is PRESENT at origin/main and ABSENT at controller HEAD (`git cat-file -e` fatal). G2-A1 is therefore correct on the merits and must be kept.

**Actual `max_concurrent_without_new_measurement` value in the origin/main blob: `1`.**

```
$ git show b7ded2ee:docs/portfolio/portfolio-v1/resource-policy-v2.yaml | sed -n '9,14p'
heavy_local_exec:
  policy: SERIAL_OR_EXPLICIT_LEASE
  max_concurrent_without_new_measurement: 1
ffmpeg_or_model_heavy_exec:
  policy: SERIAL_OR_EXPLICIT_LEASE
  max_concurrent_without_new_measurement: 1
```

Both heavy-exec namespaces carry `1`. Also present: `same_gate_simultaneous_writer_controllers: 1`, `canonical_integration_budget: 1`, and `writer_expansion.requirement: MEASURED_ACCEPTED_MILESTONE_THROUGHPUT_WITHOUT_UNACCEPTABLE_CONTENTION_OR_REWORK` with no numeric contention threshold — matching the design's §15 DEP-7.

**FALSIFIED sub-claim inside the same §0 paragraph (blocker B-6):** the design says "the Gate-2 worktree has **no `docs/portfolio/` and no `docs/superpowers/`**". The `docs/portfolio/` half is true; the `docs/superpowers/` half is false — the directory exists at `082a195` and contains this very design. Only the amendment *file* is absent. The false half makes §0's envelope hazard self-refuting (the artifact cannot be in a directory the artifact says does not exist).

---

## 3. OVER-REACH HUNT

| # | Over-reach | Evidence | Verdict |
| --- | --- | --- | --- |
| O-1 | §2.3: "**Eight** digests in the frozen config are 64-zero placeholders." | `git show 082a195:config/gate0/default.json \| grep -o '"0\{64\}"' \| wc -l` -> `6`. Named in Lane C §1.3 as eight: `corpus.source_manifest_digest, model.processor_digest, policy.egress_manifest_digest, sandbox.bwrap_digest, sandbox.interpreter_digest, sandbox.argv_digest, sandbox.mount_policy_digest, blinding.blind_mapping_digest`. The last two are **populated real hashes**: `sandbox.argv_digest=5034e67e…fa8e`, `sandbox.mount_policy_digest=63640c6d…d739`. Real count = 6. | **FALSIFIED** (blocker B-4). This is a Lane C assertion promoted into the design without the byte re-verification §18.1 claims was performed. |
| O-2 | §5: "**No threshold may appear in a Gate-2 protocol or report**" (line 242). | §9.2 `I5` requires "Preregistered numeric bounds (deficit, deadline, contention, amplification)"; §9.3 `P5` "All thresholds are numeric and frozen"; §10.1 uses "preregistered threshold / floor / multiple" as pass-fail gates; §11.1 `M2-1` validator "exits non-zero on a fixture with a missing threshold"; `M2-6`; §11.2 `M3-6` "Every threshold is numeric and non-placeholder"; §12 demands "A preregistered numeric contention threshold". The preregistration apparatus is unsatisfiable as literally written, and §18's "Internal consistency … PASS" is falsified. | **FALSIFIED / internal contradiction** (blocker B-5). |
| O-3 | §5 row "Recovery latency \| seconds (wall) \| Difference of recorded ISO-8601 timestamps", limit stated only as "no contracted monotonic clock; clock steps undetectable". | The frozen recovery records carry no wall time at all: `failure.py:57` `started_at: str = "1970-01-01T00:00:00Z"`, `ended_at=None`; `lifecycle.py:65` `now: str = "1970-01-01T00:00:00Z"`; `cli.py:185-186` calls `advance_stage(...)` with no `now`. Only `stages/report.py:60` uses a real `datetime.now`. Latency from recorded transition/attempt timestamps is therefore **structurally impossible**, not merely limited. | **FALSIFIED over-claim of measurability** (blocker B-6). |
| O-4 | §4 "Honest unreachability": classes (b), (c-live), (d), (g-rebuild), (l) "must be recorded `UNREACHABLE`". | The same table gives (b) as "Needs shim (harness-scoped synthetic)" and (c) as "PARTIAL (live needs shim)", and §4's preamble explicitly authorizes exactly that tool: "External `PYTHONPATH` shim raising at the *N*th `os.replace`/`os.fsync`". An unbuilt harness is **untested today**, not structurally unreachable. Only (d) (stage-keyed re-entry), (l) (no lock exists) and arguably (g-rebuild) (no entrypoint) have structural reasons. | **Over-strong negative** — note that recording (b)/(c-live) as UNREACHABLE is exactly the move that would let a coverage ledger claim they are excluded rather than untested. |
| O-5 | §4(b): "The **only** real side-effect boundaries: the paired boundary publish, the `repeat` publish, the `preflight` binding." | `git grep` over `src/gate0/` shows durable writes also in `src/gate0/stages/inventory.py` (lines 18, 31-35, 47-49, 67: `mkdir`, `write_bytes`, `unlink`). Those are unreachable from the CLI (only tests import them) but reachable from tests. True of the CLI dispatch surface; false of the package. | Minor over-reach (CLI-scoped claim stated package-wide). |
| O-6 | §5.1(1): "macOS exposes no per-run accounting surface." | The same document relies on BSD `time` max-RSS and post-`wait` child `ru_maxrss` (§5), and on `sysctl`-derived RAM in §8. The honest bound is "no per-run accounting under admitted concurrency > 1 / no cgroup-equivalent contention surface", not "no per-run accounting surface". | Over-strong negative (moderate). |
| O-7 | §2.2: B0 "is contractually complete and synthetically verified". | Supported by the cited receipt (`origin/main:docs/gate0/implementation-receipt.md`, blob identical at both refs `06f98329545f8560310cc9907b00bc9456e37259`): T10 row records synthetic repeatability/verifier checks passed and "legal non-repeat stages remain explicit `NOT_OBSERVED`"; lines 9-10, 91-92 record runtime/host/model/archive as `NOT_OBSERVED`. | CONFIRMED (not over-reach). |
| O-8 | §13.3: D16/D22/D23 are inherited authority; "All three remain unmet." | `docs/architecture/ASTRA_DECISION_REGISTER.md` exists at controller HEAD and origin/main with identical blob `de9f658355a37c07300575e7a4e2aa4c2ba4e2b7`; D16 line 29 (reopen: "Measured capacity or latency need"), D22 line 35 (reopen: "Gate-2 measured workload/fault evidence"), D23 line 36 (reopen: "Predeclared capacity/fault test fails a simpler run"). No such measurement exists in the tree. | CONFIRMED. |
| O-9 | §0 table: maturity `M1_CONTRACTED`, deficit `NOT_OBSERVED`. | `docs/gates/gate2/COORDINATOR_STATE.md` exists at controller HEAD (only there), lines 13-14 state exactly `M1_CONTRACTED` and `NOT_OBSERVED`. | CONFIRMED. |
| O-10 | §0 table: shared-contract blob `c0b665d7…`; §11.1 `M2-1` re-asserts it. | `git rev-parse 082a195:docs/architecture/CANONICAL_CONTRACTS.md` -> `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; same at `b7ded2ee`. | CONFIRMED. |
| O-11 | §8 environment facts. | `python3 --version` -> `Python 3.14.7`; `sysctl -n hw.ncpu` -> `15`; `sysctl -n hw.memsize` -> `25769803776`; `df -k /` -> total `971298980` KB (=926.3 GiB), avail `466128640` KB (=444.5 GiB); `ls /usr/bin/python3.11` and `/usr/bin/bwrap` -> No such file; `which ffmpeg ffprobe` -> present; `python3 -c "import pytest"` -> ImportError (lock pins `pytest==8.3.3`, `requirements/gate0.lock:2`). `scripts/verify-gate0.py:157` prints `python_version` from `ConfigDigest`, not from the interpreter (`src/gate0/config.py:165` reads `data["runtime"]["python_version"]`). | CONFIRMED (all eight §8 facts reproduced on this host). |

Lane-assertion promotion audit: the only promoted lane assertion found to be wrong is O-1 (Lane C §1.3 -> design §2.3). §18.1 asserts byte-level controller re-verification of "the `STAGE_REENTRY` predicate and its stage-not-attempt scoping; the five-part idempotency key …; the `NOT_OBSERVED`/exit-20 CLI branch; the `_RUNTIME_ONLY` replay-identity strip; the absent seed/concurrency/repetition config fields; the byte-identity of `src/` …". The `STAGE_REENTRY` predicate was verified *in the function* but not *through the CLI*, which is why B-3 was missed; `NOT_OBSERVED`/exit-20 was verified at the cited lines but not quantified over the blocked branch. The re-verification claim is therefore overstated for those two items.

Stale Gate-0 Linux/bwrap-era values: **none treated as current authority.** §2.3 and §8 correct the record (declared `/usr/bin/python3.11`, `3.11.9` and `/usr/bin/bwrap` do not exist on this host; `docs/gate0/implementation-receipt.md:91-92` says the same). The design does not reuse the frozen retrieval gates (20/24, 5/24, 3/6) as capacity thresholds — §5 explicitly forbids it. No finding.

Authority relied on that is absent from the controller branch: only `docs/portfolio/` (resource policy) and the executor-amendment file — and the design *does* say so (§0, §13.2, §14), which is the right handling. The defect is the over-broad *directory* claim (B-6), not silence.

---

## 4. MISSING FAILURE FAMILY

**Verdict: a genuine deterministic fault family is absent — "transition/attempt referential divergence".**

Probe (read-only import of the frozen module; fixture in `/tmp`):

```
$ PYTHONPATH=src python3 - <<'EOF'
from gate0.run_state import stage_order_decision
m = {"run_id":"run_X",
     "stage_transitions":[{"transition_id":"t1","run_id":"run_X","attempt_id":"attempt_ghost",
                           "stage":"prepare","from_status":"PLANNED","to_status":"SUCCEEDED"}],
     "attempts": []}
for s in ("prepare","inventory","split"): 
    d = stage_order_decision(s, m); print(s, d.allowed, d.reason)
EOF
prepare False STAGE_HISTORY
inventory True  None          <-- accepted
split  False STAGE_PREDECESSOR
```

And through the real CLI, the same attempt-less manifest admits `inventory` (see §1(a) probe: `{"status": "NOT_OBSERVED"}` / exit 20 rather than any block), while `attempts` remains `[]` after three invocations.

Why it is a real gap:

- The ordering gate reads **only** `stage_transitions` (`run_state.py:43-74`). Nothing validates that a transition's `attempt_id` resolves to an `attempts[]` row.
- `git grep -n "stage_transitions" 082a195 -- src/ scripts/` returns only `cli.py:190` and `run_state.py:43`. The contract validator `src/gate0/contracts/validator.py` never consumes `stage_transitions` at all; its FK work (`_validate_discovery`, envelope `producer_attempt_id` joins, the sentinel join at lines 315-325) covers policy ids, envelopes and the preflight sentinel, **not** transitions↔attempts.
- The run_manifest schema requires both arrays but cannot express a cross-array key.
- It is deterministic and injectable by hand-authored on-disk state (no timing, no shim), i.e. inside the protocol's own permitted mechanism list.
- It matters for restart/recovery/idempotency correctness: design §7 `R-1` ("exactly one terminal transition per `(run_id, attempt_id, stage)`"), `R-2` (SUCCEEDED attempt's artifacts) and `can_retry` all key on `attempt_id`, while the gate that decides whether work may advance ignores it. A run can therefore advance on a transition whose attempt record does not exist, so the logical-job/idempotency evidence the design measures can be entirely absent while the gate reports the predecessor satisfied.

The design's §4 class (i) does not cover it: (i) enumerates "Truncated JSON, non-object root, missing keys, duplicate transition id, foreign `run_id`, unknown status" — "missing keys" means missing *transition fields* (run_state `_TRANSITION_FIELDS`), not a missing attempt row, and a ghost `attempt_id` is not rejected, so (i)'s "Categorical rejection; rejection is monotone" is false for this shape.

A second, related absence worth recording: **first-stage state-validation bypass** (§1(b) caveat 1 + blocker B-3). A truncated/corrupt `run_manifest.json` produces no rejection for `prepare`:

```
$ printf '{"run_id":"run_Y", "stage_transitions": [ THIS IS NOT JSON' > /tmp/cert3-probe2/out/run_Y/run_manifest.json
$ PYTHONPATH=src python3 src/gate0/cli.py prepare --run /tmp/cert3-probe2/out/run_Y ... --run-id run_Y
{"command": "prepare", "evidence_state": "NOT_OBSERVED", "status": "NOT_OBSERVED"}
exit=20        # no rejection; healthy-run output is identical
$ PYTHONPATH=src python3 src/gate0/cli.py inventory --run /tmp/cert3-probe2/out/run_Y ... 
exit=20        # control: also 20, but with no diagnostic output at all
```

Neither (a)–(l) nor the "silent-corruption signatures" list names this.

I did **not** find any other genuinely absent family after testing clock timestamps (a measurement limit, not an injectable fault), ENOSPC/EACCES (subsumed by (h)'s unusable-restore-target), and crash-before-persist (already declared `NOT_OBSERVED` in §5.1(3)).

---

## 5. CLEAN-NEGATIVE GENUINENESS

**Verdict: the §9.6 meta-guard is respected in the artifact text, but two defects make the clean negative undecidable/latent rather than live.**

Respected:

- §1 ("The decision has a **legitimate negative**… That outcome is not a failure of the Gate and is not a reason to widen the workload") and §9.5 `T1 NO_DEFICIT_OBSERVED` -> "All mechanism branches close for this workload/protocol/config".
- §9.6 states the capability requirement and requires an independent certifier check **before** the first run.
- The negative is *mandatory*, not optional: §11.2 `M3-2` requires at least one complete terminal branch through the disposition emitter "**including `T1 NO_DEFICIT_OBSERVED`** — proving the negative path is reachable, not merely declared".
- §10.1 gives every experiment an explicit PASS = CLEAN_NEGATIVE condition, and §10.1's closing filter limits a FAIL to "the smallest mechanism", explicitly forbidding the queue-for-a-T4-FAIL bait.
- §11.3, §12 and §14 symmetrically forbid both over-claims ("a mechanism is required" *and* "the simple design is adequate").

Not clean:

1. **`M3-2`/§10.1 `T1` presuppose a deliverable the design simultaneously refuses to own.** `T1 Persistence` and `T4 Scheduler` require "the complete baseline" (§2.2, DEP-1), which is Gate-0 work that "Gate 2 may not commission or perform". So as of `M1_CONTRACTED` the clean negative is *declared* reachable but is not exercisable; §13.1's claim that Approach A "makes a clean negative reachable" is true only conditionally on AR-3.
2. **The threshold contradiction (O-2) can render the negative undecidable.** If §5's "**No threshold may appear in a Gate-2 protocol or report**" is obeyed literally, then `I5`/`P5`, `T1`'s "preregistered multiple", `T2`'s "preregistered floor", `M2-1`'s missing-threshold fixture and `M3-6` cannot exist, so no protocol can decide whether the simpler design passed, and `T1` is unreachable in the other direction (no bound to pass). The ban needs to be narrowed to *production-SLA* thresholds before the meta-guard is genuinely satisfiable.

I found no incentive term, scoring rule, maturity ladder, or dependency-register entry that rewards a deficit or penalises `T1`; on the text, the negative is symmetric and attractive. The two defects above are decidable/definitional, not motivational.

---

## 6. MECHANISM LEAKAGE

**Verdict: no actionable leak.** No sentence in the design, taken alone, specifies enough to implement or procure a queue, scheduler, lease, durable log, cache service, vector store, Drive materializer, or proxy lifecycle. Every named mechanism appears only in a conditional "measured pattern → later evaluation / NOT justified today" frame:

- §10 table (lines 465-475) names the nine mechanisms but each row's content is an *evidence condition* plus a *simpler alternative*, ending `| **NOT justified** |`; the reading constraints (lines 477-482) bar satisfaction "by architecture argument, provider documentation, a design rationale, or this document".
- §10.1 `T1`-`T9` are pass/fail observations on the simpler arm, not designs, and the cross-cutting filter (lines 526-529) restricts a FAIL to "the smallest mechanism addressing the observed failure".
- §12 states the mechanism's absence is a `NOT_OBSERVED` impossibility ("what would make it decidable"), including "an out-of-process append-only observer surviving the crash — which is exactly the durable-log/queue class this design does **not** adopt" (lines 277-281).
- §16 lists the mechanism-procurement sentences as **prohibited** (line 708 names Redis/Kafka/Qdrant/ANN/proxy toolchain only to forbid them).

Closest-to-borderline sentences, reported for completeness and quoted exactly (neither is a procurement/implementation specification):

1. "**T7 Vector persistence** — build the simplest arm-local disposable index; measure per-query latency and rebuild time, ≥3 repetitions." (line 513-514) — an instruction to build a *disposable, rebuildable* local index for a falsification arm, no service, no store, no ANN library, no persistence across runs; §10's row still ends "Any adopted index remains a rebuildable projection" (line 515).
2. "| **Cache** | Repeated work over identical idempotency keys exceeding a preregistered share, cache key bound to idempotency key + config digest | Recompute plus rebuildable projections | **NOT justified** |" (line 468) — a key-binding condition, not a cache design.

No leak reaches the "implement or procure" bar. This is a `no leak found` result, not an absence of search: the grep covered Redis/Kafka/Qdrant/LanceDB/durable log/broker/daemon/cache service/vector store/materialize/proxy lifecycle/lease/scheduler/queue across all 779 lines.

---

## 7. BLOCKERS

1. **B-1 — Missing deterministic fault family (transition↔attempt referential divergence).** §4's taxonomy (a)–(l) has no class for a terminal transition whose `attempt_id` resolves to no `attempts[]` row, and nothing in `src/`/`scripts/` validates that foreign key. Observed: `stage_order_decision("inventory", …)` returns `allowed=True` and the CLI admits `inventory` on a manifest with `prepare:SUCCEEDED` and `attempts: []`. This is deterministic, locally injectable, and directly undermines `R-1`/`R-2` and `can_retry`, all of which key on `attempt_id` while the gate that admits work does not.
2. **B-2 — §2.2's universal CLI claim is false.** "Every non-`repeat`, non-`preflight` stage emits `{"status":"NOT_OBSERVED"}` and exits `20`" is falsified: an unmet predecessor yields `{"status":"BLOCKED_PREREQUISITE", "reason":"STAGE_PREDECESSOR"}` / 20 (observed). It also contradicts the design's own §4(a) and §18's internal-consistency PASS.
3. **B-3 — First-stage ordering bypass falsifies §3 row 6 and §4(i).** Because `cli.py:224` skips loading the manifest for `prepare`, (i) `prepare` re-entry with an existing `prepare:SUCCEEDED` row is **not** blocked (observed `NOT_OBSERVED`/20, not `BLOCKED_PREREQUISITE`/`STAGE_HISTORY`), so §3 row 6's restart predicate "requires zero valid transition rows" is not the executable behaviour; and (ii) a truncated/corrupt manifest is **not** rejected for `prepare` (observed), falsifying §4(i)'s "Categorical rejection; rejection is monotone" at the entry stage.
4. **B-4 — §2.3 "Eight digests … are 64-zero placeholders" is falsified.** Exactly **6**; `sandbox.argv_digest` (`5034e67e…`) and `sandbox.mount_policy_digest` (`63640c6d…`) are populated real digests. The erroneous eight-item list is Lane C §1.3, promoted into the design without the byte check §18.1 claims.
5. **B-5 — The preregistration apparatus is self-contradictory on thresholds.** §5 "No threshold may appear in a Gate-2 protocol or report" vs §9.2 `I5`, §9.3 `P5`, §10.1's preregistered thresholds/floors/multiples, §11.1 `M2-1`/`M2-6`, §11.2 `M3-6` and §12's "preregistered numeric contention threshold". As written, `M2-1`/`M3-6` cannot both hold and §18's "Internal consistency … PASS" is falsified. (Blocks §5.5's clean-negative decidability as well.)
6. **B-6 — §5 claims a measurability the frozen records cannot support.** "Recovery latency | seconds (wall) | Difference of recorded ISO-8601 timestamps" is impossible, not merely limited: every attempt/transition timestamp is the constant `1970-01-01T00:00:00Z` (`failure.py:57`, `lifecycle.py:65`, `cli.py:185-186` passes no `now`; only `stages/report.py:60` uses real time, on a different artifact). The stated limit ("no contracted monotonic clock") understates this to a caveat. This also makes §5's "Total wall time … manifest timestamps **and** external time observation, both recorded" misleading as to what the manifest contributes.
7. **B-7 — §0's envelope-hazard sentence is partly false.** "the Gate-2 worktree has no `docs/portfolio/` and no `docs/superpowers/`" — `docs/superpowers/` exists at `082a195` and contains this design; only the executor-amendment file is absent. Rule G2-A1 itself is CONFIRMED and unaffected.

## 8. COMMENTS (non-blocking)

- **C-1 — §4's "Honest unreachability" is over-strong for (b) and (c-live).** Those are labelled `UNREACHABLE` with reason "Needs shim", while the same section authorizes the `PYTHONPATH` shim as the deterministic injection tool. Record them `NOT_YET_HARNESSED`/`UNTESTED_TODAY` rather than `UNREACHABLE`, so a coverage ledger cannot claim them as structurally excluded.
- **C-2 — §4(b) "the only real side-effect boundaries" is CLI-scoped but stated package-wide.** `src/gate0/stages/inventory.py` performs real durable writes (lines 18, 31-35, 47-49, 67) reachable from tests though not from the CLI.
- **C-3 — §5.1(1) "macOS exposes no per-run accounting surface" is over-strong** against the same document's use of BSD `time` max-RSS and post-`wait` child `ru_maxrss`; the supportable claim is "no per-run accounting under admitted concurrency > 1".
- **C-4 — §15 DEP-3 under-reports the serialization loss.** `AttemptRecord.to_dict` drops `error_class` as well as `target_set_digest`, and the design's own retry predicate (§3 row 4, `repeat.py:22`) requires `error_class`. DEP-3 should name both fields.
- **C-5 — internal inconsistency in §2.2 vs §4(a)** (same root cause as B-2) and §18 self-review rows "Internal consistency … PASS" and "Evidence labelling … no child assertion was promoted without controller re-verification" are overstated; §18.1 should record which lane assertions were re-read against bytes and which were not (B-4).

---

## 9. FINAL VERDICT

**CERTIFIED_BLOCKED** — 7 numbered blockers (B-1 … B-7).

Item-1 verdict summary: (a) FALSIFIED as stated (citation lines correct; universal false); (b) CONFIRMED for `run_state.py:70-71`, but the first-stage behaviour is FALSIFIED; (c) CONFIRMED (five-part key, `target_set_digest` excluded) with the added finding that `error_class` also fails to survive `to_dict`; (d) CONFIRMED (exact set); (e) CONFIRMED; (f) CONFIRMED (empty diff, per-file blob equality). Items 2, 3, 5, 6 as tabulated above; item 4 found a genuine missing family (B-1).

The four highest-value defects are B-1 (taxonomy gap that matters for restart/recovery/idempotency), B-3 (first-stage ordering bypass), B-5 (threshold contradiction blocking the preregistration apparatus and the clean negative's decidability) and B-4 (a false observed count promoted unverified). None requires editing the design to *evaluate*: all are correctable in place without touching the shared contract (`c0b665d7…` unchanged, verified), and none is a gate-promotion or mechanism-adoption issue.

**Maturity claim check:** `M1_CONTRACTED` is the correct claimable tier and `M4` is correctly refused. This memo does not promote any gate.
