# Environment and resource survey

## Binding identity and scope

- Lane: `ENVIRONMENT-RESOURCES`; branch `survey/ccv1-environment-resources`.
- Base and inspected HEAD: `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- This is repository/configuration inspection only. No tests, environment mutation, model/media/provider activity, or build was performed.

## Verified authority

- `docs/portfolio/portfolio-v1/resource-policy-v4.yaml` sets heavy local execution and FFmpeg/model-heavy execution to `SERIAL_OR_EXPLICIT_LEASE`, max one concurrent operation without new accepted measurement. No candidate-specific lease or accepted new measurement is present in this checkout: `NOT_OBSERVED`.
- Resource-policy v4 normally permits project/user-scoped prerequisite recovery, but the narrower Gate-0 Revision-18 authorization at `docs/agent-runs/run-20260923-gate0-rev18-implementation-authorization-v1/owner-implementation-authorization.md` explicitly excludes dependency provisioning/download/installation and Homebrew/pip activity. It also excludes build/sign, Generation B, live Stage B, provider/model/network activity, protected media, and Gate promotion. The narrower authority controls.
- Codex requested model family is LUNA / medium under the repository protocol. This lane's effective model metadata is not independently observable here; assignment states `gpt-6-luna` / medium. No model was loaded or queried.

## Environment and test evidence

- Current shell inspection: `/opt/homebrew/bin/python3` reports Python `3.14.7`; `uv`, `ffmpeg`, and `ffprobe` executables resolve under `/opt/homebrew/bin`. `pytest` does not resolve on PATH. `.venv-gate0` is absent from this worktree.
- `requirements/gate0.lock` contains only `pytest==8.3.3`; the implementation plan names Python `3.11.9` as the planned runtime. Therefore the current worktree does not expose the historical locked test environment, and no exact-lock test environment is established for this lane.
- Historical checked-in `docs/gate0/implementation-receipt.md` records `.venv-gate0` Python 3.11.9 / pytest 8.3.3, `pip check` clean, and 143 Gate-0 tests passed on an earlier integrated-main observation. This is historical receipt evidence, not a fresh observation of the current worktree or candidate.
- The receipt states synthetic-only checks passed while real decoder/media behavior, model feasibility/inference, host enforcement, and Linux bwrap/Python child-boundary execution remain `NOT_OBSERVED`. No claim of current candidate runtime validation follows from that receipt.

## Dependency classification

- Python 3.11.9 and locked pytest are implementation/test-environment requirements in the approved Gate-0 plan/lock. The current Python 3.14.7 alone does not establish compatibility with the locked runtime.
- FFmpeg/ffprobe are named by the historical Gate-0 tech stack and runtime config contract. Their binaries being on PATH is only availability evidence; no decoder/media execution was authorized or performed. They are not required to run the cited synthetic test receipt as a product service.
- A local embedding model is a capability/runtime dependency for the semantic arm, not a hard dependency for static contract checks or synthetic test fixtures. The receipt explicitly leaves model feasibility/inference `NOT_OBSERVED`. Model presence, size, compatibility, and lease state are `NOT_OBSERVED` in this checkout.
- Heavy runtime concurrency is governed separately from logical agent concurrency. Candidate-specific active heavy-runtime use/lease state is `NOT_OBSERVED`; do not infer a free lease from absence of a lease artifact.
