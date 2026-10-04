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


## 8. Load-bearing algorithm/test closure

### 8.1 P2 generation identity — exact H and complete negative closure

Preserve the v2 H byte encoding exactly:

~~~text
ASCII G0_GENERATION_IDENTITY_V1
one NUL octet
u16be(len(base_controller_commit ASCII bytes))
base_controller_commit lowercase ASCII bytes
u16be(len(applicable_spec_blob ASCII bytes))
applicable_spec_blob lowercase ASCII bytes
u16be(len(applicable_plan_blob ASCII bytes))
applicable_plan_blob lowercase ASCII bytes
u64be(generation_ordinal)
~~~

Generation identity is the lowercase 64-character SHA-256 hex digest of those exact bytes.

Every repository identity is verifier-derived and must be non-empty, lowercase, ASCII hexadecimal and exact Git object-id width used by this repository: 40 hex characters for commit ids and blob ids. The encoded length must fit u16.

generation_ordinal must be int but not bool and satisfy 1 <= generation_ordinal <= 2**64 - 1.

Every malformed precondition fails before the hash primitive is reached with EvidenceDagError(code=GENERATION_IDENTITY_COLLISION, ...). No generation identity is returned.

Exact negative family:

- repository identity empty;
- repository identity uppercase;
- repository identity non-hex;
- repository identity wrong length;
- synthetic repository identity whose encoded length exceeds u16;
- ordinal 0;
- ordinal -1;
- ordinal non-integer string "1";
- ordinal 2**64;
- ordinal 2**64 + 1.

Tests monkeypatch the module-private _sha256_generation_identity_payload(payload:bytes)->str to a forbidden callable and require call count zero for every invalid case.

Independent four-input mutation tests remain mandatory for base_controller_commit, applicable_spec_blob, applicable_plan_blob and generation_ordinal.

Committed identity reuse remains independently rejected by comparing the candidate against distinct generation identities read from reachable committed S10 manifests.

### 8.2 Exact hop-limit / cycle precedence

Each PATH_CANONICALIZATION_V1 invocation begins with:

symlink_hops = 0

visited_symlink_pathnames = empty set

Immediately before expansion of an observed symlink:

1. if symlink_hops == 32, return family CANONICALIZATION_FAILURE with reason CANONICALIZATION_FAILURE_HOP_LIMIT and do not expand;
2. otherwise increment symlink_hops exactly once;
3. then evaluate repeated pathname;
4. if pathname was already visited, return SYMLINK_CYCLE;
5. otherwise record pathname and continue.

Required executable cases:

- chain_fs(31) succeeds with expansion_count 31;
- chain_fs(32) succeeds with expansion_count 32;
- chain_fs(33) stops before expansion 33, reason hop-limit, expansion_count 32;
- competing_hop_cycle_fs has symlink_hops already 32 and the next observed pathname is also already visited and is a symlink; expected hop-limit, not cycle, expansion_count remains 32;
- repeated pathname at hop 5 returns SYMLINK_CYCLE;
- stricter synthetic host primitive limit maps fail-closed without redefining project constant 32;
- looser host primitive never permits expansion 33.

### 8.3 Complete stable-census executable matrix

Task 3 implements exactly these named deterministic cases:

| # | Test name | Expected result |
|---|---|---|
| 1 | test_census_both_roots_fully_enumerated | PASS |
| 2 | test_census_lstat_classifies_before_link_follow | PASS |
| 3 | test_census_recurses_only_real_directories | PASS |
| 4 | test_census_directory_symlink_fails_without_traversal | DEPENDENCY_INVENTORY_DERIVATION_INVALID |
| 5 | test_census_file_symlink_retains_exact_raw_target_bytes | PASS |
| 6 | test_census_file_symlink_records_exact_canonical_target | PASS |
| 7 | test_census_resolved_target_owns_scope | PASS |
| 8 | test_census_namespace_row_grammar_exact | PASS |
| 9 | test_census_b_independently_reenumerates | PASS |
| 10 | test_census_a_b_namespace_sets_must_match_exactly | DEPENDENCY_INVENTORY_DERIVATION_INVALID |
| 11 | test_census_a_b_use_same_classifier | PASS |
| 12 | test_census_native_digest_stability_required | DEPENDENCY_INVENTORY_DERIVATION_INVALID on mutation |
| 13 | test_census_a_bytes_drive_parse_digest_and_materialization | PASS with first-read identity |
| 14 | test_census_non_native_content_only_mutation_may_pass | PASS |
| 15 | test_census_non_native_to_native_transition_fails | DEPENDENCY_INVENTORY_DERIVATION_INVALID |
| 16 | test_census_native_to_non_native_transition_fails | DEPENDENCY_INVENTORY_DERIVATION_INVALID |
| 17 | test_census_native_byte_mutation_fails | DEPENDENCY_INVENTORY_DERIVATION_INVALID |
| 18 | test_census_symlink_retarget_fails | DEPENDENCY_INVENTORY_DERIVATION_INVALID |
| 19 | test_census_insert_remove_rename_kind_mutations_fail | each named mutation fails with DEPENDENCY_INVENTORY_DERIVATION_INVALID |
| 20 | test_census_transient_state_is_not_serialized | PASS; census/path/raw-link state absent from durable manifest |
| 21 | test_census_success_does_not_claim_atomic_historical_snapshot | PASS; result contains no atomic-snapshot claim |

This matrix is executable test data, not prose-only coverage.

### 8.4 Native-manifest serialization

Preserve exact canonical serialization:

1. UTF-8 bytes of PYTHON_NATIVE_RUNTIME_CLOSURE_V1;
2. one NUL octet;
3. unsigned 64-bit big-endian member count;
4. for each sorted row: unsigned 16-bit big-endian scope-tag byte length; scope bytes; unsigned 32-bit big-endian path byte length; path bytes; 32 raw SHA-256 digest bytes.

Sort by scope-tag UTF-8 bytes, exact canonical relative-path UTF-8 bytes, then lowercase digest ASCII bytes.

Duplicate canonical row after target de-duplication fails.

No separator or newline follows the final 32 raw digest bytes.

Tests cover member-count overflow, scope-length overflow, path-length overflow, duplicate rows and traversal-order invariance.

### 8.5 Exact S1 to renderer to S2 to signer chain

measure_and_handoff_n4a owns this exact chain:

1. require s1.role == S1;
2. require anchored_s2.role == S2;
3. measure the exact s1 object;
4. hand that same object identity to render_s2_from_s1;
5. receive one renderer-produced FrozenArtifact with role S2;
6. require renderer-produced S2 bytes equal anchored S2 bytes;
7. measure that same renderer-produced S2 object;
8. hand that same renderer-produced S2 object to invoke_stage_b_build_app;
9. create the retained five-field primitive only from those two governed measurement returns;
10. return renderer-produced S2 in N4AProductionResult so tests can assert object continuity.

Reject before process leaf invocation:

- wrong FrozenArtifact role;
- equal-value but unauthorized S1 object substitution where the governed caller must supply the exact anchored S1;
- renderer-produced S2 differing from anchored S2;
- independently supplied unrelated S2;
- equal-value caller-created S2 attempting to replace renderer output.

#### Deterministic build environment

invoke_stage_b_build_app begins with exactly:

~~~python
env: dict[str,str] = {}
~~~

It then adds only:

- GATE0_STAGE_B_FROZEN_S2 = verifier-created private frozen-S2 file;
- GATE0_STAGE_B_SEALED_DESTINATION = verifier-owned sealed application destination;
- STAGE_B_SIGN_IDENTITY = verifier-owned signing identity;
- HOME = verifier-owned scratch_root/home;
- TMPDIR = verifier-owned scratch_root/tmp;
- XDG_CACHE_HOME = verifier-owned scratch_root/cache;
- PATH = /usr/bin:/bin:/usr/sbin:/sbin.

No inherited variable survives. In particular absent are BASH_ENV, ENV, PYTHONPATH, every DYLD_ prefix, arbitrary caller PATH, Stage-B discovery/render/output variables and caller config.

Tests inject hostile inherited values and inspect the exact environment handed to _run_stage_b_build_process.

#### Path / symlink origin safety

The verifier factory derives:

- generation scratch root = repository_root/.stage-b-build/generation_identity;
- private S2 file = scratch_root/frozen-s2.entitlements;
- sealed destination = scratch_root/StageBSandboxRunner.app.

Required invariants:

- exact generation-bound expected root;
- verifier-exclusive creation; pre-existing generation root fails;
- no symlink at .stage-b-build, generation component, private-S2 path or destination;
- path-component-bound membership under the verified scratch root;
- private S2 created exclusive/no-follow and re-read byte-exact before leaf use;
- destination absent before build;
- post-build lstat/re-resolution still identifies the same governed destination under the same root;
- synthetic replacement/retarget between explicit verification/use checkpoints fails closed.

