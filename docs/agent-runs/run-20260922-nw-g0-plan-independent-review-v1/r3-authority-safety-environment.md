# G0-R3 Independent Authority / Safety / Environment Review

## Review envelope

- Reviewer: `G0-R3`
- Mode: independent review only
- Focus: authority, safety, environment, privacy/provenance, Mac/portable separation
- Review freeze: `planning/chatgpt-first-remaining-work-v1@517506f5d76e345d4e0ce690f38afa5e120351f5`
- Gate-0 base: `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Candidate: `chatgpt/gate0-plan-revision-v1@1cf72c581286f3555a45b0ec2deda597d030ee42`
- Plan freeze: `372557d1b6632453f5d6590c84e68fac92aa111b`
- Plan blob: `95b0b9361807e5921c9b45a6b1bfd82cbd687ea7`
- Governing Revision-7 design: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`
- Review branch base: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`

Fresh GitHub verification established that the review-freeze branch, Gate-0 controller branch and plan-author branch resolve exactly to the declared SHAs. The candidate is a descendant of the Gate-0 base. The plan-freeze commit to candidate-head delta adds only the author run package; the plan blob remains `95b0b936...`. Canonical `main` was observed at `12e3b199591511f46c9e885008ad69237f462fb7` before this review branch was written.

No implementation, Stage-B execution, signed probe, provider/model call, model acquisition, dependency installation, protected/archive media processing, or target-Mac build/sign execution was performed by this review.

## Governing authority read

The review was checked against `AGENTS.md`, `CANONICAL_CONTRACTS.md`, the certified Revision-7 evidence-DAG design, its durable design ruling, Gate-0 coordinator state, the original PR3 authority/safety review, the original planning closeout, the corrected plan and its author-run package.

The controlling facts are:

- Revision 7 does not authorize implementation, a live probe, a generation execution, runtime policy, or Gate promotion.
- The Generation-B runtime policy is a separate pre-execution artifact under `CANONICAL_CONTRACTS.md §5`.
- Generation B cannot execute until every Tier-1 row exists and verifies; the verifier role evaluates the gate. Caller-supplied assertions cannot satisfy a row.
- B1 remains mandatory and is not replaceable by generation-local reproducibility.
- The complete signed app is not retained; only the governed privacy-reduced projection may be tracked.
- P13 has a typed scan domain: declared/textual projection members and elided-member names, excluding opaque binary CodeDirectory bytes.
- P25 includes every tracked artifact of the generation, including the tracked run ledger.
- V-18 Class B is semantic: string matching is necessary but not sufficient; a field cannot select/propose/override a P20 mode regardless of its spelling.

## Verdict

`NEEDS_WORK`.

The revision materially improves the predecessor and closes the prior direct `/usr/bin/codesign` test hazard, the `BUILD_ROOT` defect, and the earlier P13 omission of `identity.json`. It nevertheless leaves seven material authority/safety/evidence defects.

## Findings

### R3-AUTH-01 — Task-16 build/sign exception is contradictory authorization prose

**Plan location:** lines 110–113 (global hard prohibitions), line 4665 (Task 16 environment/authorization statement), lines 5018–5020 (terminal “What this plan does NOT authorize” paragraph).

**Rule violated:** plan approval, implementation authorization and actual build/sign runtime authorization must remain separate. The plan’s global constraints say no build/sign execution, and Task 16 says actual build/sign execution is `OWNER_GATED_RUNTIME`. The terminal paragraph instead says the plan does not authorize “a build/sign operation **outside** the explicitly gated Task 16 step”, which logically carves out Task 16 from the prohibition.

**Severity:** MATERIAL_BLOCKER.

**Smallest bounded correction:** replace the terminal sentence with an unconditional statement that this plan authorizes no actual build/sign execution. State that, after separate implementation authorization, Task 16 may implement the handoff and run shim/static tests only; actual build/sign execution remains a distinct later runtime authorization.

### R3-BUILD-01 — verifier ownership of the N4a destination is asserted but not mechanically bound

**Plan location:** Task 8 `SealedDestination.create_exclusive()` around lines 2708–2721; Task 15 `prepare_sealed_destination()` around lines 4499–4514; Task 16 interface line 4675 and shell lines 4769–4783.

**Rule violated:** Revision-7 §8.1 requires the build/sign destination to be verifier-constructed and never caller-selected. The shell accepts `STAGE_B_SEALED_DESTINATION` from its environment and validates only that the directory contains a forgeable `.exclusive` marker and no other entry. No production invocation in the plan binds that environment value to the exact `Path` returned by the verifier’s `prepare_sealed_destination()`. A caller can create a directory plus `.exclusive` and present it to the script.

The prior real-signer test hazard is closed: the proposed script contains no literal `/usr/bin/codesign`; Swift and codesign are absolute injected seams; missing/relative seams fail; `BUILD_ROOT` remains defined under `set -u`; unit tests reach only absolute shims. The remaining defect is ownership/provenance, not signer isolation.

**Severity:** MATERIAL_BLOCKER.

**Smallest bounded correction:** add one verifier-owned production invocation boundary that constructs the generation-scoped destination and immediately supplies that exact object/path to the build handoff without a producer/caller-selectable destination surface. The acceptance check must distinguish a verifier-issued destination from a caller-created look-alike; add a negative test showing a forged marker directory cannot satisfy the production handoff.

### R3-EVID-01 — caller-supplied Tier-1 results can fabricate a SATISFIED gate

**Plan location:** Task 14 `evaluate_tier1_gate(capability_results=...)` lines 4213–4225; Task 15 test lines 4353–4358; Task 15 `EvidenceDagRun.enter(..., capability_results=None)` around lines 4444–4451.

**Rule violated:** Revision-7 §14.2 requires each Tier-1 row to be evaluated by a named machine check under the verifier role; a caller-supplied assertion satisfies no row. The production gate accepts an arbitrary mapping of `PredicateResult` tuples. The portable test constructs eighteen `("SATISFIED", None, None)` tuples and uses them to enter N7 and N8 successfully. This is an evidence upgrade created entirely by test-supplied data, including rows whose real subjects require future Mac/build evidence.

`execute_generation_b()` remains a hard refusal, so this does not execute Generation B. It still falsifies the claimed Mac/portable evidence boundary and the Tier-1 verifier contract.

**Severity:** MATERIAL_BLOCKER.

**Smallest bounded correction:** production `tier1_state` / `enter` must derive every row from verifier-owned evidence and named checks, not accept raw result tuples. If injection is needed for unit tests, confine it to a test-only/private evaluator that cannot drive production stage entry or produce a tracked gate record. Add a negative test proving an arbitrary all-pass mapping cannot make the production gate SATISFIED.

### R3-B1-01 — P7 exposes a caller-controlled replacement for the normative B1 digest

**Plan location:** Task 9 interface line 2836; test line 2889; implementation lines 2977–2979.

**Rule violated:** DR-1/DR-9 and Revision-7 B1 require byte-exact equality against the normative historical S8 constant. `evaluate_p7(s8_bytes, expected_sha256=CONSTANT)` exposes `expected_sha256` as a production predicate argument, and the plan’s own test passes the digest of arbitrary synthetic bytes and expects `SATISFIED`. That turns the mandatory baseline into a caller-retargetable comparison.

**Severity:** MATERIAL_BLOCKER.

**Smallest bounded correction:** remove the expected-digest argument from production `evaluate_p7`; bind the normative constant inside the predicate. Test generic hashing through a separate helper that is not registered as P7 and cannot produce the B1 predicate result.

### R3-PRIV-01 — privacy scanners interpret opaque binary members as text

**Plan location:** Task 7 lines 2492–2500; Task 13 lines 3981–3995.

**Rule violated:** privacy controls must preserve typed scan domains and must not inspect opaque binary bytes as text. Task 7’s P13 `textual_names` includes `DER-Entitlements.blob`, then decodes it with UTF-8/ignore. Task 13 P25 reads every S13 blob, including `CodeDirectory.bin`, `code-region.bin`, superblob bytes and DER material, and decodes each with UTF-8/ignore before applying personal-field regexes. This defeats the explicit typed-domain discipline even though Task 7 correctly excludes `CodeDirectory.bin` from its own named P13 set.

**Severity:** MATERIAL_BLOCKER.

**Smallest bounded correction:** define an explicit typed surface registry. Personal-field regexes run only on declared textual/structured fields after their proper parser; opaque binary members are checked only by byte-/structure-appropriate predicates. P25 must cover the required tracked artifact set without converting opaque binary evidence into text.

### R3-PRIV-02 — P25 can pass without scanning the mandatory tracked run ledger

**Plan location:** Task 13 interface lines 3774–3776; test lines 3852–3857; implementation lines 3979–3985.

**Rule violated:** Revision-7 P25 and §12.3 require the tracked run ledger to be inside the prohibition domain. The proposed `evaluate_p25(..., ledger_path: str | None = None)` makes the ledger caller-selected and optional. The clean-path test calls P25 with no ledger and expects `SATISFIED`. The test named “package or ledger” never constructs a tainted ledger case.

**Severity:** MATERIAL_BLOCKER.

**Smallest bounded correction:** derive the generation ledger location from verifier/repository authority and make its scan mandatory whenever P25 is evaluated. Absence/unresolvability of the required ledger must fail closed. Add explicit clean-ledger, tainted-ledger and missing-ledger tests.

### R3-V18-01 — V-18 Class-B enforcement is token-only, contrary to the certified semantic rule

**Plan location:** Task 11 tests around lines 3390–3404 and implementation lines 3495–3509.

**Rule violated:** Revision-7 V-18 states that canonical forbidden names are only a deterministic scan aid and that “string matching alone does not define semantics”. The governing question is whether a declared artifact field’s purpose/source/consumer selects, proposes, declares, overrides or exempts a P20 retention mode. The plan’s `evaluate_v18` receives only a mapping of names/types and a token list; it rejects exact known names but has no representation of field purpose, source or consumer. A semantically equivalent selector under another name therefore passes.

**Severity:** MATERIAL_BLOCKER.

**Smallest bounded correction:** make V-18 operate over the actual declared schema inventory with machine-readable source/purpose/consumer metadata (or another deterministic semantic representation), and prove both selector classes against that inventory. Add a negative test using a differently named field whose declared semantics select a P20 mode.

## Boundary checks that passed

- **Freeze/lineage:** PASS. Declared refs and plan blob are exact and immutable after the plan freeze.
- **Direct live execution commands:** PASS. No plan test/command performs live Stage B, Generation B, App-Sandbox denial probing, provider/model inference, model download, dependency installation or protected/archive media processing.
- **Real signer reachability from unit tests:** PASS. The corrected Task-16 unit path uses explicit absolute shims; no ambient `codesign` fallback and no literal `/usr/bin/codesign` remain in the replacement.
- **BUILD_ROOT / dirty destination checks:** PASS as written. `BUILD_ROOT` is defined under `set -u`; absent/relative command seams and missing/dirty marker destinations refuse. This does not cure R3-BUILD-01’s provenance defect.
- **Whole-app retention:** PASS. The plan keeps the signed app transient/scratch and tracks the privacy-reduced seal, not the whole app.
- **Requirements/CMS retention:** PASS. Requirements and CMS bytes are elided; governed digests are retained.
- **Unbound slots -4/-6:** PASS. They remain structural all-zero state outside P20’s evidence-value modes.
- **Network/dependency scope:** PASS. No task command performs provider/API egress, arbitrary external egress, model acquisition or implicit dependency installation. Missing environment prerequisites stop.
- **Git/history safety:** PASS. No hard reset, `git clean`, force push or history rewrite is planned; canonical `main`, governing specs/rulings/shared contracts and the broken predecessor history remain unmodified by this review.

## Six-cycle result

1. Current authority accuracy — PASS.
2. Cross-plan consistency — FAIL: R3-AUTH-01.
3. Authority-contract integrity — FAIL: R3-BUILD-01, R3-EVID-01, R3-B1-01.
4. Falsifiable safety boundaries — FAIL: R3-EVID-01 and R3-BUILD-01.
5. Privacy/provenance honesty — FAIL: R3-PRIV-01, R3-PRIV-02, R3-V18-01.
6. Clean owner-review handoff — BLOCKED until the seven material findings are corrected and a new immutable plan candidate is independently reviewed.

## Disposition

- `AUTHORITY_SEPARATION = FAIL`
- `EXECUTION_BOUNDARIES = FAIL`
- `PRIVACY_SECURITY = FAIL`
- `MAC_PORTABLE_SEPARATION = FAIL`
- `PLAN_OWNER_REVIEW_READY_FROM_R3 = NO`
