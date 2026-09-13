# CERT2-B — Generation-2 Blocker-Closure Certification (Gate 2 only)

**Lane:** CERT2-B (independent certifier — adversarial closure of the CERT-3 blockers)
**Mode:** `REVIEW_ONLY` — exactly one written file (this memo). No design edit, no commit, no mutating git, no pytest, no workspace verifier, no network, no installs.
**Date:** 2026-09-13
**Stance:** I attempted to **fail** the remediation. Approval was not assumed at any point.

---

## 0. Mandatory lane preflight tuple (each field verified by a real read-only command)

| Field | Declared | Observed | Command |
| --- | --- | --- | --- |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `git rev-parse --show-toplevel` |
| `branch` | `controller/gate2/portfolio-v1` | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` |
| `base_sha` | `f161b544a44d8b91867ea8f37a95bff0812c2204` | `f161b544a44d8b91867ea8f37a95bff0812c2204` | `git rev-parse HEAD` |
| `head_sha` | `<observed>` | `f161b544a44d8b91867ea8f37a95bff0812c2204` — **equals `base_sha`** | `git rev-parse HEAD` |
| `write_mode` | `REVIEW_ONLY` | `REVIEW_ONLY` | this memo only |
| `allowed_write_paths` | `docs/agent-runs/run-20260913-gate2-wp1/lanes/CERT2-B-blocker-closure.md` | same, created by this lane | `write` |

`head_sha == base_sha` ⇒ preflight **PASSES**; not `BLOCKED`.

Pre-existing working-tree state observed and left untouched: `?? .agents/` and a sibling lane's untracked
`?? docs/agent-runs/run-20260913-gate2-wp1/lanes/CERT2-A-blocker-closure.md`. Both are unrelated to this lane.

### Frozen-target verification (not inherited from prose)

```
$ git hash-object docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md
7edd0a2841a39cce818b99a165c95fccf8ac130f          # == REMEDIATED_DESIGN_BLOB
$ git cat-file -p f161b544:docs/superpowers/specs/...design.md | git hash-object --stdin
7edd0a2841a39cce818b99a165c95fccf8ac130f          # blob at the frozen commit is identical
$ git cat-file -p 082a195:docs/superpowers/specs/...design.md | git hash-object --stdin
433ae434626b17112ad635688c339923a80daa09          # == superseded blob
$ git hash-object docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b          # == SHARED_CONTRACT_BLOB, IMMUTABLE
$ git cat-file -p f161b544:docs/architecture/CANONICAL_CONTRACTS.md | git hash-object --stdin
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b          # unchanged at the frozen revision
```

Remediated design read with `git show f161b544:<path>` → 915 lines (superseded: 779).
Diff scope: `git diff --stat 082a195 f161b544` → design `+262/-75`; plus the three CERT lane memos and the ledger.

Authority re-verified at this revision: `origin/main` = `b7ded2ee…`; `git merge-base f161b544 origin/main` = `2d9981c1…`;
`origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml` blob = `7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c`;
`origin/main:docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md` blob = `24b7e1cf3f75bae8428b420e01bd620a3c353686` — both match the digests newly pinned by rule G2-A1.

All probes were run against the frozen worktree with throwaway fixtures under `/tmp` and the **read-only** CLI
(`PYTHONPATH=src python3 -m gate0.cli …`). Nothing inside the repository was modified except this memo.

---

## 1. Per-item verdict table

| Item | CERT-3 defect | Verdict at `f161b544` | Evidence |
| --- | --- | --- | --- |
| **B-1** | Missing deterministic fault family: transition↔attempt referential divergence | **RESOLVED** | §4 class (m) L235; §4 prose L241–246; DEP-10 L775. Probe re-run: `allowed=True`, CLI admits `inventory`, `attempts[]` unchanged. |
| **B-2** | §2.2 universal `NOT_OBSERVED` claim false | **RESOLVED** | §2.2 L132–133. Probe re-run: admitted → `NOT_OBSERVED`/20; unmet predecessor → `BLOCKED_PREREQUISITE`/`STAGE_PREDECESSOR`/20. |
| **B-3** | First-stage ordering bypass falsified §3 row 6 and §4(i) | **RESOLVED** | §3 row 6 caveat L197; §4(i) L231. Both probes re-run; observed behaviour now matches the stated text. |
| **B-4** | "Eight digests … are 64-zero placeholders" falsified | **RESOLVED** | §2.3 L162–170. Independent re-count: exactly **6**; `argv_digest=5034e67e…`, `mount_policy_digest=63640c6d…` populated. |
| **B-5** | §5 threshold ban contradicted I5/P5/§10.1/M2-1/M2-6/M3-6/§12 | **RESOLVED** (one residual comment, N-C3) | §5 L263–269 rescoped to production-derived thresholds with an explicit experiment-local carve-out naming I5, P5, §10.1, M2-1, M3-6. |
| **B-6** | Recovery latency from recorded ISO-8601 impossible | **RESOLVED** | §5 L282 + §5.1 item 5 L315–318. Citations verified at `failure.py:57`, `lifecycle.py:65`, `cli.py:185-186`. One residual comment (N-C2). |
| **B-7** | §0 "no `docs/portfolio/` and no `docs/superpowers/`" partly false | **RESOLVED** | §0 L31–47 corrected; `docs/superpowers/` present, `docs/portfolio/` absent; G2-A1 now pins both authority blobs by digest. |
| **C-1** | §4 `UNREACHABLE` over-strong for (b) and (c-live) | **RESOLVED** | §4 "Honest unreachability" L248–252 records them `NOT_YET_HARNESSED`. |
| **C-2** | §4(b) "the only real side-effect boundaries" CLI-scoped, stated package-wide | **RESOLVED** | §4(b) L224 now "**CLI-reachable**" plus a parenthetical conceding test-reachable stage-module writes. |
| **C-3** | §5.1(1) "macOS exposes no per-run accounting surface" over-strong | **RESOLVED** | §5.1(1) L295–300 rescoped to the **aggregate** view at concurrency > 1. |
| **C-4** | DEP-3 under-reported the serialization loss | **RESOLVED** | DEP-3 L768 names `target_set_digest`, `error_class` **and** `sealed`. |
| **C-5** | §18/§18.1 overstated verification performed | **RESOLVED** | §18 "Evidence labelling" → `PARTIAL at first commit…`; §18.1 "Scope correction" L839–842. |
| **N-1** | *(new)* §20 asserts a completed second-generation re-certification that had not occurred | **NEW_DEFECT_INTRODUCED — BLOCKER** | §20 L910–912 vs. the co-committed ledger's CERT2-1/2/3 rows = `pending`. See §3. |

Roll-up: **7/7 CERT-3 blockers RESOLVED; 5/5 CERT-3 comments RESOLVED; 1 NEW blocker introduced (N-1).**

---

## 2. Item-by-item closure with quoted remediated text and re-run probes

### B-1 — transition↔attempt referential divergence → **RESOLVED**

Quoted remediated text:

> `| **(m)** *Added* — transition↔attempt referential divergence | The ordering gate versus the `attempts[]` record set | Fixture whose transition rows name an `attempt_id` that resolves to no `attempts[]` row (including an empty `attempts[]`) | The divergence is **detected** as a referential-integrity failure | The ordering gate admits work on a manifest that cannot be reconciled to any attempt — observed this run: `stage_order_decision("inventory", …)` returns `allowed=True` with `attempts: []`; no layer in `src/` or `scripts/` validates the foreign key | **YES — injectable, and currently undetected** |` — **L235**

> `**Added classes (i)–(m)** are included because each is a real failure family … Class (m) is the highest-severity addition: it is injectable today and is currently undetected by any layer, which matters because R-1/R-2 and retry eligibility all key on `attempt_id` while the gate that admits work does not.` — **L241–246**

> `| **DEP-10** | No layer validates that a transition row's `attempt_id` resolves to an `attempts[]` row, so the ordering gate admits work on an unreconcilable manifest (fault class (m)) | Gate 0 | … |` — **L775**

