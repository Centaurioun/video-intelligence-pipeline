# H3-A07 Task 11 False-Green Prebuild Audit

## Disposition

`A07_TASK11_PREBUILD_READY` — design-only packet complete for the seven requested attacks. This status does not mean H3-A07 is ready to build. `H3-A06` is an unsatisfied hard build dependency (`PLANNED` in the supplied controller snapshot), so do not launch A07 BUILD. No live Stage-B, provider, build, signing, test, or product/test mutation was performed for this packet.

## Authority and examined state

- Stable controller reference and packet base: `85c154e044a109742c9e806aee2ea8515068887d`.
- H3-A07 Frozen Core: `.orchestration/remaining-work/prompts/H3-A07/core.md`, version `h3-a07-core-v1.0.0`, SHA-256 `999d100bcb7f79e9f4f3d1335944cfe3ffad8f2b59bf9cfc1f65334560699ce7` (verified against the file).
- H3-A07 core says successor Task numbering comes from the projection-dataflow successor spec/plan and explicitly forbids substituting the older Rev-18 V7 Task 4–12 numbering (`core.md:13`). Task 11’s four required false-green names and one-writer rule are at `core.md:82-83,97-100`.
- Atlas records H3-A06 and H3-A07 as `PLANNED`, with A07 depending on A06 through `HARD_BUILD_DEPENDENCY`; A06 unlocks A07. No A06 run/verification artifact exists at this base. This agrees with the owner-supplied dependency state.
- Consumed contract objects are available by immutable Git blob IDs: spec `d3d7a4611e375317e651049bceb345fe0d879744`, plan `5770a349b2b052e201d9c49b78092cb41bb38d39`, and amendment `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96`. At this base their named filesystem paths are absent. The current H3-B05 checkout also contains only an untracked, partial spec-path copy; it is not a substitute for the pinned blob. The packet therefore cites blob IDs and labels implementation behavior `NOT_OBSERVED`.

## Source and function map

At the stable base, `src/gate0/feasibility/` and the planned successor test files are absent. In particular, `macos_stage_b_evidence_boundary.py`, `macos_stage_b_evidence_projection.py`, `macos_stage_b_evidence_seal.py`, `macos_stage_b_evidence_constants.py`, `test_evidence_boundary.py`, `test_evidence_projection.py`, `test_evidence_seal.py`, `test_evidence_constants.py`, `evidence_dag_fixtures.py`, and `evidence_dag_interface_manifest.py` cannot be inspected as current implementation. No acceptance result or specific runtime false-green is claimed.

The pinned successor contract does name the future seams: `capture_signed_image_projection_source(application)`, `_parse_signed_image_projection_source(source, measured_primitive)`, `project_signed_image(source, measured_primitive)`, `seal_n4b(s7, handoff)`, `_bind_n4a_handoff(capability, handoff)`, and `_claim_n4a_lifecycle(...)` (spec blob `d3d…`, §§5–7; plan blob `5770…`, Tasks 1–10). Task 11 assigns its four required tests to boundary/projection/seal test files and fixture support (plan blob `5770…`, Task 11). These are contract targets, not observed functions at base.

The separate, dirty H3-B05 working tree has untracked helper candidates at `tests/gate0/unit/evidence_dag_fixtures.py` and `tests/gate0/unit/evidence_dag_interface_manifest.py`. Their visible function names include `scan_production_effects` and `load_plan_contract`; they are not part of this packet base and import successor modules that are absent there. They are not treated as authoritative or used as test oracles.

## Attack-design conclusions

The four core-named challenges remain distinct: (1) old seal contract/signature versus the new handoff contract; (2) fixture-derived expected values versus an independent verifier oracle; (3) literal canonical manifest bytes and digest; and (4) a missing required member masked by an empty/default fallback. Three additional required challenges are assigned separate test functions: implementation-owned path lists cannot define the expected path set; copied/value-equal capability cannot claim a registered handoff; and old Rev-18 V7 task numbering/spec cannot satisfy the pinned successor contract.

For the canonical `identity.json` literal, the successor plan/spec give an independent 2,110-byte UTF-8 vector with no BOM or trailing LF and SHA-256 `44391c8f9e0bde48dd2a5738526428f993056e7bf1a3a211f2f9def8b78ec310` (spec blob `d3d…`, §8; plan blob `5770…`, Task 5). The expected bytes must be embedded/derived solely from that frozen literal, never from a production serializer, implementation-owned path/member constants, or fixture output.

The path oracle is a separate assertion from the byte oracle: use the eight fixed output paths from spec §3 as a test-owned literal and compare the complete resulting tree path set. A mutated implementation path list must remain detectable. The capability oracle is an identity check, not equality or numeric `id` reuse: pass a copied/value-equal capability against the live original registration, require refusal without consuming the original, then prove the original remains claimable once. The successor spec requires exact registered handoff referent identity (`registered_handoff_ref() is handoff`) and exact capability/context identity (spec blob `d3d…`, §6).

For the old-seal-signature attack, the prior V7 interface manifest explicitly declares `seal_n4b(s7, capability: N4ASealCapability) -> SealResult` at `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md:5211-5224`, with a concrete old-form call at line 25263. The successor signature is `seal_n4b(s7, handoff: N4ASealHandoff) -> SealResult` (spec blob `d3d…`, §5; plan blob `5770…`, Task 7). Pass the old capability object as the second argument to the successor contract and require fail-closed refusal; the expected new argument contract is independently pinned to the successor blob. The exact runtime rejection behavior remains `NOT_OBSERVED` until implementation exists.

For stale numbering, bind the acceptance fixture to the A07 core version/hash and successor spec/plan blob IDs. Deliberately substitute the old V7 Task-11/12 mapping from `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md` and require it to fail contract matching. Do not infer successor task ownership from the old plan.

## Verification boundary

This was a read-only source/contract audit. No pytest, live Stage-B, build, signing, provider, or media operation was run. `python3` parsed both JSON maps, the frozen-core SHA-256 matched the supplied value, and `git diff --cached --check` passed. The high-confidence secret scan found no tracked-file matches. `bash scripts/verify-workspace.sh` was run and returned exit 1 with two repository-wide failures: `local branch is not main` (this task is on its requested execution branch) and `reference-pack source/map integrity status is INPUT_NOT_AVAILABLE`; the other reported checks passed. No unrelated verifier repair was attempted. The branch contains only this packet’s four documentation outputs; independent review and end-of-task Git synchronization are recorded separately.
