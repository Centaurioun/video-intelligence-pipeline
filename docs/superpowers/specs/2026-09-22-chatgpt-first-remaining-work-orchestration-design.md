# ChatGPT-First Remaining-Work Orchestration Design

**Status:** DRAFT FOR OWNER REVIEW  
**Base:** canonical `main@12e3b199591511f46c9e885008ad69237f462fb7`  
**Purpose:** redesign the remaining Video Intelligence Pipeline work so GPT-5.6 Sol/High performs all work that does not require the owner's exact Mac/runtime/real-media environment, while Codex is reserved for the residual local-runtime execution graph.

## 1. Intent

The project should no longer treat Codex as the default executor for every research, design, review, planning, test-design, static-certification, or portable-runtime task.

The preferred remaining-work pipeline is:

```text
canonical main
  -> capability/work graph
  -> parallel ChatGPT/Sol preparation lanes
  -> fresh ChatGPT/Sol synthesis + cold review
  -> reviewed Git-backed candidate package
  -> Codex only for Mac-local/runtime/real-media gaps
  -> autonomous bounded remediation on failure
  -> ChatGPT/Sol terminal reconciliation
```

The owner remains the authority for real/protected-media access, editorial decisions, Gate promotion, provider/model changes, production/export, and destructive actions.

## 2. Why this design

Codex/Luna allowance is comparatively scarce. Many previous Codex lanes performed work that is principally repository reasoning rather than Mac-local execution: architecture review, provenance analysis, Gate crosswalks, evidence audits, documentation reconciliation, static code review, test-gap analysis, and certification memos.

GPT-5.6 Sol/High can perform those tasks directly against GitHub and can also create branches, candidate code/tests, schemas, plans, review findings, and portable verification artifacts. Codex should therefore be used where exact local runtime evidence is load-bearing.

## 3. Capability classes

Every remaining-work node is assigned one primary execution class:

### CHATGPT_NATIVE

Repository reasoning/writing not dependent on the owner's local runtime.

Examples:
- architecture and brainstorming;
- implementation-plan drafting after owner-approved designs;
- static code review and adversarial review;
- Gate/dependency crosswalks;
- evidence/provenance audits;
- documentation/handoff reconciliation;
- candidate code/tests/schemas that can be reasoned about without Mac-only behavior.

### CHATGPT_PORTABLE_EXECUTABLE

Work ChatGPT can execute in its Linux sandbox using repository files or safe uploaded fixtures/tooling.

Examples:
- pure Python tests;
- schema/parser/verifier tests;
- generated-media FFmpeg probes;
- portable candidate implementations;
- Linux-side regression reproduction;
- exact-source FFmpeg source inspection/build attempts where practical.

A Linux PASS is never silently upgraded to a macOS PASS.

### CODEX_MAC_LOCAL_REQUIRED

Work whose conclusion depends on the owner's exact Mac/local environment.

Examples:
- exact Homebrew/macOS FFmpeg/ffprobe behavior;
- Apple Silicon/MPS;
- codesign/App Sandbox;
- exact local filesystem/worktree state;
- local model runtime;
- real source-media operations;
- performance/resource measurements tied to that machine;
- Mac-local final runtime validation of ChatGPT-authored candidate code.

### OWNER_REQUIRED

Human authority or judgment.

Examples:
- new real/protected-media authorization;
- editorial decisions;
- architecture approval when required;
- implementation-plan approval when required;
- Gate promotion;
- provider/model changes;
- production/export.

## 4. Remaining-work workstreams

This design uses six ChatGPT workstreams.

- **A — Gate 0:** current-authority reconciliation, Stage-B/reproducibility-recovery reasoning, static/design preparation, and exact separation of portable vs Mac/App-Sandbox tasks.
- **B — Gate 1:** dependency/readiness reconciliation, representation/capability benchmark design preparation, and preparation of all benchmark work that does not require the missing Gate-0 terminal prerequisite.
- **C — Gate 2:** reliability/scale dependency map, real-workload protocol preparation, negative-result-preserving measurement design, and explicit prevention of premature infrastructure selection.
- **D — Gate 3:** crosswalk the newly integrated real-source FVS evidence into Gate-3 authority without promotion, identify remaining editing/QC evidence gaps, and prepare future authorized real/protected-media work.
- **E — Cross-cutting portable verification:** portable test execution, schemas/parsers, generated-media FFmpeg testing, static/adversarial product review, and preparation of a Mac verification bundle contract.
- **F — Portfolio synthesis:** starts after A–E have durable outputs; resolves contradictions, builds the remaining-work dependency graph, partitions the residual Codex graph, and produces the owner review package.

