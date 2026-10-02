# G0 Task-3 Capture-Semantics Successor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans only after separate owner implementation authorization. Steps use checkbox (`- [ ]`) syntax for tracking. This document authorizes neither workflow execution nor a fourth Task-3 candidate.

**Goal:** Replace only historical Task 3 with descriptor-anchored, verifier-owned capture while preserving accepted Tasks 1–2 and every unrelated predecessor contract.

**Architecture:** `DESCRIPTOR_ANCHORED_CAPTURE + VERIFIER_OWNED_WRITE_FREE_LIFECYCLE`. Establish the complete origin descriptor graph during trusted registration, retain it continuously until acceptance or terminal refusal, and acquire three immutable physical-input buffers through those descriptors. Publish the seven-member source only after bounded final checks; capture-only resource release preserves original-application control through N5.

**Tech Stack:** Existing Gate-0 Python/pytest environment; standard-library `os`, `stat`, `struct`, `hashlib`, dataclasses, threading; no dependency additions, installs, downloads, native extensions, notifications, snapshots, or services.

**Spec:** `docs/superpowers/specs/2026-10-02-g0-task3-capture-semantics-successor-spec.md` at owner-approved `503add9cd5071e262ba05a1030c18d85c64f52cd`, blob `fe4024aba0c9428aa2e69d070ab1c906fae99fc9`, SHA-256 `3dccaf1118fbf382bc23802afda019aa0c66aa27d2cd3ff11452a84ecd489c73`.

## Global Constraints

- `IMPLEMENTATION_AUTHORIZED=NO`. Owner approval of the written amendment authorizes this planning stage only. All checkboxes below describe future work conditional on separate plan approval and explicit implementation authority.
- `P-G0R-T9-PROJECTION-DATAFLOW=OPEN`; `TASK4_12_STATUS=PARKED`.
- Local/synthetic-only future tests. No live Stage-B, producer/build/sign/codesign execution, provider/model/cloud operation, protected/archive media, Gate promotion, or canonical-main integration.
- No dependency install/download. Routine dependency-recovery policy does not override Revision-18 restrictions. Reuse a verified installed project environment; an environment/import/collection failure is not RED.
- Accepted Task 1 `0b6440ac02383f45cc437783e88576f559d8dfe9` and Task 2 `0fcf55ce31a7e32f3d8b20cfd3db0b4114e2ac3e` are frozen. Preserve public dataclasses, field order/types, `N4ASealHandoff`, weakref identity, capability tuple, legacy/N4B shared one-shot claim, and the existing primitive leaf.
- `_REGISTRY_LOCK` stays one non-reentrant short in-memory lock. No traversal/open/read/stat/close/parsing/wait/capture under it. Filesystem session state is separate from public values and capability/primitive/projection storage.
- No caller paths, selectors, callbacks, parser/provider/strategy arguments, new public API, or new product path.
- Every required unavailable observation is `NOT_OBSERVED` and refuses. No zero/empty fallback, retry-until-equal, or numeric/content reconstruction of lost origin lifetime.
- No universal G6 interval-history or G7 hostile-writer claim. Sequential endpoint checks are bounded observations. Cooperative lifecycle is not OS exclusion; advisory locks do not exclude an intentionally ignoring same-user writer.
- No kqueue/vnode surveillance, privileged snapshot, hostile-writer stress harness, or extra mutation-history architecture is needed.
- Preserve all source objects. No automatic delete/rewrite/rename of original application, no partial successful source, and no B/S9 durable output from this task.
- Requested future executor: GPT-6 Luna, reasoning medium, frozen concrete `gpt-6-luna` where supported; never substitute Sol for children. This planning run launches no children or model operations. The owner's requested parent configuration is SOL 6.1 HIGH; effective parent configuration is not asserted by document metadata.

## Review Focus

1. Provenance closed and a byte-identical replacement opened before capture: terminal lost-origin refusal, pinned by `test_capture_origin_lifetime_cannot_be_reconstructed`.
2. `Contents` replaced between physical reads: anchored descriptors cannot yield a successful mixed-tree source; final full chain refuses, pinned by `test_capture_generation3_contents_swap_refuses`.
3. Participating cleanup/invalidation attempted while capture is active: poison eligibility immediately, defer physical cleanup until refusal, retain N5 control, pinned by `test_capture_lifecycle_loss_and_cleanup_attempt_refuse`.
4. Close raises after actually releasing a descriptor: no returned source, drain all remaining descriptors and report cleanup refusal, pinned by `test_capture_descriptor_cleanup_all_terminal_paths`.
5. Namespace metadata matches but an original is detached/renamed/beneath a replacement: complete chain validation refuses, pinned by `test_capture_full_namespace_boundary_refuses`.

---

## Authority packet and unchanged predecessors

| Binding | Exact value / disposition |
|---|---|
| Approved amendment branch | `codex/g0-task3-capture-semantics-spec-20261002` |
| Approved amendment HEAD/blob/SHA-256 | Values in Spec above; verify all three before future work |
| Predecessor planning head | `1714f5830c64bc3ffbd5cf3b16f4fc4b3be47e2d` |
| Predecessor successor spec | `docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md`, blob `d3d7a4611e375317e651049bceb345fe0d879744` |
| Predecessor successor plan | `docs/superpowers/plans/2026-09-27-g0-v7-task9-projection-dataflow-successor-implementation-plan.md`, blob `5770a349b2b052e201d9c49b78092cb41bb38d39` |
| Earlier predecessor blobs | spec `21e651503bff6dc2b369ad45923d16a3af8adf1c`; plan `aad90adfedd616eee25b8302ce4f937130462bd6`; historical, untouched |
| Amended implementation base | `3683eaf259aa8974a3e0d8666a9c196754bb503e` |
| Accepted Task 1 | `0b6440ac02383f45cc437783e88576f559d8dfe9` |
| Accepted Task 2 / future code starting point | `0fcf55ce31a7e32f3d8b20cfd3db0b4114e2ac3e` |
| Rejected generations | `82d6368d26c437c83eafd4936e96fffbf90730a8`, `a1cea8bead8381b51d51fc2dcf785bf4c43e8bba`, `f020f9dae443ae62566cbec844de0d89b4ea9ee6`: failure evidence only; never base/template/cherry-pick source |

The approved amendment's embedded review-pending status is historical. The current owner's message approves that exact text for invoking writing-plans; do not edit the spec to reconcile its status. Planning branch ancestry does not supply the code base: this branch is based on the approved spec commit, while future code starts at accepted Task 2 after an explicit authority packet confirms it. Read accepted code with `git show 0fcf55ce31a7e32f3d8b20cfd3db0b4114e2ac3e:<path>`; do not implement on this documentation branch.

The old Task-3 wording about seven independent member reads is superseded only by this replacement. Tasks 4–12 retain their files/interfaces/ownership and remain parked. No independent schema/manifest/parser/seal redesign is added here.

## Exact future file structure and ownership

| Mode | Path | Responsibility |
|---|---|---|
| Modify | `src/gate0/feasibility/macos_stage_b_evidence_boundary.py` | Private registration eligibility, exact invocation/context/generation identity, writer/lifecycle coordination and final publication permission |
| Create at accepted Task-2 base | `src/gate0/feasibility/macos_stage_b_evidence_projection.py` | Private retained descriptor graph/session, reads, required checks, bounded extraction and immutable source assembly |
| Modify | `tests/gate0/unit/evidence_dag_fixtures.py` | Synthetic Mach-O/bundle bytes and test-only I/O trace utilities |
| Create at accepted Task-2 base | `tests/gate0/unit/test_evidence_projection.py` | Deterministic capture tests using real temporary directories/descriptors and narrow fault injection |
| Modify — narrow dependent expansion | `tests/gate0/unit/test_evidence_boundary.py` | Producer-to-registration ordering, cooperative lifecycle loss/cleanup, registry lock instrumentation, accepted Task-1/2 regressions |

