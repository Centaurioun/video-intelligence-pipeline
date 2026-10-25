# Lane E — Contract / Authority Adversarial Review (G3 A-7 cross-contract readiness)

- Reviewer lane: `contract-adversarial` (independent; did not author either document)
- Base SHA: `813f1982416fda7cb5619c903a607df148df2140` (verified: `git log --oneline -3` shows `813f19824` as HEAD)
- Documents attacked: `docs/decisions/2026-10-25-g3-a7-cross-contract-integration-readiness.md` (packet) and `docs/superpowers/plans/2026-10-25-g3-a7-stream-identity-mapping-implementation-plan.md` (plan)
- Scope: contract/authority only (code feasibility is lane F). No file other than this memo was written. No commit/push/merge. No network, no media, no ffprobe, no pytest run.
- Labels used: **MEASURED** = I ran the command; **CODE_STATE** = static read at base; **NOT_OBSERVED** = not established. Nothing here is labelled VERIFIED. Suite count 1223 passed/1 xfailed is lane D's MEASURED result at this base; I did not re-run it (NOT_OBSERVED by me).

## A. Verdict

**DO_NOT_SHIP.** The packet is unusually disciplined about *not* manufacturing authority (A-7 stays PENDING, IT-8 stays PARKED_BLOCKED, no grant/PASS/witness invented), but the deliverable it asks an owner to adopt — §3 — is internally incomplete and unenforceable in two places, and two §5 "resolved" rows decide cross-contract questions by assertion. All defects are fixable in one revision, but §3 must not be adopted as written.

## B. Findings

### W2C-1 — BLOCKER — §3's fail-closed branch refuses on a condition §3 never states; the plan then invents it
- Anchor: packet:82 (`Fail-closed branch`: "If *any* of (1)–(8) cannot be established … `… EDIT-LIST-UNSUPPORTED`"). No item among packet:71–80 (conditions 1–10) mentions `edts`/`elst`/edit lists.
- Evidence (CODE_STATE): the adopted rule therefore neither requires nor authorizes an edit-list check, yet lists its refusal class; plan:123 supplies the missing rule ("Any direct `edts/elst` on any trak → `EDIT-LIST-UNSUPPORTED`"). An owner adopting §3 verbatim adopts a refusal class with no predicate; the plan implements a rule §3 does not contain. Packet §4.9/§7 also never names edit lists.
- Fix: add an explicit condition (11) with exact edit-list text (see W2C-7), or delete the class from §3 and from plan S2 rule 10. Keep the two documents byte-identical on this point.

### W2C-2 — BLOCKER — condition (1)'s "bound evidence" is not establishable: the probe artifact is not source-bound, and §4.5's stated mitigation does not exist
- Anchor: packet:71 (rule 1: probe facts are "the exact stream rows of a persisted probe artifact whose canonical-JSON digest the caller re-computed … for the *same named source*") and packet:145 (§4.5 item 3: "it *requires* the caller to pass both the digest string and a `provenance` argument naming the artifact, records both in its evidence object").
- Evidence (CODE_STATE):
  - Plan S2 exact signature (plan:88–105) has **no** `provenance` argument; `StreamIdentityEvidence` has **no** provenance field. Plan S3 policy signature (plan:170–172) also has none. The declared API contradicts packet:145.
  - No persisted evidence binds a probe artifact to a source: the sealed refinement `byte_authority` carries only `container_path`, `measurement_artifact_path`, `selected_stream_index`, `snapshot_evidence` (`src/gate3/refinement.py:590–601`); the probe artifact file is canonical ffprobe stdout only, while `source_sha256` lives on the in-memory `RealSourceProbeBinding` (`src/vip_fvs/real_source_probe.py:193–220`). The bundle payload has `source.probe_artifact_ref` + `probe_digest` but nothing ties that artifact to `source.source_sha256` (`src/vip_fvs/review_bundle.py:125,155–156`; no probe-artifact read anywhere in bundle validation).
  - Consequence: at the bundle consumer (S5) the rule's central claim — evidence for *this* source — cannot be established; a caller-supplied `provenance` string would be a self-assertion, i.e. exactly the silent upgrade §4.5 says the packet exists to prevent.
