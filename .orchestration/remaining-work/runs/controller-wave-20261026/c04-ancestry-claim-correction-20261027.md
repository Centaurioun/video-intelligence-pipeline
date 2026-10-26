# H3-C04 ancestry claim correction

Status: **APPEND-ONLY CORRECTION; shared-ledger disposition pending**
Observed canonical main: `02b7bb3b80aff301b657733155780b934fa70fba`
Candidate: `5d482a1016b97d663c57ad31d8bac21c19c8c799`

This record corrects two distinct ancestry statements without modifying their historical sources.

## False controller-ledger claim

At controller commit `83ed5503505fcb917516be9411d28a62442426db`, controller ledger blob `2c9214fc4cf9b07574a6e6748240ed2f7186f021` says at line 765, under `h3_c05.hard_dependencies.H3-C04`: `VERIFIED at 5d482a1016b97d663c57ad31d8bac21c19c8c799; ancestor of main`.

The candidate-to-main ancestry clause is false. `git merge-base --is-ancestor 5d482a1016b97d663c57ad31d8bac21c19c8c799 02b7bb3b80aff301b657733155780b934fa70fba` exits 1; merge base is `edde2579e8eb3ccd8954685b267e379afd6a159f`. Corrected interpretation: the historical candidate remains verified at its own candidate scope; it is not an ancestor of the observed canonical main, and whole-candidate adoption is not established.

## Misattribution in the design candidate

At the same controller commit, design candidate blob `18ffdddba8e7e1e24ae45fb9f3de2734a73c725a` says at line 104 that the historical receipt contains a false candidate-to-main ancestry claim. That attribution is incorrect.

The immutable receipt `.orchestration/worker-receipts/C/C04-JOURNAL-EXACT-VERIFICATION/areaC-v3-20261006-0090.json` is blob `9239bcd1521c0e5d12a9e5655310bd66efa6f926` at commit `f663aff69`. Its `/candidate/remote_branch_tip_descends_from_candidate` field at line 19 relates verification branch tip `7ce0d9604aaa1a9c27494519093af1451209075d` to candidate `5d482a…`; that ancestry check succeeds. The field does not assert that the candidate is an ancestor of main. Preserve receipt bytes unchanged.

## Current-main path and behavior evidence

The candidate and observed main have identical blobs for `src/vip_fvs/multi_source_recovery.py` (`355c3c6386484bcc74de0ccfaae9f8c4fa132fc8`) and `tests/vip_fvs/integration/test_multi_source_recovery.py` (`68c57302f5a53ecde92374a557201d72b14f6ebb`). `src/vip_fvs/real_source_service.py` differs: candidate `bfacd059456145b33a93825b724a877dda853ff1`, main `d308be5a1b300986f0c429a6a38b43c32ad0e777`.

Controller current-main verification command:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=experiments:src:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -vv -q tests/vip_fvs/integration/test_multi_source_recovery.py experiments/persistent_local_index/tests/test_source_lifecycle.py tests/vip_fvs/unit/test_real_source_service.py
```

Observed result: exit 0, 45 passed in 3.15s. This includes the exact recovery suite and bounded source-lifecycle/service tests on current main. It does not establish authentic-media runtime behavior, which remains `NOT_OBSERVED`.

## Bounded correction text for future ledger/design updates

Use: “H3-C04 candidate `5d482a1016b97d663c57ad31d8bac21c19c8c799` is historically VERIFIED at candidate scope and is not an ancestor of main `02b7bb3b80aff301b657733155780b934fa70fba`. The terminal receipt's ancestry field concerns verification branch tip `7ce0d9604aaa1a9c27494519093af1451209075d` descending from the candidate. Current main has exact matching recovery module/test blobs and passes the current-main focused suite; the candidate's `real_source_service.py` is not the current-main file. Whole-candidate adoption and authentic runtime are not established.”

This addendum is evidence and proposed correction only. It does not edit the ledger, design candidate, receipt, source, Atlas, WBS, or any frozen contract, and it does not itself admit a candidate or authorize downstream implementation.
