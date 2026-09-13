# CERT-2 — Independent Certification: Evidence Classes, Falsifiability, Threshold Discipline

**Lane:** CERT-2 (adversarial certifier — the job is to fail the artifact, not to ratify it)
**Run:** `run-20260913-gate2-wp1`
**Agent id:** `3e1f610d-0faa-4fae-b390-276b736ce0b1` (per controller ledger row `CERT-2`)
**Write mode:** `REVIEW_ONLY` — this memo is the only file written by this lane
**Certification scope:** evidence-class correctness; evidence-strength inflation; falsifiability of
the §9 decision procedure; threshold discipline; measurement honesty (§5); exit-criteria
decidability (§11). Adversarial; every verdict below is grounded in a re-run read-only command or a
quoted byte.

---

## 0. Mandatory lane preflight tuple

| Field | Verified value | Verification command / result |
| --- | --- | --- |
| `repository_root` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `git rev-parse --show-toplevel` → same path |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` | `pwd` → same path |
| `branch` | `controller/gate2/portfolio-v1` | `git rev-parse --abbrev-ref HEAD` → `controller/gate2/portfolio-v1` |
| `base_sha` | `082a195e648f8fa6f1fdcf01ef8434139fa9c49d` | declared frozen target |
| `head_sha` (observed) | `082a195e648f8fa6f1fdcf01ef8434139fa9c49d` | `git rev-parse HEAD` → identical to `base_sha`; **head_sha == base_sha, proceed** |
| `write_mode` | `REVIEW_ONLY` | no mutating git, no pytest, no verifier run, no installs, no network |
| `allowed_write_paths` | `docs/agent-runs/run-20260913-gate2-wp1/lanes/CERT-2-evidence-falsifiability.md` | this file only |

**Frozen-target integrity (independently re-derived, not inherited from prose):**

- `git cat-file -t 082a195e…` → `commit`
- `git show 082a195e…:<CERTIFIED_DESIGN_PATH> | git hash-object --stdin` →
  `433ae434626b17112ad635688c339923a80daa09` = `CERTIFIED_DESIGN_BLOB` ✅
- `git rev-parse 082a195e…:docs/superpowers/specs/2026-09-13-…-design.md` →
  `433ae434626b17112ad635688c339923a80daa09` ✅
- `git rev-parse origin/main` → `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` = `CANONICAL_AUTHORITY_SHA` ✅
- `git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md` → `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
  and the same at `origin/main` = `SHARED_CONTRACT_BLOB` ✅ (immutable; unchanged by this lane)
- Design size: `779` lines.

**Workspace-state note (not authored by this lane).** Preflight `git status --porcelain` initially
showed only `?? .agents/`. During the lane a parent-controller edit appeared:
` M docs/agent-runs/run-20260913-gate2-wp1/ledger.md` (+52/−12, mtime `2026-09-13T21:54:59`),
whose content is the controller's own ledger update (lane dispositions + `CERT-1/2/3` rows). This
lane issued only read-only commands and did not write it. Recorded so the final head-state is not
misattributed.

---

## 1. Independent probe results (raw, re-run this lane)

