# Recovery record

The immutable recovery anchor is the freeze tag
`freeze/pre-pilot-run-20260913-issue15-pilot1-57fc653` and the verified bundle
recorded in `backup-manifest.md`. Recovery procedure: stop dispatch, persist
controller and portfolio checkpoints, mark inactive children, record candidate
SHAs, recreate from the frozen SHA or exact candidate, revalidate all bindings,
then resume. No interruption was injected during bootstrap; injected-recovery
latency remains to be measured in the controller canary.
