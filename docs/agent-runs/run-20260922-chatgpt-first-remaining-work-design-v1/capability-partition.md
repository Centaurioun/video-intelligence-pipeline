# Capability Partition

| Work type | Default executor | Portable execution? | Mac/local required? | Owner gate? |
|---|---|---:|---:|---:|
| Architecture/design | ChatGPT Sol/High | N/A | No | Approval before implementation planning |
| Implementation-plan drafting | ChatGPT Sol/High | N/A | No | Owner approves plan before execution where required |
| Static code review | ChatGPT Sol/High | Yes | No | No |
| Evidence/provenance audit | ChatGPT Sol/High | Yes | No | No |
| Gate crosswalk/state reconciliation | ChatGPT Sol/High | Yes | No | No |
| Docs/handoff reconciliation | ChatGPT Sol/High | Yes | No | No |
| Pure-Python tests | ChatGPT portable | Yes | Usually no | No |
| Schema/parser/verifier tests | ChatGPT portable | Yes | Usually no | No |
| Generated-media FFmpeg behavior | ChatGPT portable | Yes | No, unless claim is Mac-specific | No |
| Candidate Python/code changes | ChatGPT candidate branch | Often | Sometimes | Design/plan authority still applies |
| Linux FFmpeg behavior | ChatGPT portable | Yes | No | No |
| Exact macOS FFmpeg/Homebrew behavior | Codex | No | Yes | No if already within authorized test envelope |
| Apple codesign/App Sandbox | Codex | No | Yes | May require explicit owner authority |
| MPS/model runtime | Codex | No | Yes | Model download/change requires owner authority |
| Real source-media execution | Codex | No | Yes | Explicit owner authorization |
| Local performance/scale measurement | Codex | No | Yes | Exact workload authorization |
| Human editorial decision | Owner | No | N/A | Owner |
| Gate promotion | Owner | No | N/A | Owner |
| Production/export | Codex after owner authorization | No | Yes | Explicit owner authorization |

## Rule

If a task can be completed and meaningfully verified as repository/static or portable work, do not spend Codex allowance merely because Codex could also perform it.

If the claim is environment-specific, retain the environment qualifier until the exact environment is observed.
