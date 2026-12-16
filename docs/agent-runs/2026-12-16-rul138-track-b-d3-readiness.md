# RUL-138 Track B — D3 execution-readiness packet

**Status:** `PREPARATION_COMPLETE / D3_NOT_READY`
**Evidence base:** RUL-137 accepted D1 inventory; RUL-130A/RUL-132 historical packets; current integration candidate `626c18648c9c066a4aa131735ca743707a378843` and lineage through `f610ff19fc40feb028e4af141be3bab09352507f`.
**Scope:** static reconciliation only. No symlink following, interpreter execution, imports, model loading/inference, media, network, package install, host/security mutation, or source change.

## Six-cycle decision review

1. **Purpose:** D3 would establish a tiny synthetic execution readiness decision, not retrieval utility or operational acceptance.
2. **Identity:** D1 matched 12/12 model files and 49/49 runtime distributions to the recorded profile/lock. Runtime interpreter identity remains `NOT_OBSERVED`; entrypoint symlinks were not followed. Python metadata reports 3.13.18 but does not prove the resolved executable identity.
3. **Compatibility:** loader construction statically uses `SentenceTransformer(model_root, device="mps", local_files_only=True, model_kwargs={"torch_dtype": torch.bfloat16})`, then its processor and text/image/video encoders. Historical synthetic successes (R223 and later R277/R278 receipts) are tied to older candidate/authority contexts and do not qualify this candidate. R233 records that the frozen loader binding is not safely reusable for a new operational release. Exact current-candidate constructor-to-persisted-output compatibility is `NOT_OBSERVED`.
4. **Containment:** local-only library flags and offline environment variables do not enforce OS-level egress denial. No enforceable network boundary is evidenced. D3 must not proceed until an already-authorized containment mechanism is named and independently verified without a network probe.
5. **Resources:** tracker samples RSS/MPS/disk at pre/post model load and around encoder calls; it is not continuous monitoring or an OS hard quota. Temporary disk is measured by walking the configured scratch tree at sample points. RSS and MPS allocations overlap on unified memory and must not be added as separate pools.
6. **Decision:** D3 is not ready for execution. Request a new narrow Owner/Architect decision only after identity, compatible loader path, and enforceable containment are resolved. No D3 action is authorized by this packet.

## Required gates and proposed bounded envelope

Before any future D3: (a) separately authorize resolving the exact Python executable symlink chain and hashing/version-checking the target; (b) freeze the exact current-candidate loader/processor path and prove compatibility by static contract review; (c) identify an existing OS-enforced egress-denied environment and its evidence; (d) name exact synthetic input digests and scratch/cache roots; (e) approve one attempt and an abort owner. No security setting changes or provisioning are included.

The current tracker defaults are 16 text inputs, 2 image inputs, 2 video inputs, 6 GiB RSS, 8 GiB MPS driver allocation, and 64 MiB scratch; these are operation-bound samples/checks, not continuously enforced quotas. If prerequisites are separately satisfied, proposed maximum envelope for a later directive is one model construction and at most three synthetic inputs (one text, two images), with no video input; 120 seconds wall time; sampled process RSS 4 GiB; MPS driver allocation 6 GiB; scratch 256 MiB. These proposed caps are not currently configured or qualified limits. Because current tracker sampling is operation-bound, a later protocol needs an independent watchdog and enforceable scratch quota or must abort before execution. Any identity mismatch, missing observation, unexpected egress, exceeded cap, source/media access, or unapproved artifact is an immediate abort; no retry.

## Current decision fields

- `MODEL_IDENTITY`: `VERIFIED` against D1 static inventory only.
- `RUNTIME_DISTRIBUTION_IDENTITY`: `VERIFIED` against static lock reconciliation only.
- `INTERPRETER_EXECUTABLE_IDENTITY`: `NOT_OBSERVED`.
- `CURRENT_CANDIDATE_EXECUTION_COMPATIBILITY`: `NOT_OBSERVED` / historical R233 concern.
- `ENFORCEABLE_EGRESS_DENIAL`: `NOT_OBSERVED`.
- `RESOURCE_ENFORCEMENT`: sampled checks observed; continuous guard/quota `NOT_OBSERVED`.
- `D2_REQUIRED`: `NO` for currently matching artifact reuse; no acquisition authority.
- `D3_READINESS`: `NOT_READY`.
- `D3_OWNER_REQUEST`: first decide whether to authorize only symlink-target identity inspection and static loader-compatibility investigation as a separate prerequisite packet. This does not authorize D3 execution. A later, separate execution grant must wait until containment and watchdog/scratch enforcement evidence is attached and reviewed.

**Limit:** this packet does not establish authenticity, operational qualification, useful retrieval, or product/Gate acceptance.
