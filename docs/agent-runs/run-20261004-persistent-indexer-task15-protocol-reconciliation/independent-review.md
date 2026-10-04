# Independent Review — Task15 Verification Protocol Amendment

**Run/lane:** `PERSISTENT-INDEXER-LEDGER-V1-TASK15-CURRENT-STATE-VERIFICATION-PROTOCOL-RECONCILIATION` / `REVIEW-TASK15-PROTOCOL-01`
**Review mode:** independent, read-only code-review agent
**Requested model/reasoning:** GPT-6 Luna / medium
**Reviewed amendment base:** `d0693c8906b28213e9adff6028dc3ec59791df28`
**Reviewed amendment SHA-256:** `9dc1ad2c3ae998ed83705759ab1d9fcef995b9e8101a221b06eac3eed56b8f68`
**Original plan SHA-256:** `374fa6eb4bcd456a5954a39f0f56968ff3452c38a714434da25682435bdddc06`
**Task15 evidence reviewed:** `f764ff39d7df1d4c6239fb730239fcda375364ba`
**Verifier source inspected:** `scripts/verify-remaining-work-atlas.py` and `scripts/preflight-remaining-work-launch.py` from the Task14 evidence checkout.

## Disposition

**ACCEPT — protocol only.** The amendment is a forward-only verification-procedure reconciliation. It does not establish Task15 implementation completion.

## Challenge results

- **Historical verification was initially too dependent on the existing flag.** The current `--historical-launch-pack` path uses supplied manifest data and current file paths; it does not itself prove immutable saved candidate/core/overlay identity. The final amendment closes this gap by making the flag structural evidence only and requiring launch-snapshot and generated-candidate commit/tree binding, per-path Git blob IDs plus SHA-256, prompt-to-core/overlay byte comparison, and a blocker on missing or mismatched historical objects. The draft specifies reproducible `git cat-file` / `git rev-parse` checks and includes launch-bootstrap evidence when relied on.
- **Current packet refusals could otherwise hide a regression.** The final amendment requires each `EXPECTED_FAIL_CLOSED` result to cite the exact current Atlas state and corroborating overlay/materialized-base evidence with commit/blob identity. It also requires current Atlas verification to PASS, focused/adversarial preflight tests to pass, and an independent review; unexplained or regression-caused refusals remain failures. Current preflight cannot substitute for historical Batch-006 authentication.
- **Candidate/controller evidence could otherwise be mixed.** The final amendment runs the repaired candidate's verifier/preflight against the exact current controller data root using supported `--root`, or requires relevant script/helper blob identity when using the controller checkout. It records invocation source commit/tree and blob IDs. The reviewer confirmed `--root` support in the verifier and preflight scripts.
- **Boolean/integer parity remains a real blocker.** The receipt records that `ordinal: true` was accepted by the runtime validator after recomputing the digest, even though the schema rejects booleans. The amendment keeps parity repair and focused/adversarial reruns as prerequisites and disallows classifying that defect as expected packet drift.

## Review history note

The first review attempt could not see the uncommitted amendment from the reviewer checkout and therefore did not assess its exception wording. The reviewer was directed to the exact absolute amendment path, assessed the draft, raised the historical-authentication gap, then raised two precision conditions. The final reviewed revision incorporated those conditions and received the ACCEPT disposition above. No files were edited by the reviewer.

## Remaining execution conditions

Before implementation Task15 can pass, the separate boolean/integer parity repair must be present; the exact repaired implementation candidate and then-current controller snapshot must be bound; immutable historical evidence for Batches 001, 002, and 006 must authenticate; current Atlas/C03/registry state must validate; and every former Batch-006 packet preflight result must be classified from its exact corroborated current reason. Historical authentication failure remains a real blocker.