Tests include scratch-root symlink, private-S2 symlink replacement, destination symlink, path escape and replacement between checkpoints.

The implementation claims detection at the explicit checkpoints only. It does not claim stronger operating-system-wide race freedom.

### 8.6 N5 exact-type negative handle closure

Positive API remains one argument:

~~~python
def extract_s8_from_n4a_application(application:N4ATransientApplication)->bytes
~~~

Before _run_codesign_entitlements, validate exact type, verifier provenance guard, active generation, lifecycle freshness, unconsumed state and exact private subject path.

Exact-type negative fixtures:

- wrong generation;
- stale lifecycle;
- already consumed;
- replayed shallow/deep copy sharing consumed lifecycle;
- exact-type hand construction without lawful factory guard;
- exact-type object with substituted private subject;
- exact-type object whose subject encodes commit-B path.

Every case raises SIGNED_BYTES_NOT_VERIFIER_DERIVED and asserts leaf invocation count zero.

Wrong Python type is an additional API-shape test only; it is not the forgery proof.

### 8.7 Mechanical N4a oracle A/B/C inspection

Task 8 creates tests/gate0/unit/evidence_dag_oracle_manifest.py:

~~~python
class OracleInspectionDomain(str,Enum):
    A="A"
    B="B"
    C="C"

@dataclass(frozen=True)
class OracleInspectionCase:
    domain:OracleInspectionDomain
    surface_id:str
    production_paths:tuple[str,...]
    mechanism:Literal["AST_SIGNATURE","AST_ASSIGNMENT","AST_CALL","TEXT_SCHEMA","IMPORT_GRAPH","PACKAGE_MANIFEST","IMPORT_RESOLUTION"]
    forbidden_form:str
    expected:Literal["ABSENT","IMPORT_FAILS"]
~~~

Exactly one inspection record exists for every Revision-18 named surface.

A — configuration/data:
A01 CLI; A02 environment; A03 artifact/schema; A04 runtime policy; A05 producer fields; A06 build/runtime-adapter configuration; A07 feature/config switches.

B — programmatic interfaces:
B01 signatures; B02 constructors; B03 callable/dependency-injection parameters; B04 setters; B05 mutators; B06 factories; B07 registries; B08 plugin/provider maps; B09 callbacks/hooks; B10 strategies; B11 public/internal production measurer/helper APIs; B12 module-loader/import hooks; B13 production-accessible mutable helper globals; B14 callable-bearing generic configuration; B15 dynamic dispatch; B16 equivalent selector-bearing call/assignment forms.

C — production package/import:
C01 production source roots; C02 package/install manifests; C03 dependency manifests/distributions; C04 ordinary production sys.path; C05 module-search resolution; C06 ordinary production import failure; C07 re-export/alias graph.

Programmatic inspection examines signatures, constructors, setters/mutators, factories, registries, callbacks/hooks, strategies, globals, loader hooks, dynamic dispatch and callable-bearing configs.

Package/import inspection checks source roots, install/package manifests, dependency manifests, import resolution and re-export/alias graph.

Explicit attacks include measurer= parameter, setter hook and registry insertion.

The test-only oracle module must not appear in ordinary production import closure; ordinary production import must fail.

### 8.8 Tier-1 row 21 — actual production call-site instrumentation

Exact production call sites that would perform forbidden re-observation or execution:

- host dependency observation: macos_stage_b_evidence_snapshot._derive_dependency_inventory_from_host(verifier_inputs:VerifierSnapshotInputs)->tuple[DependencyInventoryEntry,...]
- stable-census observation: macos_stage_b_evidence_runtime.capture_stable_census(...)->StableCensusResult
- host native-image re-read: macos_stage_b_evidence_snapshot._read_host_native_image(path:Path)->bytes
- live build boundary: macos_stage_b_evidence_boundary.invoke_stage_b_build_app(...)->N4ATransientApplication
- N5 codesign extraction: macos_stage_b_evidence_s8._run_codesign_entitlements(application:N4ATransientApplication)->subprocess.CompletedProcess[bytes]

Row-21 production evaluator:

~~~python
def evaluate_row21_retained_reverification(retained:RetainedRow21Fixture)->Tier1RowResult
~~~

Dedicated test monkeypatches those exact module attributes to one forbidden callable that increments a counter, then invokes the real retained-evidence evaluator.

Require:

1. forbidden invocation count zero;
2. exact retained B subject loaded;
3. exact S8 read from S13;
4. exact S1 read from B parent S7;
5. expected policy reconstructed only from retained S1 and frozen semantics;
6. P7 rerun;
7. P8 rerun including parsed S8 == parsed retained embedded entitlement payload;
8. retained event-time S11 RESULT provenance record loaded and asserted as a record, not primitive event evidence;
9. historical B1 not used as gate;
10. B never used as codesign subject;
11. no claim of historical N5 re-observation.

### 8.9 316-row behavior-executing projection

Task 13 creates tests/gate0/unit/evidence_dag_adversarial_cases.py:

~~~python
class AdversarialExpectedKind(str,Enum):
    PASS="PASS"
    FAILURE="FAILURE"

@dataclass(frozen=True)
class AdversarialExecutableCase:
    row_id:str
    normalized_domain:str
    domain_sha256:str
    normalized_case:str
    case_sha256:str
    normalized_required_outcome:str
    outcome_sha256:str
    executor_id:str
    fixture_builder_id:str
    mutation_action_id:str
    expected_kind:AdversarialExpectedKind
    expected_failure_code:EvidenceFailureCode|None

@dataclass(frozen=True)
class AdversarialExecutionObservation:
    executor_id:str
    fixture_builder_id:str
    mutation_action_id:str
    observed_kind:AdversarialExpectedKind
    observed_failure_code:EvidenceFailureCode|None
~~~

Normalization:

- decode escaped Markdown pipe;
- strip leading/trailing ASCII spaces/tabs;
- collapse internal ASCII spaces/tabs to one ASCII space;
- preserve all other Unicode code points;
- hash normalized UTF-8 bytes with SHA-256.

Every frozen normative row REV18-ADV-001 through REV18-ADV-316 maps to exactly one descriptor.

Executable algorithm:

1. load exact frozen normative row from spec blob 21e651503bff6dc2b369ad45923d16a3af8adf1c;
2. recompute normalized text and hashes;
3. resolve exactly one descriptor;
4. resolve named fixture builder;
5. build specified fixture;
6. resolve/apply named mutation/action;
7. resolve named executor and invoke governing production callable;
8. observe real success or real governed failure;
9. compare exact expected kind/failure outcome.

Forbidden:

- empty fixture/action/outcome id;
- no-op action;
- unconditional PASS;
- executor that checks only row text/count;
- generic executor ignoring mutation/action;
- catch-all success.

Shared executors are lawful only when row-specific builder/action parameters cause the distinct normative behavior.

Meta-tests require each executor to consume fixture_builder_id, mutation_action_id and expected outcome. Changing an action id must change behavior or fail descriptor validation; silently ignoring it fails.

### 8.10 Static shell contract

Task 15 owns test-only:

~~~python
@dataclass(frozen=True)
class ShellCommand:
    argv_tokens:tuple[str,...]

@dataclass(frozen=True)
class ShellContract:
    required_nonempty_variables:tuple[str,...]
    commands:tuple[ShellCommand,...]
    referenced_variables:tuple[str,...]

def parse_stage_b_shell_contract(text:str)->ShellContract
~~~

Parser joins backslash continuations, ignores blank/comment lines, recognizes [[ -n "$VAR" ]] guards, tokenizes simple governed command lines with shlex, records variable references and rejects unsupported shell constructs in governed build/codesign/copy lines rather than guessing.

Static assertions:

- GATE0_STAGE_B_FROZEN_S2, GATE0_STAGE_B_SEALED_DESTINATION and STAGE_B_SIGN_IDENTITY each checked non-empty;
- frozen-S2 variable is actual codesign --entitlements argument;
- sealed destination is only app build/copy destination and codesign subject;
- signing identity is actual codesign --sign identity;
- historical fallback variables absent from referenced-variable set;
- discovery/render scripts absent from command set;
- no shell N5 extraction;
- no alternate output path.

Task 15 additionally runs bash -n and never executes the shell script.

## 9. Predicate and Tier-1 ownership

### 9.1 P1–P25 implementation/test owners

