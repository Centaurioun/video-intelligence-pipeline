# R145 Synthetic Loader Seam Remediation Receipt

## Disposition

**READY FOR R145 COMPOSED VERIFICATION REVIEW.** The preserved R145 candidate failed before reference encoding because `build_video_identity` rejected the loader's immutable nested `MappingProxyType` values. On the accepted R147 base, the existing `_exact_object` identity projection accepts `Mapping` inputs and detaches them to regular dictionaries; `_video_identity_expected_coverage` similarly detaches nested occurrence bindings. With those R147 changes in place, the actual loader-produced immutable context passes identity validation, admitted-snapshot validation, reference admission, checked synthetic encoding, P3 scoring, and result projection. No R145/P3 source or frozen P3 test was modified.

## Binding and provenance

- Goal/lane: `VIP07-SUCCESSOR-20261208-R154` / `VIP07-P4-R145-COMPOSED-R154`
- Ruling 154 accepted R147 candidate: `192c825de3826a7155f0013f46d73fed642da276`
- Accepted R147 tree: `6fbdb252718d6d4fd3a0268145212dc3066c15b2`
- R147 independent review: `fbc34c450d742f6445f31a3a2c7a7f25a0c2d16b`
- Verification lane: `/Users/yusuf/.codex/worktrees/616e/video-intelligence-pipeline`
- Branch: `codex/vip07-p4-r145-compose-r154-20261208`
- Candidate HEAD remains the accepted R147 base above; this receipt and the three source/test paths below are uncommitted pending controller review.
- Preserved original R145 source checkout was read only. Its original failure evidence remains in its receipt and was not altered.

## Authorized paths

- `src/vip_fvs/video_reference_context.py` — carries forward the authorized keyword-only `synthetic_video_encoder: EncodeVideoWindows | None` seam. Missing encoder remains explicitly unavailable; the supplied encoder runs through the existing checked synthetic runtime. Authority, registry, runtime, build-spec, identity, and admission checks are preserved.
- `tests/vip_fvs/unit/test_video_reference_context.py` — retains disabled zero-call behavior, invalid-authority refusal before encoding, unavailable default encoder, checked encoder batch validation, and malformed-output refusal coverage.
- `tests/vip_fvs/integration/test_video_reference_loader_composition.py` — exercises the actual loader with trusted synthetic bootstrap authority and the P3 fixture's already-admitted synthetic index; calls `search_by_video_reference` twice; checks rank, candidate source, source-native PTS/timebase, generation and query provenance; compares semantic results; and asserts source and index bytes are unchanged.
- `docs/agent-runs/2026-12-08-p4-r145-context-remediation/RECEIPT.md` — this receipt.

No other path was changed. Frozen P3 retrieval tests and all P3 source remain untouched.

## Verification

Using the existing cached Python 3.13 environment at `/Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv` with `PYTHONPATH=src:experiments`:

- Focused feature command, run twice:
  `python -m pytest -q tests/vip_fvs/unit/test_video_reference_context.py tests/vip_fvs/integration/test_video_reference_loader_composition.py tests/vip_fvs/integration/test_video_reference_retrieval.py`
  Both runs: **20 passed** (first 0.14s; second 0.10s). This includes frozen P3 composed retrieval coverage.
- The first command attempt omitted `PYTHONPATH` and failed during collection with `ModuleNotFoundError: persistent_local_index`; retrying with only `PYTHONPATH=experiments` failed with `ModuleNotFoundError: vip_fvs`. The corrected environment path above passed. These were invocation/environment setup errors, not test failures.
- `py_compile` of the authorized Python source and test files: passed.
- `git diff --check`: passed.
- Changed-range high-confidence secret-pattern scan over all four authorized paths: `CHANGED_RANGE_SECRET_SCAN: no matches`.
- `bash scripts/verify-workspace.sh`: exit 1 with exactly two failures: `local branch is not main` and `reference-pack source/map integrity check failed (external reference sources are absent in canonical main)`. Its high-confidence tracked-file secret scan passed; development source authorization reported `DISABLED_BY_OWNER`.
- No dedicated P4 feature-verifier script was present in the repository's `scripts/` inventory. The focused suite above is the feature-level execution evidence.

## Evidence and limitations

- The original R145 composition failure was projected publicly as `REFERENCE_ADMISSION_FAILED`; diagnosis recorded underlying `CANONICAL_JSON_VALUE_INVALID` when `json.dumps` received immutable mapping proxies. R147 resolves the failure at the identity projection boundary without weakening deep immutability or changing P3 consumers.
- The passing integration test proves two same-process retrievals return the same semantic candidate/rank/source-PTS result and leave fixture source/index bytes unchanged. Scope is synthetic and model-free; no real media, archive, provider, model service, production data, Gate, or production operation was used.
- Chronological pre-implementation TDD RED: `NOT_OBSERVED` (the prior R145 candidate was already implemented when supplied).
- Initial signed checkpoint: commit `e55a6a2bc767d5cbbafd048354cb171c5faec2ec`; `git show --show-signature` verified its RSA signature (key fingerprint `SHA256:krasL3b0r/WLfZR85fBc7b8d3yMEs9qScDYfS5wN0+A`).
- Post-commit focused suite at that exact HEAD: **20 passed**. Gitleaks 8.30.1 scanned each of the four authorized files separately with no leaks; `git diff HEAD^ HEAD --check` passed.
- Before publication, `git fetch origin` and `git ls-remote` confirmed the lane branch was absent, so this was an initial fast-forward-safe publication. Non-force `git push` created `origin/codex/vip07-p4-r145-compose-r154-20261208` at `e55a6a2bc767d5cbbafd048354cb171c5faec2ec`.
- This receipt update records the just-published checkpoint; the follow-up signed receipt-only commit and its publication will be reported in the controller handoff.
- No main integration or engineering integration was performed. This does not complete Tasks 6–8.