`test_evidence_boundary.py` expansion is necessary: projection-only tests cannot prove that the boundary enters eligibility only after producer completion, that boundary-owned invalidation is coordinated, or that capture completion keeps N5 control. Add tests and any narrowly needed synthetic producer fixture use; do not change accepted expected dataclass/claim behavior. No `constants.py`, seal, git, S8, interface-manifest, verifier, config, lockfile, product documentation, or other product/test edit is proposed. Existing interface/schema test files are READ/RUN only.

Future execution evidence is not implicitly authorized. A later owner packet must name its evidence directory/files and approved plan blob. Proposed minimal evidence names: `ledger.json`, `registration-red-green.json`, `capture-red-green.json`, `refusal-red-green.json`, `verification.json` under one new owner-assigned Task-3 execution run. This planning run writes only the plan, `state.json`, and `traceability.json` in its own run directory.

One future Task-3 writer owns all five paths exclusively. Run internal increments sequentially; do not split overlapping ownership into parallel children. If any public accepted contract is incompatible, STOP with `PLAN_BLOCKED_ACCEPTED_CONTRACT_CONFLICT`. If another product path is unavoidable, STOP with `PLAN_REQUIRES_SCOPE_EXPANSION`; do not edit it.

## Private seam and exact lifecycle

Existing public API remains:

```python
def capture_signed_image_projection_source(
    application: N4ATransientApplication,
) -> VerifiedSignedImageProjectionSource: ...
```

Introduce only these private seams (names below are part of the plan so tests and implementation agree):

```python
# boundary module: no new capability claim or primitive/projection byte store
def _establish_capture_binding(application, context, build_context) -> None: ...
def _begin_capture(application) -> _CaptureBinding: ...
def _capture_eligibility(binding) -> bool: ...
def _publish_capture(binding, fields: dict[str, object]) -> VerifiedSignedImageProjectionSource: ...
def _refuse_capture(binding, reason: str) -> None: ...
def _request_capture_invalidation(application, reason: str) -> None: ...
# projection module: no public selectors
def _acquire_origin_graph(context, application) -> _CaptureSession: ...
def _validate_origin_graph(session) -> None: ...
def _read_complete_physical_input(session, role: str) -> bytes: ...
def _extract_source_fields(executable: bytes, info: bytes, resources: bytes) -> dict[str, object]: ...
def _release_origin_graph(session) -> None: ...
```

All helper inputs are boundary-derived. `role` is internal and limited to `executable`, `info_plist`, `code_resources`. `fields` is private source-construction data, not a public authority channel. Lazy import projection helpers from the boundary registration hook, and lazy import boundary helpers within capture; avoid a module-import cycle.

`_CaptureBinding` is a private boundary class containing strong exact `application`/`context` references, the fixed generation string, an unforgeable registration token tied to the existing application invocation, state, eligibility version, refusal reason, and the session. `_CAPTURE_BINDINGS` is a separate private map checked by referent `is`, not a capability-claim side map; it contains control state/descriptors only, never projection buffers/primitive values. Do not repurpose or resize capability tuples. A private non-reentrant `_SOURCE_LIFECYCLE_LOCK` protects only short binding transitions; do not nest it with `_REGISTRY_LOCK`. Snapshot/check the registry in a short section and then use the private lifecycle state outside that section. Preserve `_register` metadata behavior for all handle kinds; when project code would overwrite/invalidate an existing transient-app registration, require private invalidation first, outside registry lock. A direct test-only registry removal is a final-eligibility falsifier, never a supported project mutation route. Context/anchored-S1 claim use does not invalidate the app session: accepted measurement consumes those records, so capture checks the exact app record and context identity/generation rather than demanding the context's unrelated `used` bit be False. Final registry validation and source publication are serialized with project-owned app invalidation; no filesystem calls occur in the publication critical section.

`_CaptureSession` privately owns ordered graph entries, their descriptors, role mapping, origin-live flag, observed metadata snapshots and one per-session operation lock. Each entry records fixed parent/name, expected type, descriptor and its initial stat identity. These metadata supplement continuously held descriptors; they cannot replace them. No copyable public session token or source path fallback is introduced. Session lock can span filesystem acquisition/read/validation/cleanup, but is NEVER `_REGISTRY_LOCK` or a capability lock. A lifecycle invalidation first marks eligibility lost under the short lifecycle lock and never waits there; capture observes it before publication, then terminal cleanup uses the operation lock outside either metadata lock. Project writer/cleanup entrypoints check the same private state before mutation; attempts during the protected interval poison/refuse capture rather than mutate beneath it.

| Transition | Exact precondition/action | Retention and resulting state |
|---|---|---|
| 1. Producer/build/sign complete | Existing synchronous producer returns successfully; participating writers have closed/relinquished writable handles. No producer call is run by future unit tests; test double creates bytes then closes writes before return. Build, private-S2 creation, signing, directory mutation all precede eligibility. | `PRODUCER_COMPLETE`; no retrospective mutation-free claim from process status alone; cooperating producer contract supplies writer relinquishment |
| 2. Verifier metadata registration | Construct original app instance and call existing `_register(..., 'transient-app')` unchanged. Derive context/generation/invocation only from trusted build context. | Metadata registration alone is NOT capture eligibility or filesystem provenance |
| 3. Establish trusted origin | Immediately call `_establish_capture_binding` at this boundary, before returning a capture-eligible application. Open/validate whole fixed graph outside registry lock. | Origin binding occurs HERE, not first capture read; retain every acquired descriptor; no bytes consumed |
| 4. Publish capture eligibility | Recheck exact live registry record and lifecycle after acquisition, then install private binding. One registration attempt only. | `ELIGIBLE`; complete live graph continuously retained from binding until terminal capture |
| 5. Begin/acquire bytes | `_begin_capture` requires exact registered app, context, generation, invocation and origin-live session; reserve active state. Complete pre-read graph/namespace validation. | `CAPTURING`; cooperative writers/cleanup cannot change graph; three buffers read only through retained physical descriptors |
| 6. Validate/extract | Parse one immutable executable capture; revalidate all retained descriptors, full namespace chain and final live eligibility. | Candidate fields private; no public source or durable B/S9 exists yet |
| 7. Publish/refuse | On success `_publish_capture` constructs complete frozen source with exact aliases and private capture token under short lifecycle metadata coordination; on any mismatch mark terminal refusal with `NOT_OBSERVED` where unavailable. | `ACCEPTED` or `REFUSED`; every provenance descriptor is retained until source construction/acceptance or terminal refusal |
| 8. Descriptor cleanup | Release all capture-only graph resources outside registry/lifecycle metadata locks; release reverse acquisition order and drain on error; return source only if cleanup succeeds. | No descriptor/buffer escapes. Cleanup error suppresses return, retains refusal diagnostic, and never invents a successful source |
| 9. Continuing verifier control | Keep exact original app registration/N5 subject and existing lifetime authority. Capture success/refusal/descriptor release does not authorize retarget/mutation. | `N5_CONTROL_RETAINED`; later N5 work stays parked; existing exact-app validator remains usable |

Compatibility detail: accepted base unit tests include a producer double that creates only an empty application directory and tests environment/handle behavior. Do not change their frozen expected outcome into a capture success. Metadata registration/return may remain compatible while `_establish_capture_binding` records permanent capture refusal and releases its partial graph when required inputs are absent. That app never becomes capture eligible and later capture refuses; it cannot heal by populating files/reopening at capture time. Success tests use a completed three-input synthetic bundle. Registration I/O/cleanup failure is stored as a terminal capture failure, never silently called capture success. If preserving this distinction proves incompatible with an accepted public contract, use the STOP code above rather than changing that contract.