| Predicate | Implementation owner | Executable test |
|---|---|---|
| P1 | Task 5 | test_tier1_row01_authority_echo_coherence |
| P2 | Task 5 | test_tier1_row03_generation_identity_tuple_and_reuse plus §8.1 negatives |
| P3a/P3b | Tasks 6,8,13 | test_tier1_row02_phase_aware_s1_binding |
| P4 | Tasks 8,13 | test_tier1_row04_phase_aware_s2_signer_binding |
| P5a/P5b | Tasks 9,12 | test_tier1_row05_n4a_n4b_continuity_and_oracle_isolation |
| P6 | Task 10 | test_tier1_row06_n5_subject_is_exact_n4a_transient_application |
| P7/P8 | Task 10 | test_tier1_row07_exact_s8_and_type_strict_policy and row 21 |
| P9 | Task 12 | test_tier1_row08_s11_policy_result_record |
| P10 | Task 10 | test_tier1_row09_entitlement_key_closure |
| P11 | Task 9 | test_tier1_row10_signing_identity_drift |
| P12/P13 | Task 9 | test_tier1_row11_projection_elision_and_privacy |
| P14/P15 | Task 12 | test_tier1_row12_reproducibility_and_nonvacuity |
| P16/P17 | Tasks 11,12 | test_tier1_row13_result_order_and_design_record |
| P18a/P18b/P18c | Tasks 7,12 | test_tier1_row14_anchor_bytes_immutability_digests |
| P19 | Task 11 | test_tier1_row15_p19_four_reference_arms |
| P20/P21 | Tasks 11,12 | test_tier1_row16_p20_p21_retention_and_additivity |
| P24 | Task 6 | test_tier1_row17_c2_envelope_acceptance |
| P25 | Tasks 2,3,6,13 | test_tier1_row18_p25_and_all_316_adversarial_rows |
| P22 | Task 13 | test_tier1_row19_phase_aware_p22_conjunction |
| P23 | Task 13 | test_tier1_row20_p23_self_excluding_coverage |
| Row 21 | Task 13 | test_tier1_row21_retained_evidence_reverification_only |

Every Revision-18 predicate has implementation and executable test ownership.

### 9.2 Exact Tier-1 names

Rows 1 through 21 use exactly the test names in §9.1 in row order. Row 21 names no predicate id and remains outside P22.

## 10. Final verification model

### 10.1 FV1 exact new-suite collection and zero unexpected skips

Task 1 EXPECTED_NEW_TEST_NODE_IDS is the plan-owned exact node-id inventory.

FV1:

1. run pytest --collect-only -q over every new Evidence-DAG test file;
2. extract exact node ids;
3. require exact sorted equality with EXPECTED_NEW_TEST_NODE_IDS;
4. run same files with -q -ra;
5. parse terminal summary;
6. require exit 0, failed=0, skipped=0, xfailed=0, xpassed=0.

Pytest exit code alone is insufficient.

### 10.2 FV2 baseline regression equivalence

Recreate current collection/result with the same parser as §4.

Require:

- baseline historical node ids are all present unchanged;
- current full node ids equal baseline ids union exact EXPECTED_NEW_TEST_NODE_IDS;
- no historical node disappears;
- no node outside the additive set appears;
- historical skipped/deselected/xfailed/xpassed equal baseline;
- historical failed stays zero;
- total passed equals baseline passed plus number of expected new nodes.

Historical test disappearance, extra deselection or skip behavior drift fails.

### 10.3 FV3 closed side-effect/import/call-site allowlist

AST inspection applies only to production Evidence-DAG modules and scripts/stage-b-evidence-dag.py.

Exact allowed process-launch leaves:

- macos_stage_b_evidence_git.py::_run_git — Git only;
- macos_stage_b_evidence_boundary.py::_run_stage_b_build_process — /bin/bash plus repository-resolved scripts/stage-b-build-app.sh only;
- macos_stage_b_evidence_s8.py::_run_codesign_entitlements — /usr/bin/codesign -d --entitlements :- plus private subject only.

Everything else is denied.

Scanner resolves direct and aliased imports/calls and rejects subprocess launches outside those leaves, shell=True, os.system, os.popen, os.spawn families, os.exec families, socket/network calls, HTTP/client imports, pip/Homebrew install argv and host-wide traversal APIs outside the declared bounded filesystem adapter.

Shell is inspected separately by §8.10.

### 10.4 FV4 runtime-claim honesty

Receipt must retain PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED and GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE and must state NO for profile-freeze measurement, venv provisioning, dependency install, build/sign, Generation B, live Stage B, provider/model activity and protected media.

### 10.5 FV5 changed-path allowlist

Only Task 1–16 write paths in §11 are permitted relative to implementation base.

### 10.6 FV6 protected surfaces

Require exact Revision-18 spec/ruling/owner blobs, exact historical v1/v2 plan blobs, exact approved v3 blob and no diff to protected C²/Stage-B contracts, historical conftest, historical tests/schemas, worker/controller or macos/stage_b.

### 10.7 FV7 shell syntax

bash -n scripts/stage-b-build-app.sh returns zero. No build/sign execution occurs.

### 10.8 FV8 complete interface shape

Import evidence_dag_interface_manifest.py and compare function names, parameter names/order/annotation strings, return annotations, dataclass fields/order/types, dataclass frozen status, enum exact values, EvidenceDagError, N4a five fields, M1R signature, P19/P20, Tier-1, Git, snapshots, opaque handles, seal, S8, result and package.

Any missing, extra or mismatch fails.


## 11. Exclusive writer ownership

| Task | Exclusive write paths |
|---|---|
| 1 | src/gate0/feasibility/macos_stage_b_evidence_constants.py; tests/gate0/unit/test_evidence_constants.py; tests/gate0/unit/evidence_dag_fixtures.py; tests/gate0/unit/evidence_dag_interface_manifest.py |
| 2 | src/gate0/feasibility/macos_stage_b_evidence_macho.py; tests/gate0/unit/test_evidence_macho.py |
| 3 | src/gate0/feasibility/macos_stage_b_evidence_runtime.py; tests/gate0/unit/test_evidence_runtime.py |
| 4 | src/gate0/feasibility/macos_stage_b_evidence_git.py; tests/gate0/unit/test_evidence_git.py |
| 5 | src/gate0/feasibility/macos_stage_b_evidence_authority.py; tests/gate0/unit/test_evidence_authority.py |
| 6 | src/gate0/feasibility/macos_stage_b_evidence_snapshot.py; tests/gate0/unit/test_evidence_snapshot.py |
| 7 | src/gate0/feasibility/macos_stage_b_evidence_anchor.py; tests/gate0/unit/test_evidence_anchor.py |
| 8 | src/gate0/feasibility/macos_stage_b_evidence_boundary.py; tests/gate0/unit/test_evidence_boundary.py; tests/gate0/unit/evidence_dag_oracle_manifest.py |
| 9 | src/gate0/feasibility/macos_stage_b_evidence_projection.py; src/gate0/feasibility/macos_stage_b_evidence_seal.py; tests/gate0/unit/test_evidence_projection.py; tests/gate0/unit/test_evidence_seal.py |
| 10 | src/gate0/feasibility/macos_stage_b_evidence_s8.py; tests/gate0/unit/test_evidence_s8.py |
| 11 | src/gate0/feasibility/macos_stage_b_evidence_references.py; src/gate0/feasibility/macos_stage_b_evidence_retention.py; tests/gate0/unit/test_evidence_references.py; tests/gate0/unit/test_evidence_retention.py |
| 12 | src/gate0/feasibility/macos_stage_b_evidence_results.py; src/gate0/feasibility/macos_stage_b_evidence_package.py; tests/gate0/unit/test_evidence_results.py; tests/gate0/unit/test_evidence_package.py |
| 13 | src/gate0/feasibility/macos_stage_b_evidence_gate.py; tests/gate0/unit/test_evidence_gate.py; tests/gate0/unit/test_evidence_adversarial.py; tests/gate0/unit/evidence_dag_adversarial_cases.py |
| 14 | src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py; scripts/stage-b-evidence-dag.py; tests/gate0/unit/test_evidence_orchestrator.py; tests/gate0/unit/test_stage_b_evidence_dag_cli.py |
| 15 | scripts/stage-b-build-app.sh; tests/gate0/unit/test_stage_b_evidence_build_boundary.py; .gitignore |
| 16 | docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md |

tests/gate0/conftest.py is not a write path.

## 12. Implementation tasks

Every behavior task uses test-driven development. No task may skip its RED observation.

### Task 1 — shared contracts, fixtures and static manifests

Files: exactly Task-1 paths in §11.

Dependencies: none.

Concrete RED content:

~~~python
def test_rev18_closed_enum_and_failure_sets():
    assert tuple(x.value for x in EvidenceFailureCode)==EXPECTED_29_FAILURE_CODES
    assert tuple(x.value for x in NativeCandidateClassification)==(
        "NON_NATIVE","UNSUPPORTED_MACHO_CANDIDATE","NATIVE_MEMBER",
    )
    assert tuple(x.value for x in ReferenceClass)==(
        "PATH_REFERENCE","FILE_BLOB_REFERENCE",
        "COMMIT_OBJECT_REFERENCE","AUTHORITY_DESIGN_RECORD_REFERENCE",
    )
    assert tuple(x.value for x in RetentionMode)==(
        "RETAINED_OBJECT","RETAINED_SEAL_TIME_MEASUREMENT_ONLY",
    )