```text
$ python3 -VV ; command -v python3
Python 3.14.7 (main, Aug  5 2026, 10:29:49) [Clang 21.0.0 (clang-2100.1.1.101)]
/opt/homebrew/bin/python3

$ ls -la /usr/bin/python3.11 ; ls -la /usr/bin/bwrap
ls: /usr/bin/python3.11: No such file or directory
ls: /usr/bin/bwrap: No such file or directory

$ command -v ffmpeg ; command -v ffprobe ; ffmpeg -version | head -1
/opt/homebrew/bin/ffmpeg
/opt/homebrew/bin/ffprobe
ffmpeg version 9.0.1 Copyright (c) 2000-2026 the FFmpeg developers

$ grep -n pytest requirements/gate0.lock
2:pytest==8.3.3
$ python3 -c "import pytest"
ModuleNotFoundError: No module named 'pytest'

$ sysctl -n hw.ncpu hw.memsize
15
25769803776
$ df -k /
/dev/disk3s1s1 971298980 12342136 466130992  3% /     (971298980 KiB = 926 GiB total; 466130992 KiB = 444 GiB avail)

$ git rev-parse origin/main
b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4
$ git diff --quiet HEAD origin/main -- src/ schemas/ tests/ config/ requirements/ scripts/ && echo IDENTICAL
IDENTICAL                                   # exit 0; empty diff --stat

$ git rev-parse HEAD:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
$ git rev-parse origin/main:docs/architecture/CANONICAL_CONTRACTS.md
c0b665d70b311dd98b7ff9f4f564b2d5750ed17b

$ # non-repeat / non-preflight stage behaviour (cli.py:241-242), read-only, writes nothing:
$ PYTHONPATH=src python3 -m gate0.cli prepare --run /tmp/g2probe/run-x \
    --config config/gate0/default.json --input-root inputs --output-root /tmp/g2probe --run-id run-x
{"command": "prepare", "evidence_state": "NOT_OBSERVED", "status": "NOT_OBSERVED"}
exit=20
$ ls -la /tmp/g2probe
ls: /tmp/g2probe: No such file or directory      # no artifact was created

$ PYTHONPATH=src python3 -m gate0.cli extract --run /tmp/g2probe/run-x \
    --config config/gate0/default.json --input-root inputs --output-root /tmp/g2probe --run-id run-x
(no stdout)  exit=20                              # ordering gate -> BLOCKED_PREREQUISITE

$ # 64-hex digest census in the frozen config (config/gate0/default.json):
$ python3 -c "<walk config, regex [0-9a-f]{64}>"
total 64-hex digests: 8 ; all-zero: 6
  ZERO /corpus/source_manifest_digest
  ZERO /model/processor_digest
  ZERO /policy/egress_manifest_digest
  ZERO /sandbox/bwrap_digest
  ZERO /sandbox/interpreter_digest
  ZERO /blinding/blind_mapping_digest
  REAL /sandbox/argv_digest        = 5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e
  REAL /sandbox/mount_policy_digest= 63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739

$ grep -n "seed\|concurrency\|repetition\|\"warm\"\|\"cold\"\|timeout\|deadline" config/gate0/default.json
(no output)                                       # TRUE: none declared
$ grep -n "seed\|concurrency\|repetition\|elapsed\|duration\|throughput" schemas/gate0/run_manifest.json
(no output)                                       # TRUE: none declared
$ python3 -c "<load schemas/gate0/run_manifest.json>"
$defs['at'] = {'type': 'string', 'format': 'date-time'}   # TRUE: only date-time, no sub-second

$ sed -n '25p' src/gate0/repeat.py
_RUNTIME_ONLY = frozenset({"runtime", "host", "rss", "timing", "timing_ms", "thermal", "temperature"})
$ sed -n '70,71p' src/gate0/failure.py
    def to_dict(self) -> dict[str, Any]:
        return {"attempt_id": …, "retry_of": …, "tool_environment_digest": …}   # target_set_digest ABSENT

$ git rev-list --count origin/main..89ae0cf5c1feaaecc7b59434860d7f6f6e11f460   -> 2
$ git rev-list --count origin/main..082a195e648f8fa6f1fdcf01ef8434139fa9c49d   -> 3
$ git merge-base HEAD origin/main -> 2d9981c1de62b77df6b095aadbc72439a86356a3
$ git ls-tree -r --name-only 89ae0cf… -- docs/superpowers -> (empty)
$ git ls-tree -r --name-only 89ae0cf… -- docs/portfolio    -> (empty)
$ git grep -n max_concurrent_without_new_measurement origin/main
origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml:11:  max_concurrent_without_new_measurement: 1
origin/main:docs/portfolio/portfolio-v1/resource-policy-v2.yaml:14:  max_concurrent_without_new_measurement: 1

$ /usr/bin/time -l true   -> "0.00 real 0.00 user 0.00 sys" + "1261568 maximum resident set size"  (bytes; 2-dp)
```

---

## 2. Item-by-item verdicts

### ITEM 1 — EVIDENCE-CLASS CORRECTNESS — **BLOCKER**

