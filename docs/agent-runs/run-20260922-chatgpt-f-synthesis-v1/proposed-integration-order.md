# Proposed Integration Order

No integration is executed by ChatGPT F.

## Preconditions

1. Freeze this F head.
2. Run PF-N01-F-COLD-REVIEW on a fresh review branch.
3. If F is corrected, re-freeze the corrected head and re-review the bounded delta.
4. Only after a satisfactory F review should PF-O01-GRAPH-APPROVAL be requested.

## Proposed later order

### 1 — reviewed evidence packages, path-selective

On a controlled portfolio integration branch, deliberately copy the accepted run-package documentation from:
- Lane A @ 2833c24364db1b4a57db7d80fa7db47037e36e0f;
- corrected Lane B @ 4e1ab18cde0398f1c390b203005e0a67905d7329;
- Lane C @ aeb35c442568da70372c12ccff66d3b30e07cd16;
- Lane D @ 42ddc4e6f5d223b8ebbc11adfec92dac4b05c4e8;
- corrected Lane E @ 1e46352bc12cafd5745f48268e711d44b12171d1.

Do not merge whole branches mechanically. Do not import historical superseded B/E heads. Lane-D artifacts must be consumed with R2-D-01..03 attached.

### 2 — reviewed F synthesis package

Integrate this run directory only from the final cold-reviewed F head. Its DAG and maps are routing evidence, not Gate promotion or runtime authority.

### 3 — independent repository handoff reconciliation

After the reviewed evidence package is durably integrated, an independent state-maintenance/reconciliation worker should update canonical handoff surfaces that are materially stale, especially the Gate-0 controller/frontier. Preserve historical text through audit references rather than silently erasing chronology.

CTR-02 DEP-4 token must be reconciled only by the owning Gate-2/state-maintenance authority; do not guess the winning token in portfolio integration.

### 4 — ChatGPT Next Wave candidate work

Execute NW-G0-PLAN on the correct Gate-0 authority lineage. The new full plan must not be authored as a competing copy on the synthesis/integration lineage.

Execute NW-X-PORTABILITY on its own reviewed implementation branch with TDD. Integrate only the smallest reviewed verifier/test portability changes, not the entire Lane-E branch.

### 5 — owner-gated implementation and Mac-local evidence

Only after the corresponding owner nodes close should approved Gate implementation or Codex-local measurement enter an integration candidate.

Measured Mac artifacts remain attributed to their exact environment. Portable deterministic replay/packaging can be integrated separately and must not be made Mac-local simply because the measured inputs originated there.

### 6 — final reconciliation

After material Gate results, residual repair, or runtime evidence, run an independent final state reconciliation before any canonical-main promotion.

## Explicit non-integration

- no off-main Gate-1/Gate-2 certified implementation is mechanically merged merely because it was historically certified;
- no Gate-0 broken frozen plan is edited in place;
- no provider/model/protected-media/production artifact is introduced;
- no FVS success is transformed into Gate promotion;
- no Codex runtime evidence is invented or pre-certified.