A–E are parallel-first. F is deliberately fresh and downstream of A–E.

## 5. Branch topology

No two ChatGPT instances concurrently write the same branch.

Provisional branches:

- `chatgpt/gate0-prep-v1`
- `chatgpt/gate1-prep-v1`
- `chatgpt/gate2-prep-v1`
- `chatgpt/gate3-prep-v1`
- `chatgpt/cross-cutting-portable-v1`
- `chatgpt/portfolio-synthesis-v1`

All branches start from a freshly verified canonical main unless a lane's approved design explicitly binds another immutable authority ref.

Candidate code on lane branches is evidence/candidate work, not canonical authority. Accepted work is integrated only through a separately reviewed integration step.

## 6. Evidence and environment discipline

Verification environment is metadata, not a new evidence class. Existing assertion-level classes remain unchanged.

Useful environment labels include:

- `REPO_STATIC_REVIEW`
- `CHATGPT_LINUX_SANDBOX`
- `CODEX_MACOS_LOCAL`
- `OWNER_VISUAL_REVIEW`

A claim verified only under Linux remains Linux-portable evidence until separately verified under macOS when macOS behavior is load-bearing.

## 7. Uploaded FFmpeg artifacts

External Project uploads observed during this design turn:

- exact FFmpeg source archive: `ffmpeg-9.0.1.tar.xz`
  - SHA-256: `cf38e0e28c7e5605942c4a77755349b0145804a397af37eb1fb4c77cb237f635`
  - size: about 12 MiB
  - role: exact-source reference for 9.0.1; not repository authority.

- Linux GPL x86_64 archive: `ffmpeg-n9.0-latest-linux64-gpl-9.0.tar.xz`
  - SHA-256: `0fdfc7026aa120390715a88f13aa367b583f91ca2d94808ab1a5ec381b10aacb`
  - size: about 144 MiB
  - extracted binary reports `n9.0.2-3-ga5923073bf-20260921`, not exact 9.0.1;
  - includes `libx264`;
  - role: portable Linux behavioral test tool, not an exact substitute for the Mac/Homebrew 9.0.1 runtime.

Do not commit these large binaries/archives to Git.

## 8. ChatGPT verification bundle

Instead of tracking arbitrary local files, a later Codex task should create a sanitized, user-uploadable bundle containing only review-relevant local evidence. The bundle contract is defined in the design run package.

The bundle must exclude:
- real/private media unless separately authorized;
- API keys and credentials;
- private signing keys;
- model weights;
- venvs/caches;
- large transient outputs.

## 9. Review topology

For each ChatGPT lane:

1. produce durable branch artifacts;
2. run portable checks where relevant;
3. perform lane self-review;
4. have at least one fresh Sol/High cold review before synthesis if the lane creates load-bearing design/code;
5. preserve raw findings, rejected alternatives, and limitations.

Portfolio synthesis must not silently upgrade a lane's inference to fact.

## 10. Codex residual phase

Only after the ChatGPT preparation graph is reviewed should Codex receive milestone-sized Goals.

Codex Goals should:
- read the reviewed Git-backed package;
- verify it rather than blindly obey it;
- perform exact Mac-local/runtime tasks;
- integrate accepted candidates;
- use autonomous bounded failure-remediation;
- keep intermediate failures internal;
- return only at verified milestone success or a genuine hard boundary.

## 11. Hard boundaries

This design itself authorizes no product implementation, real-media execution, provider/model activity, Gate promotion, production/export, destructive Git, or canonical-main mutation.

## 12. Approval sequence

1. Owner reviews this written orchestration design.
2. After approval, create the detailed master remaining-work plan and lane execution plans using `writing-plans`.
3. Launch A–E as fresh ChatGPT/Sol/High sessions according to those plans.
4. Launch fresh F synthesis after A–E.
5. Review the synthesis package.
6. Create only the residual Codex Goals that remain justified.

**IMPLEMENTATION_PLANNING_REQUIRES_EXPLICIT_OWNER_APPROVAL**
