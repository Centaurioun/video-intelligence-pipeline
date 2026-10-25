# Run record — G0.1.4 Stage-B Git anchor identity portability design

- **Goal:** `VIP-WBS-G0-1-4-GIT-ANCHOR-PORTABILITY-DESIGN-20261025`
- **Mode:** docs-only design + authority assessment. **No product, test, fixture, contract, receipt, snapshot, or evidence artifact was modified.**
- **Base:** `078fd6f4b25cc1f684b16e249700e241b79cbe1c` (`origin/main`, merge of PR #195)
- **Branch:** `docs/g0-stageb-git-anchor-portability-design-20261025`
- **Worktree:** `.git-anchor-worktrees/design` (isolated; shared checkout left untouched)
- **Date:** 2026-10-25 (Europe/Istanbul)

## Deliverables

| Path | Purpose |
|---|---|
| `docs/superpowers/specs/2026-10-25-g0-stageb-git-anchor-identity-portability-design.md` | Design + authority assessment (main deliverable) |
| `docs/agent-runs/run-20261025-g0-1-4-git-anchor-portability/SIX_CYCLE_REFINEMENT.md` | Six-cycle iterative refinement record |
| `docs/agent-runs/run-20261025-g0-1-4-git-anchor-portability/README.md` | This run record |
| `.../evidence/probe-identity.md` | Empirical identity/timestamp/encoding/history probe (MEASURED) |
| `.../evidence/probe-script.py` | Reproducible probe script (sha256 `0fb8969d4aac02c293bb1acc6fe6c0f79465c440b4e6e7a83a112ecb8badfdae`) |
| `.../evidence/probe-raw/{environment.log,baseline-pytest.log,probe-run.log}` | Raw probe/environment/baseline logs |
| `.../evidence/authority-audit.md` | Independent frozen-contract/authority audit lane |
| `.../evidence/red-test-matrix.md` | RED/GREEN test matrix design lane |
| `.../evidence/independent-review.md` | Independent adversarial review of the design doc |
| `.../evidence/verification-20261025.log` | Re-executed fact checks for every high-leverage claim (blob hashes, ancestry, absence greps with return codes, zero anchor commits, docs-only status) |
| `.../evidence/broad-baseline-20261025.log` | Broad `tests/gate0/unit` rerun at base (814 nodes) |
| `.../evidence/verify-workspace-{design,base}-20261025.log` | `scripts/verify-workspace.sh` output on the design worktree and on pristine base `078fd6f4b` (identical 4 pre-existing environment/worktree failures; high-confidence secret scan PASS in both) |

## Result summary

- **Root cause (MEASURED):** `_git_input` (`src/gate0/feasibility/macos_stage_b_evidence_anchor.py:39-58`) passes a *replacement* environment to `git` (PATH/HOME/GIT_CONFIG_NOSYSTEM/GIT_CONFIG_GLOBAL/GIT_TERMINAL_PROMPT/LC_ALL) with no `GIT_AUTHOR_*`/`GIT_COMMITTER_*`, so `git commit-tree` resolves identity from repo-local config and then host auto-detection. Observed #194 Linux failure is a direct consequence; macOS passes only because the host identity is auto-detectable. The defect is **latent** today — #194 repaired the fixtures, so CI is green; P1a removes the product-level dependence rather than a currently failing test, and the #194 red baseline is evidence the dependence is real.
- **Additional measured host-config leak:** repo-local `i18n.commitEncoding=ISO-8859-1` adds an `encoding` header and changes commit bytes/SHA.
- **Contract (MATCHED):** no frozen contract requires host or caller identity; S7 predicates bind parent, exact added path set, tree, and anchored byte equality (P18a), and the S7 SHA is recorded forward only (S10/S11/S13 `NAMES_COMMIT`). Identity/timestamp are unprotected metadata outside the seal.
- **Historical safety (MEASURED):** zero real S7 anchor commits/SHAs exist in the object DB, docs, or tests → changing future anchor synthesis cannot rewrite any recorded evidence.
- **Deviation found:** S7 creation/verification failures report `EVIDENCE_REFERENCE_UNRESOLVED` although the frozen stage table assigns N3 failures `PREBUILD_ANCHOR_NOT_FROZEN`; unasserted by tests.
- **Recommendation (design only):** private fixed synthetic non-personal identity + explicit UTF-8 commit encoding (P1a); failure-class conformance (P1b, independently rejectable); new `tests/gate0/unit/test_evidence_anchor.py` (P1c), which V7 Task 7 requires but which is absent from canonical history.
- **Authority:** **NOT AUTHORIZED for implementation.** `anchor.py` is absent from the live successor write inventory; V7 Task-7 authorization is consumed; `AGENTS.md` line 14 requires separate explicit approval. A bounded packet is proposed in design doc §10.4; blockers B1–B5 recorded.

## Verification performed

- `origin/main` synchronized at `078fd6f4b`; PR #194 merge and all main CI runs after #195 `success` (`gh`).
- Frozen blob hashes re-verified for the Rev-18 spec, V7 plan, successor spec/plan, and owner authorization records.
- Local broad suite at base: `PYTHONPATH=.:src .venv-gate0/bin/python -m pytest -q tests/gate0/unit` → **814 passed**, exit 0 (`evidence/broad-baseline-20261025.log` records 814 passed in 208.91 s; the independent reviewer's rerun returned 814 passed in 258.13 s). The CI broad-job selection (1,024 passed, 64 skipped on 3.11+3.14) is a different node selection and is not compared numerically.
- Probe scenarios a–h executed in temporary repositories only (macOS 27.0.1 / Darwin 27.0.0 arm64, git 2.55.0, Python 3.11.9); personal values sanitized.
- Lineage checks: no deletion commit and no main-lineage commit for `tests/gate0/unit/test_evidence_anchor.py`; successor docs not ancestors of main; no live FV5 path-set enforcer.
- Independent review lane (`evidence/independent-review.md`): **PARTIALLY_VERIFIED**, 0 blocker / 6 major / 12 minor / 4 nit; all findings corrected before commit (see design doc §13.1 and the reconciliation table below). The review does not authorize implementation.
- `scripts/verify-workspace.sh` run before commit: high-confidence secret scan PASS, no tracked credential file; its 4 FAIL lines reproduce identically on pristine base `078fd6f4b` and are attributed (topic-branch checkout, sandboxed system-python pycache, unmaterialized `external/` sources, owner-local ignored `.env.local`) in `evidence/verification-20261025.log` and the two verifier logs.
- Cited facts re-executed after drafting and captured in `evidence/verification-20261025.log` with exact commands and return codes (narrow identity grep rc 1; manifest `_git_input` grep rc 1; base Task-7 test `cat-file -e` rc 128; off-main test rc 0). Distinct nuance recorded: "commit identity" in the Rev-18 spec denotes commit-object identity, not a person identity.

## Disposition

- Design + authority assessment: **COMPLETE (docs-only)**.
- Implementation: **NOT STARTED / NOT AUTHORIZED**. Next executable packet: design doc §10.4 (`G0_1_4_ANCHOR_IDENTITY_PORTABILITY_REPAIR`), pending a bounded Owner authorization.
- PR: **#198** — https://github.com/Centaurioun/video-intelligence-pipeline/pull/198 — state **OPEN**, head `4c51765ce8d009c9a10917e8ca31a5e44b0b44c7`, base `078fd6f4b25cc1f684b16e249700e241b79cbe1c`, 15 docs-only files, `MERGEABLE`, **no auto-merge**, deliberately **OPEN and unmerged** (no Gate promotion, no WBS checkbox change). The PR body repeats that this design authorizes nothing.
- This run record was committed as `4c51765c`; a follow-up docs-only commit adds the PR reference above and changes no claim about verification.
- WBS: no edit in this PR; implication recorded in design doc §10.5 (G0.1.4 line 70 inventory entry; checkbox stays `[ ]`).

## NOT_OBSERVED

Linux empty-GECOS host behavior was not re-executed locally; GitHub macOS runner behavior for this path; Windows behavior; any real S7 anchor creation on authentic archive/media (out of scope).

## Independent-review reconciliation

| Review finding | Disposition |
|---|---|
| MAJOR 1 — inverted `_git_input` interface-manifest citation | Design §3.3/§6.5 corrected: no manifest entry exists (`git grep -c _git_input` → 0); manifested surfaces restated |
| MAJOR 2 — P1b under-specified vs the shared N4B leaf | Design §8.2 corrected: `_git_input`/`_fail` semantics unchanged; S7-only wrap route; N4B non-regression test required |
| MAJOR 3 — byte-identical SHA locks are flaky with unpinned timestamps | Design §8.4/§9 corrected: structural commit equality; SHA only within a bracketed same-second window |
| MAJOR 4 — false "PR opened" claim in this record | Corrected to the true pre-push state; PR number/head added by a follow-up commit |
| MAJOR 5 — over-attributed "#194 CI failure" repair | Corrected: P1a removes latent dependence; #194 repaired the fixture; base CI green |
| MAJOR 6 — verification-log grep citation | Corrected: log records both grep patterns with return codes; object-vs-person identity explained |
| MINOR/NIT (12 + 4) | Baseline artifact, host build, helper span, ambient-leak wording, duplicate sentence, per-call-site fallback removal, Appendix B commands, evidence classes, scenario crosswalk, two added alternatives, literal-set ownership, id-map warning — all applied |

Reviewer independently reproduced the 814-passed baseline, PR #194/CI state, successor §11 exclusion, V7 base non-ancestry, zero anchor commits, and that P18a/P18b/P18c, `derive_generation_identity`, and N4B seal propagation are unaffected.
