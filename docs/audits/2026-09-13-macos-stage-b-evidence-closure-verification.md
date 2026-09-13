# Stage-B evidence-closure verification audit

Run `run-20260913-macos-stage-b-evidence-closure` reached
`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`.

Fresh deterministic checks: `swift test` passed 9 tests; focused Stage-B Python
unit/integration suite passed 242 tests in the full `tests/gate0` run; Python
compileall and `git diff --check` passed. The workspace verifier reported only
pre-existing repository-state failures (non-main branch, reference-pack
integrity, and absent prototype `.env.local`).

The signed controller run reached the real worker. Four fixed network probes
were measured as App Sandbox denials with zero transmitted bytes. The
provider-shaped probe returned ordinary DNS error `errno=8`, hence
`NOT_OBSERVED`; the fail-closed assembler/verifier rejected the receipt before
repeatability PASS. This is an evidence deficiency, not a signing failure or
architecture failure.

Review wave at candidate `0f55e661d9b14cb213237f69a7792120727ec276` returned
NEEDS_WORK in authority, security, runtime, and receipt lanes. Their memos are
preserved under this run's `lanes/` directory. Subsequent bounded fixes closed
the controller metadata bug, explicit child evidence, venv propagation, and
run-variant comparison, but cannot convert the observed DNS error into denial.

No certified candidate SHA is issued. No canonical-main update or Gate
promotion occurred.
