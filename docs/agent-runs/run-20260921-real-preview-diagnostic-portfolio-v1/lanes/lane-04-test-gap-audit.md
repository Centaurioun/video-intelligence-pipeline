# Lane 04 — Test-vs-production gap audit

## Identity and scope

- Run: `run-20260921-real-preview-diagnostic-portfolio-v1`
- Lane: `lane-04-test-gap-audit`
- Base SHA: `a4ca08817dc8c5df07d43166cf6248f746abd681`
- Branch: `diagnostic/real-preview/lane-04`
- Scope: read-only audit of tests versus the actual `LocalPreviewAdapter` and
  public `preview-real` lifecycle. No real source, provider, network, model,
  cloud, or canonical-main execution was used.
- Evidence classification in this memo is assertion-level. Test observations
  are synthetic/local and do not establish real-source readiness.

## Files inspected

Primary implementation and lifecycle:

- `src/vip_fvs/local_preview.py` (`LocalPreviewAdapter.render_preview`)
- `src/vip_fvs/cli.py` (`_preview_real` and parser dispatch)
- `src/vip_fvs/real_preview_verifier.py`
- `src/vip_fvs/real_preview_qc.py`
- `src/vip_fvs/real_preview_receipt.py`
- `src/vip_fvs/real_plan.py`, `real_source_service.py`, `review_bundle.py`,
  `human_decision.py` (upstream lifecycle objects used by the generated chain)

Tests and fixtures:

- `tests/vip_fvs/integration/test_exact_interval_generated_media.py`
- `tests/vip_fvs/integration/test_real_preview_cli.py`
- `tests/vip_fvs/unit/test_local_preview.py`
- `tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py`
- `tests/vip_fvs/adversarial/test_local_preview_authority.py`
- `tests/vip_fvs/fixtures/materialize.py`

Repository authority read for routing: `docs/INDEX.md`,
`docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, and
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`.

## Commands and results

1. `git status --short --branch && git rev-parse HEAD` — clean lane at the
   declared base before this memo; `HEAD=a4ca08817dc8c5df07d43166cf6248f746abd681`.
2. Plain `pytest -q ...` — **NOT_OBSERVED/BLOCKED** because this host has no
   `pytest` executable.
3. `PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/vip_fvs/integration/test_exact_interval_generated_media.py tests/vip_fvs/integration/test_real_preview_cli.py tests/vip_fvs/unit/test_local_preview.py tests/vip_fvs/adversarial/test_real_preview_verifier_qc.py`
   — **24 passed in 0.47s**.
4. The exact-media test used locally installed `/opt/homebrew/bin/ffmpeg` and
   `/opt/homebrew/bin/ffprobe` to create/probe generated CFR media only. No
   owner source or external service was touched.

## What the current green tests actually prove

The generated exact-interval test proves the standalone ffmpeg command can
produce a one-video-stream output whose reported timebase is `1/600`, whose
reported `duration_ts` is 10, and whose first reported frame has PTS 0 for a
generated 60-fps fixture. It does **not** invoke `LocalPreviewAdapter`.

The generated CLI-chain test does invoke `LocalPreviewAdapter` through
`cli.main`, but both tools are temporary Python doubles: the fake ffprobe emits
only a stream/timebase/duration JSON object and the fake ffmpeg writes the bytes
`generated-preview`. Thus the chain exercises authorization, sealed plan
digests, source/evidence checks, subprocess argv construction, output probing,
independent verifier/QC calls, and receipt construction, but not actual media
decode/encode through the adapter.

The unit adapter test likewise uses an in-memory runner and a runner that writes
`preview-bytes`; the output probe is synthetic. Adversarial tests cover many
fail-closed authority and digest branches, but do not close the real-media seam.

## False-GREEN gaps (production lifecycle assumptions omitted by tests)

### G1 — No adapter-to-real-media integration test (high confidence)

The production path is `LocalPreviewAdapter` → actual ffprobe/ffmpeg → output
ffprobe → `verify_preview` → `TechnicalQC` → receipt. The only actual-media
test (`test_exact_interval_generated_media.py`) bypasses the adapter; the only
adapter integration uses fake tools. A regression in the adapter's argv,
temporary-output handling, stream map, trim behavior, or output publication can
therefore remain green if the standalone command still works. This is the
central false-green gap.

### G2 — No end-to-end assertion that the published final path is the one
verified and receipted (high confidence)

`LocalPreviewAdapter` renders to a temporary file and hard-links it to
`output_root/<plan_id>.preview.mp4`; the CLI then verifies `artifact.output_path`
and records that path. Existing tests assert that a path is a file or only
assert CLI status. They do not load the receipt and assert all of the following:
the final path is inside the authorized root, is exactly the plan-derived name,
is not the temporary path, is the path passed to the independent output probe,
and is the `preview.output_ref` in the sealed receipt. This omission is why a
path/publication regression can be missed even when bytes and status look valid.

### G3 — Fake output probe can certify non-media bytes (high confidence)

The generated CLI fake ffmpeg writes arbitrary bytes, while fake ffprobe reports
valid stream metadata for those bytes. Consequently the test can pass with a
non-decodable or empty semantic video payload, provided the double reports the
expected JSON. The standalone generated test does not bind its output to the
adapter or receipt, so it cannot detect this substitution.

### G4 — No actual decode/content and frame-boundary check at adapter output
  (high confidence)

