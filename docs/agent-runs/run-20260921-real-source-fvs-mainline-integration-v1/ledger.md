# Real-source FVS mainline integration run index

run_id=run-20260921-real-source-fvs-mainline-integration-v1
canonical_main_final=verified by final fetch; see current main HEAD
origin_main_final=verified by final fetch; see current origin/main HEAD
integration_branch=integration/real-source-fvs-mainline-v1
integration_remote_final=verified by final fetch; see current origin/integration/real-source-fvs-mainline-v1
source_remediation=origin/remediation/real-preview-autonomous-v1@29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504
diagnostic_portfolio=origin/diagnostic/real-preview-failure-portfolio-v1@be773e75fb6f2257a63b0cd049d066b3b4fce332
policy_source=5565e14e091d7937a3cf46137586390c3b1c4ca9

## Disposition

terminal_outcome=REAL_SOURCE_FVS_MAINLINE_INTEGRATION=VERIFIED_SUCCESS
product_scope=LOCAL_REAL_NON_PRODUCTION_PREVIEW
real_media_accessed=NO
real_preview_reexecuted=NO
production_or_export=NO
provider_network_activity=NO_OBSERVED

## Evidence pointers

The detailed controller ledger and lane reports are retained under
`docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/`. This dated path is
the compatibility run index required by the original integration contract; it
does not duplicate or replace the detailed records.

Final certifier records: `lanes/final2-a.md`, `lanes/final2-b.md`, and
`lanes/final2-c.md` in the 2026-09-22 run. All inspected the frozen candidate
`e362ccccfef7e389eadf61c9fc23391e29764340`.

Known verifier qualification: `src/vip_fvs/real_receipt.py` remains outside a
legacy verifier allowlist; all other workspace checks passed.
