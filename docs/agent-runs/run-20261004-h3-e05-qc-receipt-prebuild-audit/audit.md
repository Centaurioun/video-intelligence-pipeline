# H3-E05 QC / Receipt Prebuild Audit

**Task:** `H3-E05-QC-RECEIPT-SCOPED-LOCATOR-PREBUILD-AUDIT`

**Status:** `E05_PREBUILD_ORACLES_READY`

**Audit base:** `9095573c3090700859a8c7f445b545f2daa9a358`

**Frozen Core:** `h3-e05-core-v1.0.0`

**Frozen Core SHA-256:** `ab7bedbb7b5803a0e51692d8bb0040100a73ecb18395e832de361c52a7ec2d29`

**Dependency:** `H3-E04 HARD_BUILD`; exact dependency candidate/head was not provided in this prebuild task and remains a launch-time reconciliation input.

**Scoped locator contract:** Git blob `8dcbaaff709457652c9bc46ccf627f3854ae4f66` (`Locator source observation semantics v1`).

## Scope and evidence

This is a read-only code/contract audit. No product code or tests were changed or run. The three requested outputs are the only task artifacts. The six inspected modules at the audit base match the Frozen Core's listed fingerprints:

| Module | Observed blob | Frozen Core fingerprint | Match |
|---|---|---|---|
| `src/gate3/qc.py` | `e9161a659625dea00fb2b2cb5d269c2cc56de5af` | `e9161a659625dea00fb2b2cb5d269c2cc56de5af` | yes |
| `src/gate3/verify.py` | `9f46cec0e0c2f94a9997bcefea58c0672dce68b0` | `9f46cec0e0c2f94a9997bcefea58c0672dce68b0` | yes |
| `src/gate3/receipt.py` | `e009a25a49aed071c45be37f2e72b1b2a4af42e1` | `e009a25a49aed071c45be37f2e72b1b2a4af42e1` | yes |
| `src/vip_fvs/real_preview_verifier.py` | `da5145cc94ccc7186978151113680b210d1a0e67` | `da5145cc94ccc7186978151113680b210d1a0e67` | yes |
| `src/vip_fvs/real_preview_qc.py` | `9b42e82439318fbbe1a0372eba8d1793d33a5442` | `9b42e82439318fbbe1a0372eba8d1793d33a5442` | yes |
| `src/vip_fvs/real_preview_receipt.py` | `846a5a9c065e50bf7a823bc795d3f180c260c260` | `846a5a9c065e50bf7a823bc795d3f180c260c260` | yes |

The audit base is the synchronized active repair branch tip. At start, `main` equaled `origin/main` at `0f5b2c22965870578a4f57bd5fdcf84569c07a89`; the active branch equaled its remote at the audit base above. The active branch does not descend from `origin/main`; both observations are retained without merging. Pre-existing untracked state was preserved and excluded from this task's commit.

## Oracle disposition

Detailed, machine-readable acceptance oracles are in [oracle-map.json](oracle-map.json). The required future matrix should treat each mismatch as an independent refusal case and assert the refusal reason or a stable fail-closed class. Passing producer-generated claims alone is never an oracle.

The existing code already has focused checks for output digest, source digest/revision, tool digests, plan/placement/mapping/authorization bindings, selected stream/timebase/PTS, producer attempt separation, output stream/timing, receipt attempt agreement, non-production flags, and sealed receipt readback. The E05 work still needs the generalized multi-placement/multi-source cross-product: identities and digest sets must be complete and order-aware, and status must be attributable to the same exact attempt and output.

## Evidence semantics

- `TechnicalQC` is technical evidence only. A PASS must be supported by independent verification and measured output facts (stream count, timebase and duration agreement). It is `MEASURED`; it cannot imply visual or editorial suitability.
- An explicit human ACCEPT remains `EDITORIAL_INFERENCE`, bound to its decision and review-bundle digests. It cannot be synthesized from TechnicalQC.
- Visual suitability and audio observation remain `NOT_OBSERVED` unless a distinct human observation artifact is supplied and bound. Neither can be inferred from the output probe or technical PASS.
- A successful receipt remains non-production: `production_eligible=false`, `export_eligible=false`.

## Scoped source-locator finding

**Disposition: `CORE_SUCCESSOR_NEEDED`.**

`verify_preview` sends `source_path` as a pathname argument to `_probe_source`/`ffprobe`, then later calls `_sha256(source)` on that path. These are separate opens of a mutable locator. Thus the digest check proves the bytes present when hashing occurred, but does not prove that the bytes consumed by `ffprobe` were those bytes. The verifier independently reopens the mutable source locator.

The scoped locator contract says a locator is only a time-bounded occurrence observation, not content identity or a lock. Any `MEASURED` byte authority must consume the exact verified bytes through a private snapshot or a stable handle whose consumed bytes remain bound to the expected digest; a stable descriptor alone does not prevent in-place mutation. Hashing a path and then asking a tool to reopen it is explicitly insufficient. Missing, unreadable, or mismatching bytes fail closed.

The Frozen Core asks for independent source rehashing and remeasurement but does not require the remeasurement tool to consume bytes bound to that same verified digest. The locator contract fingerprint is also absent from the Frozen Core's consumed-contract list. This is a real verifier gap, but the acceptance contract must first be reconciled or versioned so implementation can be judged against the stable-byte invariant. Do not dispatch E05 as READY under the current core until that successor/contract reconciliation records the invariant, exact consumed contract fingerprint, and adversarial oracle.

## Future deltas and write boundary

Recommended core successor delta: require a private verified source snapshot or equivalently protected byte source; hash and probe that exact byte object; refuse any source mutation/substitution between verification and tool consumption; bind the snapshot identity/digest into verifier evidence and the receipt lineage. Add a race/adversarial oracle that swaps or mutates the locator between the currently separate hash/probe operations and proves the verifier cannot report PASS for unbound bytes.

This audit made no edits outside the requested output directory. The future E05 implementation write paths remain those frozen in the Core: the six named Gate-3/real-preview modules, the two listed focused tests, and `.orchestration/remaining-work/runs/H3-E05/`. Any successor Core must update the exact authorized path/contract set if needed. No canonical-main integration is authorized.

## Review and next action

The independent review is recorded in [independent-review.md](independent-review.md). The E05 prebuild oracle package is prepared, but `H3-E04 HARD_BUILD` and scoped-contract successor reconciliation are launch prerequisites. Resolve those exact refs, publish the successor Core/hash if the owner workflow accepts the contract delta, then regenerate/reconcile the launch overlay before dispatch.

The reviewer requested a wording correction to distinguish the future source-byte-count acceptance criterion from current code behavior. `oracle-map.json` now states that current verification reads/hashes the source once and compares that single measured size against both producer-recorded before/after counts; it does not claim two independent source measurements. The JSON parse and diff checks were rerun after this correction.
