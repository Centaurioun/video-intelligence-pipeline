# Native macOS Gate-0 Stage-A — Python 3.14.7 Runtime Amendment

**Date:** 2026-09-13  
**Status:** USER-AUTHORIZED NARROW RUNTIME AMENDMENT  
**Amends:** `docs/superpowers/specs/2026-09-13-native-macos-gate0-execution-design.md` for Stage-A interpreter/runtime selection only  
**Approved design branch:** `design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`  
**Historical blocked Stage-A:** `implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`  
**Diagnostic evidence:** `diagnostic/python314-compat-spike-20260913@fe01c783bd21e66153e224724b57ef046e7cdfd5`  
**Diagnostic report blob:** `b24af0dc76bcc8934db88f916f643a2af6f1d947`

## 1. Purpose and historical truth

The approved native-macOS design preferred CPython 3.11.9 only to minimize simultaneous migration variables. It explicitly stated that 3.11.9 is not a scientific Gate-0 requirement and that native dependency friction should trigger a separate explicit interpreter decision.

The first Stage-A attempt reached that trigger and remains valid historical evidence:

- disposition: `STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_BLOCKED`;
- blocker: `BLOCKED_NATIVE_PYTHON_3119`;
- exact historical branch/head: `implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`.

Nothing in this amendment rewrites, edits, supersedes, or re-labels that historical run as successful. Any resumed Stage-A execution is a new attempt with explicit predecessor linkage.

## 2. Verified diagnostic evidence

The separate diagnostic commit `fe01c783bd21e66153e224724b57ef046e7cdfd5` is one commit ahead of the blocked Stage-A head and adds only:

`docs/diagnostics/2026-09-13-python314-native-compatibility-spike.md`

The committed diagnostic records:

- requested interpreter lineage: `/opt/homebrew/bin/python3`;
- executable reported by Python: `/opt/homebrew/opt/python@3.14/bin/python3.14`;
- CPython `3.14.7`;
- native `arm64`;
- platform `macosx-26.0-arm64`;
- binary-wheel resolution for the Stage-A stack;
- clean `pip check` in an isolated diagnostic environment;
- CPU-only local loading of the frozen SigLIP bundle;
- finite non-zero image and text representations of shape `(1, 768)`;
- identical image/text digests across two clean OS processes;
- unchanged frozen model-asset hashes;
- successful native synthetic FFmpeg/ffprobe time-base and PTS observation.

The diagnostic remains compatibility evidence only and is not itself Stage-A certification.

## 3. Root-cause decision

`BLOCKED_NATIVE_PYTHON_3119` is classified as an **over-specific Stage-A runtime-acquisition constraint**, not evidence that native Apple-Silicon macOS cannot execute the Gate-0 ML stack.

Exact CPython 3.11.9 is retired as the Stage-A reference-runtime requirement.

The new Stage-A reference interpreter is:

`CPython 3.14.7 / native arm64 / existing Homebrew python@3.14 lineage`

This decision is deliberately narrow. It does not authorize arbitrary Python versions and does not make `/opt/homebrew/bin/python3` alone a sufficient runtime identity.

## 4. Frozen interpreter identity requirements

A continued Stage-A attempt must revalidate the interpreter before creating the authoritative Stage-A environment. It must record at least:

- requested path: `/opt/homebrew/bin/python3`;
- `sys.executable`;
- fully resolved real path using filesystem resolution;
- exact `sys.version` and require `sys.version_info[:3] == (3, 14, 7)`;
- require `platform.machine() == "arm64"`;
- `sysconfig.get_platform()`;
- `file` output for the requested and resolved executable;
- SHA-256 of the resolved executable;
- observable Homebrew formula identity for `python@3.14`, including installed version and prefix/provenance without performing an upgrade;
- dedicated Stage-A virtual-environment interpreter identity;
- exact dependency-lock digest.

The requested path is an entrypoint, not an identity guarantee. If `/opt/homebrew/bin/python3` resolves to a different runtime, version, architecture, formula lineage, or executable digest than the continuation freezes at preflight, runtime validation must fail rather than silently drift.

`RuntimeIdentity` may retain a single canonical executable field only if the implementation stores the **resolved** executable there and the receipt/attestation separately records the requested path and resolution evidence. Do not treat a symlink string as the frozen executable identity.

## 5. Known-good direct Stage-A dependency intent

The Python 3.14.7 diagnostic exercised the following direct versions successfully. Stage-A continuation freezes this direct intent unless a reproducible resolver contradiction is observed:

```text
pytest==8.3.3
torch==2.14.0
transformers==5.17.0
tokenizers==0.23.2
sentencepiece==0.2.2
safetensors==0.8.0
Pillow==12.3.0
numpy==2.5.3
psutil==7.2.2
protobuf==7.36.1
```