def test_fixture_prefix_and_historical_name_are_disjoint():
    assert EXPORTED_FIXTURE_NAMES
    assert all(x.startswith("evidence_dag_") for x in EXPORTED_FIXTURE_NAMES)
    assert "verifier_identity" not in EXPORTED_FIXTURE_NAMES

def test_static_interface_manifest_is_unique_and_complete():
    assert EXPECTED_INTERFACES
    assert len({(x.module,x.name) for x in EXPECTED_INTERFACES})==len(EXPECTED_INTERFACES)
    assert EXPECTED_ENUM_VALUES
    assert EXPECTED_DATACLASSES
    assert EXPECTED_NEW_TEST_NODE_IDS
~~~

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_constants.py -q
~~~

Expected RED reason: import failure because macos_stage_b_evidence_constants and the new test-owned helper/manifest modules do not exist.

Minimal implementation:

- create every §5 enum/dataclass/type;
- copy literal Revision-18 8/54/43 tables and constants into the shared module;
- create evidence_dag_fixtures.py with every §7 helper/fixture using local imports where later production modules are not yet available;
- create one static expected-interface manifest with exact shapes;
- create complete expected new pytest node-id inventory, including deterministic parameter ids for RR18-2-N01, 21 stable-census cases, structure families, 21 Tier-1 rows and REV18-ADV-001 through REV18-ADV-316;
- do not edit tests/gate0/conftest.py.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_constants.py -q
~~~

Expected GREEN result: all Task-1 tests pass.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_constants.py tests/gate0/unit/test_evidence_constants.py tests/gate0/unit/evidence_dag_fixtures.py tests/gate0/unit/evidence_dag_interface_manifest.py
git commit -m "feat(gate0): add Revision-18 evidence contracts"
~~~

### Task 2 — project-owned Mach-O parser and structural fixture families

Files: Task-2 paths in §11.

Dependencies: Task 1.

Concrete RED content:

~~~python
def test_header64_exact_layout():
    image=make_thin_arm64(ncmds=0,commands=b"")
    parsed=MACHO_NATIVE_CONTAINER_PARSE_V1(image)
    assert parsed.header.magic==0xFEEDFACF
    assert parsed.selected_slice_length==32

@pytest.mark.parametrize("command_value",ACCEPTED_COMMAND_VALUES)
def test_every_accepted_command_has_executable_minimal_fixture(command_value):
    observed=exercise_command_fixture(build_minimal_command_fixture(command_value))
    assert observed.accepted is True

@pytest.mark.parametrize("command_value",REJECTED_COMMAND_VALUES)
def test_every_rejected_numeric_policy_row_fails(command_value):
    with pytest.raises(EvidenceDagError) as exc:
        exercise_command_fixture(struct.pack("<II",command_value,8))
    assert exc.value.code is EvidenceFailureCode.DEPENDENCY_INVENTORY_DERIVATION_INVALID
~~~

For every one of the 43 accepted structural rows, define deterministic parameter ids VALID, UNDERSIZED, FORMULA_OR_TRAILING and NONZERO_RESERVED_OR_PADDING when the normative row contains required zero bytes. Each case invokes production parser and checks the exact accepted disposition or exact P25 failure.

FAT cases are separate deterministic nodes for metadata truncation, zero size, mathematical bounds, overlap, alignment, FAT64 reserved, selected inner/outer mismatch, opaque non-selected payload, gaps and trailing bytes.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_macho.py -q
~~~

Expected RED reason: macos_stage_b_evidence_macho import failure.

Minimal implementation: explicit bytes-only mathematical-integer parser matching Revision-18 container, Header64, 54 numeric and 43 structural rows. No external parser, otool, /usr/bin/file or host inspection.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_macho.py -q
~~~

Expected GREEN result: all Task-2 nodes pass.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_macho.py tests/gate0/unit/test_evidence_macho.py
git commit -m "feat(gate0): add closed Mach-O parser"
~~~

### Task 3 — M1R wrapper, path resolver, stable census and native manifest

Files: Task-3 paths.

Dependencies: Tasks 1,2.

Concrete RED content:

~~~python
@pytest.mark.parametrize("payload",[b"",b"x",b"xy",b"xyz"],ids=["0","1","2","3"])
def test_rr18_2_n01_short_bytes_never_enter_parser(monkeypatch,payload):
    calls=0
    def forbidden(data:bytes):
        nonlocal calls
        calls+=1
        raise AssertionError
    monkeypatch.setattr(runtime,"MACHO_NATIVE_CONTAINER_PARSE_V1",forbidden)
    assert runtime.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(payload) is NativeCandidateClassification.NON_NATIVE
    assert calls==0

def test_competing_hop_limit_precedes_repeat():
    fs=competing_hop_cycle_fs()
    result=canonicalize_path_v1(fs.start,fs=fs)
    assert result.family is CanonicalizationTerminalFamily.CANONICALIZATION_FAILURE
    assert result.reason is CanonicalizationFailureReason.CANONICALIZATION_FAILURE_HOP_LIMIT
    assert result.symlink_hops==32
    assert fs.expansion_count==32
~~~

The same RED file executes every §8.2 resolver case and every 21-case row of §8.3 by exact test name. Native serialization nodes assert exact bytes, no terminal separator/newline, duplicate refusal, traversal-order invariance and all three overflow surfaces.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_runtime.py -q
~~~

Expected RED reason: runtime evidence module import failure.

Minimal implementation:

- production classifier has one bytes parameter only;
- listed supported magic invokes only fixed MACHO_NATIVE_CONTAINER_PARSE_V1;
- implement project-owned 32-hop resolver with exact precedence;
- exhaustive lstat-first two-root Census A/B;
- same classifier in both passes;
- Census-A first native bytes own parsing/digest/materialization;
- exact namespace equality/classification/native-digest stability;
- no census/path/raw-link state serialized durably;
- exact native-manifest serialization.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_runtime.py -q
~~~

Expected GREEN result: all Task-3 tests pass, including four RR18-2-N01 nodes and 21 named stable-census cases.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_runtime.py tests/gate0/unit/test_evidence_runtime.py
git commit -m "feat(gate0): add M1R stable runtime closure"
~~~

### Task 4 — bounded Git object plumbing

Files: Task-4 paths.

Dependencies: Task 1.

Concrete RED content:

~~~python
def test_blob_read_uses_committed_object_not_worktree(evidence_dag_tmp_git_repo):
    commit=evidence_dag_tmp_git_repo.commit_file("x.txt",b"committed")
    evidence_dag_tmp_git_repo.write_worktree("x.txt",b"mutated")
    assert read_blob_at(commit,"x.txt")==b"committed"

def test_generation_identity_enumeration_is_distinct(evidence_dag_tmp_git_repo):
    head=evidence_dag_tmp_git_repo.commit_s10_generation_ids(("g1","g1","g2"))
    assert reachable_committed_generation_identities(head)==("g1","g2")
~~~

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_git.py -q
~~~

Expected RED reason: Git evidence module import failure.

Minimal implementation: exact §5.6 Git signatures; one private _run_git leaf; argv arrays; shell=False; capture_output=True; object type/ancestry/additive-diff/reachable-generation semantics derive from exit status and exact machine-readable output, not localized human text.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_git.py -q
~~~

Expected GREEN result: all Task-4 tests pass.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_git.py tests/gate0/unit/test_evidence_git.py
git commit -m "feat(gate0): add evidence Git plumbing"
~~~

### Task 5 — verifier authority, exact P2 and S3/S4 coherence

Files: Task-5 paths.

Dependencies: Tasks 1,4.

Concrete RED content:

~~~python
@pytest.mark.parametrize("field",(
    "base_controller_commit","applicable_spec_blob","applicable_plan_blob","generation_ordinal",
))
def test_generation_identity_mutates_with_each_normative_input(authority,field):
    baseline=derive_generation_identity(authority)
    value=getattr(authority,field)
    replacement=value+1 if field=="generation_ordinal" else mutate_lower_hex(value)
    assert derive_generation_identity(replace(authority,**{field:replacement}))!=baseline

@pytest.mark.parametrize("case",P2_INVALID_CASES)
def test_p2_invalid_preconditions_fail_before_hash(monkeypatch,case):
    calls=0
    def forbidden(payload:bytes)->str:
        nonlocal calls
        calls+=1
        raise AssertionError
    monkeypatch.setattr(authority_mod,"_sha256_generation_identity_payload",forbidden)
    with pytest.raises(EvidenceDagError) as exc:
        derive_generation_identity(case.authority)
    assert exc.value.code is EvidenceFailureCode.GENERATION_IDENTITY_COLLISION
    assert calls==0
