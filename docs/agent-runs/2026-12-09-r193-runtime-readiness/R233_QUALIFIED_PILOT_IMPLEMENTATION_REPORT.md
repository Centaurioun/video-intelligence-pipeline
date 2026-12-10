# R233 Qualified Pilot Implementation Report

## Disposition

\`READY_FOR_R233_QUALIFIED_PILOT_INTEGRATION_REVIEW\`

R233 connects the historical R223/R228 technical identity with the R231/R232 phase-specific synthetic pilot lifecycle. The verified technical identity is separately issued from BUILD and RETRIEVAL authorities; it is not treated as permission. The supervised child consumes the parent-frozen BUILD envelope, digest, technical identity, configuration, query workload, attempt ID, and evidence namespace. It constructs the model-free 768-dimensional runtime before index creation, then binds the same runtime wrappers to the authenticated sealed snapshot.

All new retrieval checks are performed before query reservation and encoding. The attempt runner now makes BUILD input identity one-shot across attempt labels and serializes reservation checks so a previously consumed attempt ID cannot consume another workload before refusal.

## Repository and candidate

- Goal: \`VIP07-R193-REAL-WORLD-QUALIFICATION\`
- Task: \`VIP07-R233-QUALIFIED-RUNTIME-PILOT-INTEGRATION\`
- Branch: \`codex/vip07-r193-runtime-readiness-20261209\`
- Authorized base: \`abfb1af50079094b4102a86ac36f52eb69e48a9b\`, tree \`89ad743080aea6ecaab0a0d39e74983bf16af2a1\`
- Reviewed implementation candidate: \`0e01e8ca324dd68c72d8f8f7a1f9fba5988bad08\`, tree \`4bba8021e918fc5a9f61110b7f28ff6f811b2b9f\`
- Candidate commits are signed and their signatures verify.
- Canonical \`main\` remains \`8b726fdb38835b808deddf6a654b22575abb3889\`; no canonical-main integration occurred.

## Live technical identity

The signed model-free preflight record is \`R233_LIVE_IDENTITY_PREFLIGHT.json\`. It records all 18 exact comparisons as matched:

- R223 native receipt raw and canonical digests, historical binding file and binding digest, and historical source candidate/tree.
- V2 runtime ID and lock, complete 49-package set, interpreter, environment, Python version and platform.
- Full pinned model inventory, weight, processor, tokenizer, effective modality configuration and retrieval prompt.
- Four frozen qualification implementation digests and both POINT / VIDEO_WINDOW profile fingerprints.

The identities were reproduced as POINT \`92e14dca9cf186049b29ba1964bcd01a5c754720ac550102c4b61aa7eedd2754\` and VIDEO_WINDOW \`b2f9f5baa81332b4ced3e859b863496dae1740933e52448ed9f58a5f5832c51f\`, each dimension 768. The current application commit is recorded separately from the historical qualification candidate.

R233’s live check and supervised lifecycle performed zero physical model loads, actual inference calls, real/protected media access, provider calls, and downloads. The historic R223 native receipt records its own earlier authorized qualification run; it is not evidence of R233 execution.

## Implementation and verification

The phase authority payload is versioned to bind \`technical_identity_sha256\` consistently across BUILD and RETRIEVAL. A shared model-free wrapper construction boundary supports both the existing post-build path and a BUILD-authorized pre-build session. The session reuses its exact encoder wrapper instances after index sealing, preserving the same technical digest and run budget.

The fresh R233 lifecycle integration confirms one 768-dimensional synthetic window, one query invocation, a nonqualifying result, and returned source-native coordinates \`[0, 2)\` with timebase \`1/30\`. Child-side revalidation uses test-owned trust and issuer-status material. Unit cases refuse expired and revoked BUILD authority before index creation and expired/revoked retrieval authority after sealing.

Verification used the existing Python 3.13 “VIP07 R215 test” environment and passed **204 tests in 3.11 seconds** across pilot, video retrieval, R228, R231 and R233 unit/integration coverage. This includes the final replay-reservation regression. The command used `PYTHONPATH=src:experiments:tests/vip_fvs/unit:tests/vip_fvs/integration`, `python -m pytest --import-mode=importlib -q`, all `tests/vip_fvs/unit/test_pilot_*.py` and `test_video_*.py`, plus the R228/R231/R233 lifecycle, video reference retrieval, video retrieval persistence, and video serving integration suites.

The exact-candidate independent review inspected \`0e01e8ca324dd68c72d8f8f7a1f9fba5988bad08\` and reported **no material findings**. The reviewer did not execute tests or runtime operations.

\`scripts/verify-workspace.sh --feature-worktree --expected-head 0e01e8ca324dd68c72d8f8f7a1f9fba5988bad08\` passed, with one reference-pack source/map integrity check \`SKIPPED / NOT_OBSERVED\` because the external reference sources are absent from this isolated worktree. Development source authorization remains \`DISABLED_BY_OWNER\`. Gitleaks 8.30.1 scanned the two R233 implementation commits from the authorized base and found no leaks. \`git diff --check\` passed. Protected model loader, encoder identity, candidate validator, qualification, representation admission and shared persistence files remain byte-identical to base.

The R232 count is reconciled as **196 passed** in its final implementation report; the earlier 195 result in the preserved receipt remains historical.

## Frozen actual-loader feasibility

Safe actual-pilot reuse is **not feasible through the current frozen loader interface**. The loader requires the historical R223 candidate pre-call binding, whose validator admits the retired R221/R223 campaign identities and \`SYNTHETIC_ONLY\` scope, before it constructs \`SentenceTransformer\`. That binding is not a new operational release. The R223 attempt permission is not reused, and R233 did not call the controlled loader.

The minimum future change is a separately adjudicated loader boundary that composes verified technical identity with a current operational release while preserving the R223 binding as historical evidence only. Any change to a hashed encoder implementation would require explicit representation-fingerprint and qualification adjudication.

## Scope limits

R233 is technical integration evidence over deterministic synthetic fixtures. It is not an actual EG2 runtime load, a real-video retrieval benchmark, source-specific rights evidence, production activation, or Gate promotion. The next actual exploratory retrieval remains held pending the Architect’s operational startup and permission-cleared corpus disposition.