Inventory participating writers from accepted boundary code: `_write_private_s2`, `_run_stage_b_build_process` (currently deferred stub), `invoke_stage_b_build_app`, and boundary registration/consumption. Private S2 is outside the captured graph but its production precedes build completion. Re-invocation through consumed build context remains refused. No participating source cleanup/retarget route exists at this accepted base: create only private invalidation/release coordination for this session, not a new product cleanup service. Future N5/cleanup code must use this seam under separately approved work. A monkeypatched raw filesystem write is an accidental/out-of-contract falsifier; persistent final mismatch still refuses, but it is not evidence that a cooperative guard excludes arbitrary writers.

## Deterministic descriptor graph

Acquire once, in this exact order; retain all ten descriptors:

```text
0 root = verified repository canonical root (checked against exact context)
1 root/.stage-b-build
2 build/<exact generation string>
3 generation/StageBSandboxRunner.app
4 application/Contents                  # one shared object
5 Contents/MacOS
6 Contents/_CodeSignature
7 MacOS/StageBSandboxRunner             # executable physical input
8 Contents/Info.plist                   # plist physical input
9 _CodeSignature/CodeResources          # resources physical input
```

Root opening uses required no-follow semantics on its final binding and validates type and registered repository identity. Fixed descendants use `os.open(name, flags, dir_fd=parent_fd)` with required `O_NOFOLLOW`, `O_DIRECTORY` for directories, `O_RDONLY` and `O_CLOEXEC`; `fstat` confirms required directory/regular-file type. Refuse unsupported `dir_fd`, `follow_symlinks=False`, no-follow/directory flags, or unsafe semantics; never use `getattr(flag, 0)` as weakening. Check capability availability before acquisition; handle `NotImplementedError`/`OSError` as refusal. A root pathname is allowed only to anchor origin initially and inspect its binding; it is never reopened as replacement provenance or a byte source. Traverse every fixed edge without following symlinks.

Complete pre-read and pre-publication checks verify: session ownership/live flag, every retained descriptor is still live and has the anchored object/type, root still names the anchored repository, then every current parent-to-child binding in order. Use `os.stat(name, dir_fd=parent_fd, follow_symlinks=False)` and compare the current binding to the corresponding retained descriptor metadata. Check upstream bindings BEFORE accepting descendant bindings: retained `Contents` alone cannot certify a replaced ancestor. Include nlink/availability/type and observed size/modification metadata consistency where applicable; treat changes as refusals, not universal history proof. No retry after an observed mismatch. A private close/loss poisons origin permanently even if an open descriptor number/path/stat/digest later matches.

After establishment do not call source `Path.read_bytes`, `open(path)`, `os.open` for leaf byte sources, per-member `Contents` discovery, or executable reread. Namespace stat is validation only. Reads use retained descriptors in executable → plist → resources order. Short reads accumulate until the initial verified size; EOF before completion, zero-sized physical input, size/type/metadata change, a read error or leftover/inconsistent bounds refuses. Require observed complete extent and recheck stats, not an arbitrary short-read assumption. The read loop may call `os.read` many times; the complete executable buffer is authoritative exactly once.

```python
# Minimal GREEN algorithm for one already retained physical object.
# All operations are outside _REGISTRY_LOCK.
expected = os.fstat(fd).st_size
if expected <= 0:
    raise boundary._fail('NOT_OBSERVED: required input is empty')
chunks = []
remaining = expected
while remaining:
    part = os.read(fd, min(remaining, 65536))
    if not part:
        raise boundary._fail('NOT_OBSERVED: truncated physical input')
    chunks.append(part)
    remaining -= len(part)
raw = b''.join(chunks)
# Compare required descriptor metadata before/after; reject observed change.
# Never seek/reread executable for another retained member.
```

Cleanup: every acquired descriptor immediately enters the owning session, even during partial graph acquisition. No descriptor is published until ownership is recorded. `_release_origin_graph` may run only after acceptance or terminal refusal; premature requests invalidate eligibility and defer release until capture terminalizes. Release once logically per owned entry; drain remaining entries even if one release reports an error. Do not blindly retry `close` after uncertain interruption or reuse descriptor numbers. Preserve a cleanup Problem and ownership until an outstanding descriptor is safely confirmed released; never discard the owner or report leak-free success on unresolved close state. Deterministic cleanup-error injection releases the real descriptor and then raises, allowing the test to prove draining/no-leak plus refusal without pretending it proves arbitrary kernel failure recovery. Normal terminal paths require every FD closed and no source filesystem changes. A registration binding that is abandoned before capture must terminally refuse and release, never rely on GC for cleanup. No invalid-input impostor may release the live original's graph.

## Synthetic fixture and instrumentation recipe (future code, not created now)

Add `capture_bundle_bytes()` and `write_capture_bundle(application_path)` to the already allowed fixture file. No signing tool or media is required. Pin exact nonempty plist/resources bytes and synthetic Requirements/CMS sentinels. The independently built executable encodes its own offset table; expected retained slices are computed by the fixture, never supplied to the product.

```python
import hashlib
import struct


def capture_bundle_bytes():
    info = b'<?xml version="1.0"?><plist version="1.0"><dict/></plist>'
    resources = b'<?xml version="1.0"?><plist version="1.0"><dict><key>files</key><dict/></dict></plist>'
    def blob(magic, payload):
        return struct.pack('>II', magic, 8 + len(payload)) + payload
    requirements = blob(0xfade0c01, b'SYNTHETIC_REQUIREMENTS_PREIMAGE')
    entitlements = blob(0xfade7171, info)
    der = blob(0xfade7172, b'\x30\x00')
    cms = blob(0xfade0b01, b'SYNTHETIC_CMS_PREIMAGE')
    # One supported thin 64-bit image; code region contains header/command.
    ident = b'synthetic\x00'
    hash_offset = 44 + len(ident) + 7 * 32
    cd_length = hash_offset + 32
    signature_length = 52 + cd_length + sum(map(len, (requirements, entitlements, der, cms)))
    header = struct.pack('<IiiIIIII', 0xfeedfacf, 0x0100000c, 0, 2, 1, 16, 0, 0)
    command = struct.pack('<IIII', 0x1d, 16, 512, signature_length)
    code = (header + command).ljust(512, b'\x00')
    special = {1: hashlib.sha256(info).digest(), 2: hashlib.sha256(requirements).digest(),
               3: hashlib.sha256(resources).digest(), 4: bytes(32),
               5: hashlib.sha256(entitlements).digest(), 6: bytes(32),
               7: hashlib.sha256(der).digest()}
    cd = struct.pack('>9I4BI', 0xfade0c02, cd_length, 0x20001, 0,
                     hash_offset, 44, 7, 1, 512, 32, 2, 0, 12, 0)
    cd += ident + b''.join(special[i] for i in range(7, 0, -1)) + hashlib.sha256(code).digest()
    blobs = ((0, cd), (2, requirements), (5, entitlements), (7, der), (0x10000, cms))
    offset = 52
    entries = []
    for kind, raw in blobs:
        entries.append(struct.pack('>II', kind, offset))
        offset += len(raw)
    index = struct.pack('>III', 0xfade0cc0, offset, 5) + b''.join(entries)
    executable = code + index + b''.join(raw for _, raw in blobs)
    expected = dict(executable_code_region_bytes=code, info_plist_bytes=info,
                    code_resources_bytes=resources, superblob_index_bytes=index,
                    code_directory_bytes=cd, entitlements_blob_bytes=entitlements,
                    der_entitlements_blob_bytes=der,
                    requirements_blob_sha256=hashlib.sha256(requirements).hexdigest(),
                    cms_signature_blob_sha256=hashlib.sha256(cms).hexdigest())
    return executable, info, resources, expected


def write_capture_bundle(application_path):
    executable, info, resources, expected = capture_bundle_bytes()
    (application_path / 'Contents/MacOS').mkdir(parents=True)
    (application_path / 'Contents/_CodeSignature').mkdir()
    (application_path / 'Contents/MacOS/StageBSandboxRunner').write_bytes(executable)
    (application_path / 'Contents/Info.plist').write_bytes(info)
    (application_path / 'Contents/_CodeSignature/CodeResources').write_bytes(resources)
    return expected
```