**Claim-by-claim re-run of the `MEASURED` table (design L341–L353):**

| # | Design claim (line) | Independent result | Verdict |
| --- | --- | --- | --- |
| 1 | Executing interpreter `Python 3.14.7` (L345) | `python3 -VV` → `Python 3.14.7` | **TRUE** |
| 2 | Test framework in declared lock "Not installed for that interpreter" (L346) | `requirements/gate0.lock:2 → pytest==8.3.3`; `python3 -c "import pytest"` → `ModuleNotFoundError` on 3.14.7 | **TRUE** |
| 3 | Declared Gate-0 interpreter `/usr/bin/python3.11` ABSENT (L347) | `ls` → No such file or directory | **TRUE** |
| 4 | Declared Gate-0 sandbox `/usr/bin/bwrap` ABSENT (L348) | `ls` → No such file or directory | **TRUE** |
| 5 | `ffmpeg`/`ffprobe` PRESENT (L349) | both resolve under `/opt/homebrew/bin`, ffmpeg 9.0.1 | **TRUE** |
| 6 | `15 CPUs; 25,769,803,776 bytes RAM` (L350) | `hw.ncpu=15`, `hw.memsize=25769803776` | **TRUE** |
| 7 | `926 GiB total, 444 GiB available` (L351) | `df -k /` → 971298980 KiB / 466130992 KiB | **TRUE** |
| 8 | `src/ schemas/ tests/ config/ requirements/ scripts/` byte-identical vs `origin/main` (L352) | `git diff --quiet … && echo IDENTICAL` → `IDENTICAL` | **TRUE** |
| 9 | Non-`repeat`/`preflight` stages "emit `NOT_OBSERVED`, exit `20`" (L353) | `prepare` reproduced verbatim: `{"status":"NOT_OBSERVED"}` + `exit=20`, no artifact written. Precision note: only a stage whose ordering decision is `allowed` reaches L241; an unmet predecessor returns `BLOCKED_PREREQUISITE` at the same exit 20 (`inventory` probe). The exit-20/no-stage-body content of the claim holds | **TRUE (with precision note)** |

No enumerated `MEASURED` claim is FALSE or NOT_REPRODUCIBLE. §8 also correctly refuses to promote
structural inference: L355–L358 label the contradiction register C-1…C-11, the class-(d) deadlock,
the class-(g) degeneracy and the class-(c)/(h) publish-window shapes as `EDITORIAL_INFERENCE`
"derived from reading bytes — they are **not** `MEASURED` runtime behaviour." I confirmed the
class-(d) deadlock is genuinely structural, not measured: `src/gate0/run_state.py:71` returns
`STAGE_REENTRY` for **any** terminal status (`_TERMINAL_STATUSES = {SUCCEEDED, PARTIAL, FAILED,
CANCELLED, BLOCKED}`), and no non-`repeat` path can write a transition (`advance_stage` is called
only at `src/gate0/cli.py:185-186`). So no structural inference is presented as `MEASURED` inside
§8. §2.3's environment claims (L159–L162) also re-verify TRUE: the declared runtime/sandbox paths
are absent, and `scripts/verify-gate0.py:157` prints `result.python_version`, which
`src/gate0/config.py:165` sources from `data["runtime"]["python_version"]` — config, not the
executing interpreter.

**BLOCKER-1 — a false structural fact was promoted from a child lane while the design asserts
lane findings were re-verified against bytes.** Design L155–L156:

> "Eight digests in the frozen config are 64-zero placeholders. A run over placeholder identity
> digests is a **template**, not a valid measurement."

