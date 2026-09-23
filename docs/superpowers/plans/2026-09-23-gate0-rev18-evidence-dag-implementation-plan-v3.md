# Gate-0 Revision-18 Evidence-DAG Implementation Plan v3 — V2 Review Remediation Successor

> For future implementation workers: this is an implementation plan only. It does not authorize implementation, profile-freeze measurement, dependency provisioning, build/sign, Generation B, live Stage B, provider/model activity, protected-media access, runtime-policy approval or Gate promotion. A later explicit owner authorization must identify this exact reviewed plan blob and exact implementation base before Task 1 may execute.

Goal: implement the final owner-approved Gate-0 Revision-18 Recovery Evidence-DAG and Tier-1 synthetic enforcement surface without widening Revision 18, while closing every accepted v2 plan-review finding and preserving the current NOT_OBSERVED runtime-evidence state.

Architecture status: frozen. This plan uses the already approved Option-A + A2R + M1R architecture. It does not select a new architecture.

Tech stack: CPython standard library; existing Gate-0 canonical JSON / identity helpers; pytest 8.3.3; Git CLI for bounded object plumbing; the existing Stage-B shell build boundary. No new dependency.

## 1. Frozen authority, successor identity, and non-regression line

### 1.1 Plan lineage

- failed v1 plan path: docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan.md
- failed v1 plan blob: 18ba38319aa67ed0995cb2cc3f8d04937f188dcc
- failed v2 review subject/base for this successor: 9062eb3309fd6286088731aa91dbf2fe05f639b8
- failed v2 plan path: docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v2.md
- failed v2 plan blob: e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2
- this v3 branch: planning/gate0-rev18-implementation-plan-v3
- this v3 plan path: docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v3.md

The v1 and v2 plans are immutable historical review evidence and are never edited.

### 1.2 Final approved Revision-18 authority

- Revision-18 design subject: b4619eb4a9ea37d63ed3f1e459a690648a4c52cb
- spec: docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
- spec blob: 21e651503bff6dc2b369ad45923d16a3af8adf1c
- ruling: docs/gates/gate0/rulings/2026-09-23-rr17-final-specification-closure-design-ruling.md
- ruling blob: 97c8c7e0ebddad715bf1002a44d71720965735d9
- final owner approval commit: 51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1
- final owner approval blob: 3f6230e8663e4267eddf7cada1608ea5396708b2

Binding architecture families remain exactly:

- G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1
- G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1
- G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1

C2_AMENDMENT_REQUIRED = NO.

### 1.3 Binding v2 review convergence

Moderator convergence:

- commit: 7737e5ea00b587edfe6bb8d46f00cf72a182e334
- path: docs/agent-runs/run-20260923-gate0-rev18-plan-v2-review-v1/moderator-convergence-and-v3-remediation-direction.md
- blob: f95b61637c80cb6048016ac35285e83417355a05

Source reviewer memos:

- P2R-1 commit 31e4343d7d0c1fd0b6b36ad813f7ba877483a739, blob 1f4f1ca3cc718a968d12a2495ee7ee7766d9fb20
- P2R-2 commit c2fe049cfe955e884a78e04f93f7546ea5ebee75, blob a5f202bff458a06646608599b0795f891f428f05
- P2R-3 commit f9333bc76f6fd2ba6e33757b82a19cbe843247f2, blob 0dd741de049ae51dfaa8ef528a3bc7458479dcaa

The moderator controls overlap and repair direction. The accepted v2 defects are implementation-plan closure defects inside Revision 18. No accepted finding requires a new architecture decision.

### 1.4 V2 closures that must not regress

Preserve:

- final Revision-18 authority binding and final owner approval binding;
- failed-v1 and failed-v2 preservation;
- the v2 concrete P2 hash algorithm H as lawful implementation closure;
- an acyclic implementation task graph;
- production M1R classifier with no parser selector;
- exact RR18-2-N01 lengths 0,1,2,3;
- exact native-manifest serialization;
- direct Mach-O 8/54/43 closure;
- exact five-field N4a retained primitive;
- capability/event honesty;
- PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED;
- implementation remains unauthorized until a later owner act.

## 2. Current evidence and authorization state

These values are invariants of this plan and ordinary synthetic implementation/testing:

PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED

GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

This plan does not authorize or claim profile-freeze measurement, owner baseline pinning, venv creation, host dependency/runtime scanning as evidence, otool or /usr/bin/file execution, Homebrew/pip activity, dependency installation/download, real build/sign execution, Generation B, live Stage B, provider/model activity, network egress, protected/archive media, runtime-policy approval or Gate promotion.

Synthetic filesystem, runtime-profile, signed-image and repository fixtures are capability fixtures only.

## 3. V3 remediation closure map