Test fixture imports the existing `n4a_lineage` pytest fixture from `test_evidence_boundary.py` (no new conftest path). It monkeypatches only `_run_stage_b_build_process` with a local function that calls `write_capture_bundle`, closes all writes, and returns `subprocess.CompletedProcess(('synthetic',), 0, b'', b'')`. Then call the real `invoke_stage_b_build_app`; never bypass the real registration/graph hook for positive capture tests. Existing incomplete-bundle producer tests remain meaningful and capture-ineligible.

The fixture must tolerate missing proposed symbols: use `getattr(boundary, '_CAPTURE_BINDINGS', {})` to retrieve the binding, then assert its presence inside the test body. Do not import an absent projection module during fixture setup, and do not skip tests because an API is absent. For capture tests use `importlib.util.find_spec` and an assertion before body-local import. Thus accepted-base RED is an intended contract assertion, never an ImportError/collection/setup error.

Trace real `os.open`, `os.read`, `os.stat`, `os.fstat`, `os.close` used by the projection module by wrappers that record call order, fd and fixed role then call original functions. Record every registration descriptor and assert it is never closed before terminal acceptance/refusal. Trace starts BEFORE real invocation, not at capture. Store instrumentation only in test helpers. Mutation hooks are installed on narrow module I/O wrappers, never exposed as product/public callbacks. The wrappers perform deterministic mutation exactly once at named milestones; do not poll/retry/stress a hostile writer.

Trace requires `fd_role`, opened/closed sets, first-read ordinal, terminal ordinal, and final source-or-error. Validate reads only from the three retained physical FDs, complete graph before first read, one `Contents` open, one executable open, no second executable acquisition, and reverse draining cleanup. Check closure by original `os.fstat(fd)` raising `EBADF` after release; do not deliberately cause fd reuse except the origin-loss test's controlled private release/new open which must remain ineligible.

## Task 3: Replace capture implementation with one coupled, independently testable deliverable

**Files:** exactly the five paths in the inventory above. Create the two absent projection files; modify the boundary/fixture files only at their stated seams. No historical candidate is an implementation template.

**Consumes:** accepted Task-1 value types; unchanged Task-2 `_REGISTRY`, `_REGISTRY_LOCK`, `_register`, `_validate_registered_handle`, claim/binding helpers; existing `invoke_stage_b_build_app`, exact registered repository/build context and fixed layout.

**Produces:** the unchanged public capture signature, exact frozen source fields/aliases, private registration-origin descriptor session/lifecycle, deterministic coverage C01–C14. Does NOT produce `project_signed_image`, Task-4 parser, canonical serializer, N4B sealing, B commit, or a five-field production-result transition (historical Task 6 remains parked).

### Preflight — authority, runtime and baseline (no behavior implementation)

- [ ] Obtain separate owner-approved execution authority that binds this plan blob and exact five-path write set; approval to write a plan is insufficient. Confirm Task 4–12 parking and Problem OPEN.
- [ ] Fetch/compare canonical main and the assigned future execution branch non-destructively. Verify accepted Task-2 HEAD is the code start; any advancement/divergence needs a new owner base decision. Verify Task 1 and amended base are ancestors of Task 2 with `git merge-base --is-ancestor` for each exact SHA.
- [ ] Verify frozen spec/plan blobs and amendment SHA-256 using `git rev-parse <bound-head>:<path>` and `git show <bound-head>:<path> | shasum -a 256`. Never transplant spec-branch product code into the accepted base.
- [ ] Use the existing `.venv-gate0/bin/pytest` runtime on the authorized execution checkout. If it is absent, reuse the known project runtime through an explicit absolute interpreter binding; do not install/download. Log the exact interpreter; command substitutions in this plan are not implicit.
- [ ] Run `PYTHONPATH=.:src .venv-gate0/bin/pytest --collect-only -q tests/gate0/unit/test_evidence_boundary.py` and then `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py`. Collection succeeds and existing tests pass before new RED work. Record real counts; historical RED of rejected candidates is `NOT_OBSERVED` for this new implementation.
- [ ] Before each increment, add only that increment's tests/support, run its RED command, check assertion failure on behavior. Missing module is tested inside a test body using `importlib.util.find_spec` + `assert spec is not None`, not as collection failure. Never count absent imports/dependencies as RED. If a new test already passes because an earlier increment covers it, record GREEN regression and use a focused weakened local mutant to demonstrate efficacy; do not fabricate chronological RED or widen implementation solely to force failure.

### Increment 3.1 — trusted origin establishment and cooperative lifecycle

- [ ] **Write behavioral tests** B01–B03 and P01–P03 in the table below, with the real temporary bundle/producer and trace. Add the fixtures above with no product behavior changes.
- [ ] **Run RED** each exact command listed for these six nodes. Expected: the accepted base has metadata-only app registration, no retained graph/private eligibility lifecycle and no capture API; assertion failures expose those absent behaviors. Imports/collection must work.
- [ ] **Minimal GREEN** add private binding/session/graph classes and seams with types/ownership above, call establishment from real `invoke_stage_b_build_app` immediately after metadata registration and before return, and implement pre-read validation. Acquiring graph must read ZERO retained bytes. Complete synthetic bundle becomes eligible; incomplete registration is permanently capture-ineligible without changing legacy builder/claim outcomes. No public source yet required by these graph-only tests.
- [ ] **Run GREEN** the same six exact node commands and the existing boundary suite. Verify short registry sections by runtime wrappers and no nested lock acquisition. Commit only `boundary.py`, new `projection.py`, fixture helper, and the two named test files from the exact inventory; commit message `feat(gate0): retain Task-3 registration-origin descriptor graph`.

```python
# Representative real tests; names/fixtures use the seams defined above.
def test_capture_registration_graph_precedes_bytes(capture_registered):
    case = capture_registered
    assert case.binding is not None, 'trusted registration-origin binding is absent'
    assert case.binding.state == 'ELIGIBLE'
    assert len(case.trace.origin_fds) == 10
    assert case.trace.reads == []
    assert len(case.trace.opens_for('Contents')) == 1
    assert set(case.trace.physical_roles) == {'executable', 'info_plist', 'code_resources'}
    assert not case.trace.closed_origin_fds


def test_capture_registry_lock_has_no_filesystem_work(capture_registered):
    # Instrumentation asserts at EVERY open/read/stat/fstat/close entry that
    # the registry lock is not held by the current operation. Thread-local
    # registry ownership tracking avoids attributing another thread's lock.
    assert capture_registered.trace.registry_fs_violations == []
```

The `capture_registered` fixture returns a test-only object with `application`, `context`, `binding` (retrieved via exact private map referent), `expected`, and `trace`. Its finalizer requests terminal refusal for unconsumed eligible graphs, releases all descriptors, and asserts no leaks. Do not leave graph-only tests' sessions alive. Return the trace's final source/error only after capture finishes; instrumentation does not provide expected bytes to the verifier.

### Increment 3.2 — descriptor reads, one extraction and immutable construction

- [ ] **Write behavioral tests** P04–P06 and P09–P10. Representative tests and source-field assembly are below; fixture success does not invoke Task 4/5 APIs.
- [ ] **Run RED** each listed command; expected: capture/extraction/source publication is absent or refuses valid registered synthetic input, short-read completion/source bytes fail. These are genuine missing behavior assertions after successful fixture setup.
- [ ] **Minimal GREEN** implement `_begin_capture`, three retained-descriptor read loops, `_extract_source_fields`, complete final checks and private `_publish_capture`. Source construction uses only immutable `bytes` and frozen tuple values and exact original app/context/generation references; never construct a public source before all required checks. Expose no full executable or Requirements/CMS preimage field. Parse exactly the supported frozen image format, rejecting unsupported/ambiguous headers rather than adding arbitrary formats.
- [ ] **Run GREEN** the same commands, then the six prior increment commands. Commit only the five inventory paths whose bytes changed; commit message `feat(gate0): capture Task-3 source from retained physical descriptors`.