~~~

P2_INVALID_CASES is exactly §8.1: empty, uppercase, non-hex, wrong length, encoded length > u16, ordinal 0, negative, non-integer, 2**64 and larger than u64.

Additional RED nodes:

- applicable plan blob comes only from fixed path docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md at controller commit;
- ordinal equals distinct reachable committed identities + 1;
- candidate committed-identity reuse rejected;
- every S3 authority echo mutated independently;
- S4 NOT_OBSERVED exact key set;
- synthetic future MEASURED_AND_OWNER_PINNED exact key set;
- missing, extra, duplicate, alias, wrong-type and independently conflicting S4 values fail P25.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_authority.py -q
~~~

Expected RED reason: authority module import failure.

Minimal implementation: preserve v2 H byte-for-byte; derive Git values only through Task 4; no producer echo defines a tuple member; malformed P2 input is rejected before hashing; P19 future-controller separation remains intact.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_authority.py -q
~~~

Expected GREEN result: all Task-5 tests pass.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_authority.py tests/gate0/unit/test_evidence_authority.py
git commit -m "feat(gate0): add verifier authority and P2 identity"
~~~

### Task 6 — canonical S1/S2/S3/S4 snapshots and dependency closure

Files: Task-6 paths.

Dependencies: Tasks 2,3,4,5.

Concrete RED content:

~~~python
def test_producer_dependency_lists_do_not_define_s1(evidence_dag_snapshot):
    producer=replace(
        evidence_dag_snapshot.producer_inputs,
        argv=("--tool-dependency=/attacker/tool","--python-dependency=/attacker/python"),
    )
    result=derive_frozen_snapshots(evidence_dag_snapshot.verifier_inputs,producer)
    assert b"/attacker/tool" not in result.s1.data
    assert b"/attacker/python" not in result.s1.data

def test_census_a_first_bytes_drive_parse_digest_materialization(evidence_dag_snapshot):
    derive_frozen_snapshots(evidence_dag_snapshot.verifier_inputs,evidence_dag_snapshot.producer_inputs)
    assert evidence_dag_snapshot.mutable_native_source.read_count==1
~~~

Additional RED nodes prove context-sensitive fixed point, Domain P/H/system, empty optional registry, family/order determinism, P24 execution_mode/target_safety reference acceptance and no target-safety predicate resurrection.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_snapshot.py -q
~~~

Expected RED reason: snapshot module import failure.

Minimal implementation:

- deterministic context-sensitive fixed point;
- one immutable byte image per admitted source;
- same-byte materialization;
- verifier-derived dependency inventory;
- private production host-observation call sites named exactly:
  _derive_dependency_inventory_from_host(verifier_inputs)->tuple[DependencyInventoryEntry,...]
  _read_host_native_image(path)->bytes
- render_s2_from_s1 accepts the exact FrozenArtifact S1 and returns FrozenArtifact S2.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_snapshot.py -q
~~~

Expected GREEN result: all Task-6 tests pass.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_snapshot.py tests/gate0/unit/test_evidence_snapshot.py
git commit -m "feat(gate0): add verifier frozen snapshots"
~~~

### Task 7 — S7 exact anchor

Files: Task-7 paths.

Dependencies: Tasks 4,6.

Concrete RED content:

~~~python
def test_s7_exact_set_parent_and_reread(evidence_dag_s7_anchor):
    assert len(evidence_dag_s7_anchor.anchored)==4
    assert {x.repository_path for x in evidence_dag_s7_anchor.anchored}=={
        "S1.json","S2.plist","S3.json","S4.json",
    }

@pytest.mark.parametrize("mutation",["missing","extra","changed","wrong_parent"])
def test_anchor_mutations_fail(mutation):
    result=anchor_mutation_fixture(mutation)
    assert result.passed is False
~~~

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_anchor.py -q
~~~

Expected RED reason: anchor module import failure.

Minimal implementation: exact S7 parent and closed S1/S2/S3/S4 set; each artifact role exactly once; re-read committed objects before success; wrong parent/role/missing/extra/changed fail.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_anchor.py -q
~~~

Expected GREEN result: all Task-7 tests pass.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_anchor.py tests/gate0/unit/test_evidence_anchor.py
git commit -m "feat(gate0): add exact S7 anchor"
~~~

### Task 8 — N4a origin boundary, opaque handles, path/env safety and A/B/C oracle proof

Files: Task-8 paths.

Dependencies: Tasks 1,6.

Concrete RED content:

~~~python
def test_n4a_retained_primitive_exactly_five_fields():
    assert tuple(f.name for f in fields(N4ABoundaryPrimitive))==(
        "format","renderer_input_sha256","renderer_input_octets",
        "signer_entitlements_sha256","signer_entitlements_octets",
    )

def test_same_s1_renderer_s2_signer_object_chain(monkeypatch,evidence_dag_frozen_s1,
                                                 evidence_dag_frozen_s2,evidence_dag_build_context):
    seen={}
    real_render=boundary.render_s2_from_s1
    def render(s1):
        seen["renderer_s1"]=s1
        produced=real_render(s1)
        seen["produced_s2"]=produced
        return produced
    def leaf(s2,build_context,private_s2_file,env):
        seen["signer_s2"]=s2
        seen["env"]=dict(env)
        build_context.sealed_destination.application_path.mkdir(parents=True)
        return subprocess.CompletedProcess(("/bin/bash","scripts/stage-b-build-app.sh"),0,b"",b"")
    monkeypatch.setattr(boundary,"render_s2_from_s1",render)
    monkeypatch.setattr(boundary,"_run_stage_b_build_process",leaf)
    result=measure_and_handoff_n4a(
        evidence_dag_frozen_s1,evidence_dag_frozen_s2,evidence_dag_build_context
    )
    assert seen["renderer_s1"] is evidence_dag_frozen_s1
    assert seen["signer_s2"] is seen["produced_s2"]
    assert result.renderer_output_s2 is seen["produced_s2"]
~~~

Required negative groups:

- wrong S1 role;
- wrong S2 role;
- equal-value substituted S1 object where exact anchored identity is required;
- renderer-produced S2 differs from anchored S2;
- unrelated/equal-value caller S2 cannot replace renderer output;
- exact-type hand-constructed sealed destination, signing identity and build context with invalid guard;
- wrong-generation/stale/copied capability before N4b;
- hostile inherited environment values absent from exact leaf env;
- scratch-root symlink;
- private-S2 symlink replacement;
- destination symlink;
- path escape;
- replacement between verification/use synthetic checkpoints;
- every A01–A07, B01–B16 and C01–C07 oracle-inspection manifest record;
- explicit measurer parameter, setter and registry attacks.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_boundary.py -q
~~~

Expected RED reason: boundary module import failure.

Minimal implementation:

- module-private verifier factory guard and active-generation registry;
- exact same-object S1/S2 continuity;
- fixed private measurement and process leaves;
- environment originates from empty mapping and adds only the seven §8.5 variables;
- generation-bound path invariants and explicit replacement checks;
- no raw producer/caller destination or app path;
- no post-return branch on test/oracle/measurer identity;
- oracle inspection executable manifest.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_boundary.py -q
~~~

Expected GREEN result: all Task-8 tests pass; no Swift or codesign process executes.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_boundary.py tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/evidence_dag_oracle_manifest.py
git commit -m "feat(gate0): add N4a verifier boundary"
~~~


### Task 9 — privacy projection and S9 seal

Files: Task-9 paths.

Dependencies: Tasks 2,4,7,8.

Concrete RED content:

~~~python
def test_n4b_parent_and_additive_projection(evidence_dag_s7_anchor,evidence_dag_n4a_result):
    seal=seal_n4b(evidence_dag_s7_anchor,evidence_dag_n4a_result.seal_capability)
    assert commit_parent(seal.commit_sha)==evidence_dag_s7_anchor.commit_sha

def test_requirements_and_cms_are_elided_with_only_lawful_digests(evidence_dag_signed_image):
    projection=project_signed_image(evidence_dag_signed_image)
    assert projection.requirements_bytes is None
    assert projection.cms_bytes is None
    assert projection.special_slot_state[-4]==bytes(32)
    assert projection.special_slot_state[-6]==bytes(32)
~~~

Additional RED nodes:

- first fresh seal capability succeeds once;
- duplicate/current copy, second use and stale duplicate fail before B;
- exact projection paths only;
- Requirements and CMS bytes absent, their exact two digest measurements retained;
- −4 and −6 all-zero structural state outside P20;
- each prohibited declared/textual personal class rejected;
- CodeDirectory team identifier treated truthfully as structural residual, never falsely claimed absent;
- B tree contains no B self SHA/tree identity.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py -q
~~~

