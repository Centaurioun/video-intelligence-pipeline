# OP05-C Main Compatibility and M5 Qualification Checklist

Status: `READ_ONLY_ASSESSMENT; QUALIFICATION_NOT_RUN`

## Candidate binding

- Assigned base / current candidate: `2a6410f37ccb8f8da165106559bbc77a34d4fc83`
- Candidate tree: `2783bdb122e7f32275ded9688bf34947054abee3`
- Lane: `codex/vip-op05-c-main-m5`
- Current `origin/main` after fetch: `6fd926cbeae016047fdaf4d3acd2397c49795fed`
- `origin/main` is an ancestor of the candidate. The candidate includes the explicit `35be2c75f` merge of `origin/main` into `antigravity/vip-op04-main-compat`; no canonical-main write or merge was performed here.

## Main compatibility and overlap

Campaign 03 candidate `af6df128ed9728382174e9128cd94364cf35ea86` and `origin/main` have merge base `9881172999b096c9f57540bb25e30a5ef5e561f5`. Since that base, `origin/main` changed 37 paths. Comparing the Campaign 03 candidate to this OP04 candidate shows 72 changed paths, of which those same 37 are main-overlap paths. The remaining 35 are campaign-only changes. This overlap is already present in the candidate's main-compatibility merge; it is not evidence of an unresolved conflict. No content-level or runtime compatibility claim is made by ancestry alone.

The 37 overlapping paths are the active synthetic workflow and manifest, `conftest.py`, `scripts/verify-workspace.sh`, persistent-index CLI/provenance/indexer/storage and tests, and the Gate-1/VIP-FVS preview, source-snapshot, recovery, and FFprobe files. The exact path set is recoverable with:

```sh
git diff --name-only 9881172999b096c9f57540bb25e30a5ef5e561f5 origin/main
```

## Candidate-bound M5 prerequisites still to qualify

The OP04 authorization packet binds convergence only after M1 `F12`, M2 pooled-label reconciliation, M3 main compatibility, Gate-1, and a commit-bound Gate-2 successor certification. For this exact candidate, the following remain `NOT_OBSERVED` in this lane:

1. **M1 / F12:** run the focused App Sandbox entitlement and Security-Scoped Bookmark qualification against the exact candidate, including the narrow Swift tests and packaged-app build/inspection needed to establish the intended entitlement boundary. Campaign 03's Seatbelt `F11` evidence does not qualify distributed App Sandbox `F12`.
2. **M2 / pooled labels:** run the focused pooled-video-label regression and affected retrieval-study adapter checks against the exact candidate; verify key identity includes `(query_id, video_id, source_revision_id)` and that outputs preserve source-revision separation.
3. **M3 / main-compat:** verify the candidate's Gate-1/active-synthetic CI selection on the reconciled `origin/main` base, with current hosted checks and conflict state captured for the eventual execution branch/PR. An ancestor relationship does not establish green CI.
4. **M5 / Gate-2:** obtain successor certification bound to the final converged commit and tree, with **Conclusion A >= 8.0/10**. Historical Campaign 03 or pre-commit scores do not transfer to this candidate. Keep Conclusion B/full-product readiness separate and held unless independently satisfied.

The required dependency order is M1 `F12` + M2 + M3 main-clean qualification, then exact-head Gate-1 and commit-bound Gate-2 Conclusion A, then bind the M5 convergence SHA. The M5 convergence prerequisite does not authorize protected media/model operations, Personal Local activation, production delivery, or canonical-main merge.

## Qualification checklist for the next exact candidate

- [ ] Freeze final convergence candidate SHA and tree after all authorized M1/M2/M3 changes.
- [ ] Re-fetch `origin/main`; confirm ancestry and classify any new overlapping paths before qualification.
- [ ] Run only the focused F12/entitlement, pooled-label, and affected retrieval-study suites; preserve exact commands and results.
- [ ] Run Gate-1 against the final exact candidate and record each required predicate.
- [ ] Obtain commit-bound Gate-2 successor review; record separate Conclusion A and Conclusion B values and dispositions.
- [ ] Bind M5 convergence only if all stated prerequisites pass; otherwise record the precise blocked predicate.

No tests, CodeScene, media, model, provider, install, production, or canonical-main operations were run for this read-only assessment.
