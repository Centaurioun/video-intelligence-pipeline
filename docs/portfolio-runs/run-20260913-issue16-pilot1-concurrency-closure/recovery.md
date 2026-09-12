# Recovery and fail-closed evidence

The fixture emits the stable event `synthetic_checkpoint_restore`, binds it to
checkpoint task `A-B-02` in two-controller mode, and records `recovered=true`
with a non-negative bounded duration. It does not retry or duplicate a
completed task.

Focused tests inject worker, barrier, and duplicate-accounting failures through
the local fixture environment. Each exits non-zero and emits a structured
failure object; no partial result is treated as passing evidence.