Expected RED reason: projection/seal module imports fail.

Minimal implementation: exact Revision-18 privacy-reduced projection, single-use N4b capability, B parent S7, exact five-field primitive serialization, P12/P13 enforcement and no complete-app retention.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py -q
~~~

Expected GREEN result: all Task-9 tests pass.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_projection.py src/gate0/feasibility/macos_stage_b_evidence_seal.py tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py
git commit -m "feat(gate0): add privacy-reduced S9 seal"
~~~

### Task 10 — positive N5 exact-S8 extraction and type-strict policy

Files: Task-10 paths.

Dependencies: Tasks 6,8,9.

Concrete RED content:

~~~python
def test_n5_positive_exact_bytes(monkeypatch,evidence_dag_n4a_result):
    exact=b"<?xml version='1.0'?><plist><dict/></plist>\n"
    calls=0
    def leaf(application):
        nonlocal calls
        calls+=1
        return subprocess.CompletedProcess(
            ("/usr/bin/codesign","-d","--entitlements",":-",str(application._subject_path)),
            0,exact,b"",
        )
    monkeypatch.setattr(s8mod,"_run_codesign_entitlements",leaf)
    assert extract_s8_from_n4a_application(
        evidence_dag_n4a_result.transient_application
    )==exact
    assert calls==1
~~~

Exact-type negative table:

| Case | Required result |
|---|---|
| wrong generation | SIGNED_BYTES_NOT_VERIFIER_DERIVED; leaf count 0 |
| stale lifecycle | SIGNED_BYTES_NOT_VERIFIER_DERIVED; leaf count 0 |
| already consumed | SIGNED_BYTES_NOT_VERIFIER_DERIVED; leaf count 0 |
| replayed copy | SIGNED_BYTES_NOT_VERIFIER_DERIVED; leaf count 0 |
| hand-constructed exact type without lawful guard | SIGNED_BYTES_NOT_VERIFIER_DERIVED; leaf count 0 |
| substituted private subject | SIGNED_BYTES_NOT_VERIFIER_DERIVED; leaf count 0 |
| commit-B path encoded as subject | SIGNED_BYTES_NOT_VERIFIER_DERIVED; leaf count 0 |

Additional RED nodes:

- extractor signature exactly one parameter named application;
- wrong Python type refused but not counted as forgery proof;
- fixed private leaf argv exactly /usr/bin/codesign -d --entitlements :- PRIVATE_SUBJECT;
- CLI cannot select app/bundle path;
- stdout retained byte-for-byte with no decode/trim/re-serialization;
- parsed exact S8 equals parsed retained embedded entitlement payload;
- Boolean true differs from integer 1;
- arrays differ from scalars;
- string/non-string mismatch fails;
- exact renderer-defined array order;
- missing key, extra key and path widening fail;
- each of four prohibited network entitlement keys fails.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_s8.py -q
~~~

Expected RED reason: S8 module import failure.

Minimal implementation: validate verifier-owned handle provenance before private leaf; fixed codesign extraction subject from handle only; exact stdout retention; expected policy reconstructed only from exact S1 and frozen renderer/schema semantics.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_s8.py -q
~~~

Expected GREEN result: all Task-10 tests pass; real codesign never executes.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_s8.py tests/gate0/unit/test_evidence_s8.py
git commit -m "feat(gate0): add verifier-owned N5 S8 extraction"
~~~

### Task 11 — P19 four reference arms and P20 closed two-mode retention

Files: Task-11 paths.

Dependencies: Tasks 4,5,9,10.

Concrete RED content:

~~~python
@pytest.mark.parametrize("reference_class",list(ReferenceClass))
def test_each_p19_class_resolves_exactly_one_arm(reference_class):
    reference,context,arm=build_reference_case(reference_class)
    result=resolve_p19_reference(reference,context)
    assert result.passed is True
    assert result.resolved_arm==arm

def test_p20_closed_constant_exact_members():
    assert MEASUREMENT_ONLY_DIGEST_KEYS==frozenset({
        "requirements_blob_sha256","cms_signature_blob_sha256",
    })

def test_foreign_digest_cannot_be_mode_b(evidence_dag_retention):
    assignment=assign_p20_retention(
        evidence_dag_retention.foreign_digest_value,
        evidence_dag_retention.context,
    )
    evaluation=evaluate_p20_retention(assignment,evidence_dag_retention.context)
    assert evaluation.passed is False
    assert evaluation.failure_code is EvidenceFailureCode.EVIDENCE_NOT_RETAINED
~~~

Additional RED nodes:

- P19 arm d substitutes reviewer/sibling/later refs and fails;
- each arm-d tuple component independently falsified;
- exact authority bytes/decision id/P17 digest checked;
- RetentionContext has no measurement-only key set field;
- caller/config/artifact attempts to inject a third/foreign key have no production input surface;
- Mode B requires closed membership, P12 lawful elision and proven absent preimage;
- retained preimage forces Mode A;
- −4/−6 structural state never enters RecordedEvidenceValue;
- P20 has exactly two modes.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_references.py tests/gate0/unit/test_evidence_retention.py -q
~~~

Expected RED reason: reference/retention module imports fail.

Minimal implementation: exact four P19 classes/arms and module-owned immutable two-member MEASUREMENT_ONLY_DIGEST_KEYS. No caller/context/config selector exists.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_references.py tests/gate0/unit/test_evidence_retention.py -q
~~~

Expected GREEN result: all Task-11 tests pass.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_references.py src/gate0/feasibility/macos_stage_b_evidence_retention.py tests/gate0/unit/test_evidence_references.py tests/gate0/unit/test_evidence_retention.py
git commit -m "feat(gate0): add P19 P20 closure"
~~~

### Task 12 — result serializers, reproducibility and S13 package

Files: Task-12 paths.

Dependencies: Tasks 1,7,10,11.

Concrete RED content:

~~~python
def test_s11_serializes_supplied_gate_result_without_evaluating(evidence_dag_result_builder):
    synthetic=Tier1GateResult(
        Tier1Phase.GENERATION_REASSERTION,
        False,
        (Tier1RowResult(
            19,Tier1RowKind.AGGREGATE,("P22",),False,
            EvidenceFailureCode.GENERATION_B_TIER1_GATE_UNMET,
        ),),
    )
    record=json.loads(
        serialize_s11(evidence_dag_result_builder.s11_inputs,synthetic).decode("utf-8")
    )
    assert record["tier1_gate_state"]=="FAIL"

def test_s10_before_s12_is_refused(evidence_dag_result_builder):
    with pytest.raises(EvidenceDagError) as exc:
        evidence_dag_result_builder.create_s10_before_s12()
    assert exc.value.code is EvidenceFailureCode.RESULT_MANIFEST_NOT_FINAL
~~~

Additional RED nodes:

- S11 records supplied actual typed gate state and no hidden evaluator;
- exact S11 before S12 before S10 order;
- S10 excludes itself and S13 commit SHA;
- P17 exact decision id and exact authority byte digest;
- S13 parent S9;
- S13 adds exact S8/S11/S12/S10;
- MDRT empty for S7..S9, S9..S13 and S7..S13;
- every pre-existing S7/S9 path byte-identical in S13.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_results.py tests/gate0/unit/test_evidence_package.py -q
~~~

Expected RED reason: result/package module imports fail.

Minimal implementation: serializers accept already-computed Task-1 Tier1GateResult; no Task-13 evaluator dependency; exact result order, self-exclusion and additive package contract.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_results.py tests/gate0/unit/test_evidence_package.py -q
~~~

Expected GREEN result: all Task-12 tests pass.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_results.py src/gate0/feasibility/macos_stage_b_evidence_package.py tests/gate0/unit/test_evidence_results.py tests/gate0/unit/test_evidence_package.py
git commit -m "feat(gate0): add result and package artifacts"
~~~

### Task 13 — 21-row Tier-1 gate, production-call-site row 21 and 316 behavior descriptors

Files: Task-13 paths.

Dependencies: Tasks 1 through 12.

Concrete RED content:

~~~python
def test_tier1_shape_is_exact():
    assert len(TIER1_ROW_DEFINITIONS)==21
    assert all(x.kind is Tier1RowKind.CAPABILITY for x in TIER1_ROW_DEFINITIONS[:18])
    assert TIER1_ROW_DEFINITIONS[18].kind is Tier1RowKind.AGGREGATE
    assert TIER1_ROW_DEFINITIONS[19].kind is Tier1RowKind.CLOSURE
    assert TIER1_ROW_DEFINITIONS[20].kind is Tier1RowKind.REVERIFICATION
    assert TIER1_ROW_DEFINITIONS[20].predicate_ids==()

