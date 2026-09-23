# V4 authorization-order audit

- **Lane:** `v4-auth-audit`
- **Base:** `3c7582ff325115129ad58f7baf9e8da149417f69` (`integration/real-source-fvs-integration-v1`)
- **Mode:** read-only defect reproduction; no product files changed
- **Verdict:** `FAIL` — both requested defects reproduce.

## Source evidence

`src/vip_fvs/cli.py` loads the owner artifact and checks only that selected
fields are non-`None` at lines 159–166. It then calls `_real_runtime(args)` at
line 167, before constructing the request and passing it to
`prepare_real_source` (lines 196–202). There is no exact comparison of the
owner authorization against CLI `source`, query, model, index/output roots, or
source revision before runtime construction. The downstream service’s
identity checks (`src/vip_fvs/real_source_service.py:72–105`) therefore occur
after the CLI has already opened the runtime.

The authorization payload is rebuilt at `src/vip_fvs/cli.py:173–195`, but
`allowed_stages` is hard-coded to `['probe', 'retrieve', 'refine']` at line
190. The owner-provided tuple is discarded, even though the loader preserves
it (`src/vip_fvs/pilot_authorization.py:139–152`).

## Reproduction

An ephemeral Python harness (`/tmp/repro_v4_auth.py`, not committed) loaded
`cli.py` with only its standard-library authorization loader and stubbed the
runtime/request boundaries. It used a valid extended owner authorization whose
`source_path` was `owner.mp4`, while CLI `args.source` was a different valid
`other.mp4`; the owner list was `['decode', 'embed', 'index', 'thumbnail']`.

Command:

```text
python3 /tmp/repro_v4_auth.py
```

Observed output:

```text
CASE source mismatch: runtime_calls= ['runtime'] captured= 1 request_source= .../owner.mp4
CASE widened stages: owner= ['decode', 'embed', 'index', 'thumbnail'] emitted= ['probe', 'retrieve', 'refine']
```

The first line proves runtime construction occurs despite the exact owner
source mismatch. The second proves the emitted request authorization widens/
changes the owner stage scope rather than preserving the owner list. The
harness stopped immediately after request construction, so no probe, retrieval,
model inference, or artifact publication was performed.

## Scope note

No implementation or test edits were made in this lane. The existing V3
adversarial test covers service-level refusal before probing, but does not
exercise the CLI `_prepare_real` ordering or owner-stage preservation boundary.
