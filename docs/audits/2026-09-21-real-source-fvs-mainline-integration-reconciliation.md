# Real-source FVS mainline integration reconciliation

**Disposition:** `REAL_SOURCE_FVS_MAINLINE_INTEGRATION=VERIFIED_SUCCESS`

**Canonical final:** `main` and `origin/main` were equal at the final fetch;
the current hashes are read from Git rather than self-recorded inside the
commit that changes them.

## Verified

- local REAL semantic retrieval and source-native exact refinement;
- explicit human ACCEPT decision and REAL plan lineage;
- local REAL non-production preview evidence, verifier PASS, TechnicalQC PASS,
  and authoritative receipt revalidation PASS;
- source immutability and selected-stream/timebase/PTS authority;
- bounded autonomous-remediation process policy on main;
- focused FVS tests (265 passed), Gate-0/Gate-3 tests (180 passed), and the
  persistent-index suite (160 passed, 10 skipped);
- three final independent certifiers passed from the frozen integration
  candidate; secret scan and forbidden-artifact review passed.

The preserved v4 evidence identifies source SHA
`3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139`, interval
`[35110,35120)` at `1/600`, stream `0`, preview SHA
`7bd06d8661db9beb331b734a3c368ee9ed16703fb059ebecfe82719b3b0408ce`, and
receipt digest `8437337226855fd442cf49ebb3454cbc4928b08eb7e3f8accc7622451947b34d`.
The preview media itself is not committed.

## Not authorized / not claimed

This reconciliation does not authorize production export, publication,
distribution, Gate promotion, archive-wide quality, provider/cloud inference,
model download, or broad protected-media execution. Human screenshot evidence,
if referenced outside the repository, is `VISUALLY_OBSERVED` only; no audio
observation is claimed.

Historical v1/v2 failures, diagnostic records, superseded attempts, and
experimental branches remain preserved and explicitly non-current.

## Verification qualification

The workspace verifier has one pre-existing/legacy allowlist qualification:
`src/vip_fvs/real_receipt.py` is reported as unexpected even though it is an
accepted source surface. This was not suppressed or removed. All other
workspace checks, secret checks, diff checks, and final synchronization checks
passed.

See the complete run index at
`docs/agent-runs/run-20260921-real-source-fvs-mainline-integration-v1/` and the
detailed controller ledger at
`docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/ledger.md`.