- Fix: make the evidence object carry and check `probe_source_sha256 == container_sha256` (bind has the snapshot-verified binding value; bundle would need a payload/evidence field — which reopens B-3/P-4 "no schema change"), **or** rewrite rule 1 to state plainly that probe-artifact provenance is an unverified caller obligation and stop calling it "bound evidence". Do not ship the claim as written.

### W2C-3 — MAJOR — the `size != 0` condition cannot be implemented with the reader §3 mandates, and the plan has no RED row for it
- Anchor: packet:73 (rule 3: "`size != 1`), `size != 0` … The only permitted box reader is the header-aware one at `src/gate3/container.py:60-74`"). Plan hard constraint: "Reads boxes with `container._boxes` only" (plan:130).
- Evidence (CODE_STATE): `_boxes` normalises `size == 0` to `end - pos` (`src/gate3/container.py:63-64`) and yields `(typ, payload_start, end, box_start)`; the raw size field is not exposed, so `size == 0` is indistinguishable from an explicit size within a `_boxes`-only reader. A normalised `size == 0` `tkhd` would therefore be admitted exactly where §3 says refuse. Plan RED rows R-01…R-19 (plan:135–154) contain no `size == 0` row (only size==1 R-09, version R-10, ids R-11), so the C-5 (packet:31) addition is untested and unimplementable without a header peek that rule 3 does not authorise.
- Fix: authorise and document one explicit 8-byte header peek of the size field in the module contract (with a RED row), or drop the `size == 0` clause and C-5.

### W2C-4 — MAJOR — §5 claims A-12/IT-6 is "Satisfied by construction"; it is contradicted by the packet's own architecture
- Anchor: packet:188 ("Satisfied by construction: re-derivation re-reads *bytes and a persisted JSON*").
- Evidence (CODE_STATE): S5 (plan:237–260) re-reads container bytes from `byte_authority` and re-parses boxes at every bundle validation — i.e. an additional full container parse outside `SourceSnapshotStore`, on a consumption path. `matrix:34` bounds A-12 to "digest/verbatim-binding re-check only … **no second full parse**", and `design:83` (R-8) says "No second full-source parse outside the snapshot store" (R-7 at `design:82` requires snapshot bytes to be read only through `SourceSnapshotStore`). Bind also adds a second parse of bytes already parsed at `src/vip_fvs/refinement_adapter.py:183`. No prerequisite row covers this (compare P-4/P-5); it is declared resolved in prose.
- Fix: add an A-12 (and R-7/R-8) confirmation prerequisite with the exact bound, or bound the bundle check to digest/verbatim re-check only. Removing it from §6 while declaring it satisfied is an authority-adjacent decision.

### W2C-5 — MAJOR — §5's A-1 row misdescribes the call graph and distributes a placement decision
- Anchor: packet:183 ("`P2` does **not** compose into `prepare_real_source` … A-1 stays PENDING and is **not** a prerequisite for the bind slice").
- Evidence (CODE_STATE): `prepare_real_source` is defined at `src/vip_fvs/real_source_service.py:453`; its default adapter is invoked at `:540–552` (`adapter = request.refinement_adapter or refine_retrieval_candidate`), so the predicate inside `refine_retrieval_candidate` executes **inside** `prepare_real_source`'s call. The row's true content is "no new parser is added to the `real_source_service.py` module (S1:155)", not "does not compose into `prepare_real_source`". A-1 (`matrix:31`, `(c) PENDING`) is the placement authority for a container measurement in that chain; asserting it is "not a prerequisite" is a decision no record supports.
- Fix: reword to the literal S1:155 claim, and add an A-1 confirmation to §6 (or state the bind slice is provisional on A-1).