```python
def test_capture_exact_registered_application_and_bytes(capture_registered):
    case = capture_registered
    from gate0.feasibility.macos_stage_b_evidence_projection import capture_signed_image_projection_source
    source = capture_signed_image_projection_source(case.application)
    assert source.source_application is case.application
    assert source.repository_context is case.context
    assert source.generation_identity == case.context.generation_identity
    for name, expected in case.expected.items():
        assert getattr(source, name) == expected
    assert all(type(getattr(source, name)) is bytes for name in case.expected if name.endswith('_bytes'))
    assert tuple(slot for slot, _ in source.special_slot_state) == (-1, -2, -3, -4, -5, -6, -7)
    assert source.special_slot_state[3][1] == bytes(32)
    assert source.special_slot_state[5][1] == bytes(32)
    assert type(source.code_directory_identity.code_slot_sha256) is tuple
    assert type(source.code_directory_identity.special_slot_sha256) is tuple
    assert case.trace.all_origin_closed_after_terminal()


def test_capture_short_reads_complete_once(capture_registered, monkeypatch):
    case = capture_registered
    projection = __import__('gate0.feasibility.macos_stage_b_evidence_projection', fromlist=['capture_signed_image_projection_source'])
    original_read = projection.os.read
    monkeypatch.setattr(projection.os, 'read', lambda fd, size: original_read(fd, min(size, 7)))
    source = projection.capture_signed_image_projection_source(case.application)
    assert source.info_plist_bytes == case.expected['info_plist_bytes']
    assert source.code_directory_bytes == case.expected['code_directory_bytes']
    assert case.trace.open_count('executable') == 1
    assert case.trace.complete_acquisitions('executable') == 1
```

Extraction recipe: unpack thin Mach-O header with supported magic/endian; validate total command extent, command count/size and unique `LC_CODE_SIGNATURE`; bound `dataoff/datasize` within the one executable buffer. Read big-endian superblob header and exactly five `(type, offset)` entries from that slice; require the frozen types CodeDirectory/Requirements/Entitlements/DER/CMS, unique offsets and bounded nonoverlapping blob lengths from each blob header. Derive `superblob_index_bytes` as exact header+table (52 bytes), retain exact complete CD/entitlement/DER blobs and digest whole Requirements/CMS blobs transiently. Parse supported CD header (`hashSize=32`, `hashType=2`, seven special slots, bounded code/hash extents); derive `codeLimit`, page size, ordered code hashes and special-slot bytes. Compare required hashes to captured code pages, plist/resources and corresponding blobs; −4/−6 are zero structural state. Produce `CodeDirectoryIdentity` with exact tuple order and None only at −4/−6. Use executable `[0,codeLimit)` exact slice as code region. Refuse encountered malformed/truncated/empty/overlapping/out-of-range extraction; do not implement the broader future Task-4 projection validator or Task-5 manifest serializer here.

```python
# Source assembly shape: these are already validated private fields, not
# caller input; source construction is boundary-owned publication.
source = VerifiedSignedImageProjectionSource(
    source_application=binding.application,
    generation_identity=binding.generation,
    repository_context=binding.context,
    executable_code_region_bytes=fields['executable_code_region_bytes'],
    info_plist_bytes=fields['info_plist_bytes'],
    code_resources_bytes=fields['code_resources_bytes'],
    superblob_index_bytes=fields['superblob_index_bytes'],
    code_directory_bytes=fields['code_directory_bytes'],
    entitlements_blob_bytes=fields['entitlements_blob_bytes'],
    der_entitlements_blob_bytes=fields['der_entitlements_blob_bytes'],
    requirements_blob_sha256=fields['requirements_blob_sha256'],
    cms_signature_blob_sha256=fields['cms_signature_blob_sha256'],
    special_slot_state=fields['special_slot_state'],
    code_directory_identity=fields['code_directory_identity'],
    _capture_registration=binding.registration_token,
)
# Mark acceptance with descriptors still retained; clean up before returning.
```

### Increment 3.3 — persistent mismatches, origin loss and terminal cleanup

- [ ] **Write behavioral tests** P07–P08, P11–P15, B04; use deterministic hooks in table for all historical classes and terminal paths. A forged app cannot terminalize the original binding. Record an expected source snapshot before edits in the immutability test.
- [ ] **Run RED** each listed node. A check already implemented in 3.1/3.2 is a GREEN regression, not a new RED; introduce each still-missing refusal/cleanup behavior only after its assertion fails. Tests for already-required functionality need an efficacy falsifier (omit that specific check in an isolated local mutant); never use a rejected candidate for RED evidence.
- [ ] **Minimal GREEN** close remaining failure paths: exact registry/lifecycle rechecks at publication, all-edge namespace validation, origin-live poisoning on private premature close, no reconstruction/healing, cleanup drain and no-success error propagation. Maintain private exact binding state through cleanup; release control-only references when no longer needed while preserving app/N5 registration. No source byte buffers in `_CAPTURE_BINDINGS` or `_REGISTRY`.
- [ ] **Run GREEN** each listed node and all earlier nodes; run existing boundary suite. Commit only the changed subset of the exact five files, message `fix(gate0): refuse lost Task-3 bindings and drain capture resources`.

```python
# Parameterized representative refusal tests; each mutation is deterministic
# and is performed on real temporary objects by the test-only helper.
import pytest
from gate0.feasibility.macos_stage_b_evidence_constants import EvidenceDagError

@pytest.mark.parametrize('edge', ('application', 'Contents', 'MacOS', '_CodeSignature',
                                 'executable', 'info_plist', 'code_resources', 'generation', 'build'))
def test_capture_byte_identical_replacement_refuses(capture_registered, edge):
    case = capture_registered
    # Rename original to a sibling, copy exact bytes/tree to required name.
    # Directory/file equality cannot substitute for descriptor-held origin.
    case.replace_with_identical_copy(edge)
    with pytest.raises(EvidenceDagError):
        case.capture()
    assert case.trace.returned_source is None
    assert case.trace.all_origin_closed_after_terminal()
    assert case.durable_s9_and_b_unchanged()


def test_capture_generation3_contents_swap_refuses(capture_registered):
    case = capture_registered
    case.trace.on_after_complete_input('executable',
        lambda: case.replace_with_identical_copy('Contents'))
    with pytest.raises(EvidenceDagError):
        case.capture()
    # The reads remain on originals; accepting these bytes after binding loss
    # would still be wrong even if no byte differs.
    assert case.trace.read_roles_from_registered_fds_only()
    assert case.trace.returned_source is None
    assert case.trace.all_origin_closed_after_terminal()
```

Implement test-only `replace_with_identical_copy(edge)` with `Path.rename` original → sibling and `shutil.copytree`/`copyfile` to old binding; only synthetic temp files. Do not put rename/copy in product. Hooks distinguish `before_read` and `before_publish`; replacement persists through observation. For symlink cases move original to a sibling and install a symlink; do not follow it to expected bytes. No universal transient-ABA oracle is asserted.

### Verification and Task-3 handoff — not historical Task 12 execution