Re-run probe (fixture: single `prepare→SUCCEEDED` transition whose `attempt_id` is a ghost; `attempts: []`):

```
$ python3 /tmp/cert2b/probe/probe_b1_b2_b3.py
B-1  transition<->attempt referential divergence (ghost attempt, attempts: [])
  direct call stage_order_decision('inventory', manifest) -> StageOrderDecision(allowed=True, stage='inventory', predecessor='prepare', reason=None)
  attempts[] = []  transition.attempt_id = attempt_GHOST_does_not_exist
  CLI `inventory` exit = 20 stdout = {"command": "inventory", "evidence_state": "NOT_OBSERVED", "status": "NOT_OBSERVED"}
   attempts[] after = []
```

Independent check that the FK is validated nowhere (the design's load-bearing claim):

```
$ grep -rn "stage_transitions" src/ scripts/ --include=*.py
src/gate0/run_state.py:43:    transitions = manifest.get("stage_transitions")
src/gate0/cli.py:190:    manifest["stage_transitions"] = [*manifest.get("stage_transitions", []), running.to_dict(), terminal.to_dict()]

$ awk 'NR>=315 && NR<=325' src/gate0/contracts/validator.py
    attempts = {a.get("attempt_id") for a in run.get("attempts", []) if isinstance(a, Mapping)}
    sentinels = [e for e in events if e.get("event_type") == "EGRESS_BLOCKED"]
    ...
    if not sentinels or len(sentinel_attempt_ids) != 1 or next(iter(sentinel_attempt_ids)) not in attempts:
        _fail("sentinel attempt is not joined to preflight attempt")
```

The only `attempts[]` join in the frozen validator is the **preflight sentinel** join (`validator.py:315-325`); it never consumes `stage_transitions`. The design's claim is accurate. **RESOLVED.**

### B-2 — §2.2 universal `NOT_OBSERVED` claim → **RESOLVED**

Quoted remediated text:

> `| Every *admitted* non-`repeat`, non-`preflight` stage emits `{"status":"NOT_OBSERVED"}` and exits `20`; no stage body runs | `src/gate0/cli.py:241-242` |` — **L132**
> `| A stage whose predecessor chain is unsatisfied is refused **earlier**, with `{"status":"BLOCKED_PREREQUISITE","reason":"STAGE_PREDECESSOR"}` and exit `20` | `src/gate0/cli.py:230-236`, `src/gate0/run_state.py:72-73`; independently re-observed this run on a fixture with `prepare:SUCCEEDED` only, invoking `embed` |` — **L133**

Re-run probes (both cases demanded by the lane task):

```
$ python3 /tmp/cert2b/probe/matrix.py
§2.2 clean fixture prepare:SUCCEEDED only -> embed (predecessor extract):
   exit=20 {"command": "embed", "predecessor": "extract", "reason": "STAGE_PREDECESSOR", "status": "BLOCKED_PREREQUISITE"}
§2.2 admitted stage: prepare:SUCCEEDED only -> inventory:
   exit=20 {"command": "inventory", "evidence_state": "NOT_OBSERVED", "status": "NOT_OBSERVED"}
```

Both the qualified universal (admitted ⇒ `NOT_OBSERVED`) and the newly-added refused case reproduce exactly as written, including the design's own `embed` fixture and the `reason`/`predecessor` fields. The self-contradiction with §4(a) and §18 raised by CERT-3 is gone. **RESOLVED.**

### B-3 — first-stage ordering bypass → **RESOLVED**

Quoted remediated text:

> `… *Caveat, measured this run:* the CLI never loads the manifest for the first stage, so this guard is **not applied at the CLI boundary** — a first-stage re-invocation returns `NOT_OBSERVED`/`20` rather than `BLOCKED_PREREQUISITE`/`STAGE_HISTORY`. The predicate is true of the function and false of the executable behaviour.` — **L197** (§3 row 6)
> `| For `prepare`, the CLI never loads the manifest, so no ordering guard applies and a corrupt or truncated manifest is **not** rejected at that boundary | `src/gate0/cli.py:223-228`; independently re-observed this run with a truncated manifest and with an existing `prepare:SUCCEEDED` row |` — **L134**
> `| **(i)** … | Truncated JSON, non-object root, missing keys, duplicate transition id, foreign `run_id`, unknown status | Categorical rejection for every stage **after the first**; rejection is monotone there. The first stage is not gated on manifest validity at all (see §3 row 6 caveat) | … |` — **L231**

Re-run probes:

```
$ python3 /tmp/cert2b/probe/probe_b1_b2_b3.py
B-3a  first-stage re-entry with existing history (prepare already SUCCEEDED)
  decision with loaded manifest -> StageOrderDecision(allowed=False, stage='prepare', predecessor=None, reason='STAGE_HISTORY')
  decision with manifest=None (what the CLI actually passes) -> StageOrderDecision(allowed=True, stage='prepare', predecessor=None, reason=None)
  CLI `prepare` exit/output: (20, '{"command": "prepare", "evidence_state": "NOT_OBSERVED", "status": "NOT_OBSERVED"}')

B-3b  truncated manifest at the first stage
  CLI `prepare` exit/output: (20, '{"command": "prepare", "evidence_state": "NOT_OBSERVED", "status": "NOT_OBSERVED"}')
  CLI `inventory` (non-first stage) exit/output: (20, '')
```

Non-first-stage rejection is also categorical and monotone across the whole §4(i) enumeration:

```
$ python3 /tmp/cert2b/probe/matrix.py
§4(i) enum matrix, stage=inventory (non-first), predecessor satisfied:
   truncated JSON               exit=20  (no stdout)
   non-object root              exit=20  (no stdout)
   missing keys (transition)    exit=20  {"command": "inventory", "predecessor": "prepare", "reason": "MALFORMED_TRANSITION", "status": "BLOCKED_PREREQUISITE"}
   duplicate transition id      exit=20  {"command": "inventory", "predecessor": "prepare", "reason": "MALFORMED_TRANSITION", "status": "BLOCKED_PREREQUISITE"}
   foreign run_id               exit=20  {"command": "inventory", "predecessor": "prepare", "reason": "MALFORMED_TRANSITION", "status": "BLOCKED_PREREQUISITE"}
   unknown status               exit=20  {"command": "inventory", "predecessor": "prepare", "reason": "MALFORMED_TRANSITION", "status": "BLOCKED_PREREQUISITE"}
   clean (control)              exit=20  {"command": "inventory", "evidence_state": "NOT_OBSERVED", "status": "NOT_OBSERVED"}
```

The remediated design now asserts exactly the observed behaviour: the restart predicate is true of the function
(`manifest=None` path) and false of the CLI; rejection is categorical **only after the first stage**.
The residual code-level bypass is disclosed, not concealed, and is no longer asserted as a guard. **RESOLVED.**

*Note (not a blocker):* the bypass itself is still not parked as its own `DEP` entry (DEP-10 covers only the FK gap).
Because the design is a design artifact whose defect was the false claim, disclosure is sufficient for closure.

### B-4 — placeholder digest count → **RESOLVED**

Quoted remediated text:

> `- **Six** digests in the frozen config are 64-zero placeholders (`corpus.source_manifest_digest`, `model.processor_digest`, `policy.egress_manifest_digest`, `sandbox.bwrap_digest`, `sandbox.interpreter_digest`, `blinding.blind_mapping_digest`). `sandbox.argv_digest` and `sandbox.mount_policy_digest` are **populated real digests**, not placeholders. … *(Correction record: the discovery-lane memo that this claim came from said "eight" and named two populated digests as placeholders. The controller re-counted the frozen config during the certification wave and corrected it; see §20.)*` — **L162–170**

Independent re-count by structured walk and by raw regex:

```
$ python3 -c "… walk(config/gate0/default.json) …"
total 64-zero placeholders: 6
   corpus.source_manifest_digest
   model.processor_digest
   policy.egress_manifest_digest
   sandbox.bwrap_digest
   sandbox.interpreter_digest
   blinding.blind_mapping_digest

argv_digest= 5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e
mount_policy_digest= 63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739

$ grep -o '0\{64\}' config/gate0/default.json | wc -l
       6
```

Count, field list, and both populated digests match the remediated text character-for-character. **RESOLVED.**

### B-5 — threshold ban vs. the preregistration apparatus → **RESOLVED**

Quoted remediated text:

> `- **Production-derived** thresholds are forbidden in every Gate-2 protocol and report — no latency, throughput, memory, or cost target derived from production expectation, product requirement, vendor claim, public benchmark, or intuition. This is **not** a ban on preregistered experiment-local bounds: `I5`, `P5`, the §10.1 pass/fail limbs, `M2-1` and `M3-6` all *require* numeric bounds. Such bounds must be declared experiment-local and reversible, must be frozen before the run that tests them, and must never be reused as, promoted to, or read as production targets.` — **L263–269**

The universal ban (`No threshold may appear in a Gate-2 protocol or report`, superseded L242) is gone; every item
CERT-3 named as contradicted is now either explicitly permitted (`I5` L432, `P5` L447, §10.1 L555–596, `M2-1` L612,
`M3-6` L652, §12 L683) or is not a threshold at all (`M2-6` L624–627 is the dependency-scan clause, which the
remediation instead gave a concrete scan pattern). The preregistration apparatus is now satisfiable, so the blocker's
load-bearing consequence ("unsatisfiable") no longer holds. **RESOLVED**, with residual comment **N-C3** (§4 below).

### B-6 — recovery latency from recorded timestamps → **RESOLVED**

Quoted remediated text:

> `| Recovery latency | seconds (wall) | Difference of recorded ISO-8601 timestamps | `NOT_RELIABLY_MEASURABLE` — structurally impossible, not merely limited: every attempt and transition timestamp in the frozen code is the constant default `1970-01-01T00:00:00Z` (`src/gate0/failure.py:57`, `src/gate0/stages/lifecycle.py:65`), and the `repeat` path calls the transition builder without a `now` (`src/gate0/cli.py:185-186`). Only report generation uses real time, on a different artifact. See §5.1 item 5 |` — **L282**
> `5. **Recovery latency and manifest-derived wall time — NOT_RELIABLY_MEASURABLE.** …` — **L315–318**

Citation verification at the frozen revision:

```
$ awk 'NR>=55 && NR<=59' src/gate0/failure.py
57:     started_at: str = "1970-01-01T00:00:00Z"
58:     ended_at: str | None = None

$ awk 'NR>=65 && NR<=65' src/gate0/stages/lifecycle.py
65: def advance_stage(… *, policy_decision_id: str | None = None, failure_event_ids: tuple[str, ...] = (), now: str = "1970-01-01T00:00:00Z") -> StageTransitionRecord:

$ awk 'NR>=185 && NR<=186' src/gate0/cli.py
185:        running = advance_stage(args.run_id, attempt.attempt_id, "repeat", "PLANNED", "RUNNING", digest, config_digest)
186:        terminal = advance_stage(args.run_id, attempt.attempt_id, "repeat", "RUNNING", "SUCCEEDED", digest, config_digest)
```

Every cited line is exact; `advance_stage` is called with no `now`, so the epoch default is persisted. The
`MEASURABLE_WITH_STATED_LIMITS` cell that CERT-3 falsified is gone, and the "Total wall time" row no longer treats
manifest timestamps as a clock. **RESOLVED**, with residual comment **N-C2** (§4 below).

### B-7 — §0 envelope-hazard sentence → **RESOLVED**

Quoted remediated text:

> `Consequently the Gate-2 worktree has **no `docs/portfolio/` directory**, and its `docs/superpowers/` tree does not contain the executor amendment — the resource policy and the executor amendment this Gate must obey exist only on `origin/main`.` — **L33–35**

Verification at the frozen revision:

```
$ git ls-tree -r --name-only f161b544 -- docs/portfolio
(empty)
$ git ls-tree -r --name-only f161b544 -- docs/superpowers
docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md
```

`docs/portfolio/` is absent; `docs/superpowers/` exists but contains only this design — so the corrected sentence is
true in both halves, and the self-refuting "no `docs/superpowers/`" claim is removed. The associated rule G2-A1 is
also strengthened from a moving-ref binding to **exact digest** binding, and both new digests verify:

```
$ git rev-parse origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml
7ab1a2937bb4bad62e2f8dd1fab2df249e46ca1c
$ git rev-parse origin/main:docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md
24b7e1cf3f75bae8428b420e01bd620a3c353686
```

**RESOLVED.** (This also closes CERT-1's non-blocking comment 6, which the G2-A1 rewrite addresses.)

### C-1 … C-5 — CERT-3 non-blocking comments

| Comment | Quoted remediated text | Verdict |
| --- | --- | --- |
| **C-1** | `Classes (d), (g-rebuild) and (l) are **structurally unreachable** today … Classes (b) and (c-live) are **`NOT_YET_HARNESSED`** — reachable in principle via the declared `PYTHONPATH` shim, but no harness exists yet; they must not be recorded as structurally excluded, and must never be scored as passing.` — **L248–252** | **RESOLVED** |
| **C-2** | `The only **CLI-reachable** in-process side-effect boundaries: the paired boundary publish, the `repeat` publish, the `preflight` binding. (Some stage modules also perform durable writes and are reachable from tests, though not from the CLI.)` — **L224** | **RESOLVED** |
| **C-3** | `no per-run aggregate accounting surface is available under admitted concurrency > 1 on this host (macOS exposes no cgroup-equivalent per-run controller) … Per-process accounting (max RSS, CPU) *is* available and is used in §5; what is unavailable is the **aggregate** view across concurrent executions.` — **L295–300** | **RESOLVED** |
| **C-4** | `attempt serialization drops **both** `target_set_digest` and `error_class` (along with `sealed`); there is no deserialization path.` — **L768** | **RESOLVED** |
| **C-5** | `**Evidence labelling** | **PARTIAL at first commit, corrected in remediation.** … the first committed revision promoted one child-lane assertion **without** the byte re-verification §18.1 claimed: the placeholder-digest count ("eight" instead of six).` — **L833**; `**Scope correction.** The first committed revision of §18.1 overstated this list: it claimed re-verification of items that had not in fact been re-counted.` — **L839–842** | **RESOLVED** (residual note N-C4) |

C-2's concession is independently true: `src/gate0/stages/inventory.py` performs durable writes at lines 18
(`mkdir`), 31–33 (`write_bytes`), 35 (`mkdir`), 47 (`unlink`), 49 and 67 (`write_bytes`) — reachable from tests, not
from the CLI. C-4's widened list is also true: `AttemptRecord.to_dict()` emits neither `error_class`,
`target_set_digest`, nor `sealed`.

---

## 3. The new defect: §20 misstates what happened in generation 1 — **BLOCKER N-1**

**N-1 — §20 claims a completed second-generation re-certification that had not occurred at the frozen revision.**

Quoted remediated text (§20, "Certification and remediation record"):

> `The corrected revision was re-certified by a second certification generation before this design was reported as ready for architecture review. No blocker resolution required a shared-contract change; the contract blob remained `c0b665d7…` throughout.` — **L910–912**

The same commit's own ledger (`docs/agent-runs/run-20260913-gate2-wp1/ledger.md`) records that re-certification as
**not started**:

```
$ git show f161b544:docs/agent-runs/run-20260913-gate2-wp1/ledger.md | sed -n '56,58p'
| CERT2-1 | (see §9) | one-shot | Generation-2 re-certification | pending | pending | pending |
| CERT2-2 | (see §9) | one-shot | Generation-2 re-certification | pending | pending | pending |
| CERT2-3 | (see §9) | one-shot | Generation-2 re-certification | pending | pending | pending |

$ git ls-tree -r --name-only f161b544 docs/agent-runs/run-20260913-gate2-wp1/lanes/
… A-…, B-…, C-…, CERT-1-…, CERT-2-…, CERT-3-…, D-…, E-…        # no CERT2-* memo exists
```

Additionally, the remediation commit's own message (`git log -1 --format=%B f161b544`) records only that the union
of generation-1 blockers "was resolved … in one remediation pass"; it makes **no** claim that a second generation
ran. §20 therefore adds a claim that neither the commit message nor the ledger supports, and that the ledger
explicitly contradicts.

**Why this is a blocker, not a nit.** §20 is part of the certified artifact (blob `7edd0a28…`). A reader of the
frozen revision — the architecture reviewer the artifact is addressed to — is told as completed fact that an
independent second-generation re-certification already cleared the revision. In truth, the revision is being
re-certified *now* (this memo is part of that generation), and at freeze the process had not begun. That is the same
defect class that generation 1 blocked on: a load-bearing status claim promoted into the design without the byte-
or record-level verification it asserts (cf. CERT-2 BLOCKER-1, CERT-3 B-4, and §18's own new "PARTIAL" admission).
It is material precisely because it is a claim about the *independence* of the verification of the frozen bytes.

It is also self-undermining in a second way: §20's closing line — `**Unresolved at freeze:** nothing that blocks
architecture review.` (L914) — presents a re-certification-cleared artifact while the same commit records the
re-certification as `pending`.

*Scope note:* the rest of §20 **is** accurate. Verified against the memos: CERT-1 = `CERTIFIED_PASS_WITH_COMMENTS`,
0 blockers, 6 comments (L6, L194–196 of the CERT-1 memo); CERT-2 = `CERTIFIED_BLOCKED`, 6 blockers; CERT-3 =
`CERTIFIED_BLOCKED`, 7 blockers (CERT-3 §7, §9). All 13 generation-1 blockers are individually traceable to one of
§20's 13 correction bullets (CERT-3 B-1…B-7 → items 3, 2, 2, 1, 4, 5, 12; CERT-2 BLOCKER-1…6 → items 1, 5, 6, 4, 8, 7),
and the "contract blob remained `c0b665d7…`" claim is true at both revisions. **One sentence, not the record, is
false — but that sentence is a completion claim, and it is the only thing standing between "remediated" and
"independently re-certified".**

### Explicit answer to the mandated question

> Does the remediation's new §20 certification record accurately describe what actually happened in generation 1,
> or does it misstate it?

**It misstates it.** The generation-1 portion (the three-certifier table, all 13 blockers, the 13 corrections, the
contract-blob non-mutation) is accurate and command-verified. But §20 additionally asserts at L910–912 that
`The corrected revision was re-certified by a second certification generation before this design was reported as
ready for architecture review` — a past-tense completion claim for a process that, at `f161b544`, the co-committed
ledger records as `pending`, for which no memo exists, and which is in fact executing now. §20 also carries that
false status into its closing line (`nothing that blocks architecture review`, L914). **Misstatement confirmed.**

---

## 4. Additional non-blocking comments raised by this lane (new)

- **N-C2 — §5's "Only report generation uses real time, on a different artifact" is over-broad.** It is true that no
  attempt/transition record carries wall time, but real time is also read at `src/gate0/contracts/validator.py:213`
  (`… <= datetime.now(timezone.utc)` for policy-expiry evaluation). That is not report generation. The honest bound
  is "no attempt or transition record carries a clock; only report generation *stamps* one". The classification
  (`NOT_RELIABLY_MEASURABLE`) is unaffected.
- **N-C3 — residual tension on the contention limb.** §5 L267 makes `I5`'s preregistered numeric bounds (which
  explicitly include "contention", L432) permissible, while DEP-7 L772 ("Gate 2 must not invent one"), §13.2
  ("Declare a numeric contention bound inside Gate 2" — rejected) and AR-4 L814 still treat a numeric contention
  bound as a governance decision Gate 2 may not make. A coherent reading exists (policy-level governance numeric vs.
  experiment-local bound), but the two are not reconciled in text. Non-blocking because it does not make the
  apparatus unsatisfiable.
- **N-C4 — §18's unchanged blanket row.** The diff corrected the "Evidence labelling" row but left
  `**Internal consistency** — no section contradicts another | PASS` (L829) unamended, while two rows above
  (N-C2/N-C3) are over-broad. Low severity, but the row's title is a universal claim. Relatedly, §18 L833's
  "Four other child claims were re-counted and corrected in the same pass" is unenumerated; CERT-3's promotion audit
  concluded that exactly **one** promoted lane assertion (Lane C §1.3 → §2.3) was wrong, so the count of four
  "child claims" is not traceable to a named list.
- **N-C5 — §20's correction list omits the remediated CERT-3 comments.** §20 item 13 covers C-5 and item 5 covers
  C-4, but the C-1/C-2/C-3 text changes (L248–252, L224, L295–300) are not mentioned even though §20's header
  claims the record of "[c]orrections applied". Cosmetic completeness gap.

**Not a defect found:** the six CERT-1 non-blocking comments were also all addressed in the remediation
(T2 hit-rate floor removed L566–568; §3 row 13 "eligible" qualifier added L204; §16 Gate-1 row added L789;
G2-A1 digest pinning L41–47; §3 row 4 authority split L195; T9 synthetic-fixture bound L593–594) even though §20
does not list them.

---

## 5. Final verdict

**CERTIFIED_BLOCKED**

- **RESOLVED:** all seven CERT-3 blockers **B-1 … B-7**.
- **RESOLVED:** all five CERT-3 non-blocking comments **C-1 … C-5**.
- **NEW blocker (1):** **N-1** — §20 L910–912 asserts a completed generation-2 re-certification that the
  co-committed ledger records as `pending` at the frozen revision, and carries that status into §20's closing
  "nothing that blocks architecture review" claim. Blob `7edd0a28…` therefore misstates the verification status of
  its own bytes. Remedy is textual and one-sentence: state the re-certification as pending/conditional, or re-freeze
  §20 after this generation's verdicts are recorded.
- **No unresolved CERT-3 blocker remains**; no shared-contract change is required (`c0b665d7…` unchanged at
  `f161b544`); no gate promoted; no mechanism adopted.

*(This lane promotes no gate. Maturity remains `M1_CONTRACTED`; the reliability/scale deficit remains `NOT_OBSERVED`.)*