Measured: the frozen config contains **8** 64-hex digest fields, of which **6** are 64-zero
(`source_manifest_digest`, `processor_digest`, `egress_manifest_digest`, `bwrap_digest`,
`interpreter_digest`, `blind_mapping_digest`). The other two are real hashes and are named in the
same design sentence's source: Lane C
`docs/agent-runs/run-20260913-gate2-wp1/lanes/C-capacity-measurement-protocol.md:124` lists the
"eight" as including `sandbox.argv_digest` (= `5034e67e…`) and `sandbox.mount_policy_digest`
(= `63640c6d…`) — neither is zero. The number `8` was copied from the child lane and asserted as a
byte-observed fact. That directly falsifies §0 L55–L56 ("their findings were **independently
re-verified by the controller against the bytes** before any were promoted into this design (§18)")
and §18.1 L751–L760 (which enumerates the re-verification set and does not cover this claim). The
error is one word to fix, but it is a false claim about the frozen artifact produced by the exact
control the design claims is airtight — so it is certifiable as a blocker, not a nit.

*Also recorded (non-blocking, precision):* §0 L32–L33 "the controller branch carries **2** commits
absent from `origin/main`" is TRUE at its stated anchor `89ae0cf` (`rev-list --count` = 2) but is
**3** at the certified SHA; likewise "the Gate-2 worktree has no … `docs/superpowers/`" is TRUE at
`89ae0cf` (empty `ls-tree`) but the certified commit itself creates that path. Neither is false
relative to the declared anchor.

### ITEM 2 — EVIDENCE-STRENGTH INFLATION — **PASS** (with two scoped comments)

- The five approved classes are stated exactly and separately at L336–L337, matching `AGENTS.md`
  §6; `NOT_OBSERVED` is declared "an availability/status marker, never a class" (L337) and is
  headed "**(availability status, no evidence class)**" at L360. I traced every `NOT_OBSERVED`
  occurrence (L29, L89–L90, L281, L337, L360–L367, L645, L665, L670–L671): each is a status of a
  claim, a deficit, or an emitted CLI value — **never** a sixth evidence class.
- §8's anti-inflation rules (L369–L373) correctly refuse: design rationale as `MEASURED`; synthetic
  results generalised to the archive; config attestation as runtime attestation; unplanned
  observations as evidence of need.
- No synthetic expectation, documentation citation, or child-lane assertion is labelled `MEASURED`.
  §2.2 (L130) cites `origin/main:docs/gate0/implementation-receipt.md` as evidence of what the
  receipt records `NOT_OBSERVED` — a citation, not a measurement claim. §10's "The evidence class
  is `MEASURED` throughout" (L460) is a *condition on future* justifying evidence, immediately
  qualified by "**No mechanism in this table is justified today**" (L463).
- Comment (2-a): §2.3's config/schema bullets (L147–L158) are structural inference but are **not
  enumerated** in §8's inference paragraph (L355–L358), which names only the register and classes
  (c)/(d)/(g)/(h). The claim that turned out false (BLOCKER-1) sits in exactly that unenumerated gap.
- Comment (2-b): §4's "Reachable today?" column (L209–L220) is structural inference for
  (a),(e),(f),(i),(j),(k) as well; only (c)/(d)/(g)/(h) appear in §8's inference list. None is
  claimed `MEASURED`, so this is a labelling-completeness gap, not inflation.

### ITEM 3 — FALSIFIABILITY OF THE DECISION PROCEDURE — **BLOCKER**

**(a) Does an observation terminate every branch? — NO (blocker).** §9.5's `T1`–`T8` each carry a
meaning and consequence, and §9.4's `S0`–`S9` each have an output. But `S0` is defined as
"verify freeze digest and `P1`–`P8`" (L420), and §9.3 states its own semantics:

> "### 9.3 Required preconditions — failure blocks the *run*, not the conclusion" (L402)

Eight preconditions exist (L404–L416), yet the branch table maps exactly one of them: `T2
RUN_INVALID_POLICY_OR_IDENTITY` covers policy/identity, i.e. `P4`, and `T3 PROTOCOL_INVALID`
covers "Coverage/binding/evidence-shape defect". `P1` (simplest configuration), `P2` (workload
authorized), `P3` (protocol determinism), `P5` (thresholds frozen), `P6` (upstream dependency set
frozen), `P7` (deterministic producer), `P8` (concurrency within bound) have **no terminal branch
and no S9 disposition**. `P6` is additionally declared "**currently unsatisfied**" (L412). So the
procedure as written can halt at its first step in a state the branch table cannot name — an
observation with no terminal branch. This fails the "falsifiable procedure" requirement
independently of any run.

**(b) Is `T1` reachable in principle and uncontradicted? — YES.** L79–L80 declares the negative
legitimate and not a reason to widen the workload; L431 closes "All mechanism branches … for this
workload/protocol/config"; §9.6 (L440–L444) makes the clean negative a required capability; §11.2
`M3-2` (L563–L565) requires `T1 NO_DEFICIT_OBSERVED` be exercised end-to-end "proving the negative
path is reachable, not merely declared". No section contradicts it. `T1` is unreachable *today*
only because `B0` is not executable (§2.2, L120–L139) — a declared precondition, not a
contradiction.

**(c) Can a branch be reinterpreted to keep a mechanism alive after a clean negative? —
Comment (3-c).** `T1`'s consequence is scoped "for this workload/protocol/config" (L431), and §9.5
explicitly allows re-preregistration after `T3` ("correct and re-preregister", L433) and `T5`
("sharpen the protocol", L435). Nothing forbids re-scoping to a different workload/protocol to
revive the same mechanism; the mitigations are §1 L80 and §6 L300–L302 ("A workload whose shape
could not occur under the authorized workload is a rigged-baseline mode"). Adequately but not
airtight-ly guarded; this compounds BLOCKER-5.

**(d) Any terminal branch unreachable or self-contradictory? — No `T`-branch defect; the defect is
the missing `S0` branch (blocker above).** All of `T1`–`T8` are satisfiable in principle;
`T6 NO_MECHANISM_MAPPED` and `T7 INSUFFICIENT_OBSERVABILITY` are reachable. Noted: §9.3's title
("failure blocks the *run*, not the conclusion") is itself unrepresented in §9.5 — the run can be
blocked without producing any of the eight dispositions.

**(e) Is the §9.6 meta-guard checkable by a certifier before the first run? — YES in principle,
but it is wired to nothing (Comment 3-e).** L442–L444: "This capability must be stated in the
protocol artifact and checked by an independent certifier **before** the first run." A certifier can
read the protocol artifact and test whether its decision rule admits `T1`; the requirement is
executable. However neither `I1`–`I10` (L389–L400) carries a meta-guard field, nor does any
`M2-1…M2-8` / `M3-1…M3-8` criterion mention §9.6, so the mandated pre-run check has no decidable
exit criterion or artifact slot.

### ITEM 4 — THRESHOLD DISCIPLINE — **BLOCKER**

**No production SLA is invented (verified).** Exhaustive grep for `SLA|p99|p95|availability|target|
budget|threshold` finds only: prohibitions (L242–L243, L535, L574), preregistration mechanics
(L395, L410), and per-experiment placeholders ("a preregistered threshold", L510, L514, L522) — no
numeric latency/throughput/memory/cost/availability target anywhere. **No Gate-0 retrieval
diagnostic is reused or scaled:** `20/24`, `5/24`, `3/6` occur only at L245–L246 (must never be
reused/scaled/reinterpreted as capacity thresholds) and L642 (rejected-alternative row). Both
checks PASS.

**BLOCKER-4 — the artifact's threshold rule contradicts itself.** L242, under the rules governing
the whole §5 table:

> "No threshold may appear in a Gate-2 protocol or report, and **production SLA numbers are
> forbidden**"

against the same design's own mandates:

- `I5` "Preregistered numeric bounds (deficit, deadline, contention, amplification)" (L395);
- `P5` "All thresholds are numeric and frozen; never edited inside a run" (L410);
- `M2-1` "a validator exits `0` on it and non-zero on a fixture with a **missing threshold** or
  digest" (L540–L542);
- `M3-6` "**Every threshold is numeric** and non-placeholder; the placeholder scan still passes"
  (L571).

A later protocol author can cite L242 to omit the numeric bound that `I5`/`P5` require, or cite
`I5` to include one L242 forbids. Because the no-invented-threshold guarantee is enforced by
preregistration, this contradiction makes the guarantee itself undecidable at the artifact level —
and it falsifies §18's "Internal consistency … PASS" (L743).

**BLOCKER-5 — §9.7 is insufficient to prevent post-hoc threshold selection across repeated
preregistrations.** L446–L452 requires each comparison be "preregistered **before** the run that
tests it" with a timestamp earlier than the run, and `I10` freezes `I1`–`I9` "**before** the first
attempt" (L400). That closes within-run selection. It does **not** close across-run selection:
`T3` (L433) says "correct and re-preregister", `T5` (L435) says "sharpen the protocol", `T4` (L434)
implies re-running until reproduction — with **no** limit on the number of preregistrations, no
supersession lineage, and no requirement to disclose previously frozen bounds. Each new threshold
is still "timestamped earlier than" its own run, so a mechanism can be pursued by iterating bounds
until a crossing appears, then claimed at `T8`. `M2-1/M2-2` (L540–L544) validate field presence and
placeholders, not supersession. The `T1` qualifier "for this workload/protocol/config" (L431) is the
same loophole's second door (Comment 3-c). §9.7 is therefore not sufficient as written.

### ITEM 5 — MEASUREMENT HONESTY — **BLOCKER**

§5 does classify **16** variables (L250–L265; row census = 16 variable rows) plus **3** §5.1
`NOT_RELIABLY_MEASURABLE` items — counts verified. §5.1's three items each name a **missing
surface** and explicitly decline to build it (L267–L283): (1) "an OS-level per-run accounting
surface **plus** a declared measurement lease"; (2) "a privileged telemetry surface, a declared
non-interactive host state, and an agreed digest treatment"; (3) "an out-of-process append-only
observer surviving the crash — which is exactly the durable-log/queue class this design does
**not** adopt", closing with "None of these three missing surfaces is authorized. They are recorded
as limits, not requests." (L283). That half of the item **PASSES**; no §5.1 item is phrased as a
build request.

**BLOCKER-2 — the `Retries` variable is classified over-optimistically and contradicts the design's
own park register.** L252:

> `| Retries | attempts + legality boolean | Count non-null retry_of; evaluate the
> retry-eligibility predicate per edge | RELIABLY_MEASURABLE_NOW |`

§15 DEP-3 (L685):

> "`target_set_digest` is excluded from the idempotency key and **dropped by attempt
> serialization**, so **retry-eligibility inputs cannot survive persistence**"

Code confirms it: `src/gate0/failure.py:70-71` `AttemptRecord.to_dict()` emits `attempt_id,
run_id, stage, idempotency_key, input_digest, config_digest, policy_decision_id, started_at,
ended_at, exit_code, stage_status, output_artifact_refs, retry_of, failure_refs,
tool_environment_digest` — **no `target_set_digest`**; while the retry-eligibility predicate
`can_retry` (`src/gate0/repeat.py:22`) ends with `and previous.target_set_digest ==
candidate.target_set_digest`. The persisted surface therefore cannot evaluate the predicate the
design says is reliably measurable now, and the design says so itself two sections later. The class
must be weakened (or the row split: `retry_of` counting is reliable; legality evaluation is not).

Secondary over-optimism / stated-limits omissions (Comment 5-a, non-blocking):
- L251 `Completed/failed/partial attempt counts — RELIABLY_MEASURABLE_NOW` and L255 `Recovery
  outcome — Reconstruct per stage from transitions + attempts` omit that `AttemptRecord.create`
  and `advance_stage` are invoked **only** on the `repeat` path (`src/gate0/cli.py:182`,
  `cli.py:185-186`; `grep AttemptRecord/advance_stage` finds no other producer). For the ten-stage
  loop there are currently no attempts and no transitions to count or reconstruct from.
- L256 `Recovery latency — seconds (wall)` via "recorded ISO-8601 timestamps" inherits whole-second
  resolution from `$defs.at` (`format: date-time`, L157–L158); the stated limit mentions clock
  steps but not the 1-s quantisation.
- L263 `Recomputation / rebuild cost — "Run both replay modes"`: only one replay mode is
  structurally available for rebuild, and §15 DEP-4 (L686) records "No projection-rebuild
  entrypoint exists". The limit line says only that both modes must be "executable under a declared
  runtime identity".

Verified sound (spot-checks): L259 peak memory "Darwin reports **bytes**" — `/usr/bin/time -l true`
→ `1261568 maximum resident set size`; L257 "BSD `time` reports `real` at 2-decimal resolution" —
`0.00 real 0.00 user 0.00 sys`; L261 block counters `0`/APFS caveat consistent with this host;
L264 13-artifact closure exists (`scripts/verify-gate0.py:17, :121-131`).

### ITEM 6 — EXIT-CRITERIA DECIDABILITY — **BLOCKER**

§11 asserts "Each is decidable by a command or a named artifact" (L536). Findings:

**BLOCKER-6 — `M3-4` quantifies over a set the design never enumerates.** L567–L568:

> "- [ ] **M3-4** Each deficit class has at least one synthetic positive case and one
> false-suggestion discrimination case."

The design references "deficit class" only at L396 (`I6`: "mapping a measurement pattern to exactly
one deficit class") and L382 ("causal deficit classification"), and never defines the class list.
The taxonomy exists only in the *child-lane* memo (L51: `D-…decision-rules.md` — "deficit classes"),
which §3's governance note (L192–L197) and §0 (L55) treat as candidate evidence, not canonical.
§4's classes `(a)`–`(l)` are **fault-injection** classes, not deficit classes; §10's rows are
mechanisms. So "each deficit class" cannot be evaluated — the criterion is not decidable as written.

Further decidability/spurious-satisfaction defects (Comments, non-blocking unless the parent
disagrees):

- **6-a** `M2-6` L552–L553 "a **targeted absence check** over the lock/dependency files returns no
  match" and `M3-8` L574–L575 "a **forbidden-claim scan** returns no match" name no command and no
  pattern set. Both are satisfiable spuriously by a trivial/empty scan, so neither proves the
  property it claims.
- **6-b** `M3-5` L569–L570 "emits a machine-readable disposition for all nine mechanisms, each with
  an explicit `adoption: false` field" is satisfied by any static artifact listing nine
  `adoption: false` values; it requires no binding to the §9.4 procedure or to any run, so it can be
  green while the decision procedure does not exist. (Mechanism count is 9 — verified: §10 rows
  L467–L475 and §10.1 experiments `T1`–`T9` = 9 each.)
- **6-c** `M2-4` L547–L549 guards only the schemas: "`git diff origin/main -- schemas/` is empty".
  §2.3's binding rule is broader — Gate-2 additions "must be a **separate Gate-2 measurement
  manifest** … **never by editing the frozen Gate-0 config**" (L147–L149). No `M2`/`M3` criterion
  checks `config/gate0/default.json` (or `src/`), and `M2-1` checks only the shared-contract blob,
  so the frozen config and frozen code are unguarded by the exit criteria.
- **6-d** `M2-7` L554–L555 "no protected media was read" is decidable only against a declared
  protected-media root; the design names none (the frozen config's only adjacent surface is
  `policy.review_input.authorized_root`).
- **6-e** Label collision: §10.1's falsification experiments are labelled `T1`–`T9` (L489–L524)
  using the same tokens as §9.5's terminal branches `T1`–`T8` (L431–L438) — e.g. §10.1 `T1` =
  Persistence vs §9.5 `T1` = `NO_DEFICIT_OBSERVED`. `M3-2` disambiguates by name, but `M2-8`
  ("The §10.1 branch-closure conditions … one per mechanism", L556) and `M3-2` both use bare `T1`,
  which is a misinterpretation surface for a certifier.

Criteria verified genuinely decidable: `M2-1` (validator exit codes + blob hash), `M2-2`
(placeholder scan), `M2-3` (byte-identical harness re-run), `M2-4` (git diff), `M2-5` (fail-closed
exit codes), `M2-8` (9 closure conditions), `M3-1` (N ≥ 2 identical digests), `M3-2` (T1
exercised), `M3-3` (`conserve_targets` raises, `src/gate0/failure.py`), `M3-6`, `M3-7`. §11's claim
"**None is satisfied today**" (L536) is consistent with the certified state (M1_CONTRACTED).

---

## 3. Blocker register (each independently verified)

| # | Item | Blocker | Exact evidence |
| --- | --- | --- | --- |
| **B1** | 1 | §2.3 L155–L156 claims "**Eight** digests in the frozen config are 64-zero placeholders"; **six** are. Traced to Lane C memo L124, which mislabels `sandbox.argv_digest` (`5034e67e…`) and `sandbox.mount_policy_digest` (`63640c6d…`) as 64-zero. Falsifies §0 L55–L56 and §18.1 L751–L760 "independently re-verified … against the bytes". | config census; Lane C L124; design L155–L156, L55–L56, L751–L760 |
| **B2** | 5 | §5 L252 `Retries = RELIABLY_MEASURABLE_NOW` via "evaluate the retry-eligibility predicate per edge", contradicted by §15 DEP-3 L685 and by `failure.py:70-71` / `repeat.py:22`. | design L252, L685; `src/gate0/failure.py:71`; `src/gate0/repeat.py:22` |
| **B3** | 3 | §9.3 `P1`–`P3`, `P5`–`P8` failure at `S0` (L420) has **no terminal branch** in §9.5; `T2` covers only `P4`, `T3` only coverage/binding/evidence-shape. `P6` is "currently unsatisfied" (L412), so the procedure halts at step one in an unnameable state. | design L402–L416, L420, L427–L438 |
| **B4** | 4 | L242 "No threshold may appear in a Gate-2 protocol or report" contradicts `I5` L395, `P5` L410, `M2-1` L541 ("missing threshold"), `M3-6` L571 ("Every threshold is numeric"). Falsifies §18 L743 internal-consistency PASS. | design L242, L395, L410, L541, L571, L743 |
| **B5** | 4 | §9.7 L446–L452 insufficient against post-hoc selection: unlimited re-preregistration after `T3`/`T4`/`T5` (L433–L435) with no supersession lineage, disclosure, or count limit; each new bound is still "timestamped earlier than" its own run. `T1`'s "for this workload/protocol/config" (L431) is the same door. | design L431–L435, L446–L452, L540–L544 |
| **B6** | 6 | `M3-4` L567–L568 quantifies over "each deficit class"; the design never enumerates a deficit-class set (only `I6` L396 and the child-lane memo L51). Not decidable as written. | design L567–L568, L396, L51, L192–L197 |

**Comment register (non-blocking):** 2-a §2.3 bullets absent from §8's inference list; 2-b §4
reachability column outside the inference list; 3-c `T1` re-scoping path; 3-e §9.6 meta-guard has no
`M2`/`M3` criterion or `I`-field; 5-a attempt/transition producers exist only on the `repeat` path
(`cli.py:182`, `:185-186`); 5-b recovery-latency 1-s quantisation unstated; 5-c "both replay modes"
vs DEP-4; 6-a unnamed scan patterns in `M2-6`/`M3-8`; 6-b `M3-5` statically satisfiable; 6-c
`config/gate0/default.json` and `src/` unguarded; 6-d no declared protected-media root; 6-e
`T1`–`T9` label collision between §9.5 and §10.1; §0 anchor freshness (2 vs 3 divergent commits).

**Scope statement.** This lane verified only the frozen artifact `082a195…`
(blob `433ae434…`). It wrote this memo and nothing else, ran no mutating git, no pytest, no
workspace verifier, no installs, and no network, and promotes no gate.

---

## 4. Final verdict

**CERTIFIED_BLOCKED**

Six blockers: **B1** (false child-lane-derived digest count asserted as byte-verified), **B2**
(`Retries` classified `RELIABLY_MEASURABLE_NOW` against the design's own DEP-3), **B3** (`S0`
precondition failure has no terminal branch), **B4** (self-contradictory threshold rule), **B5**
(§9.7 insufficient against iterated re-preregistration), **B6** (`M3-4` quantifies over an
unenumerated deficit-class set). All six are text-level and low-cost to remediate; none requires
new measurement, and none licenses any mechanism.
