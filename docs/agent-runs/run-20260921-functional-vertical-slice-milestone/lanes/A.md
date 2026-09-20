# Lane A — Gate-0 source adapter

## Identity

- Run: `run-20260921-functional-vertical-slice-milestone`
- Lane: `A`
- Executor: GPT-5.6 Luna, Medium (effective settings supplied by the lane contract)
- Base SHA: `c3c7420dd14004451ef6d827369ad72176065972`
- Worktree: `/Users/yusuf/.codex/worktrees/fvs-lane-a-source`

## Scope and implementation

Implemented the local/synthetic source boundary in `src/vip_fvs/source_adapter.py` and its unit tests in `tests/vip_fvs/unit/test_source_adapter.py`.

`inventory_source` hashes the source bytes read-only with Gate-0 `digest_bytes`, derives deterministic opaque occurrence/content identifiers, delegates discovery validation and artifact publication to `gate0.stages.inventory.inventory`, and returns a frozen `SourceBinding`. The binding retains the typed Gate-0 `RevisionRef`, separately stores the observed SHA-256, policy decision reference, custody state, complete inventory payload, and a source-manifest `ArtifactEnvelope`. The logical revision identifier is never overloaded with the byte digest. Synthetic structural probe evidence is explicit and is not presented as decoded-media evidence.

## Verification evidence

- Focused TDD test: `PYTHONPATH=src uv run --with pytest==8.3.3 python -m pytest tests/vip_fvs/unit/test_source_adapter.py -q` — **2 passed**.
- Gate-0 regression subset: `PYTHONPATH=src uv run --with pytest==8.3.3 python -m pytest tests/gate0/unit/test_identity.py tests/gate0/integration/test_inventory_policy.py -q` — **22 passed**.
- Combined focused/regression run: **24 passed**.
- `git diff --check` — passed.
- No generated media, databases, provider calls, or model downloads were introduced.

## Deferred / boundary notes

- `src/vip_fvs/__init__.py` is intentionally not included; Lane H owns that shared path.
- Real media probing, VFR timing, semantic retrieval, and downstream provenance are owned by later lanes.
- The adapter accepts an already-issued `PolicyDecision`; it does not manufacture authorization or bypass Gate-0 policy checks.