### W2C-6 — MAJOR — S3's legacy branch admits with no evidence, contradicting §3 and making the adopted rule vacuous on the current corpus
- Anchor: plan:184 (S3 step 3: "when `stream_count == 1` … the pre-`P2` behaviour is preserved unchanged (no evidence required)"), R-G5 plan:196. §3 says admission is allowed "only when all of (1)–(7) hold" (packet:70).
- Evidence (CODE_STATE): the branch skips condition (1) (bound inputs) and (4)–(6) (track-ID/probe-ID/positional checks) entirely. Lane D's MEASURED enumeration shows the whole current synthetic corpus and every `fixturegen` fixture is single-trak, so the new rule's safety content is exercised by nothing it is claimed to protect; §4.6's "replaced by the predicate … strictly stronger" is false on this path (it is the old heuristic). Also `stream_count` is untyped: it must be the **container** trak count; if a caller passes the probe-side count (1) for a multi-trak container, the bypass admits an unproven `k ↔ traks[k]` mapping — the exact namespace confusion §8 forbids.
- Fix: either state that §3 governs `N > 1` only and single-trak handling stays under P0 (an explicit adoption-text scope statement), or remove the bypass for cases where evidence is available; rename the parameter `container_trak_count` and assert its provenance in S3.

### W2C-7 — MAJOR — A-9 is papered over: the plan refuses edit lists that A-9 authorises and that bind today
- Anchor: packet §5 (packet:179–190) has **no A-9 row**, while plan:123/R-19 refuse any direct `edts/elst` on **any** trak.
- Evidence (CODE_STATE): `matrix:31` is A-9 `(b) AUTHORIZED_BY_OWNER_APPROVAL`: "Strict V1: require `elst.media_time == 0`; nonzero ⇒ `EDIT_LIST_ORIGIN_NOT_APPLIED` on both routes". The timing authority already implements exactly that: `src/gate3/refinement.py:116–118` accepts origin 0 and refuses nonzero; `src/gate3/container.py:124–131,188–190` parses one non-negative elst. So an origin-zero edit list (including a benign audio-track edit list on a non-selected trak) is currently accepted and correct, and the plan's blanket refusal would refuse a correct mapping and contradict an authorised rule.
- Fix: replace the blanket refusal with the A-9-consistent rule (refuse only if the selected trak's elst has non-zero media time; do not inspect unrelated traks), add the A-9 row to §5, and add a positive RED/GREEN pair for origin-zero elst.

### W2C-8 — MAJOR — the B-10 provenance label has no permitted carrier, so condition (10) is unenforceable
- Anchor: packet:80 (rule 10) and packet:164–166 (§4.8 Tier 2: "`demuxer_build_state ∈ {OBSERVED, NOT_OBSERVED}` travels with any *claim* … and must appear in every receipt that cites the mapping").
- Evidence (CODE_STATE): §4.4/§7 forbid new bundle/receipt fields; `_validate_payload` uses exact nested key sets (`src/vip_fvs/review_bundle.py:125`) and the schema is `additionalProperties: false`; P-6 (tool-identity sidecar) is optional and only affects the probe directory, not receipts. No named existing field can carry the label.
- Fix: name the existing field that carries it (e.g. `refinement.method.tool` / a diagnostic in the refusal text) and test it, or drop Tier 2 and keep the limitation as prose in the record. "Must appear in every receipt" plus "no receipt shape change" is self-contradictory.

### W2C-9 — MAJOR — "internal diagnostics, not contract vocabulary" does not survive A-5 once tests pin the strings
- Anchor: packet:82 last sentence; packet:184 (A-5 row: "The rule is adopted with **no** new namespace").
- Evidence (CODE_STATE): plan R-01…R-19 pin exact diagnostics (`REFUSED / POSITIONAL-MISMATCH`, etc.) and R-B4 (plan:228) requires "the new diagnostic appears"; those tests make the 12 names de facto vocabulary that A-5 (`matrix:27`, `(c) PENDING`) reserves. The 12 kebab-case names also differ in count/style from PR #203 §7.2's 15 `R-ID-REFUSE-*` names (lane C ledger), i.e. a new naming convention appears despite "no new namespace". Plan global constraint "Never add … a new refusal-code namespace" (plan:21) is breached in substance.
- Fix: tests should assert the existing refusal face + a documented non-contract detail (or a private enum with an explicit "not a contract code" comment), and §3 should say the strings may change without a contract delta. Add an explicit A-5-owner note to P-7.

### W2C-10 — MAJOR — S1's declared write scope omits the files its own blast radius and stop guard say it may need to re-baseline
- Anchor: plan:44–46 (S1 exclusive write paths: `src/gate3/fixturegen.py`, new test only) vs plan:69 ("Known consumers: ~17 test modules, `src/vip_fvs/coordinator.py`, …") and plan:71 (stop guard contingent on changing expectations in rows that assert `track_ID`/`modification_time`/`duration`/`id`).
- Evidence (CODE_STATE): 16 `.py` test modules under `tests/` import `fixturegen` (MEASURED: `grep -rl fixturegen tests --include=*.py | wc -l` → 16) plus `src/vip_fvs/coordinator.py:344,424`. Any re-baseline of those consumer assertions is an undeclared write surface (no `W-*` owner, no P-3 grant text for them; `src/gate3/AGENTS.md:15` forbids widening).
- Fix: enumerate the consumer paths S1 may edit in the exclusive write paths and P-3, or state explicitly that consumer expectations must not change and the slice stops if they do.

### W2C-11 — MINOR — "verifier … compares a now-proven quantity" is an unconditional IT-8 efficacy claim
- Anchor: packet:151 ("Once the bundle gate and the bind gate are sound, the verifier's existing … check (`:385-386`) compares a now-proven quantity").
- Evidence (CODE_STATE): A-7 is `(c) PENDING` (`matrix:29`) and the packet's own §5 promises IT-8 "gains neither derivation nor a claim"; WBS:257/`:9` keep IT-8 PARKED_BLOCKED. The sentence asserts present-tense soundness of a verifier check for a rule that is not adopted.
- Fix: conditional wording ("would compare … only if §3 is adopted"); delete any implication of IT-8 progress.

### W2C-12 — MINOR — a3:27 is misquoted twice; a schema successor would be scoped against the wrong key count
- Anchor: packet:48 ("21-key closed body") and packet:52 ("21-key closed set").
- Evidence (CODE_STATE, lane A): a3:27 says "20 body keys + `evidence_sha256` = 21 total evidence keys, closed exact set"; the body is 20, not 21.
- Fix: "20-key body + digest". This matters because §4.4's "successor to `D-2`" decision turns on which set is closed.

### W2C-13 — MINOR — §3's "evaluation order" disagrees with the plan's evaluation order
- Anchor: packet:82 lists `PROBE-ID-UNUSABLE` **before** `COUNT-MISMATCH`; plan steps 6/7 (plan:120–122) evaluate count before probe-id.
- Evidence (CODE_STATE): an input failing both yields different diagnostics in the adopted text vs the plan; §3 says "in evaluation order", so the string is contract text (before A-5 types it).
- Fix: one order in both documents.

### W2C-14 — MINOR — C-5's normative premise is uncited, and is currently unimplementable anyway
- Anchor: packet:31 ("a legal-per-spec `tkhd` cannot be the last child, so `size==0` must be refused too").
- Evidence (NOT_OBSERVED): no ISO/IEC 14496-12 clause is cited and no spec file exists in-repo; `_boxes` would parse a trailing `size==0` tkhd cleanly (`container.py:63-64`). The conclusion may be right (fail-closed is safe), but the adoption text states it as spec fact.
- Fix: cite the normative clause or reword as an explicit conservative refusal; combined with W2C-3, this clause should probably be dropped.

### W2C-15 — MINOR — S1's consumer citation points at a non-existent path
- Anchor: plan:69 "`prototypes/…/functional_prototype.py:129-133`".
- Evidence (MEASURED): `find . -name functional_prototype.py` → only `./src/gate3/functional_prototype.py`; its `:129–133` is the `generate_fixture` import/call. There is no `prototypes/.../functional_prototype.py`.
- Fix: correct the path. (Measured "~17 test modules" vs 16 `.py` modules is within "~"; not a defect.)

### W2C-16 — MINOR — B-9's use of `design:427` over-reads an open request for a different module
- Anchor: packet:58 (Governing text: `matrix:28`; `design:427`).
- Evidence (CODE_STATE): `design:427` is A-6's request to approve `composed_temporal.py` — a different module, and itself a request, not a grant; `matrix:28` is the governing text and is `(c) PENDING`. This is the same over-read class the lane-C ledger flagged as F-B1 in PR #203, recurring here.
- Fix: cite `matrix:28` only; say plainly that no record yet authorises a second Gate-3 module.

### W2C-17 — MINOR — §5's A-11/IT-8 row implies the bundle check is already the authorised refusal subset
- Anchor: packet:187 (A-11/IT-8 row: "Scope is cut to bind + bundle validation. The verifier is untouched, so IT-8 gains neither derivation nor a claim").
- Evidence (CODE_STATE): `matrix:33`'s refusal subset is scoped to the verifier/shared preview; `matrix:62` names the verifier guard. Bundle validation is a different surface and needs the B-5/P-5 disposition (as §6 correctly says). The §5 row reads as if the bundle check were already covered.
- Fix: say "bind + bundle await B-5/P-5; neither is IT-8's authorised refusal subset".

## C. Authority audit (task items b and d)

- **No manufactured authority found.** §2/§11 keep A-7 `PENDING`; §3 says it "does not itself authorize implementation"; IT-8 stays `PARKED_BLOCKED`; no grant/PASS/witness/`AUTHORIZED_CURRENT` marker is fabricated; no contradiction of `WBS:257` ("Adoption is NOT granted"), `matrix:29` (A-7 `(c)`), `WBS:9`, or IT-8's park. ADR-0003's disabled-enforcement wording is respected.
- **What is over-claimed instead:** §5 resolves A-1 and A-12 "at design level" and drops them from §6 entirely (W2C-4, W2C-5); §4.6/§5 assert verifier readiness (W2C-11); B-10 converts an open precondition into a label with no carrier (W2C-8). These are decisions by assertion, not grants.
- **Conflict resolution honesty:** A-5 partial (W2C-9); A-6 honest in §5 but citation-overreached (W2C-16); A-7 honest; A-9 **omitted/papered over** (W2C-7); A-11/IT-8 careful but §5 phrasing overstates (W2C-17); A-1/A-12 over-claimed (W2C-4, W2C-5).
- **Forbidden surfaces:** neither document instructs edits to the canonical WBS, `schemas/**`, `container.py`, `refinement.py`, `source_snapshot.py`, `real_source_probe.py`, `local_preview.py`, the verifier, Gate-0, protected media, or merge; plan global constraints (plan:19–27) are explicit. The only write-scope gap is the undeclared consumer-test re-baseline (W2C-10).

## D. Verdict and required fixes

**DO_NOT_SHIP.** To ship: (1) fix §3 W2C-1/W2C-2/W2C-3/W2C-6 and the A-9 row W2C-7; (2) demote the A-1/A-12 "resolved by assertion" rows to prerequisites or explicit unresolved conflicts (W2C-4, W2C-5); (3) give the B-10 label a real carrier or drop Tier 2 (W2C-8); (4) make diagnostic pinning A-5-safe (W2C-9); (5) fix the plan's S1 write scope and the small citation drifts (W2C-10, W2C-12, W2C-14, W2C-15, W2C-16, W2C-17).