- [ ] Run all named nodes with `PYTHONPATH=.:src .venv-gate0/bin/pytest -q -ra tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_boundary.py`. Require no unexpected skips/xfails, no failures/errors, actual counts and cleanup trace evidence.
- [ ] Run READ/RUN-only interface test `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_constants.py::test_plan_owned_interface_manifest_is_unique_and_complete tests/gate0/unit/test_evidence_boundary.py::test_successor_shared_type_manifest_matches_frozen_spec`. These exist at accepted Tasks 1–2; do not call parked Task-6 `test_successor_interface_manifest_matches_frozen_spec` or create it just for verification.
- [ ] Verify literal predecessor fixture without implementing a serializer: extract the `Canonical fixture vector` JSON block from bound predecessor spec blob, assert `len(raw)==2110` and SHA-256 `44391c8f9e0bde48dd2a5738526428f993056e7bf1a3a211f2f9def8b78ec310`. The test P15 performs this independent READ-only check; it does not execute Task 5. Compare existing manifest/type data and eight member inventory to unchanged predecessor bindings.
- [ ] Run authorized broad local/synthetic unit regression `PYTHONPATH=.:src .venv-gate0/bin/pytest -q -ra tests/gate0/unit`. The prior 1,341 count is historical, not a future prediction. Enumerate/reconcile all skip/xfail node IDs; any new/unexplained skip blocks Task-3 acceptance. This is Task-3 regression, not resumption of Tasks 4–12.
- [ ] Run `git diff --check`, changed-path audit against five-file inventory, frozen-type/claim diff audit, workspace verifier and filename-only secret audit before authorized execution checkpoint. Do not remedy branch/main-only or absent ignored-state verifier conditions by copying credentials, fetching external sources or editing config. Record exact failures separately.
- [ ] Commit all verified product/test changes before freezing a future candidate. Evidence commits follow candidate freeze and use only later owner-authorized evidence paths; evidence-only HEAD is separate. Product/test changes invalidate candidate and require rerunning focused/interface/broad verification.
- [ ] Report a candidate awaiting explicit Task-3 disposition; child completion/tests are not acceptance. Keep Problem OPEN and Tasks 4–12 PARKED. Even Task-3 acceptance does not itself provide a current instruction to execute Task 4; owner continuation authority is required.

## Executable acceptance matrix

Every row below defines exact proposed test node, command, deterministic stimulus/oracle, expected first missing-behavior RED and minimal GREEN responsibility. Prefix B tests live in `test_evidence_boundary.py`; P tests in `test_evidence_projection.py`. All test code is added only during future authorized execution. Each node's GREEN reruns the identical command. Commit boundaries are 3.1, 3.2 or 3.3 above. Repeated parameters are cases of the stated node, not unnamed tasks.

### B01 — test_capture_producer_registration_lifecycle_order

- Increment / commit boundary: **3.1**; covers C01, C03, C08.
- Test file: `tests/gate0/unit/test_evidence_boundary.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py::test_capture_producer_registration_lifecycle_order`.
- Deterministic stimulus and required assertions: Trace completed producer writes/close → metadata registration → ten graph acquisitions → eligible. No read during registration. Reinvocation of consumed build context refuses; no participating producer/sign mutation route can run after eligibility.
- Expected behavioral RED: metadata-only registration has no eligibility/graph ordering.
- Minimal GREEN: boundary hook and cooperative transition guards.

### B02 — test_capture_registry_lock_has_no_filesystem_work

- Increment / commit boundary: **3.1**; covers C11.
- Test file: `tests/gate0/unit/test_evidence_boundary.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py::test_capture_registry_lock_has_no_filesystem_work`.
- Deterministic stimulus and required assertions: Track current-thread registry ownership; wrap open/read/stat/fstat/close and parser entry. Assert every entry outside registry lock; verify lock still one non-reentrant threading.Lock and accepted claim tuple unchanged.
- Expected behavioral RED: origin lifecycle not established/owned outside registry sections.
- Minimal GREEN: short metadata-only snapshots/publication with separate private control.

### B03 — test_capture_incomplete_registration_never_heals

- Increment / commit boundary: **3.1**; covers C01, C03, C04, C08.
- Test file: `tests/gate0/unit/test_evidence_boundary.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py::test_capture_incomplete_registration_never_heals`.
- Deterministic stimulus and required assertions: Producer creates empty directory as accepted legacy fixture. Metadata app still returned; record terminal capture refusal. Add all physical files afterwards: capture refuses permanently, no graph re-open/no source, original registry app untouched.
- Expected behavioral RED: metadata registration can be mistaken for later discovered origin.
- Minimal GREEN: permanent capture-ineligible record; establishment only at controlled transition.

### P01 — test_capture_registration_graph_precedes_bytes

- Increment / commit boundary: **3.1**; covers C03.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_registration_graph_precedes_bytes`.
- Deterministic stimulus and required assertions: Trace before producer invocation. Assert ten live origin FDs, one Contents, all three leaf FDs before first read, zero retained-byte reads at registration. Every origin FD stays live through acceptance/refusal.
- Expected behavioral RED: no retained complete registration graph.
- Minimal GREEN: ordered session ownership; graph before bytes.

### P02 — test_capture_fixed_graph_nofollow_refuses

- Increment / commit boundary: **3.1**; covers C02, C04, C07.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_fixed_graph_nofollow_refuses`.
- Deterministic stimulus and required assertions: Parameter edges root/build/generation/application/Contents/MacOS/_CodeSignature/executable/info_plist/code_resources and phase registration/pre_read/pre_publish. Prohibited symlink/wrong type refuses with no read before full pre-read validation. Root replacement checks registered context identity. Historical Generation-1 ancestor symlink is explicitly build/generation case.
- Expected behavioral RED: graph eligibility or required no-follow checks missing.
- Minimal GREEN: required flags, relative opens, full type and namespace checks.

### P03 — test_capture_required_platform_semantics_fail_closed

- Increment / commit boundary: **3.1**; covers C02, C12.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_required_platform_semantics_fail_closed`.
- Deterministic stimulus and required assertions: Independently mask required O_NOFOLLOW/O_DIRECTORY/O_CLOEXEC or os.open dir_fd/os.stat follow_symlinks support; inject NotImplementedError. Registration/capture refuses without weakening and partial FDs close.
- Expected behavioral RED: no capability check/closed refusal control.
- Minimal GREEN: early platform checks plus acquisition failure drain.

### P04 — test_capture_exact_registered_application_and_bytes

- Increment / commit boundary: **3.2**; covers C01, C06, C09, C10.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_exact_registered_application_and_bytes`.
- Deterministic stimulus and required assertions: Real registered synthetic bundle accepted, exact is aliases, generation, all seven exact byte fields, required digest values, CD identity and slot tuples; no selector in inspect.signature. Accepted source private token is exact binding token.
- Expected behavioral RED: capture API absent or cannot return exact valid bytes.
- Minimal GREEN: unchanged signature and immutable source assembly.

### P05 — test_capture_impostor_refuses_without_consuming_origin

- Increment / commit boundary: **3.2**; covers C01, C11.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_impostor_refuses_without_consuming_origin`.
- Deterministic stimulus and required assertions: Parametrize copy.copy app, reconstructed value-equal app, forged token, stale generation, cross-context, other invocation, mismatched subject, ineligible binding. Each refuses before reads/release/valid-origin poisoning; exact original remains eligible and capture succeeds afterwards.
- Expected behavioral RED: exact capture registration not enforced.
- Minimal GREEN: exact private referents, live registry/context/generation/token checks.

### P06 — test_capture_executable_acquired_once_no_fallback

- Increment / commit boundary: **3.2**; covers C03, C06.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_executable_acquired_once_no_fallback`.
- Deterministic stimulus and required assertions: Trace one executable physical open at registration and one complete read sequence; all five executable-retained fields plus Requirements/CMS digests derive from that immutable buffer. Make any leaf reopen/path-read raise; capture still succeeds. Session performs no downstream per-member reads.
- Expected behavioral RED: source capture missing or repeated path acquisition.
- Minimal GREEN: retained-FD-only physical reads; one executable extractor input.

### P07 — test_capture_origin_lifetime_cannot_be_reconstructed

- Increment / commit boundary: **3.3**; covers C01, C03, C04, C12.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_origin_lifetime_cannot_be_reconstructed`.
- Deterministic stimulus and required assertions: Through private session release/invalidation seam attempt close before capture and during capture, then reopen identical original/replacement and restore matching path/numeric/content/digest data. Lost-origin marker refuses; metadata match never heals it. Reject graph-copy/session impostor. Do not use probabilistic inode/id reuse.
- Expected behavioral RED: absence of permanent origin-live control permits reconstruction.
- Minimal GREEN: poison lost lifetime; reject matching replacement descriptors.

### P08 — test_capture_byte_identical_replacement_refuses

- Increment / commit boundary: **3.3**; covers C04, C07.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_byte_identical_replacement_refuses`.
- Deterministic stimulus and required assertions: Parametrize build/generation/application/Contents/MacOS/_CodeSignature/executable/info_plist/code_resources and before_read/before_publish. Rename original; install identical copied directory/file; current binding differs while held original readable. Refuse. Historical Generation-2 ordinary-directory replacement is explicit build/generation case.
- Expected behavioral RED: missing complete upstream namespace comparison.
- Minimal GREEN: all-edge validation tied to continuously held origin.

