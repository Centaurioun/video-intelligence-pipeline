# Root H Implementation Plan — Owner/Coordinator Review Adjudication

**Date:** 2026-09-25
**Reviewed Root-H head:** `0f7e351491eb684ccbb8a13a026897b1777fbd70`
**Approved spec blob:** `14a0419091a88282059b7e4fa345a13f2e91e0d8`
**Reviewed plan blob:** `b96e63178e0a2da437ae875b05f70ee43e926ff9`

```
STATUS=ROOT_H_IMPLEMENTATION_PLAN_NEEDS_BOUNDED_CORRECTION
DESIGN_STATUS=APPROVED
SPEC_STATUS=APPROVED
PLAN_OWNER_APPROVAL=NO
IMPLEMENTATION_AUTHORIZED=false
```

## 1. Fresh repository verification

Independently verified:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root H `=0f7e351491eb684ccbb8a13a026897b1777fbd70`;
- bootstrap/admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- Root-H plan commit parent `=c87dcbeb598ed8df6f1e8f964e5bd42781073a9c`;
- the plan commit adds exactly one documentation artifact;
- plan blob `=b96e63178e0a2da437ae875b05f70ee43e926ff9`;
- frozen spec remains `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- `scripts/verify-workspace.sh` remains `7b681fd60408b39b48f15f148e4247a142865b20`;
- Root-H test allocation remains `2359336adb2e4b0f434a206edc16bcfd1897595f`;
- no implementation occurred.

The plan is detailed and several choices are sound: no alternate authority-ref seam, fixed operational trust-root name, two exact implementation paths, untracked-denial intent, stdlib-only test approach, hostile-filename escaping, and truthful unrelated-verifier failures.

The blockers below are implementation-plan defects, not spec defects.

## 2. H-P1-1 — cited preimages are resolved by branch path instead of exact blob identity

Frozen spec §6.2 requires cited artifacts to be consumed by exact blob identity because a citation may remain valid even after the branch-relative path advances or disappears.

The plan's proposed `post_baseline()` instead does:

```python
actual = _blob_sha(commit, cpath)
if actual != csha:
    raise Deny(...)
