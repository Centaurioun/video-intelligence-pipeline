# Lane O — identity adversarial

## Preflight

- Run: `run-20260921-local-semantic-pilot-implementation`
- Lane: `O-identity-adversarial`
- Branch: `agent/run-20260921-local-semantic-pilot-implementation/O-identity-adversarial`
- Base SHA: `9e421c36f6fca144dd839a87843182a83e74c6d6`
- Effective executor: `gpt-5.6-luna`
- Effective reasoning: `medium`
- Write mode: `CANDIDATE_WRITE`
- Exclusive paths: `tests/vip_fvs/adversarial/test_local_semantic_identity.py`, this memo
- Preflight status: clean worktree at the frozen base; no production files changed

## Work performed

Added adversarial tests covering:

- representation identity changes when model/weights identity, processor digest,
  preprocessing/padding digest, or sampling-manifest digest changes;
- distinct generation attempts remaining distinct even when pooled vectors are
  byte-identical;
- semantic-seconds intervals retaining their typed domain when numeric values
  resemble source ticks;
- fractional semantic timestamp endpoints being rejected as ill-typed; and
- source-PTS claims without deterministic typed provenance downgrading back to a
  non-binding semantic locator.

## Verification

- `git diff --check`: PASS.
- `PYTHONPATH=src:. uv run --with pytest pytest -q tests/vip_fvs/adversarial/test_local_semantic_identity.py`: **4 passed, 4 failed**.
- The four failures are intentional contract findings: the current
  `_representation_id` uses only revision/window/attempt and aliases changes to
  model, processor, preprocessing, and sampling identity. The semantic typing
  checks pass.

## Verdict

`NEEDS_PRODUCTION_FIX` — tests are complete and expose the missing identity
binding; no production change was authorized in this lane.

