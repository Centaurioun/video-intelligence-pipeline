# Adversarial/static review — real-source FVS mainline integration

- run: `run-20260922-real-source-fvs-mainline-v1`
- lane: `adversarial-review`
- mode: `REVIEW_ONLY`
- worktree: `/tmp/goal-real-fvs-adversarial-review` (reported by Git as `/private/tmp/goal-real-fvs-adversarial-review`)
- branch: `agent/run-20260922-real-source-fvs-mainline-v1/adversarial-review`
- base reviewed: `aed09ca6404c20609d6d14bd11e46e8392254fb9`
- remediation candidate reviewed: `remediation/real-preview-autonomous-v1@29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504`
- effective model/reasoning: `gpt-5.6-luna / medium`
- product files changed: none
- real/protected media, provider/network activity, model download, export: none

## Evidence inspected

Read the repository reading-order documents and the pasted Goal packet, then
inspected the final remediation implementation and tests for:

- `src/vip_fvs/local_preview.py`
- `src/vip_fvs/real_preview_verifier.py`
- `src/vip_fvs/real_preview_qc.py`
- `src/vip_fvs/real_preview_receipt.py`
- `src/vip_fvs/cli.py`
- `schemas/vip_fvs/real_preview_receipt.v1.json`
- final remediation ledger and certification memos

The final remediation evidence records the v3/v4 bounded real-preview output,
source before/after digest equality, measured `[35110,35120)` source-PTS
interval at `1/600`, one output video stream, and `production_eligible=NO`,
`export_eligible=NO`. Those are accepted as persisted evidence only; this lane
did not rerun the real attempt.

## Findings

### AR-1 — BLOCKER if the verifier API is an authority boundary: default mode permits malformed sealed digests

`verify_preview()` accepts `strict_artifact_digests=False` by default. When
`plan_artifacts` and `authorization` are supplied, the authority comparison is
guarded by `(strict_artifact_digests or _is_sha256(actual))`. Therefore an
untrusted `PreviewArtifact` whose `plan_digest`, `placement_digest`,
`mapping_digest`, or `authorization_digest` is `None`, empty, or short can
bypass comparison and reach `PASS`. The production CLI does pass
`strict_artifact_digests=True`, and the added regression covers that CLI path,
but the independently named verifier remains forgeable through its public
default API. Make strict binding unconditional whenever sealed authority is
provided (or reject malformed fields before the comparison), then retain the
malformed-value regressions without relying on a caller flag.

This is a load-bearing concern if any future coordinator, receipt builder, or
test harness invokes the verifier directly; it is not disproved by the current
CLI test.

### AR-2 — BLOCKER for receipt-only success closure: relative output refs bypass output revalidation

`RealPreviewReceipt._success_artifact_boundary()` only checks the preview file
when `Path(preview["output_ref"]).is_absolute()` is true. A `SUCCEEDED` receipt
with a relative `output_ref` can therefore pass `RealPreviewReceipt.create()`
without an output file, output digest, or byte-count check, while the verifier
and QC refs are still present. This is reproducible against the final code: a
synthetic record based on the existing `valid_record()` fixture, with absolute
verifier/QC files and the default relative `preview.mp4`, is accepted as
`SUCCEEDED` although `preview.mp4` does not exist.

The production CLI emits absolute refs, but the receipt loader is the durable
success boundary and the JSON schema permits any non-empty string. Reject
relative `output_ref` for `SUCCEEDED`, or resolve it against and require it to
remain beneath the sealed authorized output root; then add a missing-relative,
mutated-relative, and outside-root regression. Failed/refused receipts can
remain artifact-free as currently intended.

### AR-3 — HIGH: receipt “root containment” is not bound to the authorization output root

For absolute refs, `_success_artifact_boundary()` defines the root as
`verifier.parent` and checks output/verifier/QC are in that common directory.
The receipt record does not carry `authorization.output_root`, nor does the
loader re-load the authorization artifact to compare it. Consequently a
self-consistent success receipt can use an attacker-selected common directory
that is not the owner-authorized output root. If common-directory containment
is the intended weaker receipt invariant, document it explicitly; otherwise
include/bind the authorized output-root identity in the receipt and validate
all success refs against it.

### AR-4 — MEDIUM: exact output timing does not independently attest first output PTS

The adapter and verifier check one video stream, timebase, and
`duration_ts == end-start`; the adapter's generated-media test checks the same.
Neither output probe asserts first-frame PTS equals zero (or the declared output
timeline origin). `setpts=PTS-STARTPTS` is the intended producer behavior, but
the verifier is described as independent and re-reads only duration/timebase.
If output-origin representability is part of the accepted timing contract,
add first-PTS measurement and a regression; otherwise record that duration and
timebase are the bounded QC claim and do not imply exact output-origin proof.

### AR-5 — MEDIUM / explicit non-claim: subprocess egress is not OS-level denied

The adapter uses absolute local paths, `shell=False`, `-nostdin`, and local
ffprobe/ffmpeg argv, which is appropriate for this bounded local path. It does
not establish OS/process-level network denial. The receipts and ledger correctly
retain `provider_network_activity=NO_OBSERVED` rather than claiming egress
proof. Mainline handoff must preserve this wording and must not promote it to
`EGRESS_BLOCKED` or provider absence verification.

## Integration disposition

`NEEDS_WORK` for a strict closed-boundary interpretation until AR-1 and AR-2
are fixed or explicitly narrowed in the public contract. AR-3 should be
resolved before treating receipt reload as an owner-authorized artifact
boundary. The persisted v3/v4 evidence itself is internally coherent and does
not authorize production/export, Gate promotion, protected/archive execution,
or visual/audio claims.

Mainline integration risk: do not merge the remediation branch wholesale. It
contains broad historical/docs changes and deletions relative to current main.
Select the approved FVS implementation surface, the final preview remediation
source/tests/schema deltas, and their run evidence; preserve current-main
handoff/audit files unless explicitly reconciled. Run focused VIP tests,
workspace verifier, secret audit, and final canonical synchronization after
selection.