| Finding | Binding closure |
|---|---|
| V3-01 | §8.1 and Task 5: complete P2 malformed/overflow negative family, pre-hash fail-closed proof |
| V3-02 | §8.6 and Task 10: exact-type wrong-generation/stale/consumed/replayed/forged/substituted/commit-B handle rejection before leaf |
| V3-03 | §8.8 and Task 13: row-21 patches actual production host/census/read/build/codesign call sites |
| V3-04 | §6 and Task 1: no change to tests/gate0/conftest.py; all new fixtures use evidence_dag_ prefix |
| V3-05 | §7 and Tasks 1–15: every helper/fixture signature, type and minimum semantics defined |
| V3-06 | §5: complete shared production type closure; no load-bearing bare placeholder types |
| V3-07 | §8.5 and Task 8: build environment starts from an empty verifier-owned mapping |
| V3-08 | §8.5 and Tasks 6/8: exact S1 object to renderer to produced S2 object to signer continuity |
| V3-09 | §8.5–§8.6 and Tasks 8–10: verifier-owned opaque handles with module-private provenance guard |
| V3-10 | §8.5 and Task 8: generation-bound root, exclusive creation, symlink/path containment and replacement checks |
| V3-11 | §8.10 and Task 15: structural shell-contract parser plus bash -n, never shell execution |
| V3-12 | §10.1 and Task 16 FV1: exact collection inventory plus parsed zero skipped/xfail proof |
| V3-13 | §4 and §10.2: frozen pre-change baseline JSON and additive-equivalence comparison |
| V3-14 | §10.3: positive side-effect/import/call-site allowlist plus shell inspection |
| V3-15 | §5.14 and §10.8: one static expected-interface manifest checks complete shapes, values and frozen status |
| V3-16 | §8.2 and Task 3: exact 32-hop/cycle competing case and precise chain_fs(n) law |
| V3-17 | §8.3 and Task 3: explicit 21-case stable-census executable matrix |
| V3-18 | §8.7 and Task 8: executable A/B/C oracle-inspection manifest over every named Revision-18 surface |
| V3-19 | §5.9 and Task 11: immutable production MEASUREMENT_ONLY_DIGEST_KEYS, no caller replacement |
| V3-20 | §8.9 and Task 13: 316 rows map one-to-one to behavior-executing descriptors |

All twenty closures are implementation detail inside Revision 18. None changes the DAG, predicates, failure vocabulary, P19 classes, P20 modes, owner decisions or C².

## 4. Future implementation-run preconditions and frozen baseline

A later explicit implementation authorization must identify G0_REV18_IMPLEMENTATION_BASE, G0_REV18_APPROVED_PLAN_BLOB and an already-present GATE0_PY.

Run:

~~~bash
"$GATE0_PY" -m pytest --version
~~~

Expected: pytest 8.3.3 exactly.

Before Task 1, capture one untracked baseline at .git/gate0-rev18-prechange-baseline.json. It records schema gate0-rev18-prechange-baseline.v1, exact implementation base SHA, sorted collected node ids and integer counts for passed, failed, skipped, deselected, xfailed and xpassed.

Exact commands:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 --collect-only -q > .git/gate0-rev18-prechange.collect.txt
set +e
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q -ra > .git/gate0-rev18-prechange.run.txt
status=$?
set -e
"$GATE0_PY" - <<'PY'
import json, os, re
from pathlib import Path
collect=Path(".git/gate0-rev18-prechange.collect.txt").read_text(encoding="utf-8").splitlines()
run=Path(".git/gate0-rev18-prechange.run.txt").read_text(encoding="utf-8")
nodes=sorted(x.strip() for x in collect if "::" in x and not x.startswith("="))
summary=next((x for x in reversed(run.splitlines()) if re.search(r"\b(passed|failed|skipped|deselected|xfailed|xpassed)\b",x)),"")
counts={k:0 for k in ("passed","failed","skipped","deselected","xfailed","xpassed")}
for n,k in re.findall(r"(\d+)\s+(passed|failed|skipped|deselected|xfailed|xpassed)",summary):
    counts[k]=int(n)