def test_tier1_row21_retained_evidence_reverification_only(
    monkeypatch,evidence_dag_retained_row21
):
    calls=0
    def forbidden(*args,**kwargs):
        nonlocal calls
        calls+=1
        raise AssertionError("row21 forbidden production call site invoked")
    monkeypatch.setattr(snapshot,"_derive_dependency_inventory_from_host",forbidden)
    monkeypatch.setattr(runtime,"capture_stable_census",forbidden)
    monkeypatch.setattr(snapshot,"_read_host_native_image",forbidden)
    monkeypatch.setattr(boundary,"invoke_stage_b_build_app",forbidden)
    monkeypatch.setattr(s8mod,"_run_codesign_entitlements",forbidden)
    result=evaluate_row21_retained_reverification(evidence_dag_retained_row21)
    assert result.passed is True
    assert calls==0
~~~

316-row RED:

~~~python
@pytest.mark.parametrize(
    "normative_row",NORMATIVE_ADVERSARIAL_ROWS,ids=lambda row:row.row_id
)
def test_every_rev18_adversarial_row_executes_governing_behavior(normative_row):
    descriptor=descriptor_for(normative_row)
    observation=execute_descriptor(descriptor)
    assert observation.executor_id==descriptor.executor_id
    assert observation.fixture_builder_id==descriptor.fixture_builder_id
    assert observation.mutation_action_id==descriptor.mutation_action_id
    assert observation.observed_kind is descriptor.expected_kind
    assert observation.observed_failure_code is descriptor.expected_failure_code
~~~

Mapping meta-tests require:

- normative rows == 316;
- descriptors == 316;
- ids exactly REV18-ADV-001 through REV18-ADV-316;
- no duplicate/unmapped/extraneous descriptor;
- no empty executor/builder/action/outcome;
- no no-op executor or unconditional PASS;
- executor consumes fixture_builder_id, mutation_action_id and expected outcome;
- changing action id changes behavior or fails descriptor validation;
- each executor ultimately invokes the governing production callable.

Also implement every named Tier-1 row from §9, row 19 phase-aware conjunction over rows 1–18 and row 20 P23 self-excluding predicate coverage.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_gate.py tests/gate0/unit/test_evidence_adversarial.py -q
~~~

Expected RED reason: gate/adversarial imports fail.

Minimal implementation: table-driven 21-row evaluators; row 21 repository-only path; immutable spec parser bound to exact spec blob; complete descriptor registry and behavior dispatcher; no family-sampling shortcut.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_gate.py tests/gate0/unit/test_evidence_adversarial.py -q
~~~

Expected GREEN result: all Task-13 tests pass and exactly 316 adversarial parameter identities execute.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_gate.py tests/gate0/unit/test_evidence_gate.py tests/gate0/unit/test_evidence_adversarial.py tests/gate0/unit/evidence_dag_adversarial_cases.py
git commit -m "feat(gate0): add complete Tier-1 gate"
~~~

### Task 14 — orchestrator and non-live CLI

Files: Task-14 paths.

Dependencies: Tasks 7,8,9,10,11,12,13.

Concrete RED content:

~~~python
def test_orchestrator_records_exact_actual_gate_result(evidence_dag_orchestrator):
    gate=evidence_dag_orchestrator.evaluate_generation_gate()
    s11=evidence_dag_orchestrator.serialize_s11_with(gate)
    assert json.loads(s11)["tier1_gate_state"]==("PASS" if gate.passed else "FAIL")

def test_cli_has_no_n5_subject_retargeting_argument(evidence_dag_cli_parser):
    options={o for a in evidence_dag_cli_parser._actions for o in a.option_strings}
    assert options.isdisjoint({"--app","--bundle","--signed-app","--app-path","--bundle-path"})
~~~

Additional RED nodes reject N4b before N4a, N6 before N5, N7 before S10 and every Generation-B entry while baseline is NOT_OBSERVED.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_orchestrator.py tests/gate0/unit/test_stage_b_evidence_dag_cli.py -q
~~~

Expected RED reason: orchestrator/CLI imports fail.

Minimal implementation: orchestrator sequences typed outputs and passes exact Task-13 Tier1GateResult to Task-12 serializer. CLI provides only static-check, tier1-preentry and verify-package; it has no build/sign/live/Generation-B command and no N5 subject selector.

GREEN command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_orchestrator.py tests/gate0/unit/test_stage_b_evidence_dag_cli.py -q
~~~

Expected GREEN result: all Task-14 tests pass.

Exact commit:

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py scripts/stage-b-evidence-dag.py tests/gate0/unit/test_evidence_orchestrator.py tests/gate0/unit/test_stage_b_evidence_dag_cli.py
git commit -m "feat(gate0): add evidence DAG orchestration"
~~~

### Task 15 — static shell boundary and unconditional scratch ignore

Files: Task-15 paths.

Dependencies: Tasks 8,14.

No test executes the shell script, Swift or codesign.

Concrete RED content:

~~~python
def test_shell_contract_exact(evidence_dag_script_text):
    contract=parse_stage_b_shell_contract(evidence_dag_script_text)
    assert set(contract.required_nonempty_variables)=={
        "GATE0_STAGE_B_FROZEN_S2",
        "GATE0_STAGE_B_SEALED_DESTINATION",
        "STAGE_B_SIGN_IDENTITY",
    }
    codesign=next(
        c for c in contract.commands
        if "/usr/bin/codesign" in c.argv_tokens and "--sign" in c.argv_tokens
    )
    assert "$STAGE_B_SIGN_IDENTITY" in codesign.argv_tokens
    assert "$GATE0_STAGE_B_FROZEN_S2" in codesign.argv_tokens
    assert "$GATE0_STAGE_B_SEALED_DESTINATION" in codesign.argv_tokens

def test_shell_forbidden_fallbacks_absent(evidence_dag_script_text):
    contract=parse_stage_b_shell_contract(evidence_dag_script_text)
    assert set(contract.referenced_variables).isdisjoint({
        "STAGE_B_DISCOVERY","STAGE_B_ENTITLEMENTS",
        "STAGE_B_OUTPUT_ROOT","STAGE_B_BUILD_ROOT",
    })
~~~

Additional RED nodes:

- each required variable has an explicit non-empty guard;
- frozen-S2 variable is actual codesign entitlement argument;
- sealed destination is actual build/copy destination and codesign subject;
- signing identity is actual codesign identity;
- discovery/render commands absent;
- no codesign entitlement extraction in shell;
- no designated-requirement scratch emission;
- no alternate output/app path;
- .stage-b-build/ exists exactly in root .gitignore.

RED command:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_stage_b_evidence_build_boundary.py -q
~~~

Expected RED reason: the frozen-base shell re-runs discovery/rendering, uses historical fallback variables, does its own N5-style extraction/requirement capture and lacks the new exact static contract.

Minimal implementation:

- require only the three verifier variables above;
- remove historical discovery/render/output fallback inputs;
- use frozen S2 as actual codesign entitlements file;
- use sealed destination as only application destination/subject;
- use verifier signing identity as actual sign identity;
- keep build/sign/verify commands but do not perform N5 extraction in shell;
- use absolute system executable paths where practical;
- add exactly .stage-b-build/ to root .gitignore.

GREEN commands:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_stage_b_evidence_build_boundary.py -q
bash -n scripts/stage-b-build-app.sh
~~~

Expected GREEN result: static unit test passes and bash -n exits zero; no build/sign process executes.

Exact commit:

~~~bash
git add scripts/stage-b-build-app.sh tests/gate0/unit/test_stage_b_evidence_build_boundary.py .gitignore
git commit -m "refactor(gate0): bind static Stage-B build boundary"
~~~

### Task 16 — full verification, independent code review and implementation receipt

File: Task-16 path.

Dependencies: Tasks 14,15.

This task runs only under separate implementation authorization.

#### FV1 — exact new collection / zero-skip proof

Run collect-only over all 20 new test files and save .git/g0-rev18-new.collect.txt. Run the same list with -q -ra and save .git/g0-rev18-new.run.txt. A Python parser imports EXPECTED_NEW_TEST_NODE_IDS from tests/gate0/unit/evidence_dag_interface_manifest.py and requires exact sorted collection equality.

The run parser requires exit zero and summary counts:

failed=0
skipped=0
xfailed=0
xpassed=0

This is a machine proof, not pytest-exit-only acceptance.

#### FV2 — full baseline-equivalence proof

Run full tests/gate0 collect-only and full -q -ra. Parse with the exact §4 count parser.

Require exact current node-id set:

baseline.collected_node_ids union EXPECTED_NEW_TEST_NODE_IDS

Require no historical disappearance and no extra node.

Require:

- failed=0;
- skipped equals baseline skipped;
- deselected equals baseline deselected;
- xfailed equals baseline xfailed;
- xpassed equals baseline xpassed;
- passed equals baseline passed + len(EXPECTED_NEW_TEST_NODE_IDS).

