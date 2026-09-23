# Remediation ledger

run_id=run-20260921-real-source-fvs-compliance-remediation
execution_branch=integration/real-source-fvs-integration-v1
start_sha=19ed9a31b4b50279066e0e0542644567ccc6855e
root_cause_commit=2af808cf1a16a0fb8384bc45569e6a20ea6e0f66
canonical_main_start=aed09ca6404c20609d6d14bd11e46e8392254fb9
origin_main_start=aed09ca6404c20609d6d14bd11e46e8392254fb9
start_sync=SYNCED_MAIN_EXECUTION_FAST_FORWARD
real_media_accessed=NO
provider_network_activity=NO_OBSERVED
model_download=NO

## Lanes

| lane | model/reasoning | base | write set | status |
|---|---|---|---|---|
| verifier-qc | gpt-5.6-luna/medium | 2af808cf1a16a0fb8384bc45569e6a20ea6e0f66 | verifier/QC modules, tests, memo | INTEGRATED (22c0e946 + f57fd18) |
| preview-receipt | gpt-5.6-luna/medium | 2af808cf1a16a0fb8384bc45569e6a20ea6e0f66 | preview receipt module/schema/tests, memo | INTEGRATED (b54f70d6) |
| preview-cli | gpt-5.6-luna/medium | 2af808cf1a16a0fb8384bc45569e6a20ea6e0f66 | CLI/tests, memo | REJECTED/BLOCKED (canonical preflight); replacement integrated (f6cb8bd6) |
| preview-cli-isolated | gpt-5.6-luna/medium | 2af808cf1a16a0fb8384bc45569e6a20ea6e0f66 | CLI/tests, memo | INTEGRATED (f6cb8bd6) |

## Integrated verification

- focused preview remediation: `19 passed`
- focused preview remediation after independent-probe and evidence-binding fixes: `19 passed`
- `tests/vip_fvs`: `203 passed`
- `tests/gate0`: `179 passed`
- `experiments/persistent_local_index/tests`: `179 passed, 10 skipped`
- Gate-3 synthetic regression focus: `16 passed`
- `git diff --check`: passed
- no real media, provider/network, model download, or dependency install

Independent-probe remediation commit: `7f8a5a7056ff71f044619fd2e42da2326debf059`.

Evidence-binding hardening commit: `c516de64fc7f9e60a972b15b104d1599e1d5a1fd`.

V2 residual correction product commits: `8b39c69a052a5bab3d1f09f11e50e50bffca78c7`, `de19709760974e97cc47e539870a9cb2789eec05`, `4a94879c630cf4d8f3a19f5cbec37f6ea57d67bc`, `9e5e9921f68e5ad233691aebc0d29122cc0fa2e5`.

V2 residual RED/GREEN focus: `13 passed` verifier/QC adversarial tests and `4 passed` full public preview CLI tests. Fresh full `tests/vip_fvs`: `210 passed`.

Final certification wave from that frozen base: certifier A `PASS`
(`b0c0bce49162e1e878b22f0c56066bf1599ccc06`), certifier B `PASS`
(`9ef0f419c19fe4ec61c5134bd26d84371f93c3e4`), and certifier C `PASS`
(`2e4487a92d81ca34ed8e43fe72312f1d75821a78`).

The generic workspace verifier was run from the execution worktree. Its
repository-wide baseline checks reported four pre-existing scope failures
(non-main branch, reference-pack integrity, prototype `.env.local` policy,
and the verifier's historical unexpected-source allowlist); its secret scan
passed. These are not remediation-product failures and remain recorded rather
than hidden.

## V3 prepare-plan authority remediation

- V3 base synchronized at `d7d5da59ba50d40b8a9b73a0492f06206c436720`.
- Root cause: `TASK3_COMPACT_REFINEMENT_BYPASSED_AUTHORITATIVE_REFINEMENT_BOUNDARY`.
- Independent audit lane memo integrated from `be0f0847ff452b1ebcfe92084d71eaa3db59e308`.
- Candidate changes invoke the approved refinement adapter, persist a full Gate-3 record,
  resolve it during plan construction, remove predicate replacement, validate exact
  prepare scope, and explicitly refuse unsupported stream tails.
- `python3 -m compileall -q src/vip_fvs` and `git diff --check` passed.
- Existing runtimes plus repository-checked-in pytest wheels were used; no
  dependency installation was attempted. `tests/gate0 tests/gate3` passed
  (180 passed), `tests/vip_fvs` passed (213 passed), and
  `experiments/persistent_local_index/tests` passed (179 passed, 10 skipped).
- The generated prepare-to-plan-preview chain passed without authority
  monkeypatching; timing evidence accepts ffprobe's integer timestamp strings.
- Latest candidate after parser and fixture hardening: `e3aa68e9bce0002078a62ec3b37c5b735c2681ff`.
- Workspace verifier: four pre-existing failures (non-main branch, reference-pack
  source/map integrity, prototype `.env.local`, historical `real_receipt.py`
  allowlist); tracked-secret scan passed.
