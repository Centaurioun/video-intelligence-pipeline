# H3-A05 attempt-4 independent VERIFY review

## Disposition

**PASS_WITH_LOW_SUGGESTION.** No blocker found in the Task-8 regression additions. The product diff from base `e98660b32078ac163b7b74655651bc55ad8315d3` to candidate `236e426b59d75df86bf09d53e4bf9d4e8c273e03` changes only `tests/gate0/unit/test_evidence_boundary.py`; the other changed path is the H3-A05 attempt handoff artifact. The candidate is based on the recorded base tree `d13a71821f6bf0fd116635918c0a26457c5b58df`. Review checkout HEAD was later (`59f2213de1ad27edcb7177fe09380b3d8ca4f9b1`); the test file has no delta between candidate and that HEAD. No forbidden source edits are present in the candidate diff.

## Findings

- **LOW suggestion — broaden the explicit self-reference assertion.** At `tests/gate0/unit/test_evidence_boundary.py:1321-1323`, the test checks that the B commit and tree SHAs are absent from `S9/identity.json`. That directly guards the expected identity metadata location and is consistent with the frozen Core's no-B-self-reference requirement, but does not assert their absence from every other committed B blob. The exact projection-byte assertions make an accidental value unlikely, but checking all eight S9 blobs would make the test oracle match the broad “no commit/tree/post-B identity inside B” contract wording. This does not block the candidate.

## Evidence and contract fit

- `core.md` and `core.json` resolve to the frozen `h3-a05-core-v1.0.0`; all five consumed contract object IDs listed by the Core resolve as Git blobs. Their pinned values match the Core's consumed-contract list.
- The added assertions compare the candidate B tree's path set against the inherited S7 names plus exactly the eight prescribed S9 names, compare every inherited `(mode, oid)` pair unchanged, require each S9 entry mode to be `100644`, and reread each S9 blob against the corresponding explicit handoff projection bytes.
- Existing exact parent assertion is retained. The new refusal test supplies an S7 anchor with mismatched parent lineage, expects the documented refusal, proves the seal's Git input writer was never called, and checks refs and reachable commit subjects remain unchanged. Together with the production path's use of `_git_input` for object writes, this is effective evidence for refusal-before-B-object-write on this refusal path.
- The test exercises a synthetic lineage and a single pre-write anchor-mismatch refusal; it does not establish live host/signing behavior or prove every refusal path separately. These limits are appropriate to this local/synthetic contract scope.
- Handoff records baseline `147 passed`, focused post-change `8 passed`, final pair `148 passed`, `git diff --check PASS`, and `behavioral_red: NOT_OBSERVED`. I did not rerun tests; these results are recorded evidence, not independently reproduced in this review.

## Scope observations

The attempt handoff artifact currently has `candidate_head_sha` and `candidate_tree` set to `null` even though this review was given the candidate SHA/tree identity. This is a handoff completeness issue, not a product-code finding; it should be corrected in the durable state before acceptance/adjudication. No push or integration was performed.
