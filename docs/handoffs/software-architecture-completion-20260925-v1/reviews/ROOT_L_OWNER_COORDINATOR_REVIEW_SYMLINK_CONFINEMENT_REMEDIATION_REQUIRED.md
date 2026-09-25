# Root L Owner/Coordinator Review — Symlink Confinement Remediation Required

**Date:** 2026-09-25  
**Reviewed remote head:** `07f0f16b4bf66c55135c21ddfbb2e2c7789d2368`  
**Continuation start:** `076d3ee3a3d4fb5831bb0281e7cbf7e6fb36504d`  
**Canonical main:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

```
STATUS=ROOT_L_REMEDIATION_REQUIRED
ROOT_L_ACCEPTED_TERMINAL=NO
MAIN_INTEGRATION_READY=NO
```

## Independently verified accepted closures

The following remediation families are substantively present and remain accepted unless regressed:

- L2-R0 machine-readable Root-L state repair;
- L2-R1 stale DEF-4 xfail removal;
- L2-R2 achieved-size vector append gate with truncate-only restoration;
- L2-R3 durable-proof post-commit manifest-mirror classification;
- L2-R4 cross-generation publication serialization;
- L2-R5 read-only persisted-identity preflight before identity-bearing rewrite;
- L2-R6 lexical/token generation-id confinement including FL2-D1/FL2-D2 join-site repair;
- unchanged Root-K public interface digest as reported;
- prior Gate-2 Tasks 6–11 closure.

The fresh falsification work was valuable and found a real pre-lock escape that was repaired.

## Bookkeeping correction

The terminal response reports:

`PRODUCT_TERMINAL_SHA=7255e14c763379effce65bf49019857e4c625a43`

That SHA does not exist in the repository.

The actual last source/test-changing commit is:

`7255e14cbc31b45d1eece7081fa2329f2d0ebaa6`

The reported value appears to splice the prefix of the actual product commit with the suffix of its parent `bb764968...`.

This is not by itself a product blocker, but the durable handoff/terminal report must be corrected.

## New load-bearing blocker — L2-R6b filesystem indirection / symlink escape

```
SOURCE=FRESH_OWNER_COORDINATOR_FALSIFICATION
DISPOSITION=CONFIRMED_PUBLIC_API_PATH_INTEGRITY_BLOCKER
```

The current shared `validate_joined_generation_root()` deliberately proves only lexical/path-flavour confinement and is explicitly filesystem-free.

That is insufficient for the already-frozen L2-R6 owner requirement:

> reject any form that resolves outside `index_root/generations/<one component>`; a rejected call must create no out-of-root artifact.

### Reproduction

Given a valid generation id, pre-create:

```
index_root/
  generations/
    <valid-generation-id> -> /outside
```

Then call `indexer.index_inputs(...)`.

Current flow:

1. `validate_joined_generation_root(index_root/"generations", valid_id)` returns the lexical child path because the id itself is valid;
2. `generation_paths(...).lock` produces `.../<valid-id>/writer.lock`;
3. `WriterLock.__enter__` calls `parent.mkdir(parents=True, exist_ok=True)`;
4. Python accepts the existing directory symlink;
5. `os.open(.../writer.lock, O_CREAT)` follows the symlinked parent;
6. `/outside/writer.lock` is created before `open_or_create_generation` can provide any later defense.

A minimal Python reproduction of the exact `mkdir(exist_ok=True) + os.open(O_CREAT)` behavior confirms the outside file is created through the symlink.

After that, the generation tree / manifest / SQLite / vectors paths can likewise resolve through the same symlink.

Therefore the current statement:

`GENERATION_ID_PATH_CONFINEMENT=PASS`

is too strong.

### Scope

The same class must be tested at both public filesystem join paths:

- `indexer.index_inputs`;
- `storage.open_or_create_generation`.

Also test:

- the `generations` managed directory itself being a pre-existing symlink to outside;
- a generation-id child symlink to another sibling inside `generations` (identity aliasing, even though not out-of-root).

The explicit operator-supplied `index_root` itself need not be redefined in this continuation; this defect concerns managed descendants beneath that root.

### Root cause

The FL2-D1/FL2-D2 repair intentionally made the shared validator filesystem-free to guarantee no side effects before lock derivation.

That solved caller-controlled textual traversal but created an incomplete interpretation of "resolves outside": filesystem indirection is never observed.

The defect is therefore not duplicated lexical validation; it is a missing second dimension of confinement:

```
SAFE_GENERATION_JOIN
=
LEXICAL_SINGLE_COMPONENT
AND
FILESYSTEM_INDIRECTION_CONFINED
```

## Required closure — L2-R6b

This is a bounded bugfix under the already-approved L2-R6 architecture; no new product architecture is authorized.

Required behavior:

1. preserve the existing portable lexical generation-id rules;
2. before deriving/acquiring a generation writer lock, reject a pre-existing symlink/indirection in the managed `generations` directory or selected generation child when it can redirect/alias the managed generation path;
3. `open_or_create_generation` must independently reassert the same filesystem-indirection rule before any generation identity write;
4. a refused call creates no artifact outside the explicit operator index root;
5. a refused call does not mutate the external symlink target;
6. a generation child symlink to a sibling is refused, not adopted as the selected generation;
7. honest derived 64-hex generation ids and ordinary existing real directories still work;
8. do not silently widen into a hostile-concurrent-filesystem/dirfd/openat security architecture. If race-free defense against an external process replacing directories between validation and use is required to satisfy tests, stop with `GOAL_BLOCKED_ARCHITECTURE_DECISION`.

Prefer one shared decision primitive so indexer/storage cannot drift again. Exact implementation is left to TDD/systematic debugging.

## Required RED tests before product change

At minimum:

- `index_inputs`: valid-id child symlink to outside -> typed refusal, external target byte/tree snapshot unchanged;
- `open_or_create_generation`: same;
- managed `generations` directory symlink to outside -> typed refusal, external target unchanged;
- valid-id child symlink to sibling generation -> typed refusal / no alias adoption;
- honest absent generation child -> success;
- honest existing real generation directory -> resume success;
- existing lexical escape tests remain green;
- K public-interface digest remains unchanged unless separately surfaced.

Tests must prove the vulnerable pre-fix code actually fails the new RED cases.

## Existing residuals

The previously routed items remain non-blocking for Root L unless this repair makes them causally relevant:

- DELTA-L-3 -> Root N;
- DELTA-L-4 -> Root N/O;
- DEF-8 -> Root N;
- RES-L2-1/2/3/4 -> N/O evidence/cleanup.

## Required terminal conditions after L2-R6b

All previous Root-L terminal conditions still apply, plus:

```
GENERATION_ID_LEXICAL_CONFINEMENT=PASS
GENERATION_FILESYSTEM_INDIRECTION_CONFINEMENT=PASS
PRELOCK_SYMLINK_ESCAPE=REFUSED
DIRECT_OPEN_SYMLINK_ESCAPE=REFUSED
GENERATIONS_DIR_SYMLINK_ESCAPE=REFUSED
GENERATION_SIBLING_ALIAS=REFUSED
OUT_OF_ROOT_ARTIFACTS_ON_REFUSAL=NONE
```

The exact product SHA must be reported correctly.

No merge to main is authorized.
