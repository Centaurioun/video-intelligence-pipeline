# Graph reconciliation memo

## Compact handoff

```text
STATUS=COMPLETE
LANE=graph-reconciliation
RUN=run-20260922-real-source-fvs-mainline-v1
BASE=aed09ca6404c20609d6d14bd11e46e8392254fb9
CURRENT_MAIN_AT_GRAPH_AUDIT=aed09ca6404c20609d6d14bd11e46e8392254fb9
REMEDIATION=origin/remediation/real-preview-autonomous-v1@29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504
IMPLEMENTATION_BASE=14cb15862bbc5ddfb64c6711bc07a2047edac560
MERGE_BASE=e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b
COUNTS_MAIN_REM=11/264
VERDICT=PATH_UNION_RECOMMENDED
BLOCKERS=none for graph analysis; canonical integrator must select approved paths
```

## Verified topology

`git fetch --prune origin` confirmed:

- `origin/main` = `aed09ca6404c20609d6d14bd11e46e8392254fb9`;
- `origin/remediation/real-preview-autonomous-v1` =
  `29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504`;
- merge base = `e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`;
- `git rev-list --left-right --count origin/main...origin/remediation/real-preview-autonomous-v1`
  = `11 264`.

The accepted implementation receipt identifies `14cb1586` as the final
implementation head. It is an ancestor of the remediation tip, but not of
current main. The remediation branch therefore contains both the accepted
implementation and a long, later diagnostic/remediation history; its tip is
not a safe cherry-pick unit.

## Minimum coherent import

There is no small independent commit range that reconstructs the accepted
implementation: the real-source modules depend on the earlier FVS, Gate-3,
persistent-index, and local-semantic foundations in the implementation line.
The lowest-risk minimum is a final-tree path union assembled on a fresh
main-based integration branch, with source SHAs recorded in the integration
ledger:

1. Start at current `origin/main`; retain all 11 main-only commits and their
   handoff/audit history.
2. Import the accepted implementation tree from `14cb1586` only for its
   approved product surfaces: `src/vip_fvs/`, the required `src/gate3/` and
   `src/gate0/arms/semantic.py` support, `experiments/persistent_local_index/`,
   `schemas/vip_fvs/`, and corresponding `tests/vip_fvs/`, `tests/gate3/`, and
   persistent-index tests/fixtures. Do not import generated media, caches,
   model weights, or experimental external trees.
3. Layer the remediation product delta in dependency order. The code-bearing
   commits after `14cb1586` are, in order:

   ```text
   e5644a12  independent real-preview verifier and QC
   0c9cdd76  sealed real-preview receipt
   7e5983e9  authorized real-preview CLI chain
   2a6dc01b  verifier/receipt binding
   7f8a5a70  independent output probe
   c516de64  evidence binding hardening
   8b39c69a  residual authority closure
   abac1e86  private temporary output
   d1fbf2a7  verifier binding to sealed authority digests
   3df871a6  successful-receipt attestation sealing
   f5bc8f23  bounded preview failure state
   41f480b3  canonical digest binding for legacy fixtures
   d252e61c  final authority/receipt boundary closure
   ad9da15e  adapter lifecycle test and v4 attempt evidence
   ```

   (`de197097`, `4a94879c`, and `9e5e9921` are earlier remediation-line
   changes already represented in the accepted `14cb1586` implementation
   baseline; do not replay them after that baseline.)
4. Import only the approved provenance/evidence records: real-source
   acceptance records, the remediation ledger plus v3/v4 authorization JSON,
   selected certification/remediation lane memos, and diagnostic portfolio
   records explicitly selected by the main integrator. Preserve original run
   paths and record that preview media paths/digests refer to external local
   artifacts, not repository-tracked media.
5. Integrate policy commit
   `5565e14e091d7937a3cf46137586390c3b1c4ca9` semantically, not as a raw
   three-file replacement. Preserve current-main governance text, then add
   bounded autonomous-remediation requirements to `AGENTS.md`, section 10A of
   the remote-durability protocol, and section 4 of the next-plan document.
6. Add current-main-owned handoff overlays only after the selected tree passes
   tests; do not take the remediation branch's stale project-document
   snapshots wholesale.

This path-union method avoids replaying the historical run/evidence files and
rejected/experimental lane records that are not part of the approved
milestone. If commit provenance is required for an individual file, cite its
origin SHA in the integration ledger rather than replaying unrelated commits.

## Conflict risk

The three-way graph comparison reports three governance-document conflict
surfaces, all additive and manually resolvable:

1. `AGENTS.md`: current main has owner-approved remote-durability items 44–50;
   policy commit `5565e14` adds a competing item 44. Preserve current items and
   append or fold the bounded-remediation rule without renumbering away main's
   policy.
2. `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`:
   retain current main and insert policy section `10A`; do not select the
   remediation snapshot wholesale.
3. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`: retain the current
   FVS/local-pilot overlay and insert the bounded-remediation paragraph in
   section 4; the remediation snapshot predates and would regress that state.

The implementation and test paths are additive relative to current main, so
their primary risk is missing dependency paths during an over-narrow import,
not textual merge conflict. Validate selected path closure with imports,
focused tests, and a no-secrets check before accepting it. Never merge or
cherry-pick the full remediation tip, reset main, or replay diagnostic/rejected
lane history merely to make the DAG linear.

## Evidence commands

```text
git fetch --prune origin
git merge-base origin/main origin/remediation/real-preview-autonomous-v1
git rev-list --left-right --count origin/main...origin/remediation/real-preview-autonomous-v1
git merge-tree e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b origin/main origin/remediation/real-preview-autonomous-v1
git log --reverse --oneline 14cb1586..29d79d0c5 -- src schemas tests
```

No product or canonical files were intentionally modified by this review lane;
the assigned lane memo is the only artifact to commit.
