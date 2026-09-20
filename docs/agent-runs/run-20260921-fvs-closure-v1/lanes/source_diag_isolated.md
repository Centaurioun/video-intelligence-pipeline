# Source-chain diagnostic — measured.synthetic.mp4 bypass

## Preflight tuple

- `WORKTREE=/Users/yusuf/Repos/fvs-closure-source`
- `BRANCH=agent/run-20260921-fvs-closure-v1/source-diagnostic`
- `HEAD=3cbf7d89a6637d8eca8ed2e794bcb25f8c06b35f`
- `BASE=3cbf7d89a6637d8eca8ed2e794bcb25f8c06b35f`
- `MODE=REVIEW_ONLY` (the only written path is this memo)
- `MODEL=gpt-5.6-luna`; `REASONING=medium` (effective lane settings)

## Verdict

`ROOT_CAUSE_CONFIRMED / NEEDS_MAIN_AGENT_FIX`

The synthetic coordinator does not refine the inventoried source through the
source/refinement adapter chain. It creates a second, run-local file named
`measured.synthetic.mp4`, parses that file with Gate-3, and gives that file's
digest to `gate3.refinement.refine`. The original inventoried source remains a
JSON descriptor (`*.source.json`) and is never the byte source for Gate-3
measurement. This is an identity/provenance bypass even though the generated
file's PTS happen to equal the descriptor recipe's PTS.

## Evidence trace

1. `src/vip_fvs/source_adapter.py:81-89,102-128` hashes and inventories the
   named source path, but deliberately uses `_synthetic_probe()`
   (`:57-67`) and returns the source path/digest in `SourceBinding`. It does not
   produce a decoded/container timing table. This is a valid Gate-0 inventory
   boundary, not a Gate-3 measurement source.

2. `src/vip_fvs/refinement_adapter.py:127-169` is the intended Gate-3
   boundary: it resolves the named source path, re-hashes it before and after,
   rejects a digest mismatch or mutation, calls
   `parse_iso_bmff_timing(path, ...)`, and passes the measured integer PTS,
   measured timebase, and the same `container_path`/digest into
   `gate3.refinement.refine`.

3. `src/vip_fvs/coordinator.py:73-90` reads the JSON recipe and inventories
   the descriptor. However, `:114-133` then bypasses
   `refine_retrieval_candidate` entirely. It builds `measured.synthetic.mp4`
   from recipe-derived deltas (`:122-124`), parses that new path (`:125`),
   and calls Gate-3 directly with `source_content_digest=measured["source_bytes_sha256"]`
   and `container_path=str(measured_path)` (`:126-132`). The verifier is also
   given the generated path (`:158-160`).

4. The coordinator subsequently relabels the result using the original
   descriptor digest: `refinement` is constructed with `source_content_digest`
   equal to `source_digest` at `:99-102`, while the authoritative Gate-3
   record uses the generated MP4 digest at `:131`; verifier/QC/receipt fields
   likewise mix these identities (`:162-176`). The tests assert these fields
   independently and therefore do not expose the mismatch.

5. `src/gate3/refinement.py` documents/enforces the byte authority contract:
   `_resolve_byte_authority` requires named bytes and rejects when the
   measured digest differs from `source_content_digest` (`SOURCE_DIGEST_DOES_NOT_MATCH_NAMED_BYTES`).
   The direct coordinator call is internally valid for the generated file, but
   it makes that generated file—not the inventoried source—the authority.

## Focused probe

The probe materialized `cfr_4s_shape` and reproduced the coordinator's
`build_mp4` step without changing repository files:

```
source:   cfr_4s_shape.source.json, 2842 bytes
source digest:   a63e6cc2ed74f0e9cd6f0c3eebf6f6f018c3a649b199ac019cae271f17275209
measured: measured.synthetic.mp4, 530 bytes
measured digest: 18c217a68799026bb6f4e95648ab716154a82faa1d17e26586a805b780e5b289
digest_equal=False
measured PTS=(0, 13, 25, 38, 50, 63, 75, 88)
recipe PTS=(0, 13, 25, 38, 50, 63, 75, 88)
```

Thus numerical PTS parity is not byte/source-chain parity. The source begins
with JSON (`b'{\n  "content_sha'`), while the authoritative measurement is an
unrelated generated ISO-BMFF object.

The attempted focused integration command was:

```
PYTHONPATH=src:. uv run --with pytest==8.3.3 python -m pytest \
  tests/vip_fvs/integration/test_vertical_slice.py -q
```

It stopped before reaching the source-chain assertion because the current
environment lacks `numpy` (`ModuleNotFoundError` from
`src/vip_fvs/retrieval_adapter.py:15`). This dependency issue is separate from
the confirmed source-chain defect.

## Minimal fix design for main agent

Keep the synthetic descriptor as a test recipe, but make the materialized
source's timing bytes the exact named bytes consumed by Gate-3. The smallest
safe design is:

1. Materialize a deterministic ISO-BMFF fixture (using the existing
   `gate3.fixturegen` recipe) as the source path before inventory, or add an
   explicit test-only source-materialization seam that returns both the exact
   media path and its descriptor metadata. Do not generate a second
   `measured.synthetic.mp4` after inventory.
2. Preserve Gate-0 inventory over that exact source path, then route the
   retrieval hit through `refine_retrieval_candidate` (or an equivalent
   coordinator call that retains its before/after hash and named path checks).
3. Set every downstream `source_content_digest`, verifier input path, and QC /
   receipt source digest from the one `SourceBinding.source_sha256`; require
   measured digest equality before accepting `PASS`.
4. Add an integration assertion that the Gate-3 authority path is the
   inventoried source path and that receipt `source_content_digest` equals the
   independently hashed source bytes. A regression should fail if a
   `measured.synthetic.mp4` sibling is created as a separate authority.

Do not solve this by merely copying the generated MP4 digest into the receipt:
that would hide the provenance break. The generated bytes must either become
the inventoried source itself or be removed from the authority path.

## Blockers / scope notes

- No production code or tests were changed in this lane.
- Full integration execution is currently blocked by missing `numpy`; install
  or use the repository's intended dependency environment in the main lane.
- No real media, provider, cloud, model, archive, or later-Gate execution was
  used.

