# Certification lane C — final real-preview remediation review

- **Run/lane:** `run-20260921-real-preview-autonomous-remediation-v1 / cert-c`
- **Worktree/branch:** `/private/tmp/remediation-cert-c-final` /
  `agent/run-20260921-real-preview-autonomous-remediation-v1/cert-c`
- **Frozen certification base:** `9e17e628c993286e65fff73282b607e92144d9bc`
- **Head reviewed:** `9e17e628c993286e65fff73282b607e92144d9bc`
- **Effective model/reasoning:** `gpt-5.6-luna / medium`
- **Write mode:** `REVIEW_ONLY`; this memo is the only lane write.

## Scope and safety

This was a read-only certification of the final remediation head. I did not
rerun the real preview, invoke the protected source, call providers, download
models, export, or alter product files. Existing persisted output and source
probe artifacts were read only to reproduce the ledger's representability and
artifact claims.

## Checks performed

1. The bundled Python 3.14 runtime
   `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python`
   ran the focused preview/remediation suite with
   `PYTHONPATH=.:src:experiments`:

   ```text
   40 passed in 0.49s
   ```

   Covered local-preview lifecycle/diagnostics, receipt validation, verifier
   authority binding, local-preview authority, CLI receipt behavior, and exact
   interval generated-media tests.

2. Persisted output at the ledger's `preview_path` exists and independently
   hashes to the recorded
   `7bd06d8661db9beb331b734a3c368ee9ed16703fb059ebecfe82719b3b0408ce` with
   305047 bytes. FFprobe measured exactly one video stream, timebase `1/600`,
   first PTS `0`, duration `10` ticks (`0.016667` seconds), and one frame.

3. Persisted `verifier.json` and `technical-qc.json` both report `PASS`; their
   recorded SHA-256 values match the bytes on disk. The bundled receipt loader
   accepted `preview-receipt.json` as `SUCCEEDED`, and recomputation returned
   record digest
   `669f086413b6c1ef49430b35b4afe2308af9aa6dead8237437d729e05b665926`.
   Both nested attempt IDs match the receipt attempt ID.

4. The pinned normalized source-probe artifact was queried without accessing
   source media. It contains selected-stream-0 frame/packet evidence at both
   exact endpoints `35110` and `35120`, each with duration `10`; its digest is
   the sealed `38815f9b5b9bb68542602a8e639b2bcb3c44f3d77ca116ba09b36b7949d2760a`.
   This supports the ledger's `EXACT_REPRESENTABILITY` claim for the half-open
   `[35110,35120)` source-PTS interval.

5. The v3 authorization JSON's `record_digest` was independently recomputed
   from canonical JSON and matched. The final diff from the remediation
   baseline contains only the documented local-preview/receipt/verifier/CLI
   remediation, focused tests, and run evidence under `docs/agent-runs/`;
   no `external/`, `reference-pack/`, `prototypes/`, source media, provider
   configuration, lockfile, or credential paths changed.

## Limitations / non-blocking observations

- This lane did not rerun the real preview by instruction; successful real
  execution is accepted only as persisted owner-run evidence, not claimed as a
  fresh execution here.
- `git diff --check 9e17e628^ 9e17e628` reports trailing blank lines at EOF in
  two run lane memos (`adapter-generated-media.md` and
  `publication-concurrency.md`). These are documentation whitespace findings,
  not product or evidence-integrity blockers.
- The source file itself was not hashed in this lane; source before/after
  hashes and byte counts are accepted from the sealed receipt and ledger.

## Verdict

**PASS — no certification blocker found.** The final head's focused tests,
sealed receipt/evidence coupling, exact source-PTS representability evidence,
artifact measurements, and authorized scope are mutually consistent. The
remaining observations are explicitly bounded and non-blocking.
