# V4 final certification — lane B

Status: **PASS** (`REAL_SOURCE_FVS_V4_AUTH_EVIDENCE_READY` for the reviewed product boundaries)

Candidate reviewed: `cf3ad5a5656c484fa300e3a1aec3d2e408ab103c` (includes `ae8f694` V4 implementation plus the follow-up exact operation-scope fix).
Packet reviewed: `d2bf9ffca0659eaa073b5b50751412d22368360b`.

## Scope and method

This was an independent, read-only review of the CLI pre-runtime authorization path, the real-source service's defense-in-depth authorization check, the REAL-plan authoritative-refinement loader, and the focused/adversarial tests. No real media, provider/network call, model download, or preview execution was performed. The review used a detached worktree at the candidate SHA.

## Findings

- `src/vip_fvs/cli.py::_prepare_real` loads the extended owner artifact, runs `require_prepare_authorization(...)`, and only then calls `_real_runtime(args)`. The pre-runtime validator hashes the current source and checks exact source path/revision, query digest, model root/identity/revision/weights digest, index root/digest, output root, `local_only`, selected-stream scope, expiry, revocation, and all six prepare stages.
- The derived request authorization at `cli.py:186-207` copies `owner_authorization.allowed_stages`; it does not manufacture a narrower or wider stage set. The follow-up product change in `real_source_service.py:103-105` also requires `decode`, `embed`, `index`, `probe`, `retrieve`, and `refine` at the service boundary. This closes the prior V3 scope-widening seam.
- Runtime identity is checked a second time after `_real_runtime` and before preparation (`cli.py:176-185`), covering the semantic-space/model identity, revision, and weights digest.
- `src/vip_fvs/real_plan.py::_load_authoritative_refinement` calls Gate-3's `assert_evidence_digest(RECORD_KIND_REFINEMENT, record)` and requires the recomputed digest to equal both the record and sealed ReviewBundle summary. It then checks source-probe artifact ref/digest equality against the sealed bundle before `is_binding_eligible` and source/stream/timebase/interval identity checks.
- No residual hard-coded three-stage grant or alternate evidence digest algorithm was found in the reviewed VIP FVS path. `git diff --check` passed.

## Executed verification

Using the repository's configured Python 3.14 runtime and `PYTHONPATH=src:experiments`:

```
tests/vip_fvs                                      225 passed in 1.81s
V4 auth/evidence + real-plan/source-prepare       21 passed in 0.13s
Gate-3 synthetic + authority/preview regressions  17 passed in 0.34s
```

The V4 auth tests patch `_real_runtime` with a trap for invalid source/revision/query/model/index/expiry/revocation/stage scopes, and confirm the valid envelope reaches runtime. V4 evidence tests mutate an evidence-bearing refinement field and each source-probe binding field; all are rejected. The full `tests/vip_fvs` suite is green.

## Disposition

PASS. No blocker identified against the V4 packet's two residual boundaries. This certification does not authorize real-media execution or preview; those remain separately owner-gated. The candidate reviewed is `cf3ad5a5`, not the earlier pre-scope-fix `ae8f694` alone.