cited = json.loads(_blob_text(commit, cpath))
```

That makes `admin_commit:path` authoritative and directly violates the frozen design.

### Required correction

For `recorded_write_domain_citation`:

1. require a valid cited `blob_sha`;
2. resolve/read that exact object directly from the local Git object database:
   - `git cat-file -e <blob_sha>^{blob}`;
   - `git cat-file blob <blob_sha>`;
3. treat citation `path` as provenance/diagnostic metadata only;
4. do not require current admin `commit:path` to equal the cited blob;
5. JSON pointer/value validation is performed on the exact cited blob.

Add a RED test where the cited blob remains in the object database but the same branch-relative path is subsequently changed or removed before the canonical admin ref is created. The exact citation must still be consumed successfully.

This test must explicitly discharge frozen spec §17 case 11.

## 3. H-P1-2 — cross-source union creates an authority cross-product

The proposed `post_baseline()` unions:

- all observed paths from every source into one `observed` set;
- all cited domains from every source into one `domains` set.

Classification then accepts:

`path in observed AND path matches ANY domain from ANY source`.

That can combine an observed path from source A with a domain from source B, even when source A's own citation does not authorize the path.

### Required correction

Preserve source-local pairing.

For each `post_baseline_authority_sources[]` entry independently:

1. validate that entry's exact citation blob and pointer/value;
2. derive that source's own domain list;
3. require every historical path admitted from that source to be:
   - exact member of that source's `observed_src_paths_beyond_baseline`;
   - inside that same source's cited positive domain.

Prefer returning one already-validated `post_baseline_authorized_paths` set rather than returning separate global observed/domain sets.

If a source entry claims observed paths but lacks a valid required citation, fail closed instead of silently `continue`.

Add a RED cross-source adversarial test:

- source A observes `src/gate2/x.py` but cites only `src/gate1/**`;
- source B cites `src/gate2/**` but does not observe `src/gate2/x.py`.

Required: `src/gate2/x.py` is not historical.

## 4. H-P1-3 — amendment records themselves are not validated

The plan verifies amendment path/blob declarations from the manifest but does not verify the loaded amendment record's own:

- `schema_version`;
- `record_type`;
- `status`;
- internal link to the base normalization.

Current real amendment records use:

`schema_version=portfolio-authority-normalization-amendment.v1`

`record_type=OWNER_AUTHORIZED_AUTHORITY_NORMALIZATION_AMENDMENT`

and carry the base link at:

`/amends/amended_record_blob_sha`.

The current manifest carries the corresponding link at:

`amends_record_blob_sha`.

### Required correction

For every manifest-listed amendment:

1. actual `commit:path` blob must equal manifest `record_blob_sha`;
2. manifest amendment schema/type/status must be supported;
3. loaded amendment record schema/type/status must be supported and match the manifest declaration;
4. manifest `amends_record_blob_sha` must equal the base blob;
5. amendment record `amends.amended_record_blob_sha` must equal the same base blob;
6. ordinal/id consistency must be checked sufficiently to prevent manifest/record substitution;
7. unknown/new amendment schema or record type -> DENY.

Add named RED tests for:

- unsupported amendment schema;
- unsupported amendment record type;
- internal amendment `amends.amended_record_blob_sha` mismatch while the manifest link remains correct;
- manifest/record amendment metadata disagreement.

The current coverage map's claim that spec §17 case 20 is already covered is not true until these tests exist.

## 5. H-P1-4 — positive current-write proof is modeled with an invented shape

The plan's synthetic fixtures put:

```json
{
  "implementation_authorized": true,
  "exclusive_write_paths_or_domains": [...]
}
```

directly into:

`current_implementation_write_authority.roots[]`.

That is not the shape of the current real normalization record. The real record:

- records G/H hard denials there;
- records no positive current determination for other roots;
- explicitly says `other_roots.determination_made_by_this_record = NONE`.

Actual positive authority preimages exist elsewhere. For example Gate-0 has:

- task packet blob `c2f02997e1ca1ac15a818b454baff31a9f942319` with exact `exclusive_write_paths_or_domains`;
- process authority index blob `70fa11e542ab0726023feb18e95b87d115faf61c`;
- owner implementation authorization blob `470d39c734e71aa32b7c82804e8ed5d73847bdf7`;
- manifest/root-slot `gate0_authority` bindings.

### Required correction

Do not invent a permissive current-authority field shape merely to make spec case 13 testable.

Re-read the real admin authority preimages and freeze the smallest mechanically supportable **positive current chain** using actual existing record shapes.

The corrected plan must state exactly:

- which current authority artifacts are consumed;
- which exact blob identities/pointers prove positive implementation authority;
- where the corresponding exact write domains come from;
- how explicit current false overrides/denies;
- how absent fields remain NOT TRUE for current writes.

At minimum the positive test must mirror a real supported chain rather than a synthetic field combination absent from current authority data.

If a generic positive current-chain rule cannot be proven from existing owner records without inventing a schema, the plan correction must return a bounded blocker instead of fabricating one.

Also add a genuinely positive test that actually reaches:

`AUTHORIZED_CURRENT`.

The reviewed plan currently contains no test assertion that any path becomes `AUTHORIZED_CURRENT`.

## 6. H-P1-5 — synthetic baseline-tree builder is mechanically broken for nested paths

The plan's `build_authority()` passes entries like:

`gate0/a.py`

directly to `git mktree`.

Git rejects this:

```
fatal: path gate0/a.py contains slash
```

Independent reproduction produced exit code 128.

Several planned tests use nested baseline paths, so the harness would fail before exercising the product.

There is a second related problem: `commit_all(repo, "authority")` stages baseline files into the current commit, so a later test cannot turn the same baseline-named path into a genuinely untracked path merely by overwriting it.

### Required correction

Build the frozen baseline tree object independently of current worktree tracked status.

Use one of:

- recursive `git mktree` for nested trees; or
- a temporary alternate Git index / plumbing workflow that writes an independent tree object without making baseline files current tracked files.

Then derive canonical listing text/digests from the actual generated tree via Git, not from a Python-sorted source list.

Add/retain tests proving:

- nested baseline path works;
- a path can be a member of the frozen baseline tree while the same repo-relative path is currently untracked and therefore still classifies `UNAUTHORIZED`.

## 7. H-P1-6 — the advertised TDD order is not actually RED → GREEN

The plan labels later tasks RED after Task 2 has already implemented their behavior.

Examples:

- Task 2 already implements `baseline()` and `post_baseline()`, then Task 3 writes their supposed RED tests.
- Task 2 already implements enumeration, JSON path reporting, and untracked denial, then Tasks 4/6 add tests for those behaviors.
- Task 6 explicitly says hostile-name tests “may fail”, which is not a verified RED contract.
- Task 1 says “No test may pass”, but the unchanged script already rejects unknown `--authority-ref` with usage/exit 2; that test is a pre-existing guard, not RED.

This violates the required TDD methodology.

### Required correction

Reorder the plan so each behavior-changing production step is preceded by a test that is expected to fail for that behavior.

A valid bounded decomposition can be:

1. Task 0 preflight;
2. harness + RED authority trust/digest tests (label pre-existing CLI rejection as GUARD);
3. minimal GREEN trust/digest resolver only;
4. RED historical/baseline/exact-blob/source-pair/enumeration/untracked/report tests;
5. GREEN historical/enumeration/classification;
6. RED current-root/current-positive-chain tests;
7. GREEN current-write logic;
8. CLI/unrelated-check guards + full review/verification/durability.

Equivalent ordering is acceptable if every claimed RED is genuinely pre-GREEN.

Do not label tests RED if they already pass before the corresponding production change.

## 8. H-P1-7 — empty derived authority set is mapped in the table but not tested or implemented

Spec §11.3 says an empty derived authority set is a failure condition, not a pass.

The plan's coverage map says Task 1 covers it, but there is no named test and no corresponding product predicate.

### Required correction

Add a named RED test for a valid authority record that derives no historical/current source authority and no admissible source set.

Required: DENY, not PASS.

Make the implementation rule explicit and include it in the mechanical coverage map.

## 9. H-P1-8 — “no network” test can execute the real gh binary

The planned test:

```python
env["PATH"] = "/usr/bin:/bin:/usr/local/bin"
subprocess.run(["bash", script], ...)
```

does not install the test `gh` shim and may find a real `gh` in `/usr/local/bin`. The unchanged verifier contains a real `gh repo view` check.

Therefore the test can perform network activity, contradicting the plan's own safety boundary.

### Required correction

Every temp-repo script execution must put the deterministic fake `gh` shim first in PATH.

The “resolver needs no network” check should prove the SOURCE-AUTH resolver uses only local Git operations while the unrelated existing `gh` check is satisfied by the shim.

Never invoke real `gh` in tests.

## 10. H-P1-9 — final changed-path audit uses the wrong base

Task 8 runs:

`git diff --name-only d3b477db...HEAD`

and expects only the two implementation files.

That cannot be true because Root H already contains the approved spec and plan commits after `d3b477...`.

### Required correction

The implementation-only changed-path audit must use the exact future:

`AUTHORIZED_IMPLEMENTATION_START_SHA`

as its base and require exactly:

- `scripts/verify-workspace.sh`;
- `tests/scripts/test_verify_workspace_source_authorization.py`.

A separate cumulative audit from historical root base may report the two docs plus those two implementation paths, but must not call the docs a scope violation.

## 11. H-P1-10 — remote durability ordering is incomplete and self-contradictory

The plan contains no `git push` command.

It asks to compare local HEAD with the remote before a possible “review remediation” commit, and then places the remediation commit after remote durability verification.

That cannot establish final remote durability.

### Required correction

Final order must be:

1. code review;
2. apply/commit any authorized remediation;
3. fresh focused/full verification;
4. changed-path audit;
5. normal non-force push of Root-H branch;
6. fetch;
7. confirm local HEAD == remote Root-H HEAD;
8. independently re-read final product/test blobs;
9. only then make a completion claim.

No remediation commit may occur after final remote durability verification.

## 12. Final disposition

```
ROOT_H_DESIGN=APPROVED
ROOT_H_SPEC=APPROVED
ROOT_H_PLAN_OWNER_APPROVAL=NO

BLOCKERS=
  H-P1-1_EXACT_BLOB_CITATION
  H-P1-2_SOURCE_LOCAL_PAIRING
  H-P1-3_AMENDMENT_RECORD_VALIDATION
  H-P1-4_REAL_POSITIVE_CURRENT_AUTHORITY_CHAIN
  H-P1-5_BROKEN_NESTED_BASELINE_HARNESS
  H-P1-6_TRUE_TDD_ORDER
  H-P1-7_EMPTY_DERIVED_AUTHORITY
  H-P1-8_NO_REAL_GH_NETWORK
  H-P1-9_IMPLEMENTATION_DELTA_BASE
  H-P1-10_REMOTE_DURABILITY_ORDER

SPEC_CHANGE_REQUIRED=NO
ADMIN_CHANGE_REQUIRED=NO
IMPLEMENTATION_AUTHORIZED=false

NEXT_ACTION=SAME_ROOT_H_SESSION_PLAN_ONLY_BOUNDED_CORRECTION
```

No architecture restart, new admin allocation, new implementation path, or spec rewrite is required.
