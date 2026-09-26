# Epoch Six-Cycle Refinement Matrix V1

Each epoch was separately refined against the approved rolling-frontier design.

## Epoch 1 — Current frontier

1. **Freshness:** concrete launchers pin observed Root-O and Gate-0 live heads but must re-fetch before execution.
2. **Coverage:** O closes current Root-O candidate work; G0-R preserves the existing V7 continuation; C covers noncanonical convergence evidence.
3. **Dependency:** O and G0-R have disjoint current writer domains; C is read-only. Heavy-resource steps remain serialized.
4. **Authority:** O consumes admin V4; G0-R consumes frozen V7 plan/spec/authority; C has planning/report writes only.
5. **Throughput:** all three may run concurrently without manufacturing duplicate product work.
6. **Adversarial check:** no new Gate-1/2/3 writer root is opened merely because technical debt exists.

**Result:** three concurrent top-level Goals are justified after fresh preflight.

## Epoch 2 — Frontier recomputation / independent recertification

1. **Freshness:** consumes terminal Epoch-1 handoffs and re-fetches all live refs.
2. **Coverage:** reclassifies every candidate successor plus any newly discovered Problem.
3. **Dependency:** does not promote SOFT_WAIT/HARD_WAIT/PARKED items.
4. **Authority:** Root-O fresh recertification remains review-only; frontier recompute remains planning-only.
5. **Throughput:** terminal milestones immediately free capacity for the next READY work.
6. **Adversarial check:** stale candidate SHAs or missing evidence force refusal rather than guessed activation.

**Result:** prepared now, but conditional on Epoch-1 output.

## Epoch 3 — Parallel capability wave

1. **Freshness:** exact base/authority/write domains must come from an approved Epoch-2 frontier.
2. **Coverage:** wave may include S1/S2 or other newly READY capabilities; count is adaptive.
3. **Dependency:** overlap is allowed; hidden contract dependencies are not.
4. **Authority:** each writer gets an exact packet; parked/authorization-gated work stays dormant.
5. **Throughput:** target useful dependency-safe concurrency, typically 3–6 top-level Goals only if justified.
6. **Adversarial check:** activator generates launchers but does not itself smuggle product authority.

**Result:** dormant templates plus dynamic wave activator.

## Epoch 4 — Convergence

1. **Freshness:** E consumes immutable terminal candidate heads, never moving worktrees.
2. **Coverage:** path, API, schema, semantic, Problem, evidence, and test deltas are all compared.
3. **Dependency:** F follows E; G is optional challenge; H requires approved resolution; I follows accepted remediation/candidates.
4. **Authority:** E/F/G are analysis/design; H/I require explicit write/integration packets; I never targets main.
5. **Throughput:** trivial convergence may collapse phases only after current evidence says that is safe.
6. **Adversarial check:** green tests alone never justify auto-merge; semantic conflicts remain first-class.

**Result:** five dormant adaptive launchers.

## Epoch 5 — Empirical evidence programs

1. **Freshness:** each Gate prompt requires current software baseline, protocol, corpus/workload, and authority.
2. **Coverage:** Gate-0 diagnostic, Gate-1 capability, Gate-2 reliability/scale, and separately authorized Gate-3 protected/production work are distinct.
3. **Dependency:** Gate-1 validity-bearing work waits on required Gate-0 evidence; Gate-2 mechanism work waits on measured deficit; Gate-3 waits on explicit owner authorization.
4. **Authority:** no prompt treats model/provider/media permission as implied by planning.
5. **Throughput:** heavy execution stays serialized; independent analysis/recomputation lanes may parallelize.
6. **Adversarial check:** empirical outcome evidence never becomes automatic Gate promotion or production-readiness claim.

**Result:** fail-closed dormant launchers, activated only by explicit predicates.
