# H4 Adversarial Review — H3-D01

- Run/lane: `H3-D01 / H4-ADVERSARIAL-REVIEW`
- Base SHA: `ee376e50936be6859b4b08dbbf57dbd8642f36fd`
- Head SHA: `ee376e50936be6859b4b08dbbf57dbd8642f36fd` (read-only analysis; only this memo is written)
- Status: findings; no product changes, commits, tests, or runtime/provider activity.

## Findings

### F1 — Label firewall is filename-specific, not structural (HIGH)

The certified synthetic candidate does not prove the requested property. Its public comparison validator accepts arbitrary string entries in `run_manifest.ranking_input_artifacts` (`schemas/gate1/run_manifest.json`, lines 40–45: item schema is only nonempty string). `_validate_label_firewall` rejects only the exact string `judgments.jsonl` (`src/gate1/contracts/validator.py` at certified commit `2db80cdc666ef28e00e078db53d107b00a2bd41c`, lines 37–38 and 277–279). Therefore declarations such as `labels/relevance-v3.jsonl`, `gold.jsonl`, or a label-bearing `candidates-with-relevance.jsonl` pass this specific firewall. This is a concrete static bypass from the validator predicate and open string schema; runtime execution was not performed.

The design requires gold/judgment information to be structurally unavailable to ranking/arm code except through evaluation (`gate1-representation-capability-benchmark-design.md` at `d39fad8412b904d7d79cad8e15688bd4b348991f`, lines 353–361). The plan does specify ranking before opening judgments, and a `rank_arm(query, candidates)` signature without label arguments (plan at `6071ff37028a7bf8e79fce39f77db4edb380cd6b`, lines 409–431 and 551–560), but a signature check does not constrain opaque artifacts supplied indirectly through `ranking_input_artifacts`.

**Minimal oracle:** replace the filename blacklist with a closed, typed allowlist of ranking input roles/artifact IDs, each resolved to a closed schema that excludes judgment/label fields. Add negative cases for renamed gold files, nested/path-normalized variants, and innocently named artifacts whose declared schema contains `relevant`, `judgment`, `label`, or adjudication fields. Assert ranking receives only validated typed query/candidate payloads and cannot open the evaluator's judgment store. Keep judgments available only to evaluation after ranking. The existing I04 case (`judgments.jsonl`) should remain, but is insufficient alone.

### F2 — Historical Gate-0 SHA can unlock REAL validation (HIGH)

The certified candidate's `_validate_dependency_state` accepts any 40-character lowercase hex `gate0_terminal_sha` except the one hard-coded continuation base (`validator.py` at `2db80cdc...`, lines 189–202). It does not verify that the supplied SHA names a terminal, validity-bearing Gate-0 receipt, nor require a current authority grant. The schema also checks only the SHA shape. `_validate_execution_mode` merely checks mode consistency (lines 180–187). Thus, at contract-validation level, an arbitrary historical Gate-0 commit SHA other than the excluded continuation SHA satisfies the dependency check. This statically demonstrates the bypass condition; I did not run an execution harness.

This conflicts with current H3-D01 core (`.orchestration/remaining-work/prompts/H3-D01/core.json`, task text/focused test): REAL must fail closed with `current-authority-not-granted` regardless of historical continuation/candidate SHA. The older design allows future terminal validity-bearing evidence *or explicit later owner authorization* (design at `d39fad...`, lines 208–218), and the old plan parks exact receipt SHA, real reviewers, credentials, and real execution (plan at `6071ff...`, lines 757–778); neither makes a bare SHA current authority.

**Minimal oracle:** with REAL mode and all other fields valid, test (a) continuation SHA, (b) arbitrary 40-hex SHA, (c) actual historical candidate/terminal-like SHA, and (d) malformed/missing SHA; all must fail closed under H0 with one current-authority denial. SYNTHETIC must still pass with null Gate-0 SHA plus the parked dependency state. If future authority is later introduced, require a separate current, revocable authority artifact binding scope, exact receipt identity, expiry, and approval—not mere SHA syntax.

## Paths and evidence reviewed

- User-supplied `AGENTS.md` task restrictions; `.orchestration/remaining-work/CONTROLLER_START_HERE.md`; `atlas.json` H3-D01 entry (node title and consumed fingerprints).
- `.orchestration/remaining-work/prompts/H3-D01/core.json` (frozen read/write scopes, test requirements, H0 current-authority requirement).
- `docs/architecture/CANONICAL_CONTRACTS.md` (judgment identity/provenance and policy decision invariants).
- `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md` (Gate-1 retained controller disposition: reimplement; old real-mode eligibility is stale; no real benchmark/provider work).
- Exact design and plan refs from core: design `d39fad8412b904d7d79cad8e15688bd4b348991f` / blob `0ee6fee4851a8087f63aba12f626b513c5563915`; plan `6071ff37028a7bf8e79fce39f77db4edb380cd6b` / blob `6910b3c74278255b533f74ebc0af413e44ea63e5`.
- Certified reference `2db80cdc666ef28e00e078db53d107b00a2bd41c`: `src/gate1/contracts/types.py`, `src/gate1/contracts/validator.py`, and `schemas/gate1/run_manifest.json`. Reference inspected for reimplementation lessons only.

## Problems / blockers

- No blocker to H3-D01 implementation. Both findings are bounded validator/schema/oracle gaps.
- This is static adversarial analysis only; no executable bypass test was run because the certified candidate is a reference and the current checkout has no H3-D01 implementation yet.
