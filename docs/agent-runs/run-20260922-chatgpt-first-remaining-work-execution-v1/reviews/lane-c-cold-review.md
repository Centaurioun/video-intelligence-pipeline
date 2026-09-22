# Lane C Cold Review — Gate 2

## Verdict

**PASS_WITH_FINDINGS**

Frozen subject: `chatgpt/gate2-prep-v1@aeb35c442568da70372c12ccff66d3b30e07cd16`.

Current Gate-2 controller independently reverified:
`controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`.

The mutable controller has not advanced since Lane C executed.

## Blocking findings

**NONE.**

## Non-blocking findings

### C-N1 — DEP-4 is a meaningful current state-label inconsistency

The owner-approved Gate-2 design at
`docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md`
§21.3 records:

`DEP-4 = PARKED_UPSTREAM_GATE0` — no Gate-0 projection-rebuild entrypoint; only synthetic fakes are permitted in Gate 2.

The current
`docs/gates/gate2/COORDINATOR_STATE.md@2ff37268...`
instead groups DEP-4 together with DEP-2/3/10 under
`PARKED_GATE0_REMEDIATION`, and canonical-main handoff prose repeats that grouping.

This is more than harmless spelling drift because the state tokens express different bookkeeping categories. It is **not** evidence of a deeper architectural mismatch, however: every surface agrees on the substantive fact that the rebuild capability is missing, Gate-0-owned, and does not authorize Gate-2 work.

Lane C is correct to preserve rather than silently normalize the discrepancy.

### C-N2 — current synthetic precondition code is insufficient for future real admission

At certified candidate
`88bff2e1be00bf3717a48c00a3529cabce3d16b5`,
`src/gate2/protocol.py::check_preconditions` has these current facts:

- P1 records non-empty `workload_identity`, although approved design P1 means the simplest admissible configuration;
- P2 records non-empty `configuration_identity`, although approved design P2 means the exact bounded authorized workload;
- P4 checks only presence of `policy_decision_id`, not a currently effective dispatch-time `ALLOW`;
- P6 checks `upstream_bindings_frozen`, while that boolean is omitted from `ProtocolInputs.canonical_payload()` and therefore is not freeze-digest-bound;
- P7 defaults missing `producer` to `deterministic_tool`;
- P8 defaults missing `concurrency` to 1.

The owner-approved design §9.3 requires semantic proof of those preconditions for a real scored run. These are therefore factual static contract gaps.

They **do not invalidate the current certified M3 synthetic conclusion by themselves** and do not constitute measured reliability/scale deficits. The certified config is explicitly `synthetic_only: true`; current implementation authorization is exhausted; no real workload is authorized. Lane C correctly routes any future semantic hardening through a new authorized design/implementation path rather than silently changing the synthetic candidate.

## C1 — current dependency state

**VERIFIED.**

Current Gate-2 state remains:

`M3_SYNTHETIC_READY / RELIABILITY_DEFICIT=NOT_OBSERVED / MECHANISM_JUSTIFIED=NONE / M4=NOT_AUTHORIZED_NOT_READY`.

The integrated real-source FVS milestone does **not** close:

- DEP-1 — honest executable Gate-0 serial baseline;
- DEP-5 — exact authorized real Gate-2 workload;
- DEP-6 — exact frozen real upstream dependency set;
- DEP-9 — accepted real runtime/sandbox identity.

FVS is bounded functional evidence. It is not an archive-scale workload, throughput distribution, restart/recovery experiment or mechanism-selection experiment. Lane C makes no such upgrade.

## C2 — DEP-4 terminology discrepancy

**VERIFIED as C-N1.**

Classification: **meaningful state inconsistency, non-blocking at the current parked frontier; no deeper contract mismatch observed.**

The exact label should be reconciled later by the owning authority surface without changing the substantive dependency.

## C3 — real-admission findings

**VERIFIED as C-N2.**

The findings are factual current code observations, but their consequence is future-facing:

- **P1/P2 reversal:** current code/spec mismatch.
- **P4 presence-only check:** not proof of effective dispatch-time authority.
- **P6 boolean outside freeze:** not a freeze-bound proof of the upstream set.
- **P7/P8 defaults:** omission can satisfy the synthetic check.

