# Stage-B App Sandbox Evidence-Closure Receipt

Run: `run-20260913-macos-stage-b-evidence-closure`
Branch: `implementation/macos-stage-b-evidence-closure-20260913`
Base: `5920844bcb1a32c774c8d12ae9cc439821c1e80a`

Terminal disposition: `STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK`

The signed app executed through the controller into fresh repeat roots under
`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-evidence-closure/output/repeats5`.
The run produced measured worker and runner evidence for repeat 1, but receipt
assembly/verifier correctly stopped on the provider-shaped probe:
`boundary=NOT_OBSERVED`, `outcome=NOT_OBSERVED`, `errno=8` (ordinary DNS error).
This is not App Sandbox denial evidence and is not upgraded.

Measured positive closure: Apple Development identity SHA-1
`B1B36C5E3C14AFBA93088BEDCA6600AB8C0C99C7`, certificate SHA-256
`94C1D4ED57421E3CA9F4BA861F0610A84E0E25EB9210D83631EA04FA86A8D1C2`, team
`VF4LJB772J`; signed arm64 executable digest
`b6d280671a9152f83ad98ffe585261f5ea474bbfe97b736a51abe64ef43a414d`;
App Sandbox true; network client/server/inherit absent; designated requirement
and strict codesign verification passed. Runtime was CPython 3.14.7 arm64,
SigLIP revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`, weights digest
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`, FFmpeg/
ffprobe 9.0.1. Worker evidence recorded finite CPU representations, source PTS
`[0,200,400,600]`, time base `1/1000`, immutable before/after equality,
filesystem allow/deny, child inheritance `APP_SANDBOX`, lifecycle exit 0,
termination `completed`, graceful/no-force, and `postCleanupAlive=false`.

Network evidence: remote TCP DENIED/0 bytes; loopback TCP DENIED/0 bytes;
DNS/UDP DENIED/0 bytes; proxy-shaped DENIED/0 bytes; provider-shaped
NOT_OBSERVED/0 bytes (`errno=8`). No application payload was transmitted.

Repeatability: repeat 1 and repeat 2 could not both reach schema-complete
receipt verification because the first receipt failed closed on the ordinary
provider-shaped DNS result. Same-app repeatability comparison is therefore
`NOT_OBSERVED`; no PASS is claimed.

Interface commits: network `c6db6d38530d61b3323ec9b40509032a07524f9c`, lifecycle
`8abf030af39e1007f0c75b6c214f789675cb64fc`, receipt/verifier
`08f3ac9967f74f5fa727dc9671ef4a172d421d5f`, orchestration
`802b8ca3de5893e4e1fc204dd96863fa5bcadb63`; integrated closeout head
`7a40b53`.

All prohibited actions remained prohibited: no protected media, scored/held-out
Gate-0, Issue #17, Gate promotion, MPS/CUDA, provider/cloud inference, model
mutation/download, Network Extension, system filtering, private-key export,
force push, hard reset, or destructive cleanup.