### P09 — test_capture_short_reads_complete_once

- Increment / commit boundary: **3.2**; covers C06, C09.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_short_reads_complete_once`.
- Deterministic stimulus and required assertions: Clamp every physical read to seven bytes; valid source equals literal fixture slices, executable capture/open count stays one. Also exact-size and one-byte final chunk.
- Expected behavioral RED: naive short-read handling or no capture.
- Minimal GREEN: complete bounded read loop into immutable bytes.

### P10 — test_capture_io_and_extraction_fail_closed

- Increment / commit boundary: **3.2**; covers C07, C09, C12.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_io_and_extraction_fail_closed`.
- Deterministic stimulus and required assertions: Parametrize each of three physical roles: missing, unreadable injected EACCES, empty, wrong type, short EOF, truncation, observed size/mtime inconsistency and read error. Malformed executable cases: header truncated, missing/duplicate LC command, invalid signature bounds, superblob count/type/offset/length alias/overlap, truncated CD hashes, malformed blob header. Extraction helper exception also refuses. Assert no source/partial B/S9 and all FDs drained.
- Expected behavioral RED: required read/extraction failure can be unhandled or publish partial result.
- Minimal GREEN: normalize observable failure to EvidenceDagError and terminal cleanup.

### P11 — test_capture_generation3_contents_swap_refuses

- Increment / commit boundary: **3.3**; covers C05, C06, C07.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_generation3_contents_swap_refuses`.
- Deterministic stimulus and required assertions: After executable acquisition and before plist/resources consumption replace Contents with an identical copy; trace all reads still on original registered leaves; final namespace mismatch refuses with no mixed-tree success. Repeat after plist before resources to exercise third-read boundary.
- Expected behavioral RED: old independent member path acquisition permits mixed-tree acceptance.
- Minimal GREEN: shared held Contents and full final chain refusal.

### P12 — test_capture_full_namespace_boundary_refuses

- Increment / commit boundary: **3.3**; covers C07.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_full_namespace_boundary_refuses`.
- Deterministic stimulus and required assertions: At before_read/before_publish persistently remove/unavailable/symlink/wrong-type/replace every required binding including root; detached/renamed originals and originals beneath replaced ancestors remain readable but refuse. Once mismatch observed, restore later binding to equal: already terminal refusal, no retry.
- Expected behavioral RED: readable original or endpoint retries incorrectly accepted.
- Minimal GREEN: bounded ordered checks without retry-until-equal.

### P13 — test_capture_descriptor_cleanup_all_terminal_paths

- Increment / commit boundary: **3.3**; covers C03, C12.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_descriptor_cleanup_all_terminal_paths`.
- Deterministic stimulus and required assertions: Inject graph-open failure at each acquisition ordinal; missing input, read exception, extraction exception, pre/final validation failure, lifecycle loss, normal success, abandoned eligible registration and premature release request. For each close ordinal, wrapper real-closes then raises once: remaining FDs drain, no returned source. Count logical release once, EBADF all acquired FDs, no source mutation, origin retained until terminal. Record unresolved kernel close state as cleanup failure rather than success.
- Expected behavioral RED: unowned partial FDs or missing cleanup/error suppression.
- Minimal GREEN: owned reverse draining release and explicit terminal failure.

### P14 — test_capture_retained_values_and_privacy_closed

- Increment / commit boundary: **3.3**; covers C06, C10, C13.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_retained_values_and_privacy_closed`.
- Deterministic stimulus and required assertions: Capture then change synthetic source paths through test-only raw writes: returned seven bytes and digest/CD/slot tuples unchanged. dataclasses.fields has exact accepted set, no complete executable/preimage/control fields. Sentinel Requirements/CMS bytes absent from public retained fields; CD bytes may retain structural team identity. Static source/inventory review excludes descriptor/dev/ino/token additions to future identity schema; no durable writes by capture.
- Expected behavioral RED: mutable retained buffers, forbidden preimages or accidental durable state.
- Minimal GREEN: bytes/tuples only, transient parser buffers/control metadata, no durable writer.

### P15 — test_capture_frozen_fixture_and_guarantee_limits

- Increment / commit boundary: **3.3**; covers C10, C13, C14.
- Test file: `tests/gate0/unit/test_evidence_projection.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py::test_capture_frozen_fixture_and_guarantee_limits`.
- Deterministic stimulus and required assertions: Read bound predecessor spec vector by git show; assert 2110 bytes and exact SHA-256, eight fixed S9 mappings and original N5 subject contract. Assert capture source has seven byte fields and no identity field. Contract/static guard asserts no kqueue/snapshot/hostile exclusion or universal-history API/assertion; bounded namespace observations only. Do not instantiate parked serializer/parser/seal.
- Expected behavioral RED: source inventory/contract compatibility absent; already-passing vector is regression.
- Minimal GREEN: preserve inventories and wording; test-only literal/static compatibility.

### B04 — test_capture_lifecycle_loss_and_cleanup_attempt_refuse

- Increment / commit boundary: **3.3**; covers C01, C08, C11, C12, C14.
- Test file: `tests/gate0/unit/test_evidence_boundary.py`.
- RED and GREEN command: `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py::test_capture_lifecycle_loss_and_cleanup_attempt_refuse`.
- Deterministic stimulus and required assertions: At active session and immediately pre-publication request invalidation/cleanup/retarget twice; first poisons eligibility, never mutates/closes origin before terminal refusal, second is idempotent metadata refusal. Barrier-controlled private transition race has no waiting under registry lock; no hostile writer stress. Success/refusal/cleanup retain exact original app N5 control and original registry claim semantics.
- Expected behavioral RED: no coordinated lifecycle loss/publication guard.
- Minimal GREEN: short lifecycle transitions; release after terminal; preserve app registry.

## Per-test implementation discipline and helper definitions

The snippets above plus each matrix stimulus are the exact test design, not permission to substitute superficial string-presence tests for runtime behavior. For every parameter use `pytest.mark.parametrize`, one real synthetic fixture, `pytest.raises(EvidenceDagError)` on refusals and these assertions: no returned source, zero B/S9 delta, origin not released until terminal boundary, all acquired FDs drained, no original-object mutation by product, and valid original remains usable after impostor refusal. Missing observations carry `NOT_OBSERVED`; object mismatch is refusal, never relabeled scientific evidence.

Define `case.capture()` to call ONLY `capture_signed_image_projection_source(case.application)`, record its return/error in the test trace, and re-raise errors. Define `case.durable_s9_and_b_unchanged()` by snapshotting the synthetic repo HEAD/tree and any generation-scoped S9 paths before capture, then comparing after; trace denies all Git write subprocesses and product mkdir/write calls during capture. Setup Git in the existing `n4a_lineage` fixture is allowed; a new B/S9 writer is not.

For matrix tests use these concrete test-only mutations: `missing` = rename original leaf/edge aside; `wrong_type` = replace required file with directory or directory with file; `unreadable` = one-shot `PermissionError(errno.EACCES)` on real owned fd (mode bits alone are unreliable); `short_eof` = wrapper returns `b''` before captured size; `truncation` = truncate synthetic leaf after verified size; `inconsistency` = wrapper reports changed size/mtime or actual append after first chunk; `extraction_failure` = monkeypatch private extractor to raise after all physical reads; `lifecycle_loss` = call `_request_capture_invalidation` at trace hook; `premature_close` = request private release while active, which poisons eligibility and defers physical close. Assertion wrappers must call real originals except for the precise fault; no entire fake filesystem or fake successful capture is used.