The tests check reported `duration_ts`/timebase and (in the standalone test)
one first frame PTS. They do not independently decode the adapter-published
file and assert that frames correspond to the authorized source PTS interval,
that the selected stream is actually used, or that no unexpected audio/data
streams were emitted. The contract intentionally does not make a visual claim,
but basic decodability and stream-selection are technical lifecycle assumptions
that should be measured for a real-media integration fixture.

### G5 — No success-path test for rerun/idempotency and existing output
  (medium confidence)

The adapter explicitly refuses `OUTPUT_EXISTS` rather than overwriting an
authoritative preview, and receipt saving permits an identical sealed receipt
but rejects a differing one. Tests cover neither a second `preview-real` run
against the same output nor the distinction between identical and conflicting
reruns. A production caller may encounter stale output after interruption;
the lifecycle behavior is untested.

### G6 — No failure-path assertion that temporary files are always removed
  (medium confidence)

The adapter has a `finally` cleanup for the temporary output, but tests do not
assert root contents after ffmpeg failure, output-probe failure, source digest
change, or publication collision. A cleanup regression could leave misleading
artifacts that subsequent runs or operators mistake for authoritative output.

### G7 — CLI output-root/receipt-path lifecycle is only shallowly exercised
  (medium confidence)

The public dispatch tests monkeypatch `_preview_real`; the generated chain
checks only `status == PASS`. No test loads the emitted `preview-receipt.json`,
`verifier.json`, and `technical-qc.json`, checks canonical sealed JSON/digests,
or verifies that explicit `--receipt-path` outside the default root is handled
according to policy. The implementation does resolve paths and uses sealed
receipt helpers, but this CLI filesystem contract is not asserted end to end.

### G8 — Environment/tool lifecycle remains untested for the declared tool
  identity (medium confidence)

Tool bytes are digest-bound in authorization and rechecked by the verifier, but
tests do not exercise executable replacement between authorization, production,
and verification, or a real tool version/configuration change. Synthetic files
with arbitrary bytes prove the hash branch only; they do not prove the declared
ffmpeg/ffprobe binary pair is mutually compatible.

## Claims checked and falsified/confirmed

- **Confirmed:** `test_exact_interval_generated_media.py` does not call
  `LocalPreviewAdapter`; it directly invokes ffmpeg/ffprobe.
- **Confirmed:** `test_real_preview_cli.py` generated chain reaches the adapter,
  verifier, QC, and receipt, but injects fake executable scripts and fake media
  probe output.
- **Confirmed:** current focused synthetic suite is green (24 tests).
- **Confirmed:** adapter uses a temp output then hard-link publication and
  refuses an existing final output; no test exercises the complete publication
  contract.
- **Falsified:** it is not correct to say “the preview path is entirely
  monkeypatched.” The generated CLI chain does exercise real Python lifecycle
  code; only external media-tool behavior is doubled.
- **Falsified:** it is not correct to say “no exact interval test exists.” A
  direct generated-media exact tick test exists, but it is not adapter-bound.
- **NOT_OBSERVED:** real owner media behavior, VFR edge cases beyond generated
  fixtures, codec/container interoperability, tool-version compatibility,
  production/export suitability, audio, visual/editorial quality, and any
  provider/cloud behavior.

## Candidate tests/remediations (not implemented in this lane)

1. Add one local generated-media integration test that creates a small CFR and a
   nonuniform/VFR-like fixture, builds the actual sealed plan/authorization, and
   invokes `LocalPreviewAdapter` with the real `/opt/homebrew/bin/ffprobe` and
   `/opt/homebrew/bin/ffmpeg`; then independently probes the final path and
   checks decodability, selected stream, timebase, and expected duration ticks.
2. Extend the public CLI generated chain to load the emitted receipt and all
   referenced artifacts. Assert `preview.output_ref == artifact.output_path`,
   the path is under authorized `output_root`, no `.tmp` remains, and a
   second identical receipt is idempotent while a conflicting receipt fails.
3. Add a subprocess-double test for ffmpeg failure/output-probe failure that
   asserts no temporary output remains and no final output is published.
4. Add an adversarial test replacing either tool after authorization and before
   verification; assert the expected tool-digest refusal.
5. Keep these tests synthetic/local and bounded. They must not be interpreted as
   owner-source validation or a production/export certification.

## Limitations and verdict

The audit is static plus synthetic/generated-media only. The runtime used
Python 3.14 with a locally available pytest environment, not the repository's
historical Gate-0 locked runtime. No test or command accessed real protected
media. The focused suite's green result is therefore **MEASURED synthetic test
evidence**, not real-source lifecycle evidence.

Verdict: **TEST_GAP_CONFIRMED — adapter-bound real-media lifecycle is not covered**.
The direct generated exact-interval test is useful but insufficient to certify
the actual `LocalPreviewAdapter` path. G1–G4 are material false-GREEN risks;
G5–G8 are secondary lifecycle coverage gaps. No authoritative production fix
is proposed or applied in this lane.

## Final lane state

- Head SHA after report commit: the commit containing this memo; exact SHA is
  supplied in the parent handoff because recording a commit's own SHA would be
  self-referential.
- Changed paths: this memo only.
- Verdict: `TEST_GAP_CONFIRMED`.
- Blockers: no repository pytest executable; focused runtime succeeded via the
  available local runtime. Real-source execution is outside authorization.
