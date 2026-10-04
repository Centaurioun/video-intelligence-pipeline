# Gate-0 Revision-18 Evidence-DAG Implementation Plan v2 — Review-Remediated Successor

> **For future implementation workers:** this is an implementation plan only. A later explicit owner authorization is required before any task below may be executed. When authorized, use the Superpowers workflows for using-git-worktrees, test-driven-development, systematic-debugging, requesting-code-review, receiving-code-review, and verification-before-completion.

**Goal:** Implement the already owner-approved Gate-0 Revision-18 Recovery Evidence-DAG and its Tier-1 synthetic enforcement surface, while preserving the current NOT_OBSERVED runtime-evidence state and every existing authorization boundary.

**Architecture status:** frozen. This plan does not redesign Revision 18. It repairs only implementation-plan defects accepted by the independent v1 plan review and moderator convergence.

**Tech stack:** CPython standard library, existing gate0 canonical JSON / identity helpers, pytest 8.3.3, Git CLI for bounded repository object plumbing, the existing Stage-B shell build boundary. No new dependency.

## 1. Frozen authority and successor identity

Repository base for this successor plan:

- failed v1 review subject: 483baf4bdb055111b9ff8e6f57b1a24106314a7e
- failed v1 plan path: docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan.md
- failed v1 plan blob: 18ba38319aa67ed0995cb2cc3f8d04937f188dcc
- failed v1 plan status: historical; byte-immutable; never edit it

Final approved Revision-18 authority:

- design subject: b4619eb4a9ea37d63ed3f1e459a690648a4c52cb
- spec path: docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md
- spec blob: 21e651503bff6dc2b369ad45923d16a3af8adf1c
- ruling path: docs/gates/gate0/rulings/2026-09-23-rr17-final-specification-closure-design-ruling.md
- ruling blob: 97c8c7e0ebddad715bf1002a44d71720965735d9
- final owner approval commit: 51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1
- final owner approval path: docs/agent-runs/run-20260923-gate0-rev18-independent-review-v1/owner-approved-final-rev18-design.md
- final owner approval blob: 3f6230e8663e4267eddf7cada1608ea5396708b2

Binding architecture families remain exactly:

- G0-DEPENDENCY-CLOSURE-A-VERIFIER-SEED-MACHO-V1
- G0-SEED-AUTHORITY-A2R-FROZEN-NATIVE-RUNTIME-PROFILE-V1
- G0-A2R-M1R-PERMISSION-NATIVE-CLOSURE-KEG-ROOT-V1

Binding v1-plan review convergence:

- moderator commit: 6628877f406dce17faf6c55bdf9069822b8a148e
- moderator path: docs/agent-runs/run-20260923-gate0-rev18-plan-review-v1/moderator-convergence-and-plan-remediation-direction.md
- moderator blob: aa1c5c52086a1841dbbca49e5a4da36990091365
- material plan blockers: M01 through M16
- nonblocking findings carried into v2: N01 and N02
- architecture decision required by those findings: NO

Authority order during any later implementation is:

explicit current owner authorization
> final owner-approved Revision-18 spec/ruling
> this independently reviewed and owner-accepted successor plan
> implementation task packet
> controller
> child implementation choice.

No lower layer may widen a higher layer.

## 2. Current evidence and non-authorization state

These values are invariants throughout this planning candidate and throughout ordinary synthetic implementation/testing:

PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED

GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

This plan does not authorize or claim:

- implementation execution;
- profile-freeze measurement;
- venv provisioning;
- host runtime scanning;
- otool or file execution;
- Homebrew or pip activity;
- dependency installation or download;
- build/sign execution;
- Generation B;
- live Stage B;
- provider/model activity;
- network egress;
- protected/archive media;
- runtime-policy approval;
- Gate promotion.

Synthetic Census/profile fixtures are capability fixtures only. They create no runtime authority and no future owner pin.

## 3. Later implementation-run preconditions

Before Task 1 on a separately authorized isolated implementation worktree:

1. Set G0_REV18_IMPLEMENTATION_BASE to the exact owner-authorized implementation-base commit.
2. Set G0_REV18_APPROVED_PLAN_BLOB to the exact independently reviewed and owner-accepted v2 plan blob named by that implementation authorization.
3. Resolve an already-present Python interpreter as GATE0_PY.
4. Run:

~~~bash
"$GATE0_PY" -m pytest --version
~~~

Expected: pytest 8.3.3 exactly.

5. Run:

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
~~~

Expected: the full pre-change Gate-0 baseline completes without installing anything. Record the exact result/count in the implementation receipt.

6. If either precondition cannot be satisfied with already-present tooling, stop with:

GATE0_REV18_IMPLEMENTATION_BLOCKED_LOCAL_TEST_ENV

Do not create a venv and do not install or download anything.

The test interpreter is tooling only. It is never evidence for the frozen A2R CPython 3.14.7 subject.

## 4. File ownership

Every implementation write path has exactly one task owner.

| Task | Exclusive write paths |
|---|---|
| 1 | src/gate0/feasibility/macos_stage_b_evidence_constants.py; tests/gate0/unit/test_evidence_constants.py |
| 2 | src/gate0/feasibility/macos_stage_b_evidence_macho.py; tests/gate0/unit/test_evidence_macho.py |
| 3 | src/gate0/feasibility/macos_stage_b_evidence_runtime.py; tests/gate0/unit/test_evidence_runtime.py; tests/gate0/conftest.py |
| 4 | src/gate0/feasibility/macos_stage_b_evidence_git.py; tests/gate0/unit/test_evidence_git.py |
| 5 | src/gate0/feasibility/macos_stage_b_evidence_authority.py; tests/gate0/unit/test_evidence_authority.py |
| 6 | src/gate0/feasibility/macos_stage_b_evidence_snapshot.py; tests/gate0/unit/test_evidence_snapshot.py |
| 7 | src/gate0/feasibility/macos_stage_b_evidence_anchor.py; tests/gate0/unit/test_evidence_anchor.py |
| 8 | src/gate0/feasibility/macos_stage_b_evidence_boundary.py; tests/gate0/unit/test_evidence_boundary.py |
| 9 | src/gate0/feasibility/macos_stage_b_evidence_projection.py; src/gate0/feasibility/macos_stage_b_evidence_seal.py; tests/gate0/unit/test_evidence_projection.py; tests/gate0/unit/test_evidence_seal.py |
| 10 | src/gate0/feasibility/macos_stage_b_evidence_s8.py; tests/gate0/unit/test_evidence_s8.py |
| 11 | src/gate0/feasibility/macos_stage_b_evidence_references.py; src/gate0/feasibility/macos_stage_b_evidence_retention.py; tests/gate0/unit/test_evidence_references.py; tests/gate0/unit/test_evidence_retention.py |
| 12 | src/gate0/feasibility/macos_stage_b_evidence_results.py; src/gate0/feasibility/macos_stage_b_evidence_package.py; tests/gate0/unit/test_evidence_results.py; tests/gate0/unit/test_evidence_package.py |
| 13 | src/gate0/feasibility/macos_stage_b_evidence_gate.py; tests/gate0/unit/test_evidence_gate.py; tests/gate0/unit/test_evidence_adversarial.py |
| 14 | src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py; scripts/stage-b-evidence-dag.py; tests/gate0/unit/test_evidence_orchestrator.py; tests/gate0/unit/test_stage_b_evidence_dag_cli.py |
| 15 | scripts/stage-b-build-app.sh; tests/gate0/unit/test_stage_b_evidence_build_boundary.py; .gitignore |
| 16 | docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md |

Explicitly preserve unless a later separately authorized design change says otherwise:

- src/gate0/feasibility/macos_stage_b_contract.py
- src/gate0/feasibility/macos_stage_b_v3_schema.py
- src/gate0/feasibility/macos_stage_b_v3_predicates.py
- src/gate0/feasibility/macos_stage_b_verdict.py
- src/gate0/feasibility/macos_stage_b_worker.py
- scripts/stage-b-signed-controller.py
- macos/stage_b/**
- existing schemas/gate0/**
- existing v1/v2/v3 tests
- the failed v1 plan
- the approved Revision-18 spec/ruling/owner records

## 5. Exact shared contracts

Task 1 owns these shared shapes so later tasks do not invent incompatible representations.

### 5.1 Error rule

Operational functions either return the exact typed success object declared below or raise:

~~~python
@dataclass(frozen=True)
class EvidenceDagError(Exception):
    code: EvidenceFailureCode
    reason: str
~~~

Predicate/gate evaluators do not encode ordinary predicate failure as an exception; they return typed failed results with the governing failure code.

### 5.2 Frozen artifacts and S7

~~~python
@dataclass(frozen=True)
class FrozenArtifact:
    role: Literal["S1", "S2", "S3", "S4"]
    repository_path: str
    data: bytes
    sha256: str
    octets: int

@dataclass(frozen=True)
class AnchoredBlob:
    repository_path: str
    blob_id: str
    sha256: str
    octets: int

@dataclass(frozen=True)
class S7AnchorCreateResult:
    commit_sha: str
    tree_sha: str
    parent_commit_sha: str
    anchored: tuple[AnchoredBlob, ...]

@dataclass(frozen=True)
class S7VerificationResult:
    passed: bool
    failure_code: EvidenceFailureCode | None
    anchored_digests: tuple[tuple[str, str], ...]
~~~

Exact callable signatures:

~~~python
def create_s7_anchor(
    parent_commit_sha: str,
    artifacts: tuple[FrozenArtifact, FrozenArtifact, FrozenArtifact, FrozenArtifact],
) -> S7AnchorCreateResult

def verify_s7_anchor(
    anchor: S7AnchorCreateResult,
    artifacts: tuple[FrozenArtifact, FrozenArtifact, FrozenArtifact, FrozenArtifact],
) -> S7VerificationResult
~~~

The artifact tuple must contain each role S1/S2/S3/S4 exactly once. Missing, duplicate, extra-role, wrong-parent or byte mismatch fails.

### 5.3 P19 reference resolution

~~~python
@dataclass(frozen=True)
class EvidenceReference:
    reference_class: ReferenceClass
    repository_path: str | None
    object_id: str | None
    expected_sha256: str | None
    authority_ref: str | None

@dataclass(frozen=True)
class ReferenceResolutionContext:
    s7_commit_sha: str
    s13_commit_sha: str
    base_controller_commit: str

@dataclass(frozen=True)
class ReferenceResolution:
    passed: bool
    resolved_arm: Literal["a", "b", "c", "d"] | None
    resolved_object_id: str | None
    resolved_sha256: str | None
    failure_code: EvidenceFailureCode | None

def resolve_p19_reference(
    reference: EvidenceReference,
    context: ReferenceResolutionContext,
) -> ReferenceResolution
~~~

Exactly four ReferenceClass values exist: PATH_REFERENCE, FILE_BLOB_REFERENCE, COMMIT_OBJECT_REFERENCE, AUTHORITY_DESIGN_RECORD_REFERENCE. No fifth class exists.

### 5.4 P20 retention assignment

~~~python
@dataclass(frozen=True)
class RecordedEvidenceValue:
    artifact_role: Literal["S8", "S9", "S11", "S12", "S10"]
    key: str
    value_kind: Literal["DIGEST", "COMMIT_ID", "TREE_ID", "BLOB_ID"]
    value: str

@dataclass(frozen=True)
class RetentionContext:
    s7_commit_sha: str
    s9_commit_sha: str
    s13_commit_sha: str
    measurement_only_digest_keys: frozenset[str]

@dataclass(frozen=True)
class RetentionAssignment:
    value: RecordedEvidenceValue
    mode: RetentionMode

@dataclass(frozen=True)
class RetentionEvaluation:
    passed: bool
    mode: RetentionMode | None
    resolution_kind: Literal["RETAINED_OBJECT", "RETAINED_MEASUREMENT_RECORD"] | None
    failure_code: EvidenceFailureCode | None

def assign_p20_retention(
    value: RecordedEvidenceValue,
    context: RetentionContext,
) -> RetentionAssignment

def evaluate_p20_retention(
    assignment: RetentionAssignment,
    context: RetentionContext,
) -> RetentionEvaluation
~~~

RetentionMode has exactly RETAINED_OBJECT and RETAINED_SEAL_TIME_MEASUREMENT_ONLY. No artifact field, caller argument, config, environment value or narrative selects the mode. The all-zero special-slot states -4 and -6 are outside RecordedEvidenceValue and therefore outside P20, not a third mode.

### 5.5 Tier-1 result types

~~~python
class Tier1Phase(str, Enum):
    PRE_ENTRY = "PRE_ENTRY"
    GENERATION_REASSERTION = "GENERATION_REASSERTION"
    LATER_AUDIT = "LATER_AUDIT"

class Tier1RowKind(str, Enum):
    CAPABILITY = "CAPABILITY"
    AGGREGATE = "AGGREGATE"
    CLOSURE = "CLOSURE"
    REVERIFICATION = "REVERIFICATION"

@dataclass(frozen=True)
class Tier1RowResult:
    row_id: int
    kind: Tier1RowKind
    predicate_ids: tuple[str, ...]
    passed: bool
    failure_code: EvidenceFailureCode | None

@dataclass(frozen=True)
class Tier1GateResult:
    phase: Tier1Phase
    passed: bool
    rows: tuple[Tier1RowResult, ...]

@dataclass(frozen=True)
class Tier1EvaluationInputs:
    authority: object
    snapshots: object
    anchor: object
    boundary_capability: object
    seal: object
    s8: object
    references: object
    retention: object
    reproducibility: object

@dataclass(frozen=True)
class RetainedEventEvidence:
    s9_commit_sha: str
    parent_s7_commit_sha: str
    s13_commit_sha: str
~~~

Exact evaluators:

~~~python
def evaluate_tier1_preentry(
    inputs: Tier1EvaluationInputs,
) -> Tier1GateResult

def evaluate_tier1_generation(
    inputs: Tier1EvaluationInputs,
    retained: RetainedEventEvidence,
) -> Tier1GateResult

def evaluate_tier1_later_audit(
    inputs: Tier1EvaluationInputs,
    retained: RetainedEventEvidence,
) -> Tier1GateResult
~~~

S11 serialization consumes an already-computed Tier1GateResult. Task 12 tests it with explicit synthetic typed results. Task 13 later implements the real evaluator. Task 14 wires the real evaluator result into S11. This staging removes the v1 Task-12/Task-13 cycle without weakening the requirement that real S11 records the actual verifier Tier-1 result.

### 5.6 N4a transient application and capability

The retained primitive has exactly five fields:

~~~python
@dataclass(frozen=True)
class N4ABoundaryPrimitive:
    format: Literal["N4A_BOUNDARY_PRIMITIVE_V1"]
    renderer_input_sha256: str
    renderer_input_octets: int
    signer_entitlements_sha256: str
    signer_entitlements_octets: int
~~~

Same-invocation continuity state is transient/private and is not a sixth retained field.

Production transient types are opaque outside macos_stage_b_evidence_boundary.py:

~~~python
@dataclass(frozen=True)
class VerifierOwnedSealedDestination:
    scratch_root: Path
    application_path: Path
    generation_identity: str

@dataclass(frozen=True)
class VerifierOwnedSigningIdentity:
    value: str

@dataclass(frozen=True)
class N4ASealCapability:
    _generation_identity: str
    _shared_consumption_state: object
    _transient_application_state: object
    _factory_guard: object

@dataclass(frozen=True)
class N4ATransientApplication:
    _generation_identity: str
    _subject_path: Path
    _lifecycle_state: object
    _factory_guard: object

@dataclass(frozen=True)
class N4AProductionResult:
    primitive: N4ABoundaryPrimitive
    seal_capability: N4ASealCapability
    transient_application: N4ATransientApplication
~~~

Exact boundary signatures:

~~~python
def invoke_stage_b_build_app(
    s2: FrozenArtifact,
    sealed_destination: VerifierOwnedSealedDestination,
    signing_identity: VerifierOwnedSigningIdentity,
) -> N4ATransientApplication

def measure_and_handoff_n4a(
    s1: FrozenArtifact,
    s2: FrozenArtifact,
    sealed_destination: VerifierOwnedSealedDestination,
    signing_identity: VerifierOwnedSigningIdentity,
) -> N4AProductionResult
~~~

invoke_stage_b_build_app accepts no app path, bundle path, entitlement path, environment mapping, callback, provider, runtime adapter or subprocess function from its caller.

The adapter writes s2.data byte-for-byte, using exclusive create, to a verifier-owned private file under sealed_destination.scratch_root, re-reads it and requires exact equality, then invokes exactly scripts/stage-b-build-app.sh through one fixed private subprocess leaf. The destination and signing identity are verifier-owned typed inputs from the same N4a lifecycle.

The production environment rule is exact:

1. begin with dict(os.environ);
2. delete every inherited key whose name begins GATE0_STAGE_B_ or STAGE_B_;
3. add exactly:
   - GATE0_STAGE_B_FROZEN_S2 = the adapter-created private S2 file path;
   - GATE0_STAGE_B_SEALED_DESTINATION = sealed_destination.application_path;
   - STAGE_B_SIGN_IDENTITY = signing_identity.value;
4. do not add a discovery, entitlement, output-root, app, bundle, measurer, oracle, callback or provider selector;
5. run argv exactly /bin/bash plus the repository-resolved scripts/stage-b-build-app.sh path, cwd at the repository root, shell=False, check=False, capture_output=True;
6. non-zero exit or failure to produce exactly sealed_destination.application_path raises BUILD_OUTPUT_SEAL_NOT_FROZEN;
7. success returns the opaque N4ATransientApplication bound to that exact produced path and generation identity.

Tests instrument only the fixed private subprocess leaf inside the test process; they never execute Swift or codesign.

### 5.7 Positive N5 exact-S8 extraction

Owned by macos_stage_b_evidence_s8.py:

~~~python
def extract_s8_from_n4a_application(
    application: N4ATransientApplication,
) -> bytes
~~~

This API accepts no filesystem path and no bundle/app selector.

It obtains the subject only through the module-private capability accessor on the verifier-owned N4ATransientApplication. The one fixed private production subprocess leaf runs argv exactly:

~~~text
/usr/bin/codesign
-d
--entitlements
:-
N4A_PRIVATE_SUBJECT
~~~

with shell=False and capture_output=True. A non-zero result, wrong generation, consumed/stale/forged handle, or subject substitution raises SIGNED_BYTES_NOT_VERIFIER_DERIVED. On success, the function returns stdout bytes exactly, with no decoding, plist reserialization, trimming, newline addition or normalization. Unit tests instrument only this fixed private leaf inside the test process and never execute real codesign.

Commit B is never accepted by this API and is never the codesign subject.

### 5.8 Remaining load-bearing cross-task signatures

Git plumbing owned by Task 4:

~~~python
def read_blob_at(commit_sha: str, repository_path: str) -> bytes
def blob_id_at(commit_sha: str, repository_path: str) -> str
def object_type(object_id: str) -> Literal["commit", "tree", "blob"]
def commit_parent(commit_sha: str) -> str
def commit_tree(commit_sha: str) -> str
def strict_ancestor(ancestor_commit: str, descendant_commit: str) -> bool
def reachable_committed_generation_identities(
    evaluation_commit: str,
) -> tuple[str, ...]
def additive_mdrt_paths(base_commit: str, head_commit: str) -> tuple[str, ...]
~~~

Mach-O / runtime objects used across Tasks 2, 3 and 6:

~~~python
@dataclass(frozen=True)
class ParsedMachO:
    selected_slice_offset: int
    selected_slice_length: int
    header: object
    load_commands: tuple[object, ...]
    dependency_edges: tuple[str, ...]

@dataclass(frozen=True)
class StableCensusResult:
    namespace_a: tuple[object, ...]
    namespace_b: tuple[object, ...]
    census_a_native_images: tuple[tuple[str, bytes], ...]
    native_manifest_rows: tuple[object, ...]
    native_manifest_bytes: bytes
    native_manifest_sha256: str
    native_member_count: int

def canonicalize_path_v1(path: PurePath, *, fs: CensusFS) -> CanonicalizationResult
def capture_stable_census(base_root: PurePath, venv_root: PurePath, *, fs: CensusFS) -> StableCensusResult
def serialize_native_manifest(result: StableCensusResult) -> bytes
~~~

The fs parameter is the filesystem observation boundary, not a parser/oracle selector. Production supplies the fixed OS-backed adapter; synthetic tests supply the deterministic fake.

Snapshot boundary owned by Task 6:

~~~python
@dataclass(frozen=True)
class FrozenSnapshotSet:
    s1: FrozenArtifact
    s2: FrozenArtifact
    s3: FrozenArtifact
    s4: FrozenArtifact
    dependency_inventory: tuple[object, ...]

def derive_frozen_snapshots(
    verifier_inputs: VerifierSnapshotInputs,
    producer_inputs: ProducerSnapshotInputs,
) -> FrozenSnapshotSet

def render_s2_from_s1(s1_bytes: bytes) -> bytes
~~~

Seal boundary owned by Task 9:

~~~python
@dataclass(frozen=True)
class SealResult:
    commit_sha: str
    tree_sha: str
    parent_s7_commit_sha: str
    projection_members: tuple[tuple[str, str], ...]
    identity_json_sha256: str

def seal_n4b(
    s7: S7AnchorCreateResult,
    capability: N4ASealCapability,
) -> SealResult
~~~

seal_n4b accepts no signed-image path, app path, bundle path, projection object or caller-provided signed bytes. The fresh capability carries the verifier-private transient application state from the immediately preceding N4a invocation. Pure projection helpers may accept synthetic byte trees inside tests, but the production N4b entry point cannot be retargeted.

S8/policy boundary owned by Task 10:

~~~python
@dataclass(frozen=True)
class S8Capture:
    exact_bytes: bytes
    sha256: str
    parsed_policy: object

def capture_and_evaluate_s8(
    application: N4ATransientApplication,
    exact_s1: FrozenArtifact,
    seal: SealResult,
) -> S8Capture
~~~

capture_and_evaluate_s8 calls extract_s8_from_n4a_application exactly once and derives expected policy only from exact_s1 plus frozen renderer/schema semantics.

Result/package boundary owned by Task 12:

~~~python
@dataclass(frozen=True)
class ResultArtifacts:
    s11_bytes: bytes
    s12_bytes: bytes
    s10_bytes: bytes

@dataclass(frozen=True)
class PackageResult:
    s13_commit_sha: str
    parent_s9_commit_sha: str

def build_result_artifacts(
    inputs: S11Inputs,
    tier1_result: Tier1GateResult,
    reproducibility_inputs: object,
    seal: SealResult,
    s8: S8Capture,
) -> ResultArtifacts

def create_s13_package(
    s9_commit_sha: str,
    result_artifacts: ResultArtifacts,
    s8: S8Capture,
) -> PackageResult
~~~

### 5.9 Test-only helper contract

All non-production names used in task snippets are owned explicitly; no test helper is an implementation interface.

tests/gate0/conftest.py appends fixtures/factories with these callable shapes:

~~~python
def chain_fs(hops: int, *, host_limit: int | None = None) -> SyntheticCensusFS
def cycle_fs() -> SyntheticCensusFS
def tmp_git_repo() -> TmpGitRepo
def frozen_artifacts() -> tuple[FrozenArtifact, FrozenArtifact, FrozenArtifact, FrozenArtifact]
def snapshot_fixture() -> SnapshotFixture
def frozen_s1() -> FrozenArtifact
def frozen_s2() -> FrozenArtifact
def verifier_destination() -> VerifierOwnedSealedDestination
def verifier_identity() -> VerifierOwnedSigningIdentity
def n4a_transient_application() -> N4ATransientApplication
def forged_application() -> object
def commit_b_reference() -> object
def reference_fixture(reference_class: ReferenceClass) -> tuple[EvidenceReference, ReferenceResolutionContext, str]
def retention_fixture() -> RetentionFixture
def s11_inputs() -> S11Inputs
def result_builder() -> ResultBuilder
def retained_row21_fixture() -> RetainedRow21Fixture
~~~

Task-local helpers are defined in the test file before first use:
- Task 2: make_thin_arm64, build_minimal_command_fixture, exercise_command_fixture;
- Task 5: mutate_lower_hex;
- Task 13: normative-matrix parser, row-id assignment and executor mapping.

## 6. P2 generation identity — exact implementation contract

P2 is bound to Revision-18 §7.2 exactly.

At the future integrated controller evaluation:

- base_controller_commit = exact governing Gate-0 controller commit frozen at evaluation;
- applicable_spec_blob = exact Revision-18 spec blob resolved at that commit;
- applicable_plan_blob = exact blob of docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md at that same controller commit;
- generation_ordinal = one plus the number of distinct generation identities already recorded in committed result manifests reachable from the evaluation point.

No S3 field, producer echo, runtime config or caller argument defines any member.

The implementation-open H is fixed by this plan as SHA-256 over the following unambiguous byte encoding:

~~~text
ASCII "G0_GENERATION_IDENTITY_V1"
one NUL octet
u16be(len(base_controller_commit ASCII bytes))
base_controller_commit lowercase ASCII bytes
u16be(len(applicable_spec_blob ASCII bytes))
applicable_spec_blob lowercase ASCII bytes
u16be(len(applicable_plan_blob ASCII bytes))
applicable_plan_blob lowercase ASCII bytes
u64be(generation_ordinal)
~~~

generation_identity is the lowercase 64-character SHA-256 hex digest of exactly those bytes.

Before hashing:

- every repository identity is verifier-derived from Git object plumbing;
- each identity must be non-empty lowercase hexadecimal;
- generation_ordinal must be an integer at least 1 and fit unsigned 64-bit;
- overflow or malformed repository identity fails closed;
- the applicable plan path is the fixed path above and is not configurable.

Exact production signature:

~~~python
@dataclass(frozen=True)
class AuthorityTuple:
    base_controller_commit: str
    applicable_spec_blob: str
    applicable_plan_blob: str
    design_record_blob: str
    generation_ordinal: int

def derive_authority_tuple(
    base_controller_commit: str,
) -> AuthorityTuple

def derive_generation_identity(
    authority: AuthorityTuple,
) -> str
~~~

derive_authority_tuple is the only producer of AuthorityTuple in production and gets all Git values through Task 4. Tests may instantiate immutable tuples only to falsify individual hash inputs.

Committed identity reuse is checked against distinct generation identities obtained from committed S10 result manifests reachable from base_controller_commit through Task-4 Git history/object functions. Duplicate occurrences of the same prior identity count once; the new ordinal is distinct_count + 1. The candidate identity must not already appear in that committed reachable set.

## 7. Exact M1R laws carried into implementation

### 7.1 Production classifier has no parser injection

Production API:

~~~python
def M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(
    data: bytes,
) -> NativeCandidateClassification
~~~

No second positional argument, keyword argument, parser parameter, config selector, registry, mutable parser-selector global or runtime override exists.

For a SUPPORTED project magic, it invokes exactly the project-owned:

~~~python
def MACHO_NATIVE_CONTAINER_PARSE_V1(
    data: bytes,
) -> ParsedMachO
~~~

Test-process invocation counting monkeypatches only the fixed module call site and restores it after each test. That instrumentation creates no production-selectable parser surface.

Owner obligation RR18-2-N01 is exact:

- length 0 -> NON_NATIVE, parser call count 0;
- length 1 -> NON_NATIVE, parser call count 0;
- length 2 -> NON_NATIVE, parser call count 0;
- length 3 -> NON_NATIVE, parser call count 0.

### 7.2 Native-manifest serialization

Canonical rows sort by:

1. scope-tag UTF-8 bytes;
2. exact canonical relative-path UTF-8 bytes;
3. lowercase digest ASCII bytes.

After target de-duplication, any duplicate canonical row fails.

Serialization bytes are exactly:

1. UTF-8 bytes of PYTHON_NATIVE_RUNTIME_CLOSURE_V1;
2. one NUL octet;
3. unsigned 64-bit big-endian member count;
4. for each sorted row:
   - unsigned 16-bit big-endian scope-tag byte length;
   - scope-tag UTF-8 bytes;
   - unsigned 32-bit big-endian path byte length;
   - path UTF-8 bytes;
   - exact 32 raw SHA-256 digest bytes.

There is no separator, no newline, no normalization, no host path and no unspecified metadata. Count/length overflow fails.

Tests must cover member-count overflow, scope-length overflow, path-length overflow, duplicate rows, and traversal-order invariance.

### 7.3 Exact 32-hop path canonicalization

Each invocation starts with:

symlink_hops = 0

visited_symlink_pathnames = empty set

Immediately before expansion of an observed symlink:

1. if symlink_hops == 32, return exact reason CANONICALIZATION_FAILURE_HOP_LIMIT and do not expand;
2. otherwise increment symlink_hops exactly once;
3. then evaluate the repeated-pathname rule;
4. if the pathname is already visited, return exactly SYMLINK_CYCLE;
5. otherwise record it and continue.

Required assertions:

- 31 expansions may resolve;
- exactly 32 expansions may resolve;
- expansion 33 never occurs;
- an attempted 33rd expansion returns exact CANONICALIZATION_FAILURE_HOP_LIMIT;
- a repeated pathname encountered before the ceiling returns SYMLINK_CYCLE;
- continuously fresh pathnames still terminate at the project ceiling;
- a stricter host/library limit fails closed but does not redefine project authority;
- a looser host/library limit never permits expansion 33.

## 8. N4a oracle isolation — complete negative domain

Task 8 and Tier-1 row 5 mechanically inspect every Revision-18 domain.

**A — configuration/data**

- CLI;
- environment;
- artifact/schema;
- runtime policy;
- producer fields;
- build/runtime-adapter configuration;
- feature/config switches.

**B — programmatic production interfaces**

- signatures;
- constructors;
- callable/dependency-injection parameters;
- setters;
- mutators;
- factories;
- registries;
- plugin/provider maps;
- callbacks/hooks;
- strategies;
- public/internal production measurer/helper APIs;
- module-loader/import hooks;
- production-accessible mutable measurer/helper globals;
- callable-bearing generic configuration;
- dynamic dispatch;
- equivalents.

**C — production package/import**

- production source roots;
- packaging/install manifests;
- dependency manifests/distributions;
- ordinary production sys.path;
- module-search resolution;
- ordinary import failure;
- re-export/alias graph.

Explicit falsifiers include, at minimum:

- measure_and_handoff(..., measurer=...);
- set_measurement_primitive(fn);
- MEASURER_REGISTRY[...].

The test-only oracle implementation is test-owned only. It is absent from production source/package/install/dependency surfaces and ordinary production import resolution. No sentinel/oracle result is retained or promoted to N4a, Generation-B or runtime evidence.

## 9. 316-row adversarial matrix projection

The implementation does not hand-maintain a smaller attack-family sample.

tests/gate0/unit/test_evidence_adversarial.py must read the approved specification through immutable Git object identity:

b4619eb4a9ea37d63ed3f1e459a690648a4c52cb:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md

and first require that the resolved blob is exactly:

21e651503bff6dc2b369ad45923d16a3af8adf1c

A test-only parser locates the exact heading TABLE-TIER1-ADVERSARIAL-MATRIX, locates the exact three-column header Domain / Deterministic case / Required outcome, decodes Markdown table rows with escaped-pipe awareness, and stops at the next non-table section boundary.

For the normative row sequence in document order, assign exactly:

REV18-ADV-001
through
REV18-ADV-316

The executable pytest projection is:

~~~python
@pytest.mark.parametrize(
    "normative_row",
    NORMATIVE_ADVERSARIAL_ROWS,
    ids=lambda row: row.row_id,
)
def test_every_rev18_adversarial_row(normative_row):
    executor = executor_for_normative_row(normative_row)
    assert executor is not None
    executor(normative_row)
~~~

executor_for_normative_row has no catch-all PASS and no no-op fallback. Unknown normative text fails the mapping-closure test.

Mandatory mapping-closure assertions:

- normative row count == 316;
- mapped row count == 316;
- set of row ids is exactly REV18-ADV-001 through REV18-ADV-316;
- no duplicate row id;
- no duplicate mapping claim for one normative row;
- no unmapped normative row;
- no executable case claims an id outside the normative set.

Parameterization may share fixture builders, but it may not collapse normative rows.

For every accepted Mach-O command structural family, every normative valid and malformed matrix row remains its own executable parameter identity. This includes every undersized, formula/trailing-size, string-offset/NUL/padding, reserved-field, section-count, LC_BUILD_VERSION tool-count and other command-specific malformed variant present in the frozen matrix. A single valid fixture per accepted command does not satisfy this requirement.

## 10. Predicate implementation/test ownership

| Predicate | Implementation owner | Primary test owner |
|---|---|---|
| P1 | Task 5 authority | test_evidence_authority.py; Tier-1 row 1 |
| P2 | Task 5 authority | test_evidence_authority.py; Tier-1 row 3 |
| P3a | Task 8 boundary + Task 13 | test_evidence_boundary.py; Tier-1 row 2 |
| P3b | Task 6 snapshot + Task 13 | test_evidence_snapshot.py; Tier-1 row 2 |
| P4 | Task 8 boundary + Task 13 | test_evidence_boundary.py; Tier-1 row 4 |
| P5a | Task 9 seal | test_evidence_seal.py; Tier-1 row 5 |
| P5b | Task 9 seal + Task 12 result manifest | test_evidence_seal.py; test_evidence_results.py |
| P6 | Task 10 N5 extractor | test_evidence_s8.py; Tier-1 row 6 |
| P7 | Task 10 policy | test_evidence_s8.py; Tier-1 rows 7 and 21 |
| P8 | Task 10 exact S8 + Task 12 package | test_evidence_s8.py; Tier-1 rows 7 and 21 |
| P9 | Task 12 S11 | test_evidence_results.py; Tier-1 row 8 |
| P10 | Task 10 policy | test_evidence_s8.py; Tier-1 row 9 |
| P11 | Task 9 projection/seal | test_evidence_projection.py; Tier-1 row 10 |
| P12 | Task 9 projection | test_evidence_projection.py; Tier-1 row 11 |
| P13 | Task 9 privacy | test_evidence_projection.py; Tier-1 row 11 |
| P14 | Task 12 reproducibility | test_evidence_results.py; Tier-1 row 12 |
| P15 | Task 12 reproducibility | test_evidence_results.py; Tier-1 row 12 |
| P16 | Task 12 results | test_evidence_results.py; Tier-1 row 13 |
| P17 | Task 11 arm d + Task 12 record | test_evidence_references.py; test_evidence_results.py; Tier-1 row 13 |
| P18a | Task 7 anchor | test_evidence_anchor.py; Tier-1 row 14 |
| P18b | Task 7 anchor | test_evidence_anchor.py; Tier-1 row 14 |
| P18c | Task 7 anchor + Task 12 S11 | test_evidence_anchor.py; test_evidence_results.py; Tier-1 row 14 |
| P19 | Task 11 references | test_evidence_references.py; Tier-1 row 15 |
| P20 | Task 11 retention | test_evidence_retention.py; Tier-1 row 16 |
| P21 | Task 12 package | test_evidence_package.py; Tier-1 row 16 |
| P22 | Task 13 gate | test_evidence_gate.py; Tier-1 row 19 |
| P23 | Task 13 coverage | test_evidence_gate.py; Tier-1 row 20 |
| P24 | Task 6 snapshot | test_evidence_snapshot.py; Tier-1 row 17 |
| P25 | Tasks 2, 3, 6, 13 | test_evidence_macho.py; test_evidence_runtime.py; test_evidence_snapshot.py; test_evidence_adversarial.py; Tier-1 row 18 |

## 11. Tier-1 rows 1–21 — named executable contracts

| Row | Exact named test contract |
|---|---|
| 1 | test_tier1_row01_authority_echo_coherence |
| 2 | test_tier1_row02_phase_aware_s1_binding |
| 3 | test_tier1_row03_generation_identity_tuple_and_reuse |
| 4 | test_tier1_row04_phase_aware_s2_signer_binding |
| 5 | test_tier1_row05_n4a_n4b_continuity_and_oracle_isolation |
| 6 | test_tier1_row06_n5_subject_is_exact_n4a_transient_application |
| 7 | test_tier1_row07_exact_s8_and_type_strict_policy |
| 8 | test_tier1_row08_s11_policy_result_record |
| 9 | test_tier1_row09_entitlement_key_closure |
| 10 | test_tier1_row10_signing_identity_drift |
| 11 | test_tier1_row11_projection_elision_and_privacy |
| 12 | test_tier1_row12_reproducibility_and_nonvacuity |
| 13 | test_tier1_row13_result_order_and_design_record |
| 14 | test_tier1_row14_anchor_bytes_immutability_digests |
| 15 | test_tier1_row15_p19_four_reference_arms |
| 16 | test_tier1_row16_p20_p21_retention_and_additivity |
| 17 | test_tier1_row17_c2_envelope_acceptance |
| 18 | test_tier1_row18_p25_and_all_316_adversarial_rows |
| 19 | test_tier1_row19_phase_aware_p22_conjunction |
| 20 | test_tier1_row20_p23_self_excluding_coverage |
| 21 | test_tier1_row21_retained_evidence_reverification_only |

Row 21 is outside P22's capability conjunction but is a mandatory Tier-1 row.

The row-21 test must construct only repository-retained subjects and assert all of the following:

1. resolve B and remeasure retained projection subjects;
2. read exact retained S8 from S13;
3. resolve parent S7 and read exact verifier-produced S1;
4. reconstruct the §10.3 expected entitlement policy from exact S1;
5. rerun type-strict P7;
6. rerun exact-S8 P8 including parsed S8 == parsed retained embedded entitlement payload;
7. check retained event-time provenance result as a record;
8. assert no host dependency adapter, census adapter, otool path, live build adapter or codesign leaf is invoked;
9. assert historical B1 is metadata only and is not a current gate;
10. assert B is never passed as a codesign subject;
11. assert the result contains no claim of historical N5 event re-observation.

## 12. Implementation tasks

### Task 1: Shared closed constants, enums and result contracts

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_constants.py
- Create tests/gate0/unit/test_evidence_constants.py

**Dependencies:** none.

**RED test content**

~~~python
def test_revision18_constants_and_shared_contracts_are_closed():
    assert PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 == 32
    assert OPTIONAL_TOOL_SEED_REGISTRY_V1 == ()
    assert len(MACHO_HEADER64_FIELDS_V1) == 8
    assert len(MACHO_LOAD_COMMAND_POLICY_V1) == 54
    accepted = {
        value for value, row in MACHO_LOAD_COMMAND_POLICY_V1.items()
        if row.disposition in {
            LoadCommandDisposition.DEPENDENCY_EDGE,
            LoadCommandDisposition.SUPPORTED_NONEDGE,
        }
    }
    assert len(accepted) == 43
    assert accepted == set(MACHO_LOAD_COMMAND_STRUCTURE_V1)
    assert tuple(ReferenceClass) == (
        ReferenceClass.PATH_REFERENCE,
        ReferenceClass.FILE_BLOB_REFERENCE,
        ReferenceClass.COMMIT_OBJECT_REFERENCE,
        ReferenceClass.AUTHORITY_DESIGN_RECORD_REFERENCE,
    )
    assert tuple(RetentionMode) == (
        RetentionMode.RETAINED_OBJECT,
        RetentionMode.RETAINED_SEAL_TIME_MEASUREMENT_ONLY,
    )
    r = Tier1GateResult(Tier1Phase.PRE_ENTRY, False, ())
    assert r.phase is Tier1Phase.PRE_ENTRY
~~~

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_constants.py -q
~~~

**Expected RED reason:** import failure because macos_stage_b_evidence_constants does not yet exist.

**Minimal implementation:** add immutable enums/dataclasses and literal Revision-18 tables; copy all 54 numeric rows, all 43 accepted structural rows, the eight Header64 fields, failure-code/predicate vocabulary, four P19 classes, two P20 modes, and the shared typed contracts in §5. Do not derive the command vocabulary from a parser library.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_constants.py -q
~~~

**Expected GREEN result:** all Task-1 tests pass.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_constants.py tests/gate0/unit/test_evidence_constants.py
git commit -m "feat(gate0): add Revision-18 evidence contracts"
~~~

### Task 2: Project-owned Mach-O parser and complete structural fixtures

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_macho.py
- Create tests/gate0/unit/test_evidence_macho.py

**Dependencies:** Task 1.

**Test-only helper definition — place this before its first test use**

~~~python
def make_thin_arm64(
    *,
    ncmds: int,
    commands: bytes,
    filetype: int = 2,
    flags: int = 0,
    reserved: int = 0,
    cpusubtype: int = 0,
) -> bytes:
    header = struct.pack(
        "<IiiIIIII",
        0xFEEDFACF,
        0x0100000C,
        cpusubtype,
        filetype,
        ncmds,
        len(commands),
        flags,
        reserved,
    )
    assert len(header) == 32
    return header + commands
~~~

The layout is exactly the 32-byte little-endian Header64:
magic u32, cputype i32, cpusubtype i32, filetype u32, ncmds u32, sizeofcmds u32 equal to len(commands), flags u32, reserved u32; supplied commands begin at byte offset 32.

**RED test content**

~~~python
def test_header64_is_32_bytes_and_command_region_starts_at_32():
    image = make_thin_arm64(ncmds=0, commands=b"")
    parsed = MACHO_NATIVE_CONTAINER_PARSE_V1(image)
    assert parsed.header.header_size == 32
    assert parsed.load_command_region == (32, 32)

def test_supported_magic_with_truncated_header_fails_closed():
    with pytest.raises(MachOValidationError):
        MACHO_NATIVE_CONTAINER_PARSE_V1(bytes.fromhex("cffaedfe") + b"\x00" * 20)
~~~

Add parameterized RED cases for every FAT32/FAT64 boundary, all eight Header64 rows, all 54 numeric policy rows, every accepted structural row, and every required malformed accepted-command variant.

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_macho.py -q
~~~

**Expected RED reason:** import failure because macos_stage_b_evidence_macho does not yet exist.

**Minimal implementation:** explicit bytes-only integer decoding; project-owned container/FAT/Header64/load-command validation; exact arm64 subtype closure; exact ncmds/sizeofcmds consumption; no otool, file, ctypes Mach-O parser, or third-party parser.

Define exact production entry:

~~~python
def MACHO_NATIVE_CONTAINER_PARSE_V1(data: bytes) -> ParsedMachO
~~~

Test-only helpers build_minimal_command_fixture and exercise_command_fixture may share builders, but malformed structural variants must remain separate executable cases.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_macho.py -q
~~~

**Expected GREEN result:** all Task-2 tests pass.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_macho.py tests/gate0/unit/test_evidence_macho.py
git commit -m "feat(gate0): add closed Mach-O parser"
~~~

### Task 3: M1R wrapper, canonicalization, stable census and exact native manifest

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_runtime.py
- Create tests/gate0/unit/test_evidence_runtime.py
- Modify tests/gate0/conftest.py by appending Evidence-DAG fixtures only

**Dependencies:** Tasks 1 and 2.

**RED test content**

~~~python
@pytest.mark.parametrize("payload", [b"", b"x", b"xy", b"xyz"])
def test_rr18_2_n01_short_bytes_never_enter_native_parser(monkeypatch, payload):
    calls = 0

    def counted(data):
        nonlocal calls
        calls += 1
        raise AssertionError("native parser must not be called")

    monkeypatch.setattr(runtime, "MACHO_NATIVE_CONTAINER_PARSE_V1", counted)
    assert runtime.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(payload) is NativeCandidateClassification.NON_NATIVE
    assert calls == 0

@pytest.mark.parametrize(
    "hops,expected_expansions,expected_reason",
    [
        (31, 31, None),
        (32, 32, None),
        (33, 32, "CANONICALIZATION_FAILURE_HOP_LIMIT"),
    ],
)
def test_project_symlink_hop_boundary(chain_fs, hops, expected_expansions, expected_reason):
    fs = chain_fs(hops)
    result = canonicalize_path_v1(fs.start, fs=fs)
    assert fs.expansion_count == expected_expansions
    assert result.reason == expected_reason

def test_repeated_pathname_before_ceiling_is_cycle(cycle_fs):
    result = canonicalize_path_v1(cycle_fs.start, fs=cycle_fs)
    assert result.reason == "SYMLINK_CYCLE"
~~~

Additional exact RED contracts:
- fresh-path chain attempting expansion 33 returns hop-limit;
- stricter simulated host primitive failure maps fail-closed without changing 32;
- looser simulated host limit still produces no expansion 33;
- ordinary unlisted four-byte prefix -> NON_NATIVE without parser call;
- listed rejected magic -> UNSUPPORTED_MACHO_CANDIDATE;
- supported malformed -> parser invoked and UNSUPPORTED_MACHO_CANDIDATE;
- supported valid -> NATIVE_MEMBER;
- complete Census A/B insertion/removal/rename/kind/retarget/native-digest mutations fail;
- ordinary NON_NATIVE content change with stable pathname/kind/classification may pass;
- duplicate manifest row and each overflow fail;
- traversal-order permutations serialize identically;
- exact serialization ends after the final 32 raw digest bytes, with no newline or separator.

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_runtime.py -q
~~~

**Expected RED reason:** import failure because macos_stage_b_evidence_runtime does not yet exist.

**Minimal implementation:** implement §7 exactly. The production classifier has one bytes parameter only. Implement CensusFS as the filesystem observation protocol, stable Census A/B, Census-A immutable native images, root-disjointness, file-symlink target ownership, profile comparison and exact manifest serialization. Synthetic fixtures do not set the real baseline.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_runtime.py -q
~~~

**Expected GREEN result:** all Task-3 tests pass, including exactly four RR18-2-N01 cases.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_runtime.py tests/gate0/unit/test_evidence_runtime.py tests/gate0/conftest.py
git commit -m "feat(gate0): add M1R stable runtime closure"
~~~

### Task 4: Git object plumbing — predecessor for authority

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_git.py
- Create tests/gate0/unit/test_evidence_git.py

**Dependencies:** Task 1.

This task is an explicit predecessor of Task 5. Task 5 may not consume Git primitives before this task lands.

**RED test content**

~~~python
def test_read_blob_at_uses_committed_object_not_mutable_worktree(tmp_git_repo):
    commit = tmp_git_repo.commit_file("x.txt", b"committed")
    tmp_git_repo.write_worktree("x.txt", b"mutated")
    assert read_blob_at(commit, "x.txt") == b"committed"

def test_reachable_generation_identities_are_distinct(tmp_git_repo):
    head = tmp_git_repo.commit_s10_generation_ids(["g1", "g1", "g2"])
    assert reachable_committed_generation_identities(head) == ("g1", "g2")
~~~

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_git.py -q
~~~

**Expected RED reason:** import failure because macos_stage_b_evidence_git does not yet exist.

**Minimal implementation:** this is the only Evidence-DAG module allowed to invoke Git subprocesses. Implement exact commit:path byte reads, object type checks, strict ancestry, tree/blob reads, additive diffs, reachable committed S10 generation-identity enumeration, and temporary-repository test support. Use argv arrays, shell=False, capture_output=True; normalize failures without depending on localized human text.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_git.py -q
~~~

**Expected GREEN result:** all Task-4 tests pass.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_git.py tests/gate0/unit/test_evidence_git.py
git commit -m "feat(gate0): add evidence Git plumbing"
~~~

### Task 5: Verifier authority, exact P2 generation identity and closed S3/S4 echoes

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_authority.py
- Create tests/gate0/unit/test_evidence_authority.py

**Dependencies:** Tasks 1 and 4.

**RED test content**

~~~python
@pytest.mark.parametrize(
    "field",
    [
        "base_controller_commit",
        "applicable_spec_blob",
        "applicable_plan_blob",
        "generation_ordinal",
    ],
)
def test_generation_identity_changes_for_each_normative_input(authority, field):
    baseline = derive_generation_identity(authority)
    mutated = replace(
        authority,
        **{
            field: (
                authority.generation_ordinal + 1
                if field == "generation_ordinal"
                else mutate_lower_hex(getattr(authority, field))
            )
        },
    )
    assert derive_generation_identity(mutated) != baseline

def test_applicable_plan_blob_comes_only_from_fixed_rev18_source(tmp_git_repo):
    controller = tmp_git_repo.commit_required_authority_paths()
    authority = derive_authority_tuple(controller)
    expected = blob_id_at(
        controller,
        "docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md",
    )
    assert authority.applicable_plan_blob == expected

def test_ordinal_is_one_plus_distinct_reachable_committed_identities(tmp_git_repo):
    controller = tmp_git_repo.commit_s10_generation_ids(["g1", "g1", "g2"])
    assert derive_authority_tuple(controller).generation_ordinal == 3

def test_committed_identity_reuse_is_rejected():
    candidate = "a" * 64
    committed = ("b" * 64, candidate)
    with pytest.raises(EvidenceDagError) as exc:
        authority._reject_committed_identity_reuse(candidate, committed)
    assert exc.value.code is EvidenceFailureCode.GENERATION_IDENTITY_COLLISION
~~~

The forced_test_collision helper is test-only and is not a production argument.

Also mutate every S3 authority echo independently and every active-state S4 key/missing/extra/duplicate/alias/type case.

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_authority.py -q
~~~

**Expected RED reason:** import failure because macos_stage_b_evidence_authority does not yet exist.

**Minimal implementation:** implement §6 byte-for-byte. derive_authority_tuple resolves all Git values with Task 4. P19 arm-d source uses the Revision-18 ruling at the frozen future controller evaluation. Owner/reviewer/moderator objects remain separately pinned evidence and never substitute for future controller authority. No producer echo defines any tuple member.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_authority.py -q
~~~

**Expected GREEN result:** all Task-5 tests pass.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_authority.py tests/gate0/unit/test_evidence_authority.py
git commit -m "feat(gate0): add verifier authority and P2 identity"
~~~

### Task 6: Canonical S1/S2/S3/S4 snapshots and dependency closure

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_snapshot.py
- Create tests/gate0/unit/test_evidence_snapshot.py

**Dependencies:** Tasks 2, 3, 4 and 5.

**RED test content**

~~~python
def test_s1_ignores_producer_dependency_universe(snapshot_fixture):
    producer = snapshot_fixture.producer_config(
        tool_dependency_roots=["/attacker/tool"],
        python_dependency_roots=["/attacker/python"],
    )
    result = derive_frozen_snapshots(snapshot_fixture.verifier_inputs, producer)
    assert b"/attacker/tool" not in result.s1.data
    assert b"/attacker/python" not in result.s1.data

def test_same_census_a_bytes_drive_parse_and_materialization(snapshot_fixture):
    source = snapshot_fixture.native_source_that_changes_on_second_read()
    derive_frozen_snapshots(snapshot_fixture.with_native_source(source), snapshot_fixture.producer)
    assert source.read_count == 1
~~~

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_snapshot.py -q
~~~

**Expected RED reason:** import failure because macos_stage_b_evidence_snapshot does not yet exist.

**Minimal implementation:** deterministic context-sensitive fixed point keyed exactly by canonical source identity plus originating governed executable context; resolve loader/executable/rpath rules, Domain P/H and system exclusion using Census-A immutable native images; verifier derives membership/cardinality/family/order; materialization uses the same captured bytes. Produce FrozenArtifact objects for S1/S2/S3/S4. render_s2_from_s1 has exact signature:

~~~python
def render_s2_from_s1(s1_bytes: bytes) -> bytes
~~~

Validate C² execution_mode and target_safety_validation_ref as envelope fields only; do not resurrect a target-safety predicate.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_snapshot.py -q
~~~

**Expected GREEN result:** all Task-6 tests pass.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_snapshot.py tests/gate0/unit/test_evidence_snapshot.py
git commit -m "feat(gate0): add verifier frozen snapshots"
~~~

### Task 7: S7 anchor creation and verification

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_anchor.py
- Create tests/gate0/unit/test_evidence_anchor.py

**Dependencies:** Tasks 4 and 6.

**RED test content**

~~~python
def test_s7_anchor_is_exact_closed_set_and_parent(tmp_git_repo, frozen_artifacts):
    result = create_s7_anchor(tmp_git_repo.s0, frozen_artifacts)
    assert result.parent_commit_sha == tmp_git_repo.s0
    assert tuple(a.repository_path for a in result.anchored) == tuple(
        a.repository_path for a in frozen_artifacts
    )
    assert verify_s7_anchor(result, frozen_artifacts).passed is True

@pytest.mark.parametrize("mutation", ["missing", "extra", "changed", "wrong_parent"])
def test_s7_anchor_mutations_fail(anchor_mutation_fixture, mutation):
    verification = anchor_mutation_fixture(mutation)
    assert verification.passed is False
~~~

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_anchor.py -q
~~~

**Expected RED reason:** import failure because macos_stage_b_evidence_anchor does not yet exist.

**Minimal implementation:** implement the exact signatures from §5.2. S7 parent is governed S0 and adds exactly S1/S2/S3/S4. Re-read each object from Git before returning success. Post-boundary worktree mutation causes P18b failure; no real build is used.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_anchor.py -q
~~~

**Expected GREEN result:** all Task-7 tests pass.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_anchor.py tests/gate0/unit/test_evidence_anchor.py
git commit -m "feat(gate0): add exact S7 anchor"
~~~

### Task 8: N4a origin-preserving boundary and Python-to-shell adapter

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_boundary.py
- Create tests/gate0/unit/test_evidence_boundary.py

**Dependencies:** Tasks 1 and 6.

**RED test content**

~~~python
def test_n4a_primitive_has_exactly_five_retained_fields():
    assert tuple(f.name for f in fields(N4ABoundaryPrimitive)) == (
        "format",
        "renderer_input_sha256",
        "renderer_input_octets",
        "signer_entitlements_sha256",
        "signer_entitlements_octets",
    )

def test_build_adapter_passes_only_verifier_owned_s2_destination_and_identity(
    monkeypatch, frozen_s1, frozen_s2, verifier_destination, verifier_identity
):
    observed = {}

    def fake_process(argv, *, cwd, env):
        observed["argv"] = argv
        observed["cwd"] = cwd
        observed["env"] = dict(env)
        verifier_destination.materialize_fake_application()
        return subprocess.CompletedProcess(argv, 0, stdout=b"", stderr=b"")

    monkeypatch.setattr(boundary, "_run_stage_b_build_process", fake_process)
    result = measure_and_handoff_n4a(
        frozen_s1,
        frozen_s2,
        verifier_destination,
        verifier_identity,
    )
    assert observed["env"]["GATE0_STAGE_B_SEALED_DESTINATION"] == str(verifier_destination.application_path)
    assert observed["env"]["STAGE_B_SIGN_IDENTITY"] == verifier_identity.value
    frozen_path = Path(observed["env"]["GATE0_STAGE_B_FROZEN_S2"])
    assert frozen_path.read_bytes() == frozen_s2.data
    assert "STAGE_B_DISCOVERY" not in observed["env"]
    assert "STAGE_B_ENTITLEMENTS" not in observed["env"]
    assert "STAGE_B_OUTPUT_ROOT" not in observed["env"]
    assert isinstance(result.transient_application, N4ATransientApplication)
~~~

Add exact negative-domain tests for all A/B/C surfaces in §8, plus explicit measurer=, setter and registry falsifiers, replay/current-copy/second-use/stale-copy capability cases, same-object identity handoff and equal-value recomputation rejection.

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_boundary.py -q
~~~

**Expected RED reason:** import failure because macos_stage_b_evidence_boundary does not yet exist.

**Minimal implementation:** implement §5.6 and §8 exactly. One production boundary, one fixed private measurement leaf, one post-return core, invocation-private continuity state, opaque single-use capability, exact five-field retained primitive. Implement the Python-to-shell adapter and exact environment rule without running it during tests. No oracle implementation is production-importable.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_boundary.py -q
~~~

**Expected GREEN result:** all Task-8 tests pass; no Swift or codesign process runs.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_boundary.py tests/gate0/unit/test_evidence_boundary.py
git commit -m "feat(gate0): add N4a verifier boundary"
~~~

### Task 9: Privacy projection and S9 seal

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_projection.py
- Create src/gate0/feasibility/macos_stage_b_evidence_seal.py
- Create tests/gate0/unit/test_evidence_projection.py
- Create tests/gate0/unit/test_evidence_seal.py

**Dependencies:** Tasks 2, 4, 7 and 8.

Task 7 is mandatory because P5a requires parent(B) = S7.

**RED test content**

~~~python
def test_s9_parent_is_exact_s7_and_projection_is_additive(
    tmp_git_repo, s7_anchor, n4a_result_with_synthetic_application
):
    b = seal_n4b(
        s7=s7_anchor,
        capability=n4a_result_with_synthetic_application.seal_capability,
    )
    assert commit_parent(b.commit_sha) == s7_anchor.commit_sha
    assert projection_paths(b) == EXPECTED_PROJECTION_PATHS

def test_projection_elides_requirements_and_cms_bytes_but_retains_only_lawful_digests(
    synthetic_signed_image
):
    projection = project_signed_image(synthetic_signed_image)
    assert projection.requirements_bytes is None
    assert projection.cms_bytes is None
    assert projection.special_slot_state[-4] == bytes(32)
    assert projection.special_slot_state[-6] == bytes(32)
~~~

Also test all forbidden declared/textual personal classes and the CodeDirectory structural-residual rule without falsely claiming that retained CodeDirectory contains no team identifier.

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py -q
~~~

**Expected RED reason:** import failure because projection/seal modules do not yet exist.

**Minimal implementation:** parse the supported synthetic signed-image fixture; retain only the Revision-18 projection; Requirements/CMS bytes are not retained; their two lawful measurement digests are retained; -4/-6 are required all-zero slot state outside P20. N4b accepts only the fresh Task-8 capability and serializes exactly the five N4a primitive fields. Commit B has parent S7 and adds exact projection paths; B tree contains no B self-identity.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py -q
~~~

**Expected GREEN result:** all Task-9 tests pass.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_projection.py src/gate0/feasibility/macos_stage_b_evidence_seal.py tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py
git commit -m "feat(gate0): add privacy-reduced S9 seal"
~~~

### Task 10: Positive N5 S8 extraction and type-strict entitlement policy

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_s8.py
- Create tests/gate0/unit/test_evidence_s8.py

**Dependencies:** Tasks 6, 8 and 9.

**RED test content**

~~~python
def test_n5_positive_subject_binding_and_exact_s8_bytes(
    monkeypatch, n4a_transient_application
):
    exact = b"<?xml version='1.0'?><plist><dict/></plist>\n"
    seen = []

    def fake_leaf(application):
        seen.append(application)
        return subprocess.CompletedProcess(
            args=["/usr/bin/codesign", "-d", "--entitlements", ":-"],
            returncode=0,
            stdout=exact,
            stderr=b"diagnostic",
        )

    monkeypatch.setattr(s8mod, "_run_codesign_entitlements", fake_leaf)
    observed = extract_s8_from_n4a_application(n4a_transient_application)
    assert seen == [n4a_transient_application]
    assert observed == exact

def test_substituted_subject_is_rejected_before_private_codesign_leaf(
    monkeypatch, forged_application
):
    called = False

    def forbidden_leaf(application):
        nonlocal called
        called = True
        raise AssertionError

    monkeypatch.setattr(s8mod, "_run_codesign_entitlements", forbidden_leaf)
    with pytest.raises(EvidenceDagError) as exc:
        extract_s8_from_n4a_application(forged_application)
    assert exc.value.code is EvidenceFailureCode.SIGNED_BYTES_NOT_VERIFIER_DERIVED
    assert called is False

def test_commit_b_is_not_an_n5_codesign_subject(commit_b_reference):
    with pytest.raises(TypeError):
        extract_s8_from_n4a_application(commit_b_reference)
~~~

Add:
- inspect.signature assertion showing the extractor has exactly one parameter named application;
- CLI parser test proving no app/bundle selector reaches it;
- fixed private leaf argv assertion for /usr/bin/codesign -d --entitlements :- plus the private N4a subject;
- exact S8 byte retention test;
- parsed S8 == parsed embedded payload;
- Boolean true vs numeric 1;
- array vs scalar;
- string vs non-string;
- exact renderer order;
- missing/extra key;
- path widening;
- all four prohibited network entitlement keys.

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_s8.py -q
~~~

**Expected RED reason:** import failure because macos_stage_b_evidence_s8 does not yet exist.

**Minimal implementation:** implement §5.7. No caller-provided path is accepted. The subject comes only from the verifier-owned N4a transient handle. The private subprocess leaf is fixed. Expected policy is reconstructed only from exact canonical S1 and frozen renderer/schema semantics: app-sandbox Boolean true; exact sorted read-only array; exact one-element read-write array; no other key. Return S8 bytes exactly.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_s8.py -q
~~~

**Expected GREEN result:** all Task-10 tests pass and no real codesign executes.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_s8.py tests/gate0/unit/test_evidence_s8.py
git commit -m "feat(gate0): add verifier-owned N5 S8 extraction"
~~~

### Task 11: P19 reference closure and P20 two-mode retention

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_references.py
- Create src/gate0/feasibility/macos_stage_b_evidence_retention.py
- Create tests/gate0/unit/test_evidence_references.py
- Create tests/gate0/unit/test_evidence_retention.py

**Dependencies:** Tasks 4, 5, 9 and 10.

**RED test content**

~~~python
@pytest.mark.parametrize("reference_class", list(ReferenceClass))
def test_p19_each_reference_class_resolves_exactly_one_arm(reference_fixture, reference_class):
    reference, context, expected_arm = reference_fixture(reference_class)
    result = resolve_p19_reference(reference, context)
    assert result.passed is True
    assert result.resolved_arm == expected_arm

def test_p20_mode_is_verifier_assigned_not_artifact_selected(retention_fixture):
    value = retention_fixture.value_with_fake_field("retention_mode", "RETAINED_OBJECT")
    with pytest.raises(EvidenceDagError):
        assign_p20_retention(value, retention_fixture.context)
~~~

Add arm-d tests substituting reviewer/sibling/later refs and each tuple component; exact authority bytes/decision id/P17 digest; Mode-B tests requiring closed key membership + P12 lawful elision + proven-absent preimage; retained preimage forces Mode A; -4/-6 are absent from RecordedEvidenceValue enumeration.

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_references.py tests/gate0/unit/test_evidence_retention.py -q
~~~

**Expected RED reason:** import failure because reference/retention modules do not yet exist.

**Minimal implementation:** implement exact §5.3/§5.4 signatures. P19 exactly four classes/arms. P20 exactly two verifier-assigned modes and exact two-member MEASUREMENT_ONLY_DIGEST_KEYS. No selector field or third mode.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_references.py tests/gate0/unit/test_evidence_retention.py -q
~~~

**Expected GREEN result:** all Task-11 tests pass.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_references.py src/gate0/feasibility/macos_stage_b_evidence_retention.py tests/gate0/unit/test_evidence_references.py tests/gate0/unit/test_evidence_retention.py
git commit -m "feat(gate0): add P19 P20 closure"
~~~

### Task 12: Result serializers, reproducibility and S13 package — no evaluator dependency

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_results.py
- Create src/gate0/feasibility/macos_stage_b_evidence_package.py
- Create tests/gate0/unit/test_evidence_results.py
- Create tests/gate0/unit/test_evidence_package.py

**Dependencies:** Tasks 1, 7, 10 and 11.

Task 12 consumes the Tier1GateResult type from Task 1, not the Task-13 evaluator.

Exact S11 interface:

~~~python
@dataclass(frozen=True)
class S11Inputs:
    predicate_results: tuple[tuple[str, bool], ...]
    anchored_digests: tuple[tuple[str, str], ...]
    policy_closure_result: bool
    decision_record_id: str
    authority_record_sha256: str

def serialize_s11(
    inputs: S11Inputs,
    tier1_result: Tier1GateResult,
) -> bytes
~~~

Real orchestration later passes the actual Task-13 verifier result. Unit tests use explicit synthetic typed gate results.

**RED test content**

~~~python
def test_s11_serializes_supplied_typed_gate_result_without_evaluating_it(s11_inputs):
    synthetic = Tier1GateResult(
        phase=Tier1Phase.GENERATION_REASSERTION,
        passed=False,
        rows=(
            Tier1RowResult(
                row_id=19,
                kind=Tier1RowKind.AGGREGATE,
                predicate_ids=("P22",),
                passed=False,
                failure_code=EvidenceFailureCode.GENERATION_B_TIER1_GATE_UNMET,
            ),
        ),
    )
    record = parse_json(serialize_s11(s11_inputs, synthetic))
    assert record["tier1_gate_state"] == "FAIL"

def test_result_order_is_s11_then_s12_then_s10(result_builder):
    with pytest.raises(EvidenceDagError):
        result_builder.create_s10_before_s12()
~~~

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_results.py tests/gate0/unit/test_evidence_package.py -q
~~~

**Expected RED reason:** import failure because result/package modules do not yet exist.

**Minimal implementation:** S11 records predicate results, anchored digests, policy closure, supplied typed actual gate result, Revision-18 decision id and exact authority digest. S12 proves exact rerender and non-vacuity. S10 is last, self-excluding, records B commit/tree/member blobs and required result identities. S13 is parented by S9 and adds exact S8/S11/S12/S10 with empty MDRT diffs over S7..S9, S9..S13 and S7..S13.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_results.py tests/gate0/unit/test_evidence_package.py -q
~~~

**Expected GREEN result:** all Task-12 tests pass.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_results.py src/gate0/feasibility/macos_stage_b_evidence_package.py tests/gate0/unit/test_evidence_results.py tests/gate0/unit/test_evidence_package.py
git commit -m "feat(gate0): add result and package artifacts"
~~~

### Task 13: 21-row phase-aware Tier-1 gate and row-preserving 316 matrix

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_gate.py
- Create tests/gate0/unit/test_evidence_gate.py
- Create tests/gate0/unit/test_evidence_adversarial.py

**Dependencies:** Tasks 1 through 12.

**RED test content**

~~~python
def test_tier1_has_exact_row_kinds_and_count():
    assert len(TIER1_ROW_DEFINITIONS) == 21
    assert [r.kind for r in TIER1_ROW_DEFINITIONS[:18]] == [Tier1RowKind.CAPABILITY] * 18
    assert TIER1_ROW_DEFINITIONS[18].kind is Tier1RowKind.AGGREGATE
    assert TIER1_ROW_DEFINITIONS[19].kind is Tier1RowKind.CLOSURE
    assert TIER1_ROW_DEFINITIONS[20].kind is Tier1RowKind.REVERIFICATION
    assert TIER1_ROW_DEFINITIONS[20].predicate_ids == ()

def test_tier1_row21_retained_evidence_reverification_only(retained_row21_fixture, monkeypatch):
    def forbidden_call(*args, **kwargs):
        raise AssertionError("row 21 must be repository-only")

    monkeypatch.setattr(retained_row21_fixture, "host_dependency_observer", forbidden_call)
    monkeypatch.setattr(retained_row21_fixture, "codesign_leaf", forbidden_call)
    result = evaluate_row21_retained_reverification(retained_row21_fixture.subject)
    assert result.passed is True
    assert retained_row21_fixture.used_exact_s8_from_s13 is True
    assert retained_row21_fixture.used_exact_s1_from_parent_s7 is True
    assert retained_row21_fixture.reconstructed_policy_from_s1 is True
    assert retained_row21_fixture.used_historical_b1_as_gate is False
    assert retained_row21_fixture.used_b_as_codesign_subject is False

def test_adversarial_projection_is_exactly_row_preserving(normative_matrix_rows, executable_mapping):
    assert len(normative_matrix_rows) == 316
    assert len(executable_mapping) == 316
    expected = {f"REV18-ADV-{n:03d}" for n in range(1, 317)}
    assert {row.row_id for row in normative_matrix_rows} == expected
    assert set(executable_mapping) == expected
~~~

Also add the 21 named tests from §11, phase-separation tests for rows 2/4, P22 conjunction, P23 self-excluding coverage, immutable spec blob/count check, and the 316-row parameterized execution from §9.

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_gate.py tests/gate0/unit/test_evidence_adversarial.py -q
~~~

**Expected RED reason:** import failure because macos_stage_b_evidence_gate does not yet exist.

**Minimal implementation:** table-driven named row callables; no producer boolean can satisfy a row. Implement exact pre-entry, generation-reassertion and later-audit evaluators from §5.5. Rows 2/4 use capability arms pre-entry and require retained S9 + parent S7 event evidence for generation/later phases. Row 19 is P22 over rows 1–18 only. Row 20 is P23 with P23 excluded from its own domain. Row 21 is mandatory but outside P22 and performs only retained-evidence re-verification. Implement the immutable 316-row parser/mapping/execution contract from §9; no attack-family sampling.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_gate.py tests/gate0/unit/test_evidence_adversarial.py -q
~~~

**Expected GREEN result:** all Task-13 tests pass; the matrix test reports exactly 316 executed parameter identities and no unmapped/duplicate/extraneous id.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_gate.py tests/gate0/unit/test_evidence_gate.py tests/gate0/unit/test_evidence_adversarial.py
git commit -m "feat(gate0): add complete Tier-1 gate"
~~~

### Task 14: Orchestrator and non-live CLI

**Files**
- Create src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py
- Create scripts/stage-b-evidence-dag.py
- Create tests/gate0/unit/test_evidence_orchestrator.py
- Create tests/gate0/unit/test_stage_b_evidence_dag_cli.py

**Dependencies:** Tasks 7 through 13.

**RED test content**

~~~python
def test_orchestrator_records_actual_verifier_gate_result_in_s11(orchestrator_fixture):
    actual = orchestrator_fixture.actual_generation_gate_result()
    s11 = orchestrator_fixture.build_s11_with_actual_result(actual)
    assert parse_json(s11)["tier1_gate_state"] == ("PASS" if actual.passed else "FAIL")

def test_cli_has_no_n5_subject_retargeting_argument(cli_parser):
    option_strings = {
        option
        for action in cli_parser._actions
        for option in action.option_strings
    }
    forbidden = {"--app", "--bundle", "--signed-app", "--app-path", "--bundle-path"}
    assert option_strings.isdisjoint(forbidden)
~~~

Also reject N4b before N4a, N6 before N5, N7 before S10, and any Generation-B entry while baseline is NOT_OBSERVED.

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_orchestrator.py tests/gate0/unit/test_stage_b_evidence_dag_cli.py -q
~~~

**Expected RED reason:** import failure because orchestrator/CLI do not yet exist.

**Minimal implementation:** orchestrator sequences typed outputs and does not rederive security truth. The generation path calls Task-13 evaluator first, then passes that exact Tier1GateResult to Task-12 serialize_s11. CLI provides only static-check, tier1-preentry and verify-package. No CLI command executes build/sign/live probe/Generation B, and no argument can retarget the N5 subject.

**GREEN command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_orchestrator.py tests/gate0/unit/test_stage_b_evidence_dag_cli.py -q
~~~

**Expected GREEN result:** all Task-14 tests pass.

**Commit**

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py scripts/stage-b-evidence-dag.py tests/gate0/unit/test_evidence_orchestrator.py tests/gate0/unit/test_stage_b_evidence_dag_cli.py
git commit -m "feat(gate0): add evidence DAG orchestration"
~~~

### Task 15: Static shell-boundary integration and unconditional scratch ignore

**Files**
- Modify scripts/stage-b-build-app.sh
- Create tests/gate0/unit/test_stage_b_evidence_build_boundary.py
- Modify .gitignore

**Dependencies:** Tasks 8 and 14.

No test executes the shell script, Swift build or codesign.

**RED test content**

~~~python
def test_shell_requires_only_verifier_frozen_s2_and_sealed_destination(script_text):
    assert "GATE0_STAGE_B_FROZEN_S2" in script_text
    assert "GATE0_STAGE_B_SEALED_DESTINATION" in script_text
    assert "stage-b-discover-host.py" not in script_text
    assert "stage-b-render-entitlements.py" not in script_text
    assert "STAGE_B_DISCOVERY" not in script_text
    assert "STAGE_B_ENTITLEMENTS" not in script_text
    assert "STAGE_B_OUTPUT_ROOT" not in script_text

def test_shell_does_not_perform_n5_entitlement_extraction(script_text):
    assert "codesign -dvvv --entitlements" not in script_text
    assert "codesign-entitlements.txt" not in script_text
    assert "designated-requirement.txt" not in script_text

def test_root_gitignore_contains_exact_stage_b_scratch_rule(repo_root):
    lines = (repo_root / ".gitignore").read_text().splitlines()
    assert ".stage-b-build/" in lines
~~~

**RED command**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_stage_b_evidence_build_boundary.py -q
~~~

**Expected RED reason:** tests fail against the frozen base because the current shell re-runs discovery/rendering, does not require the two verifier-owned variables, performs its own extraction/requirement capture, and .stage-b-build/ is absent from .gitignore.

**Minimal implementation:**
- require non-empty GATE0_STAGE_B_FROZEN_S2;
- require non-empty GATE0_STAGE_B_SEALED_DESTINATION;
- retain STAGE_B_SIGN_IDENTITY only as the verifier-owned transient signing identity input;
- remove STAGE_B_DISCOVERY, STAGE_B_ENTITLEMENTS and STAGE_B_OUTPUT_ROOT derivation;
- remove stage-b-discover-host.py and stage-b-render-entitlements.py calls;
- use only GATE0_STAGE_B_FROZEN_S2 as the codesign entitlement file;
- build/copy only to GATE0_STAGE_B_SEALED_DESTINATION;
- keep build/sign/verify commands but do not perform N5 entitlement extraction inside the shell;
- remove designated-requirement scratch emission from this boundary;
- add exactly .stage-b-build/ to root .gitignore unconditionally.

**GREEN commands**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_stage_b_evidence_build_boundary.py -q
bash -n scripts/stage-b-build-app.sh
~~~

**Expected GREEN result:** unit test passes; bash -n exits 0; no build/sign process is executed.

**Commit**

~~~bash
git add scripts/stage-b-build-app.sh tests/gate0/unit/test_stage_b_evidence_build_boundary.py .gitignore
git commit -m "refactor(gate0): bind static Stage-B build boundary"
~~~

### Task 16: Full verification, independent code review and implementation receipt

**Files**
- Create docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md

**Dependencies:** Tasks 14 and 15.

This task does not authorize itself. It runs only after separate implementation authorization.

#### Step 1 — exact full verification block

Run the following block before requesting review, then run the same block again after every accepted remediation, and run it one final time after the receipt is committed.

~~~bash
/bin/bash <<'G0_REV18_VERIFY'
set -euo pipefail

test -n "$GATE0_PY"
test -n "$G0_REV18_IMPLEMENTATION_BASE"
test -n "$G0_REV18_APPROVED_PLAN_BLOB"
git cat-file -e "$G0_REV18_IMPLEMENTATION_BASE^{commit}"

echo "FV1_NEW_EVIDENCE_DAG_SUITE"
PYTHONPATH=src "$GATE0_PY" -m pytest \
  tests/gate0/unit/test_evidence_constants.py \
  tests/gate0/unit/test_evidence_macho.py \
  tests/gate0/unit/test_evidence_runtime.py \
  tests/gate0/unit/test_evidence_git.py \
  tests/gate0/unit/test_evidence_authority.py \
  tests/gate0/unit/test_evidence_snapshot.py \
  tests/gate0/unit/test_evidence_anchor.py \
  tests/gate0/unit/test_evidence_boundary.py \
  tests/gate0/unit/test_evidence_projection.py \
  tests/gate0/unit/test_evidence_seal.py \
  tests/gate0/unit/test_evidence_s8.py \
  tests/gate0/unit/test_evidence_references.py \
  tests/gate0/unit/test_evidence_retention.py \
  tests/gate0/unit/test_evidence_results.py \
  tests/gate0/unit/test_evidence_package.py \
  tests/gate0/unit/test_evidence_gate.py \
  tests/gate0/unit/test_evidence_adversarial.py \
  tests/gate0/unit/test_evidence_orchestrator.py \
  tests/gate0/unit/test_stage_b_evidence_dag_cli.py \
  tests/gate0/unit/test_stage_b_evidence_build_boundary.py -q

echo "FV2_FULL_GATE0_REGRESSION"
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q

echo "FV3_STATIC_SIDE_EFFECT_SCAN"
PYTHONPATH=src "$GATE0_PY" - <<'PY'
import ast
from pathlib import Path

root = Path(".")
prod = sorted((root / "src/gate0/feasibility").glob("macos_stage_b_evidence_*.py"))
prod += [root / "scripts/stage-b-evidence-dag.py"]
forbidden_literals = (
    "/usr/bin/otool",
    "/usr/bin/file",
    "pip install",
    "python -m pip",
    "brew install",
    "brew upgrade",
    "api.openai.com",
)
for path in prod:
    text = path.read_text(encoding="utf-8")
    for token in forbidden_literals:
        if token in text:
            raise SystemExit(f"forbidden production token {token!r} in {path}")

allowed_subprocess_modules = {
    "macos_stage_b_evidence_git.py",
    "macos_stage_b_evidence_boundary.py",
    "macos_stage_b_evidence_s8.py",
}
for path in prod:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    calls = []
    stack = []
    class Visitor(ast.NodeVisitor):
        def visit_FunctionDef(self, node):
            stack.append(node.name)
            self.generic_visit(node)
            stack.pop()
        def visit_Call(self, node):
            f = node.func
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name):
                if f.value.id == "subprocess":
                    calls.append((stack[-1] if stack else "", f.attr))
            self.generic_visit(node)
    Visitor().visit(tree)
    if calls and path.name not in allowed_subprocess_modules:
        raise SystemExit(f"unexpected subprocess call site in {path}: {calls}")
    if path.name == "macos_stage_b_evidence_boundary.py":
        if any(name != "_run_stage_b_build_process" for name, _ in calls):
            raise SystemExit(f"unexpected boundary subprocess call site: {calls}")
    if path.name == "macos_stage_b_evidence_s8.py":
        if any(name != "_run_codesign_entitlements" for name, _ in calls):
            raise SystemExit(f"unexpected S8 subprocess call site: {calls}")

shell = (root / "scripts/stage-b-build-app.sh").read_text(encoding="utf-8")
for forbidden in (
    "stage-b-discover-host.py",
    "stage-b-render-entitlements.py",
    "codesign -dvvv --entitlements",
    "codesign-entitlements.txt",
    "designated-requirement.txt",
):
    if forbidden in shell:
        raise SystemExit(f"forbidden shell behavior remains: {forbidden}")
print("STATIC_SIDE_EFFECT_SCAN=PASS")
PY

echo "FV4_NOT_OBSERVED_AND_RUNTIME_CLAIM_SCAN"
PYTHONPATH=src "$GATE0_PY" - <<'PY'
from pathlib import Path

receipt = Path("docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md")
if receipt.exists():
    text = receipt.read_text(encoding="utf-8")
    required = {
        "PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED",
        "GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE",
        "IMPLEMENTATION_AUTHORIZED=YES",
        "PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO",
        "VENV_PROVISIONING_EXECUTED=NO",
        "DEPENDENCY_INSTALL_EXECUTED=NO",
        "BUILD_SIGN_EXECUTED=NO",
        "GENERATION_B_EXECUTED=NO",
        "LIVE_STAGE_B_EXECUTED=NO",
        "PROVIDER_MODEL_ACTIVITY=NO",
        "PROTECTED_MEDIA_TOUCHED=NO",
    }
    missing = sorted(x for x in required if x not in text)
    if missing:
        raise SystemExit(f"receipt missing honesty fields: {missing}")
    prohibited = (
        "PYTHON_NATIVE_CLOSURE_BASELINE=MEASURED",
        "GENERATION_B_EXECUTED=YES",
        "LIVE_STAGE_B_EXECUTED=YES",
        "BUILD_SIGN_EXECUTED=YES",
        "PROFILE_FREEZE_MEASUREMENT_EXECUTED=YES",
        "PROVIDER_MODEL_ACTIVITY=YES",
        "PROTECTED_MEDIA_TOUCHED=YES",
    )
    hits = [x for x in prohibited if x in text]
    if hits:
        raise SystemExit(f"prohibited runtime claim: {hits}")
print("RUNTIME_CLAIM_SCAN=PASS")
PY

echo "FV5_CHANGED_PATH_COMPARISON"
PYTHONPATH=src "$GATE0_PY" - <<'PY'
import os
import subprocess

base = os.environ["G0_REV18_IMPLEMENTATION_BASE"]
changed = set(subprocess.check_output(
    ["git", "diff", "--name-only", base, "HEAD"],
    text=True,
).splitlines())
allowed = {
    ".gitignore",
    "scripts/stage-b-build-app.sh",
    "scripts/stage-b-evidence-dag.py",
    "src/gate0/feasibility/macos_stage_b_evidence_constants.py",
    "src/gate0/feasibility/macos_stage_b_evidence_macho.py",
    "src/gate0/feasibility/macos_stage_b_evidence_runtime.py",
    "src/gate0/feasibility/macos_stage_b_evidence_git.py",
    "src/gate0/feasibility/macos_stage_b_evidence_authority.py",
    "src/gate0/feasibility/macos_stage_b_evidence_snapshot.py",
    "src/gate0/feasibility/macos_stage_b_evidence_anchor.py",
    "src/gate0/feasibility/macos_stage_b_evidence_boundary.py",
    "src/gate0/feasibility/macos_stage_b_evidence_projection.py",
    "src/gate0/feasibility/macos_stage_b_evidence_seal.py",
    "src/gate0/feasibility/macos_stage_b_evidence_s8.py",
    "src/gate0/feasibility/macos_stage_b_evidence_references.py",
    "src/gate0/feasibility/macos_stage_b_evidence_retention.py",
    "src/gate0/feasibility/macos_stage_b_evidence_results.py",
    "src/gate0/feasibility/macos_stage_b_evidence_package.py",
    "src/gate0/feasibility/macos_stage_b_evidence_gate.py",
    "src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py",
    "tests/gate0/conftest.py",
    "tests/gate0/unit/test_evidence_constants.py",
    "tests/gate0/unit/test_evidence_macho.py",
    "tests/gate0/unit/test_evidence_runtime.py",
    "tests/gate0/unit/test_evidence_git.py",
    "tests/gate0/unit/test_evidence_authority.py",
    "tests/gate0/unit/test_evidence_snapshot.py",
    "tests/gate0/unit/test_evidence_anchor.py",
    "tests/gate0/unit/test_evidence_boundary.py",
    "tests/gate0/unit/test_evidence_projection.py",
    "tests/gate0/unit/test_evidence_seal.py",
    "tests/gate0/unit/test_evidence_s8.py",
    "tests/gate0/unit/test_evidence_references.py",
    "tests/gate0/unit/test_evidence_retention.py",
    "tests/gate0/unit/test_evidence_results.py",
    "tests/gate0/unit/test_evidence_package.py",
    "tests/gate0/unit/test_evidence_gate.py",
    "tests/gate0/unit/test_evidence_adversarial.py",
    "tests/gate0/unit/test_evidence_orchestrator.py",
    "tests/gate0/unit/test_stage_b_evidence_dag_cli.py",
    "tests/gate0/unit/test_stage_b_evidence_build_boundary.py",
    "docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md",
}
unexpected = sorted(changed - allowed)
if unexpected:
    raise SystemExit(f"unexpected changed paths: {unexpected}")
print("CHANGED_PATH_COMPARISON=PASS")
PY

echo "FV6_IMMUTABLE_PROTECTED_SURFACE"
test "$(git rev-parse HEAD:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md)" = "21e651503bff6dc2b369ad45923d16a3af8adf1c"
test "$(git rev-parse HEAD:docs/gates/gate0/rulings/2026-09-23-rr17-final-specification-closure-design-ruling.md)" = "97c8c7e0ebddad715bf1002a44d71720965735d9"
test "$(git rev-parse 51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1:docs/agent-runs/run-20260923-gate0-rev18-independent-review-v1/owner-approved-final-rev18-design.md)" = "3f6230e8663e4267eddf7cada1608ea5396708b2"
test "$(git rev-parse HEAD:docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan.md)" = "18ba38319aa67ed0995cb2cc3f8d04937f188dcc"
test "$(git rev-parse HEAD:docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v2.md)" = "$G0_REV18_APPROVED_PLAN_BLOB"
git diff --exit-code "$G0_REV18_IMPLEMENTATION_BASE" HEAD -- \
  src/gate0/feasibility/macos_stage_b_contract.py \
  src/gate0/feasibility/macos_stage_b_v3_schema.py \
  src/gate0/feasibility/macos_stage_b_v3_predicates.py \
  src/gate0/feasibility/macos_stage_b_verdict.py \
  src/gate0/feasibility/macos_stage_b_worker.py \
  scripts/stage-b-signed-controller.py \
  macos/stage_b \
  schemas/gate0
echo "IMMUTABLE_PROTECTED_SURFACE=PASS"

echo "FV7_SHELL_SYNTAX"
bash -n scripts/stage-b-build-app.sh
echo "SHELL_SYNTAX=PASS"

echo "FV8_PLACEHOLDER_AND_INTERFACE_SCAN"
PYTHONPATH=src "$GATE0_PY" - <<'PY'
import inspect
from pathlib import Path
from gate0.feasibility import macos_stage_b_evidence_runtime as runtime
from gate0.feasibility import macos_stage_b_evidence_anchor as anchor
from gate0.feasibility import macos_stage_b_evidence_boundary as boundary
from gate0.feasibility import macos_stage_b_evidence_s8 as s8
from gate0.feasibility import macos_stage_b_evidence_references as refs
from gate0.feasibility import macos_stage_b_evidence_retention as retention
from gate0.feasibility import macos_stage_b_evidence_gate as gate

paths = sorted(Path("src/gate0/feasibility").glob("macos_stage_b_evidence_*.py"))
paths += [Path("scripts/stage-b-evidence-dag.py")]
for path in paths:
    text = path.read_text(encoding="utf-8")
    for marker in ("TO" + "DO", "T" + "BD", "FIX" + "ME", "X" + "XX"):
        if marker in text:
            raise SystemExit(f"placeholder marker {marker} in {path}")

expected = {
    runtime.M1R_NATIVE_CANDIDATE_CLASSIFIER_V1: ["data"],
    anchor.create_s7_anchor: ["parent_commit_sha", "artifacts"],
    anchor.verify_s7_anchor: ["anchor", "artifacts"],
    boundary.invoke_stage_b_build_app: ["s2", "sealed_destination", "signing_identity"],
    boundary.measure_and_handoff_n4a: ["s1", "s2", "sealed_destination", "signing_identity"],
    s8.extract_s8_from_n4a_application: ["application"],
    refs.resolve_p19_reference: ["reference", "context"],
    retention.assign_p20_retention: ["value", "context"],
    retention.evaluate_p20_retention: ["assignment", "context"],
    gate.evaluate_tier1_preentry: ["inputs"],
    gate.evaluate_tier1_generation: ["inputs", "retained"],
    gate.evaluate_tier1_later_audit: ["inputs", "retained"],
}
for fn, names in expected.items():
    actual = list(inspect.signature(fn).parameters)
    if actual != names:
        raise SystemExit(f"interface mismatch {fn.__module__}.{fn.__name__}: {actual} != {names}")
print("PLACEHOLDER_AND_INTERFACE_SCAN=PASS")
PY

echo "G0_REV18_FULL_VERIFICATION=PASS"
G0_REV18_VERIFY
~~~

Expected exit semantics:

- any failed command terminates the block non-zero because set -euo pipefail is active;
- FV1: new suite passes with zero skipped tests in the new synthetic suite;
- FV2: full Gate-0 suite has no regression relative to the pre-change recorded baseline; pre-existing authorization-based deselections remain honestly reported;
- FV3 prints STATIC_SIDE_EFFECT_SCAN=PASS;
- FV4 prints RUNTIME_CLAIM_SCAN=PASS and never upgrades NOT_OBSERVED;
- FV5 prints CHANGED_PATH_COMPARISON=PASS;
- FV6 prints IMMUTABLE_PROTECTED_SURFACE=PASS;
- FV7 prints SHELL_SYNTAX=PASS;
- FV8 prints PLACEHOLDER_AND_INTERFACE_SCAN=PASS;
- final line is G0_REV18_FULL_VERIFICATION=PASS.

#### Step 2 — request independent code review

Invoke Superpowers requesting-code-review on the exact implementation candidate. Reviewer focus must include stable Census A/B, project-owned 32-hop resolver, M1R parser layering, exact native serialization, N4a oracle isolation, positive P6/N5 subject binding, P19/P20, row 21, and the 316-row executable projection.

#### Step 3 — receive review and remediate only accepted findings

Use receiving-code-review. Any unexpected test/integration failure must route through systematic-debugging. Do not widen Revision-18 architecture to satisfy a review comment without owner architecture authority.

#### Step 4 — post-review full verification rerun

Run the complete G0_REV18_VERIFY block from Step 1 again byte-for-byte after the final accepted remediation.

Expected: the same eight PASS surfaces and final G0_REV18_FULL_VERIFICATION=PASS.

#### Step 5 — create and commit implementation receipt

The receipt must contain the exact implementation candidate SHA, exact pre-change baseline command/result, exact final verification command/result, code-review identity/disposition, changed paths and at least:

PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED

GENERATION_B_ELIGIBILITY=BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE

IMPLEMENTATION_AUTHORIZED=YES

PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO

VENV_PROVISIONING_EXECUTED=NO

DEPENDENCY_INSTALL_EXECUTED=NO

BUILD_SIGN_EXECUTED=NO

GENERATION_B_EXECUTED=NO

LIVE_STAGE_B_EXECUTED=NO

PROVIDER_MODEL_ACTIVITY=NO

PROTECTED_MEDIA_TOUCHED=NO

Commit:

~~~bash
git add docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md
git commit -m "docs(gate0): record Revision-18 implementation verification"
~~~

#### Step 6 — verification-before-completion after receipt

Run the complete G0_REV18_VERIFY block once more from the receipt commit.

Expected: all eight surfaces and final G0_REV18_FULL_VERIFICATION=PASS. Only then may a later authorized implementation session claim that its bounded implementation task is complete. This does not claim Gate promotion, runtime-profile measurement, Generation B or live Stage B.

## 13. Repaired dependency graph and acyclicity proof

Exact task dependencies:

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

One valid topological order is exactly:

1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16

The graph is acyclic because every dependency of Task N is a task with a strictly smaller task number in that topological order.

Important repaired edges:

- Task 4 Git plumbing precedes Task 5 authority/P2;
- Task 7 S7 precedes Task 9 seal;
- Task 12 no longer depends on Task 13 evaluator: shared Tier1GateResult is Task-1-owned;
- Task 13 consumes Task-12 result serializers but does not provide a type Task 12 needs;
- Task 14 is the first place where the actual Task-13 evaluator result is wired into Task-12 S11 serialization.

Rolling-frontier parallelism is allowed only among tasks whose full predecessor set is complete and whose exclusive write paths do not overlap. Agent count is never a reason to violate the graph.

## 14. M01–M16 and N01–N02 closure map

| Finding | Repaired plan location |
|---|---|
| M01 P2 generation identity | §§6, Task 5, Tier-1 row 3 |
| M02 positive P6/N5 extraction | §§5.6–5.7, Task 10, Tier-1 row 6 |
| M03 Tier-1 row 21 | §§11–12 Task 13, dedicated row-21 contract |
| M04 make_thin_arm64 | Task 2 helper definition before first use |
| M05 Task 4/5 dependency | Task 4 precedes Task 5; §13 |
| M06 Task 9 requires S7 | Task 9 dependencies include Task 7; §13 |
| M07 Task12/13 cycle | shared Tier1 types in Task 1; Task 12 serializer accepts typed result; §5.5, Tasks 12–14, §13 |
| M08 exact interfaces | §5 and task-specific signatures |
| M09 N4a→shell adapter | §5.6 and Task 8 |
| M10 task-local TDD commands | every behavior task 1–15 has exact RED content/command/reason/minimal implementation/GREEN/commit |
| M11 final verification commands | Task 16 G0_REV18_VERIFY block |
| M12 no parser injection | §7.1 and Task 3 |
| M13 exact manifest serialization | §7.2 and Task 3 |
| M14 exact 32-hop semantics | §7.3 and Task 3 |
| M15 complete N4a oracle isolation | §8 and Task 8 / row 5 |
| M16 row-preserving 316 matrix | §9 and Task 13 / row 18 |
| N01 .gitignore | Task 15 unconditionally adds exactly .stage-b-build/ |
| N02 five-field N4a primitive | §5.6 and Task 8; continuity state transient/private only |

## 15. Preserved closed surfaces

This successor plan does not reopen:

- final Revision-18 authority or owner approval;
- C² amendment required = NO;
- Option A;
- A2R;
- M1R;
- PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 = 32;
- stable Census A/B;
- Census-A immutable native images;
- wrapper/parser distinction;
- 8 Header64 rows;
- 54 numeric load-command policy rows;
- 43 accepted commands;
- 43 accepted structural rows;
- context-sensitive fixed point;
- same-byte materialization;
- Domain P/H;
- system exclusion;
- OPTIONAL_TOOL_SEED_REGISTRY_V1 = empty;
- P19 exactly four classes;
- P20 exactly two modes;
- S9 privacy projection;
- Requirements/CMS byte non-retention;
- Tier-1 row-2/4 capability/event separation;
- RR18-2-N01;
- no target-safety predicate resurrection.

## 16. Plan-review acceptance checklist

Independent plan review must mechanically falsify, not merely read, the following:

1. historical v1 plan remains blob 18ba38319aa67ed0995cb2cc3f8d04937f188dcc;
2. approved spec/ruling/owner records retain their exact blobs;
3. every M01–M16 repair above exists in executable task text;
4. N01–N02 are closed;
5. P1–P25 each have implementation owner and test owner;
6. Tier-1 rows 1–21 each have a named executable contract;
7. matrix extraction yields exactly 316 normative row identities and exact mapping equality;
8. the task graph is acyclic;
9. writer ownership is exclusive;
10. every load-bearing cross-task interface has exact type/signature and failure representation;
11. every behavior task has exact RED and GREEN command closure;
12. no unresolved work-marker or unresolved interface placeholder remains;
13. P2 contains the exact four tuple members, fixed applicable-plan path and ordinal rule;
14. native-manifest serialization contains no newline/separator;
15. production M1R classifier accepts bytes only and no parser selector;
16. canonicalization asserts 31/32/attempted-33rd exact outcomes and precedence;
17. positive N5 exact-S8 extraction exists and cannot accept a caller path;
18. row 21 is dedicated and forbids host re-observation/B1-as-gate/codesign re-execution claims;
19. no real runtime evidence is claimed;
20. PYTHON_NATIVE_CLOSURE_BASELINE remains NOT_OBSERVED.

## 17. Execution authorization boundary

Independent review PASS or owner acceptance of this plan would still not execute it automatically.

A future explicit implementation authorization must identify the exact accepted plan subject/blob and implementation base. Even after synthetic implementation, the first real profile-freeze measurement remains a separate owner-authorized action. Only genuinely MEASURED digest/count evidence plus a later owner-approved seed-profile pin can move Generation-B eligibility beyond BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE.

Until then:

IMPLEMENTATION_EXECUTED = NO for this planning turn

PROFILE_FREEZE_MEASUREMENT_EXECUTED = NO

VENV_PROVISIONING_EXECUTED = NO

DEPENDENCY_INSTALL_EXECUTED = NO

BUILD_SIGN_EXECUTED = NO

GENERATION_B_EXECUTED = NO

LIVE_STAGE_B_EXECUTED = NO

PROVIDER_MODEL_ACTIVITY = NO

PROTECTED_MEDIA_TOUCHED = NO