For P05 construct copies through `copy.copy`, `dataclasses.replace` where applicable, or the accepted opaque constructor with copied fields. Never `_register` an impostor as a positive source, never supply product expected bytes, and do not compare token numeric IDs. For publication-loss race use `threading.Event` to pause at a test-only wrapper before final metadata publication, issue private invalidation on the other thread, release barrier, and assert refusal. Waits occur only in test wrappers outside registry lock. This is cooperative coordination testing, not intentionally uncooperative same-user attack exclusion.

For P14 snapshot all source byte fields/tuples with immutable copies, perform raw test-only filesystem edits after success, and compare equality plus exact `bytes` types. Inspect dataclass fields against accepted Task-1 definitions; do not assert that all preimage substrings must be absent from unrelated code by chance. Test sentinel blobs chosen above specifically. Verify `code_directory_identity` retains exact accepted field types, and do not claim embedded CodeDirectory team material has been removed.

For P15 static checks read the capture module and bound spec/plan, not a nonexistent future identity serializer. The literal canonical fixture may already be GREEN; label it regression and do not pretend it was RED. Broader parser/manifest/seal compatibility will be implemented/tested by parked Tasks 4–12 only after later authority. Task 3 proves unchanged inputs/schema/vector, not unimplemented downstream runtime success.

No commit may include shared interface-manifest edits just because helpers were added. Existing helper manifest is a frozen Task-1 interface inventory; new test-only functions stay outside its product contract. If any mechanical checker requires updating another file, STOP for scope/accepted-contract adjudication instead of bypassing that checker.

## C01–C14 and normative section traceability

| Acceptance ID | Executable nodes |
|---|---|
| C01 | B01, B03, P04, P05, P07, B04 |
| C02 | P02, P03 |
| C03 | B01, B03, P01, P06, P07, P13 |
| C04 | B03, P02, P07, P08 |
| C05 | P11 |
| C06 | P04, P06, P09, P11, P14 |
| C07 | P02, P08, P10, P11, P12 |
| C08 | B01, B03, B04 |
| C09 | P04, P09, P10 |
| C10 | P04, P14, P15 |
| C11 | B02, P05, B04 |
| C12 | P03, P07, P10, P13, B04 |
| C13 | P14, P15 |
| C14 | P15, B04 |

| Approved amendment section | Plan disposition |
|---|---|
| §1 | Authority packet, inventory, preflight; unchanged historical artifacts and implementation prohibition |
| §2 | Private seam/lifecycle, graph, 3.1–3.2; exact origin distinguished from equal bytes/path |
| §3 | Global Constraints, Review Focus, P15; bounded fail-closed observations only, no universal G6/G7 claim |
| §4 | Transitions 1–9, 3.1/3.3, B01/B03/B04/P07/P13; continuous retained origin and continuing N5 control |
| §5 | Ordered ten-entry descriptor graph, 3.1, P01–P03/P07/P08/P11/P12 |
| §6 | Three read buffers, immutable assembly/extraction, 3.2, P04/P06/P09/P10/P14 |
| §7 | Pre-read and immediately pre-publication full-chain checks, P02/P07/P08/P11/P12/B04 |
| §8 | Exact ownership/private seam/lock scope/cleanup, B02/P13; public values and capability claims unchanged |
| §9 | P14/P15 and verification; closed durable inventory, vector/schema/evidence/privacy unchanged |
| §10 | Executable matrix C01–C14; future-only test steps with genuine RED/GREEN boundary |
| §11 | Narrow supersession and parked dependencies below; old Task3 only replaced |
| §12 | Owner review gate below; current approval permits planning only, not implementation |

## Narrow supersession and dependency order

**Decision A: one expanded Task-3 replacement.** Its internal TDD increments share one exclusive writer and one final Task-3 disposition. A Task-3a/3b split would duplicate lifetime/cleanup ownership over both product modules and create an intermediate incomplete publication contract. It does not materially improve ownership or TDD here. Independent RED/GREEN increments supply useful commit checkpoints without inventing parallel READY work.

Dependency: accepted Task 1 → accepted Task 2 → new Task-3 preflight → 3.1 origin/lifecycle → 3.2 bytes/extraction → 3.3 refusal/cleanup → Task-3 regression and candidate handoff → owner Task-3 disposition. All later Tasks 4–12 remain PARKED. This plan does not run or replace their task steps.

Directly dependent wording for later planning only:

- Historical Task 4 consumes this source's seven immutable members; structural projection parsing never reopens application paths or repairs missing source bytes. More complete structural validation stays Task 4.
- Historical Task 5 generates `identity.json` as the eighth member from the unchanged source/primitive; no descriptors/control/Requirements/CMS preimages or app path may enter its unchanged closed schema.
- Historical Task 6 calls capture on the exact application bound at trusted origin transition and keeps N5 identity/control after descriptor cleanup; mandatory production-result transition remains exclusively Task 6.
- Historical Tasks 7–8 seal only explicit immutable handoff bytes after unchanged one-shot claim; Task 3 does not create partial B/S9.
- Historical Tasks 9–12 may extend later acceptance/regression evidence to C01–C14 but gain no current execution authority, new inventory, manifest/schema redesign, or source reacquisition path.

All other predecessor interfaces, primitive measurement, elision/special-slot rules, P19/P20, canonical vector, S10 forward identity, N5 subject, evidence classes and approval gates are unchanged. Original plans/specs/acceptance artifacts are never edited by this planning stage.

## Planning self-review and owner gate

Self-review is performed by this planning agent, as required by writing-plans; no reviewer/certifier swarm or implementation agent is launched. Verification-before-completion applies to the documents and Git bindings now; all runtime RED/GREEN evidence remains future/unobserved.

Required checks:

1. §1–§12 mapping is complete; C01–C14 each have executable named nodes, including all three reported historical classes.
2. Every source byte is consumed through held physical descriptors established before reads; no path reopen or numeric provenance reconstruction.
3. Registration-origin descriptors stay live through acceptance or terminal refusal, including private cleanup attempts; final source construction precedes successful cleanup return.
4. Endpoint checks remain bounded; no universal G6/G7, advisory hostile-writer exclusion, surveillance or snapshots.
5. Accepted Tasks 1–2 public/type/claim contracts remain frozen; old metadata-only fixtures cannot gain retroactive provenance.
6. Registry lock remains short metadata-only; private control/descriptor storage is separate, no primitive/projection side map.
7. No Task 4–12 execution, product scope expansion, live/provider/model/media work, candidate generation or canonical-main integration.
8. Exact planning changed-path set is this plan, new run `state.json`, new run `traceability.json`; predecessor product/tests/specs/plans untouched.
9. `git diff --check`, blob/SHA binding checks, Markdown fence/placeholder scan, exact changed-path audit and filename-only secret audit pass. Workspace-wide verifier outcome is recorded separately without rewriting its preconditions.
10. Record canonical-main observation separately from documentation-branch remote durability. Final HEAD/plan blob resolve through Git, not a self-referential state field.

This is ready for owner PLAN review after document checks, not implementation acceptance/certification. Implementation must await a separate explicit owner ruling binding the plan blob, accepted Task-2 base, future five-file surface and execution evidence inventory. No execution-selection question is needed to imply authority: the owner already specifies a later Luna executor, and this turn must end at review handoff.

```text
WRITING_PLANS_COMPLETED=YES
IMPLEMENTATION_PERFORMED=NO
IMPLEMENTATION_AUTHORIZED=NO
TASK1_2_CHANGED=NO
TASK3_FOURTH_GENERATION_CREATED=NO
TASK4_12_RESUMED=NO
P_G0R_T9_PROJECTION_DATAFLOW=OPEN
CANONICAL_MAIN_MUTATED=NO
READY_FOR_OWNER_PLAN_REVIEW=YES
```
