# Gate-3 Production-Code Instructions

Scope: `src/gate3/**`.

Read repository root `AGENTS.md` and `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` before changing this subtree.

- T1–T11 are frozen. Do not redesign them.
- Exact temporal truth comes from source-native PTS/timebase evidence. Never derive exact VFR frames via seconds × nominal FPS.
- Preserve source identity/revision/stream, run/attempt identity, provenance and evidence state.
- Do not silently upgrade evidence.
- Source media is immutable.
- Synthetic/local scope only; no protected media, provider/cloud calls, production export, or model downloads.
- Every behavior change requires observed RED → minimal GREEN → refactor/regression.
- Unexpected failures require systematic root-cause debugging before fixes.
- Obey the repair/task's exact writable ownership. Do not widen your own scope.
- Candidate B may be used only according to the execution contract's DIRECT/ADAPT/TEST_ONLY/REJECT map.
- A child completion claim is not acceptance; persist a compact durable handoff and let the root independently verify/integrate.