#### FV3 — closed side-effect/import/call-site allowlist

Run a stdlib AST scanner over src/gate0/feasibility/macos_stage_b_evidence_*.py and scripts/stage-b-evidence-dag.py.

Allowed process-launch sites exactly:

- macos_stage_b_evidence_git.py::_run_git
- macos_stage_b_evidence_boundary.py::_run_stage_b_build_process
- macos_stage_b_evidence_s8.py::_run_codesign_entitlements

The scanner resolves direct and aliased imports. Outside those leaves it rejects subprocess.run/Popen/call/check_call/check_output and aliases. Everywhere it rejects shell=True, os.system, os.popen, os.spawn*, os.exec*, socket/network/HTTP clients and package-install invocation. It rejects os.walk, Path.glob and Path.rglob outside the declared bounded _OSBackedCensusFS implementation.

For the three allowed leaves it additionally checks fixed argv families:

- _run_git first executable is git and no network Git subcommand is admitted;
- _run_stage_b_build_process is /bin/bash plus repository-resolved scripts/stage-b-build-app.sh;
- _run_codesign_entitlements is /usr/bin/codesign -d --entitlements :- plus verifier-private subject.

Inspect shell separately with parse_stage_b_shell_contract.

#### FV4 — evidence/runtime honesty

If implementation receipt exists, require exact fields:

PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED
GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE
PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO
VENV_PROVISIONING_EXECUTED=NO
DEPENDENCY_INSTALL_EXECUTED=NO
BUILD_SIGN_EXECUTED=NO
GENERATION_B_EXECUTED=NO
LIVE_STAGE_B_EXECUTED=NO
PROVIDER_MODEL_ACTIVITY=NO
PROTECTED_MEDIA_TOUCHED=NO

Reject contradictory YES/MEASURED claims.

#### FV5 — exact changed-path allowlist

Compute git diff --name-only G0_REV18_IMPLEMENTATION_BASE HEAD and require subset of §11 write paths only.

#### FV6 — immutable protected surfaces

Require:

- Revision-18 spec blob 21e651503bff6dc2b369ad45923d16a3af8adf1c
- Revision-18 ruling blob 97c8c7e0ebddad715bf1002a44d71720965735d9
- final owner approval blob 3f6230e8663e4267eddf7cada1608ea5396708b2 at its pinned commit
- v1 plan blob 18ba38319aa67ed0995cb2cc3f8d04937f188dcc
- v2 plan blob e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2
- v3 plan blob equals G0_REV18_APPROVED_PLAN_BLOB.

Require git diff --exit-code over protected current C²/Stage-B contract/schema/worker/controller/macos paths and tests/gate0/conftest.py.

#### FV7 — shell syntax

~~~bash
bash -n scripts/stage-b-build-app.sh
~~~

Expected zero. No shell execution beyond syntax parser.

#### FV8 — full interface-shape manifest

Use inspect/dataclasses/importlib to compare each ExpectedInterface, ExpectedEnum and ExpectedDataclass record exactly. Parameter names/order, annotations, return annotations, fields/order/types, frozen status and enum values must match. Missing/extra entries fail.

Also run unresolved-work-marker scan over new production/test-support code with the four standard marker tokens assembled by string concatenation so the plan itself does not contain them as literals.

#### Mandatory repetition

Run FV1–FV8:

1. before independent code review;
2. after every accepted remediation;
3. after implementation receipt commit.

After first PASS, request independent code review of exact candidate. Reviewer focus includes stable Census A/B, 32-hop precedence, M1R layering, exact native serialization, N4a A/B/C isolation, opaque-handle origin, build path/env safety, positive N5 binding, P19/P20, production-call-site row 21 and all 316 behavior descriptors.

Consume review with receiving-code-review. Any unexpected failure routes through systematic-debugging. Do not widen Revision 18 to satisfy review feedback without separate owner architecture authority.

Implementation receipt records exact implementation candidate SHA, baseline receipt content/digest summary, all FV results, independent review identity/disposition, changed paths and activity-honesty fields.

Exact receipt commit:

~~~bash
git add docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md
git commit -m "docs(gate0): record Revision-18 implementation verification"
~~~

Then rerun FV1–FV8 once more from receipt commit.

## 13. Task graph and acyclicity

Exact dependencies:

- Task 1: none
- Task 2: 1
- Task 3: 1,2
- Task 4: 1
- Task 5: 1,4
- Task 6: 2,3,4,5
- Task 7: 4,6
- Task 8: 1,6
- Task 9: 2,4,7,8
- Task 10: 6,8,9
- Task 11: 4,5,9,10
- Task 12: 1,7,10,11
- Task 13: 1,2,3,4,5,6,7,8,9,10,11,12
- Task 14: 7,8,9,10,11,12,13
- Task 15: 8,14
- Task 16: 14,15

One explicit topological order is:

1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16

Every dependency points to an earlier producer. The graph is acyclic. §11 contains zero duplicate writer paths. Historical tests/gate0/conftest.py remains unchanged.

Rolling-frontier parallelism is allowed only when the full predecessor set is complete and writer paths are disjoint.

## 14. Six-Cycle refinement before freeze

### Cycle 1 — FACTUAL

Re-resolve exact spec/ruling/owner/v1/v2/moderator/reviewer blobs and confirm current evidence remains NOT_OBSERVED.

### Cycle 2 — CONSISTENCY

Cross-check every V3-01 through V3-20 closure against §§5–13. Cross-check P1–P25 owners, 21 Tier-1 row names and v2 closed surfaces.

### Cycle 3 — CONTRACT

Machine-check all shared types/signatures through one static manifest. Check P20 set non-selection, M1R no parser selector, exact N4a five fields and exact S1-to-renderer-to-S2-to-signer continuity.

### Cycle 4 — EXECUTABILITY / TDD

Verify Tasks 1–15 each contain exact files, dependency set, concrete RED content, RED command/reason, minimal implementation, GREEN command/result, git add and git commit. Verify Task 16 commands require no new dependency.

### Cycle 5 — SECURITY / PROVENANCE

Falsify forged handles, path/symlink substitution, hostile env inheritance, row-21 forbidden call sites, oracle A/B/C production reachability, foreign P20 Mode-B digest and 316 descriptor behavior mapping.

### Cycle 6 — HANDOFF / CONVERGENCE

Require all twenty v3 findings closed, graph acyclic, duplicate writer paths zero, protected surfaces immutable and no implementation/runtime activity performed in this planning turn.

## 15. Plan-review acceptance checklist

Independent review must mechanically attempt to falsify:

1. failed v1 unchanged;
2. failed v2 unchanged;
3. Revision-18 spec/ruling/owner unchanged;
4. V3-01 through V3-20 mapped to exact plan surfaces;
5. P1–P25 implementation/test ownership complete;
6. Tier-1 rows 1–21 named and executable;
7. exactly 316 behavior descriptors;
8. evidence_dag_ fixture prefix has no existing collision;
9. historical verifier_identity untouched;
10. no load-bearing bare placeholder type;
11. P20 closed digest set non-selectable;
12. production M1R parser non-selectable;
13. build environment begins from empty mapping;
14. exact same-object S1-renderer-S2-signer chain enforced;
15. exact-type forged N4a/N5 handles fail before private leaves;
16. stable-census matrix contains all 21 laws;
17. row 21 patches actual production call sites;
18. row 21 loads retained event-time RESULT provenance as a record;
19. hop-limit/cycle competing case returns hop-limit at 32 expansions;
20. Task 15 uses structural shell parser plus bash -n only;
21. FV1 proves exact collection and zero unexpected skipped/xfailed;
22. FV2 proves exact baseline plus additive set;
23. FV3 is a closed positive call-site allowlist;
24. FV8 checks full interface shape;
25. Tasks 1–15 are TDD-complete;
26. Task 16 is executable;
27. task graph acyclic;
28. duplicate writer paths zero;
29. no unresolved work marker in governed new code;
30. no architecture widening;
31. current evidence remains NOT_OBSERVED;
32. implementation remains separately unauthorized.

## 16. Planning-turn terminal state

PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED

GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

IMPLEMENTATION_AUTHORIZED=NO

IMPLEMENTATION_EXECUTED=NO

PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO

VENV_PROVISIONING_EXECUTED=NO

DEPENDENCY_INSTALL_EXECUTED=NO

BUILD_SIGN_EXECUTED=NO

GENERATION_B_EXECUTED=NO

LIVE_STAGE_B_EXECUTED=NO

PROVIDER_MODEL_ACTIVITY=NO

PROTECTED_MEDIA_TOUCHED=NO

INDEPENDENT_CERTIFICATION_CLAIMED=NO

Author-side completion may stop only at:

READY_FOR_INDEPENDENT_PLAN_REVIEW

Independent review and later owner authorization remain separate acts.