The exact `bindings` mapping *is* freeze-bound, so the correct future direction is semantic validation of the governed identities rather than inventing a new binding architecture.

No finding authorizes changing Gate-2 today, and none supports adopting queue/cache/persistence/scheduler/lease/vector/Drive/proxy infrastructure.

## C4 — preregistration candidate

**VERIFIED with no architecture-widening blocker.**

`real-workload-preregistration-candidate.md`:

- selects no real workload;
- invents no sample count, file count, duration range, archive subset or real numeric bound;
- keeps all real values `NOT_OBSERVED`;
- explicitly forbids reuse of synthetic `SYNTHETIC_PROTOCOL_TEST` bounds;
- preserves effective dispatch-time authority as a precondition;
- keeps protected/archive access separately owner-bound;
- preserves the design's supersession discipline for preregistration generations;
- carries the approved C1-C7 failure classes and BR-1..BR-9 logic;
- preserves `MECHANISM_JUSTIFIED=NONE` as a first-class clean-negative result.

The mechanism-selection table is a **future falsification map**, not infrastructure authority. Its rows are conservative paraphrases of the approved design's Q10 conditional evidence table. It does not select a mechanism or permit adoption.

No hidden archive access, provider/model activity, concurrency widening or production SLA is introduced.

## C5 — capability / owner partition

**VERIFIED.**

The lane does not reclassify portable/static work as Mac-local merely because Codex could perform it:

- exact synthetic candidate tests/verifier remain `CHATGPT_PORTABLE_EXECUTABLE` and are `NOT_OBSERVED` only because the exact candidate snapshot was not materialized;
- state reconstruction, FVS dependency cross-check and preregistration drafting remain ChatGPT-native.

The Mac-local nodes are tied to the actual future real study:

- accepted target-Mac runtime/sandbox/tool identity;
- executable honest baseline on that runtime;
- real workload timing/resource distributions;
- deterministic interruption/recovery observations;
- rerun/reproduction needed to issue a terminal real-study disposition.

Owner nodes are genuine authority boundaries: exact real workload, protected/archive access if used, any new architecture/interface for real-admission hardening, later mechanism evaluation/adoption, and Gate promotion.

## Confirmed strengths

- Clean negative remains reachable and explicit.
- `NOT_OBSERVED` is not treated as an evidence class.
- Synthetic and real outcome claims are kept separate.
- FVS is not promoted into Gate-2 reliability/scale evidence.
- Every mechanism remains `adoption:false`; no infrastructure is preselected.
- Current code gaps are described without silently fixing them under exhausted implementation authority.
- The preregistration candidate keeps real thresholds/workload identities unset rather than fabricating them.

## Evidence limitations

- Lane C did not rerun the historical 233-test certification; it correctly attributes that result to candidate `88bff2e1...`.
- Exact portable execution of the candidate remains `NOT_OBSERVED`.
- No real Gate-2 workload, Mac runtime study, restart/recovery study, archive-scale throughput observation or real mechanism comparison exists.

## Exact reviewed lane files

At `aeb35c442568da70372c12ccff66d3b30e07cd16`:

- `docs/agent-runs/run-20260922-chatgpt-c-gate2-v1/current-state.md`
- `.../measurement-contract-audit.md`
- `.../real-workload-preregistration-candidate.md`
- `.../portable-verification.md`
- `.../codex-residual.md`
- `.../owner-decisions.md`
- `.../summary.md`

Governing/code refs additionally checked:

- approved design at current controller;
- `docs/gates/gate2/COORDINATOR_STATE.md@2ff37268...`;
- `src/gate2/protocol.py@88bff2e1...`;
- `config/gate2/default.json@88bff2e1...`.

## Synthesis ruling

Lane C may enter portfolio synthesis at its frozen head **only if C-N1 and C-N2 remain explicit**.

This does not authorize a real Gate-2 run, semantic-verifier implementation, protected/archive access, mechanism evaluation/adoption, M4 promotion or Gate promotion.