The authoritative Stage-A lock remains the full resolved transitive closure with exact versions and artifact hashes. An unversioned `pip freeze` is not the authoritative lock.

## 6. Protobuf integration decision

`protobuf==7.36.1` is a required Stage-A direct dependency for this frozen runtime stack.

The diagnostic observed SigLIP tokenizer load failure without protobuf and success after adding it. Independent source verification against Transformers `v5.17.0` shows `SiglipTokenizer.__init__` explicitly invoking `requires_backends(self, "protobuf")`.

Therefore protobuf must no longer exist as an accidental diagnostic-only installation. It belongs in `requirements/gate0-macos-stage-a.in` and in the hash-pinned full lock with wheel/provenance/license evidence.

The diagnostic protobuf artifact was recorded as a universal2 abi3 wheel with SHA-256:

`3cf2ee25d006cee57294a1196ea43b37feb78e0dcd1e8af5c1aeddb777655aca`

The continuation must independently resolve and verify the selected artifact under its own authoritative lock; it must not merely copy the diagnostic hash without checking the resolver result.

## 7. Transformers 5.17.0 SigLIP feature API decision

The Stage-A SigLIP adapter is frozen against `transformers==5.17.0` for this attempt.

The diagnostic observed that `SiglipModel.get_image_features()` and `get_text_features()` return `BaseModelOutputWithPooling` objects and that the usable representation tensor is `.pooler_output`. Independent inspection of Transformers `v5.17.0` confirms the `BaseModelOutputWithPooling` return contract and pooled representation semantics.

The adapter must therefore:

- call the frozen 5.17.0 API deliberately;
- extract `.pooler_output` for both image and text feature paths;
- reject missing/non-tensor/non-finite pooled output explicitly;
- convert only the pooled tensor into the existing `EmbeddingResult` vector seam;
- never serialize, flatten, or treat the entire model-output object as an embedding;
- keep loading local-only, CPU-only, `trust_remote_code=False`, and offline;
- avoid speculative compatibility branches for untested future Transformers versions.

TDD regression coverage must prove image and text `.pooler_output` extraction, finite numeric values, matching dimensions, and real-runtime observed dimension 768.

## 8. Diagnostic repeatability identities

Diagnostic compatibility evidence recorded two clean-process equal digests for the deterministic synthetic inputs:

- image: `9f85592d0f6046d72d459991099bd10e936adce1c3f11b9ff3cc6dd751f89148`;
- text: `a5e7670231f9fc9e970d7641d99cf718924bfa83d7f3fd07be7ce1daedd5b1f0`.

These are diagnostic reference evidence only. The Stage-A continuation must produce its own two complete clean-process receipts under the frozen authoritative runtime/lock and compare those receipts according to the Stage-A plan.

## 9. Native FFmpeg diagnostic evidence

The diagnostic recorded native synthetic evidence:

- time base: `1/16384`;
- best-effort PTS: `[0, 8192, 16384]`;
- synthetic media SHA-256: `6a25a4ac68b4ed4402286492cc83c922262c187c7f0a1c8d77cee5b5be8b91b9`.

This supports native tool feasibility but does not close the prior FFmpeg review findings. Stage-A continuation must still persist/assert exact executable architecture evidence and a deterministic fixture generation command plus exact PTS/time-base oracle in its authoritative tests/receipt.

## 10. Unchanged architecture and safety boundaries

This amendment changes only the Stage-A interpreter/runtime integration decision.

Unchanged:

- native Apple-Silicon macOS remains primary;
- Stage A remains unsandboxed synthetic/non-protected CPU feasibility only;
- scientific Gate-0 core and evidence semantics remain unchanged;
- source-native PTS/timebase remains mandatory;
- VFR frame identity must never use seconds × nominal FPS;
- the frozen SigLIP revision/weights remain unchanged;
- CPU-first remains unchanged;
- MPS remains deferred;
- Stage B remains a separate later App Sandbox feasibility stage requiring Stage-A success and separate authorization;
- scored/protected Gate-0 remains unauthorized;
- Issue #17 remains inactive;
- Linux/bwrap remains frozen dormant portability evidence;
- preservation refs must not be mutated;
- no provider/cloud fallback is introduced.

## 11. Continuation identity

A resumed Stage-A run is a **new attempt**, not a continuation that edits the blocked attempt in place.

It must link explicitly to:

- predecessor blocked run: `implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`;
- diagnostic compatibility event: `diagnostic/python314-compat-spike-20260913@fe01c783bd21e66153e224724b57ef046e7cdfd5`;
- this runtime amendment and its companion continuation plan amendment.

Suggested implementation branch:

`implementation/macos-stage-a-py314-continuation-20260913`

The historical blocked branch remains frozen at its existing SHA.