payload={"schema":"gate0-rev18-prechange-baseline.v1","base_sha":os.environ["G0_REV18_IMPLEMENTATION_BASE"],"collected_node_ids":nodes,**counts}
Path(".git/gate0-rev18-prechange-baseline.json").write_text(json.dumps(payload,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
PY
test "$status" -eq 0
~~~

Required baseline: failed=0 and full suite exit 0. If tooling cannot satisfy this without installing/provisioning, stop with GATE0_REV18_IMPLEMENTATION_BLOCKED_LOCAL_TEST_ENV.

## 5. Exact shared production contracts

Task 1 owns the shared contract module. Every enum below is closed to the values listed.

### 5.1 Failure code enum

~~~python
class EvidenceFailureCode(str, Enum):
    AUTHORITY_ECHO_MISMATCH="AUTHORITY_ECHO_MISMATCH"
    AUTHORITY_CONSUMPTION_NOT_RECORDED="AUTHORITY_CONSUMPTION_NOT_RECORDED"
    GENERATION_IDENTITY_COLLISION="GENERATION_IDENTITY_COLLISION"
    RENDER_INPUT_NOT_FROZEN="RENDER_INPUT_NOT_FROZEN"
    OUTPUT_ROOT_AMBIGUOUS="OUTPUT_ROOT_AMBIGUOUS"
    PREBUILD_ANCHOR_NOT_FROZEN="PREBUILD_ANCHOR_NOT_FROZEN"
    FROZEN_EVIDENCE_MUTATED_BY_BUILD="FROZEN_EVIDENCE_MUTATED_BY_BUILD"
    ANCHOR_DIGEST_NOT_RECORDED="ANCHOR_DIGEST_NOT_RECORDED"
    BUILD_OUTPUT_SEAL_NOT_FROZEN="BUILD_OUTPUT_SEAL_NOT_FROZEN"
    SEAL_IDENTITY_HOME_INCOMPLETE="SEAL_IDENTITY_HOME_INCOMPLETE"
    SIGNING_ENTITLEMENTS_NOT_FROZEN="SIGNING_ENTITLEMENTS_NOT_FROZEN"
    SIGNING_IDENTITY_DRIFT="SIGNING_IDENTITY_DRIFT"
    SIGNED_BYTES_NOT_VERIFIER_DERIVED="SIGNED_BYTES_NOT_VERIFIER_DERIVED"
    ENTITLEMENT_ALLOWLIST_VIOLATION="ENTITLEMENT_ALLOWLIST_VIOLATION"
    ENTITLEMENT_POLICY_CLOSURE_DIVERGENCE="ENTITLEMENT_POLICY_CLOSURE_DIVERGENCE"
    S8_NOT_RETAINED_EXACTLY="S8_NOT_RETAINED_EXACTLY"
    POLICY_CLOSURE_RESULT_NOT_RECORDED="POLICY_CLOSURE_RESULT_NOT_RECORDED"
    SEAL_PROJECTION_ELISION_INVALID="SEAL_PROJECTION_ELISION_INVALID"
    SEAL_PROJECTION_PRIVACY_VIOLATION="SEAL_PROJECTION_PRIVACY_VIOLATION"
    RENDER_NOT_BYTE_REPRODUCIBLE="RENDER_NOT_BYTE_REPRODUCIBLE"
    REPRODUCIBILITY_PROOF_VACUOUS="REPRODUCIBILITY_PROOF_VACUOUS"
    RESULT_MANIFEST_NOT_FINAL="RESULT_MANIFEST_NOT_FINAL"
    EVIDENCE_PACKAGE_NOT_ADDITIVE="EVIDENCE_PACKAGE_NOT_ADDITIVE"
    EVIDENCE_NOT_RETAINED="EVIDENCE_NOT_RETAINED"
    EVIDENCE_REFERENCE_UNRESOLVED="EVIDENCE_REFERENCE_UNRESOLVED"
    DEPENDENCY_INVENTORY_DERIVATION_INVALID="DEPENDENCY_INVENTORY_DERIVATION_INVALID"
    GENERATION_B_TIER1_GATE_UNMET="GENERATION_B_TIER1_GATE_UNMET"
    GATE_COVERAGE_INCOMPLETE="GATE_COVERAGE_INCOMPLETE"
    ENVELOPE_REFERENCE_NOT_ACCEPTED="ENVELOPE_REFERENCE_NOT_ACCEPTED"

@dataclass(frozen=True)
class EvidenceDagError(Exception):
    code: EvidenceFailureCode
    reason: str
~~~

### 5.2 M1R/path types

~~~python
class NativeCandidateClassification(str, Enum):
    NON_NATIVE="NON_NATIVE"
    UNSUPPORTED_MACHO_CANDIDATE="UNSUPPORTED_MACHO_CANDIDATE"
    NATIVE_MEMBER="NATIVE_MEMBER"

class CanonicalizationTerminalFamily(str, Enum):
    SYMLINK_CYCLE="SYMLINK_CYCLE"
    DANGLING="DANGLING"
    CANONICALIZATION_FAILURE="CANONICALIZATION_FAILURE"
    RESOLVED_REGULAR_FILE="RESOLVED_REGULAR_FILE"
    RESOLVED_DIRECTORY="RESOLVED_DIRECTORY"
    RESOLVED_UNSUPPORTED_OBJECT="RESOLVED_UNSUPPORTED_OBJECT"

class CanonicalizationFailureReason(str, Enum):
    CANONICALIZATION_FAILURE_HOP_LIMIT="CANONICALIZATION_FAILURE_HOP_LIMIT"

class EntryKind(str, Enum):
    DIRECTORY="DIRECTORY"
    REGULAR_FILE="REGULAR_FILE"
    SYMLINK="SYMLINK"

class CensusScopeTag(str, Enum):
    BASE_RUNTIME="BASE_RUNTIME"
    RUN_SCOPED_VENV="RUN_SCOPED_VENV"

@dataclass(frozen=True)
class CanonicalizationResult:
    family: CanonicalizationTerminalFamily
    reason: CanonicalizationFailureReason | None
    canonical_target: PurePath | None
    symlink_hops: int
~~~

Generic operational canonicalization failure has family CANONICALIZATION_FAILURE with reason None; no extra named failure subtype is invented.

### 5.3 Census/native-manifest types

~~~python
@dataclass(frozen=True)
class CensusNamespaceRow:
    scope_tag: CensusScopeTag
    relative_path_utf8: bytes
    entry_kind: EntryKind
    raw_link_target: bytes | None
    canonicalization_result: CanonicalizationResult | None
    canonical_target: PurePath | None

@dataclass(frozen=True)
class NativeManifestRow:
    scope_tag: CensusScopeTag
    relative_path_utf8: bytes
    sha256_hex: str

@dataclass(frozen=True)
class FSEntryObservation:
    path: PurePath
    kind: EntryKind
    raw_link_target: bytes | None

@runtime_checkable
class CensusFS(Protocol):
    def list_entries(self,directory: PurePath)->tuple[FSEntryObservation,...]: ...
    def lstat_kind(self,path: PurePath)->EntryKind: ...
    def readlink_bytes(self,path: PurePath)->bytes: ...
    def read_file_bytes(self,path: PurePath)->bytes: ...
    def path_exists(self,path: PurePath)->bool: ...

@dataclass(frozen=True)
class StableCensusResult:
    namespace_a: tuple[CensusNamespaceRow,...]
    namespace_b: tuple[CensusNamespaceRow,...]
    census_a_native_images: tuple[tuple[PurePath,bytes],...]
    native_manifest_rows: tuple[NativeManifestRow,...]
    native_manifest_bytes: bytes
    native_manifest_sha256: str
    native_member_count: int

def canonicalize_path_v1(path: PurePath,*,fs: CensusFS)->CanonicalizationResult
def capture_stable_census(base_root: PurePath,venv_root: PurePath,*,fs: CensusFS)->StableCensusResult
def serialize_native_manifest(result: StableCensusResult)->bytes
def M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(data: bytes)->NativeCandidateClassification
~~~

Production supplies one fixed _OSBackedCensusFS; synthetic tests supply SyntheticCensusFS.

### 5.4 Mach-O types

~~~python
@dataclass(frozen=True)
class MachOHeader64:
    magic:int
    cputype:int
    cpusubtype:int
    filetype:int
    ncmds:int
    sizeofcmds:int
    flags:int
    reserved:int

@dataclass(frozen=True)
class ParsedLoadCommand:
    command_value:int
    command_size:int
    disposition:LoadCommandDisposition
    dependency_install_name:bytes|None
    rpath_value:bytes|None

@dataclass(frozen=True)
class ParsedMachO:
    selected_slice_offset:int
    selected_slice_length:int
    header:MachOHeader64
    load_commands:tuple[ParsedLoadCommand,...]
    dependency_edges:tuple[bytes,...]

def MACHO_NATIVE_CONTAINER_PARSE_V1(data: bytes)->ParsedMachO
~~~

### 5.5 Frozen artifacts, authority and snapshots

~~~python
@dataclass(frozen=True)
class FrozenArtifact:
    role:Literal["S1","S2","S3","S4"]
    repository_path:str
    data:bytes
    sha256:str
    octets:int

@dataclass(frozen=True)
class AuthorityTuple:
    base_controller_commit:str
    applicable_spec_blob:str
    applicable_plan_blob:str
    design_record_blob:str
    generation_ordinal:int

@dataclass(frozen=True)
class ProducerSnapshotInputs:
    argv:tuple[str,...]
    declared_output_root:str
    output_root_provenance_token:str
    execution_mode:str
    target_safety_validation_ref:str
    s4_bytes:bytes

@dataclass(frozen=True)
class DependencyInventoryEntry:
    family:Literal["PYTHON","TOOL"]
    canonical_source_identity:str
    materialized_role:str
    immutable_bytes:bytes

@dataclass(frozen=True)
class VerifierSnapshotInputs:
    authority:AuthorityTuple
    generation_identity:str
    canonical_roles:tuple[tuple[str,str],...]
    stable_census:StableCensusResult
    verified_ffmpeg_bytes:bytes
    verified_ffprobe_bytes:bytes

@dataclass(frozen=True)
class FrozenSnapshotSet:
    s1:FrozenArtifact
    s2:FrozenArtifact
    s3:FrozenArtifact
    s4:FrozenArtifact
    dependency_inventory:tuple[DependencyInventoryEntry,...]

def derive_frozen_snapshots(verifier_inputs:VerifierSnapshotInputs,producer_inputs:ProducerSnapshotInputs)->FrozenSnapshotSet
def render_s2_from_s1(s1:FrozenArtifact)->FrozenArtifact
~~~

render_s2_from_s1 requires role S1 and returns role S2.

### 5.6 S7/Git/P19/P20 contracts

~~~python
@dataclass(frozen=True)
class AnchoredBlob:
    repository_path:str
    blob_id:str
    sha256:str
    octets:int

@dataclass(frozen=True)
class S7AnchorCreateResult:
    commit_sha:str
    tree_sha:str
    parent_commit_sha:str
    anchored:tuple[AnchoredBlob,...]

@dataclass(frozen=True)
class S7VerificationResult:
    passed:bool
    failure_code:EvidenceFailureCode|None
    anchored_digests:tuple[tuple[str,str],...]

def create_s7_anchor(parent_commit_sha:str,artifacts:tuple[FrozenArtifact,FrozenArtifact,FrozenArtifact,FrozenArtifact])->S7AnchorCreateResult
def verify_s7_anchor(anchor:S7AnchorCreateResult,artifacts:tuple[FrozenArtifact,FrozenArtifact,FrozenArtifact,FrozenArtifact])->S7VerificationResult

def read_blob_at(commit_sha:str,repository_path:str)->bytes
def blob_id_at(commit_sha:str,repository_path:str)->str
def object_type(object_id:str)->Literal["commit","tree","blob"]
def commit_parent(commit_sha:str)->str
def commit_tree(commit_sha:str)->str
def strict_ancestor(ancestor_commit:str,descendant_commit:str)->bool
def reachable_committed_generation_identities(evaluation_commit:str)->tuple[str,...]
def additive_mdrt_paths(base_commit:str,head_commit:str)->tuple[str,...]
~~~

Only macos_stage_b_evidence_git.py::_run_git may launch Git.

~~~python
class ReferenceClass(str, Enum):
    PATH_REFERENCE="PATH_REFERENCE"
    FILE_BLOB_REFERENCE="FILE_BLOB_REFERENCE"
    COMMIT_OBJECT_REFERENCE="COMMIT_OBJECT_REFERENCE"
    AUTHORITY_DESIGN_RECORD_REFERENCE="AUTHORITY_DESIGN_RECORD_REFERENCE"

@dataclass(frozen=True)
class EvidenceReference:
    reference_class:ReferenceClass
    repository_path:str|None
    object_id:str|None
    expected_sha256:str|None
    authority_ref:str|None

@dataclass(frozen=True)
class ReferenceResolutionContext:
    s7_commit_sha:str
    s13_commit_sha:str
    base_controller_commit:str

@dataclass(frozen=True)
class ReferenceResolution:
    passed:bool
    resolved_arm:Literal["a","b","c","d"]|None
    resolved_object_id:str|None
    resolved_sha256:str|None
    failure_code:EvidenceFailureCode|None

def resolve_p19_reference(reference:EvidenceReference,context:ReferenceResolutionContext)->ReferenceResolution
~~~

Exactly four reference classes exist.

~~~python
class ReferenceValueKind(str, Enum):
    DIGEST="DIGEST"
    COMMIT_ID="COMMIT_ID"
    TREE_ID="TREE_ID"
    BLOB_ID="BLOB_ID"

class RetentionMode(str, Enum):
    RETAINED_OBJECT="RETAINED_OBJECT"
    RETAINED_SEAL_TIME_MEASUREMENT_ONLY="RETAINED_SEAL_TIME_MEASUREMENT_ONLY"

@dataclass(frozen=True)
class RecordedEvidenceValue:
    artifact_role:Literal["S8","S9","S11","S12","S10"]
    key:str
    value_kind:ReferenceValueKind
    value:str

@dataclass(frozen=True)
class RetentionContext:
    s7_commit_sha:str
    s9_commit_sha:str
    s13_commit_sha:str

@dataclass(frozen=True)
class RetentionAssignment:
    value:RecordedEvidenceValue
    mode:RetentionMode

@dataclass(frozen=True)
class RetentionEvaluation:
    passed:bool
    mode:RetentionMode|None
    resolution_kind:Literal["RETAINED_OBJECT","RETAINED_MEASUREMENT_RECORD"]|None
    failure_code:EvidenceFailureCode|None

MEASUREMENT_ONLY_DIGEST_KEYS=frozenset({"requirements_blob_sha256","cms_signature_blob_sha256"})

def assign_p20_retention(value:RecordedEvidenceValue,context:RetentionContext)->RetentionAssignment
def evaluate_p20_retention(assignment:RetentionAssignment,context:RetentionContext)->RetentionEvaluation
~~~

No context/caller/config may replace or widen MEASUREMENT_ONLY_DIGEST_KEYS.

### 5.7 N4a opaque handles and retained primitive

~~~python
@dataclass(frozen=True)
class N4ABoundaryPrimitive:
    format:Literal["N4A_BOUNDARY_PRIMITIVE_V1"]
    renderer_input_sha256:str
    renderer_input_octets:int
    signer_entitlements_sha256:str
    signer_entitlements_octets:int

@dataclass(frozen=True)
class _FactoryGuard:
    generation_identity:str
    nonce_bytes:bytes

@dataclass
class _ConsumptionState:
    consumed:bool
    generation_identity:str

@dataclass
class _LifecycleState:
    generation_identity:str
    current:bool
    consumed_by_n5:bool

@dataclass(frozen=True)
class VerifierOwnedSealedDestination:
    scratch_root:Path
    application_path:Path
    generation_identity:str
    _factory_guard:_FactoryGuard

@dataclass(frozen=True)
class VerifierOwnedSigningIdentity:
    value:str
    generation_identity:str
    _factory_guard:_FactoryGuard

@dataclass(frozen=True)
class N4ASealCapability:
    _generation_identity:str
    _consumption_state:_ConsumptionState
    _transient_application_state:_LifecycleState
    _factory_guard:_FactoryGuard

@dataclass(frozen=True)
class N4ATransientApplication:
    _generation_identity:str
    _subject_path:Path
    _lifecycle_state:_LifecycleState
    _factory_guard:_FactoryGuard

@dataclass(frozen=True)
class VerifierOwnedBuildContext:
    sealed_destination:VerifierOwnedSealedDestination
    signing_identity:VerifierOwnedSigningIdentity
    generation_identity:str
    _factory_guard:_FactoryGuard

@dataclass(frozen=True)
class N4AProductionResult:
    primitive:N4ABoundaryPrimitive
    seal_capability:N4ASealCapability
    transient_application:N4ATransientApplication
    renderer_output_s2:FrozenArtifact

def _create_verifier_owned_build_context(generation_identity:str,verified_signing_identity:str,repository_root:Path)->VerifierOwnedBuildContext
def invoke_stage_b_build_app(s2:FrozenArtifact,build_context:VerifierOwnedBuildContext)->N4ATransientApplication
def measure_and_handoff_n4a(s1:FrozenArtifact,anchored_s2:FrozenArtifact,build_context:VerifierOwnedBuildContext)->N4AProductionResult
~~~

A public handle constructor does not establish lawful provenance. The module-private guard must be a current registered verifier factory guard.

### 5.8 Seal, S8, results and Tier-1

~~~python
@dataclass(frozen=True)
class SealResult:
    commit_sha:str
    tree_sha:str
    parent_s7_commit_sha:str
    projection_members:tuple[tuple[str,str],...]
    identity_json_sha256:str

def seal_n4b(s7:S7AnchorCreateResult,capability:N4ASealCapability)->SealResult

@dataclass(frozen=True)
class ParsedEntitlementPolicy:
    app_sandbox:bool
    read_only_paths:tuple[str,...]
    read_write_paths:tuple[str,...]
    keys:tuple[str,...]

@dataclass(frozen=True)
class S8Capture:
    exact_bytes:bytes
    sha256:str
    parsed_policy:ParsedEntitlementPolicy

def extract_s8_from_n4a_application(application:N4ATransientApplication)->bytes
def capture_and_evaluate_s8(application:N4ATransientApplication,exact_s1:FrozenArtifact,seal:SealResult)->S8Capture

class Tier1Phase(str,Enum):
    PRE_ENTRY="PRE_ENTRY"
    GENERATION_REASSERTION="GENERATION_REASSERTION"
    LATER_AUDIT="LATER_AUDIT"

class Tier1RowKind(str,Enum):
    CAPABILITY="CAPABILITY"
    AGGREGATE="AGGREGATE"
    CLOSURE="CLOSURE"
    REVERIFICATION="REVERIFICATION"

@dataclass(frozen=True)
class DomainEvaluation:
    passed:bool
    failure_code:EvidenceFailureCode|None

@dataclass(frozen=True)
class Tier1RowResult:
    row_id:int
    kind:Tier1RowKind
    predicate_ids:tuple[str,...]
    passed:bool
    failure_code:EvidenceFailureCode|None

@dataclass(frozen=True)
class Tier1GateResult:
    phase:Tier1Phase
    passed:bool
    rows:tuple[Tier1RowResult,...]

@dataclass(frozen=True)
class Tier1EvaluationInputs:
    authority:DomainEvaluation
    snapshots:DomainEvaluation
    anchor:DomainEvaluation
    boundary:DomainEvaluation
    seal:DomainEvaluation
    s8_policy:DomainEvaluation
    references:tuple[ReferenceResolution,...]
    retention:tuple[RetentionEvaluation,...]
    reproducibility:DomainEvaluation
    envelope:DomainEvaluation
    dependency_provenance:DomainEvaluation

@dataclass(frozen=True)
class RetainedEventEvidence:
    s9_commit_sha:str
    parent_s7_commit_sha:str
    s13_commit_sha:str

def evaluate_tier1_preentry(inputs:Tier1EvaluationInputs)->Tier1GateResult
def evaluate_tier1_generation(inputs:Tier1EvaluationInputs,retained:RetainedEventEvidence)->Tier1GateResult
def evaluate_tier1_later_audit(inputs:Tier1EvaluationInputs,retained:RetainedEventEvidence)->Tier1GateResult
~~~

~~~python
@dataclass(frozen=True)
class S11Inputs:
    predicate_results:tuple[tuple[str,bool],...]
    anchored_digests:tuple[tuple[str,str],...]
    policy_closure_result:bool
    decision_record_id:str
    authority_record_sha256:str

@dataclass(frozen=True)
class ReproducibilityInputs:
    exact_s1:FrozenArtifact
    exact_s2:FrozenArtifact
    effective_field_mutation:tuple[str,str]
    noneffective_field_mutation:tuple[str,str]

@dataclass(frozen=True)
class ResultArtifacts:
    s11_bytes:bytes
    s12_bytes:bytes
    s10_bytes:bytes

@dataclass(frozen=True)
class PackageResult:
    s13_commit_sha:str
    parent_s9_commit_sha:str

def serialize_s11(inputs:S11Inputs,tier1_result:Tier1GateResult)->bytes
def build_result_artifacts(inputs:S11Inputs,tier1_result:Tier1GateResult,reproducibility_inputs:ReproducibilityInputs,seal:SealResult,s8:S8Capture)->ResultArtifacts
def create_s13_package(s9_commit_sha:str,result_artifacts:ResultArtifacts,s8:S8Capture)->PackageResult
~~~

### 5.9 Static expected-interface manifest

Task 1 creates tests/gate0/unit/evidence_dag_interface_manifest.py with frozen ExpectedInterface, ExpectedEnum and ExpectedDataclass records plus:

EXPECTED_INTERFACES
EXPECTED_ENUM_VALUES
EXPECTED_DATACLASSES
EXPECTED_NEW_TEST_NODE_IDS

The manifest includes every load-bearing API/type in §5, exact parameter names/order/annotation strings, return annotation, dataclass fields/order/types/frozen status, exact enum values, exact five-field N4a primitive, M1R one-argument signature, P19/P20, Tier-1, Git, snapshots, seal/S8/result/package and every expected new pytest node id.

## 6. Fixture namespace and historical conftest safety

tests/gate0/conftest.py is historical Stage-B infrastructure and is not modified. Its existing verifier_identity fixture remains unchanged.

All new Evidence-DAG fixtures begin exactly evidence_dag_.

Task 1 creates tests/gate0/unit/evidence_dag_fixtures.py. No other task edits it. Test modules import only the fixture functions they use. Repository-wide fixture-name scan must show zero pre-existing collision for evidence_dag_.

## 7. Exact test helper / fixture contracts

### 7.1 Synthetic census filesystem

~~~python
@dataclass(frozen=True)
class SyntheticEntry:
    kind:EntryKind
    data:bytes|None
    raw_link_target:bytes|None

@dataclass
class SyntheticCensusFS:
    start:PurePath
    entries:dict[PurePath,SyntheticEntry]
    expansion_count:int
    read_counts:dict[PurePath,int]
    host_limit:int|None

def chain_fs(n:int,*,host_limit:int|None=None)->SyntheticCensusFS
def cycle_fs(repeat_at_hop:int=2)->SyntheticCensusFS
def competing_hop_cycle_fs()->SyntheticCensusFS
~~~

n in chain_fs(n) means exactly n symlink-target expansions are required before reaching one regular file. expansion_count increments only on an actual target expansion. competing_hop_cycle_fs presents 32 successful expansions and then an already-visited symlink pathname as the next observed symlink.

### 7.2 Mach-O helpers, owned by test_evidence_macho.py

~~~python
def make_thin_arm64(*,ncmds:int,commands:bytes,filetype:int=2,flags:int=0,reserved:int=0,cpusubtype:int=0)->bytes
def build_minimal_command_fixture(command_value:int)->bytes

@dataclass(frozen=True)
class CommandExerciseResult:
    accepted:bool
    dependency_edges:tuple[bytes,...]
    failure_code:EvidenceFailureCode|None

def exercise_command_fixture(command_bytes:bytes)->CommandExerciseResult
~~~

make_thin_arm64 emits the exact 32-byte little-endian Header64 then commands at offset 32. build_minimal_command_fixture returns the smallest valid bytes for the named accepted structural row including required NUL/padding; rejected values raise ValueError. exercise_command_fixture wraps one command in one minimal valid thin arm64 image and invokes production parser.

### 7.3 Authority helper

~~~python
def mutate_lower_hex(value:str)->str
~~~

Requires non-empty lowercase hex and changes exactly one nibble while preserving length/lowercase.

### 7.4 Temporary Git helper

~~~python
@dataclass
class TmpGitRepo:
    root:Path
    env:dict[str,str]
    def commit_file(self,path:str,data:bytes)->str: ...
    def write_worktree(self,path:str,data:bytes)->None: ...
    def commit_s10_generation_ids(self,generation_ids:tuple[str,...])->str: ...
    def commit_required_authority_paths(self)->str: ...

@pytest.fixture
def evidence_dag_tmp_git_repo(tmp_path:Path)->TmpGitRepo
~~~

It creates an isolated temporary repository with deterministic local author/committer metadata and no network remote.

### 7.5 Snapshot/frozen fixtures

~~~python
@pytest.fixture
def evidence_dag_frozen_s1()->FrozenArtifact

@pytest.fixture
def evidence_dag_frozen_s2(evidence_dag_frozen_s1:FrozenArtifact)->FrozenArtifact

@dataclass
class MutableNativeSource:
    reads:tuple[bytes,...]
    read_count:int

@dataclass
class SnapshotFixture:
    verifier_inputs:VerifierSnapshotInputs
    producer_inputs:ProducerSnapshotInputs
    mutable_native_source:MutableNativeSource

@pytest.fixture
def evidence_dag_snapshot()->SnapshotFixture
~~~

S1 is minimal canonical verifier-produced input; S2 is produced from that exact S1. MutableNativeSource can expose different second-read bytes solely to falsify same-byte provenance.

### 7.6 S7 fixture

~~~python
@pytest.fixture
def evidence_dag_s7_anchor(evidence_dag_tmp_git_repo:TmpGitRepo,evidence_dag_frozen_s1:FrozenArtifact,evidence_dag_frozen_s2:FrozenArtifact)->S7AnchorCreateResult

def anchor_mutation_fixture(mutation:Literal["missing","extra","changed","wrong_parent"])->S7VerificationResult
~~~

It creates minimal S3/S4 and exact S7 over S1/S2/S3/S4.

### 7.7 N4a / signed-image fixtures

~~~python
@pytest.fixture
def evidence_dag_verifier_signing_identity()->VerifierOwnedSigningIdentity
@pytest.fixture
def evidence_dag_build_context()->VerifierOwnedBuildContext
@pytest.fixture
def evidence_dag_n4a_result()->N4AProductionResult
@pytest.fixture
def evidence_dag_synthetic_n4a_result()->N4AProductionResult

@dataclass(frozen=True)
class SyntheticSignedImage:
    executable_region:bytes
    info_plist:bytes
    code_resources:bytes
    codedirectory:bytes
    entitlements_blob:bytes
    der_entitlements_blob:bytes
    requirements_blob:bytes
    cms_blob:bytes

@pytest.fixture
def evidence_dag_signed_image()->SyntheticSignedImage
~~~

Lawful handle fixtures use the real module-private verifier factory inside the test process. Hand-construction is reserved for negative forgery fixtures.

### 7.8 Retention/result/row21/orchestrator fixtures

~~~python
@dataclass(frozen=True)
class RetentionFixture:
    context:RetentionContext
    mode_a_value:RecordedEvidenceValue
    requirements_mode_b_value:RecordedEvidenceValue
    cms_mode_b_value:RecordedEvidenceValue
    foreign_digest_value:RecordedEvidenceValue

@pytest.fixture
def evidence_dag_retention()->RetentionFixture

@dataclass
class ResultBuilder:
    s11_inputs:S11Inputs
    reproducibility_inputs:ReproducibilityInputs
    def create_s10_before_s12(self)->None: ...

@pytest.fixture
def evidence_dag_result_builder()->ResultBuilder

@dataclass(frozen=True)
class RetainedRow21Fixture:
    b_commit_sha:str
    s13_commit_sha:str
    parent_s7_commit_sha:str
    s8_path:str
    s11_result_path:str
    s1_path:str

@pytest.fixture
def evidence_dag_retained_row21()->RetainedRow21Fixture

@pytest.fixture
def evidence_dag_orchestrator()->EvidenceDagOrchestrator
@pytest.fixture
def evidence_dag_cli_parser()->argparse.ArgumentParser
@pytest.fixture
def evidence_dag_script_text()->str
@pytest.fixture
def evidence_dag_repo_root()->Path
~~~

RetainedRow21Fixture contains repository-retained subjects only; no host path or transient application path.
