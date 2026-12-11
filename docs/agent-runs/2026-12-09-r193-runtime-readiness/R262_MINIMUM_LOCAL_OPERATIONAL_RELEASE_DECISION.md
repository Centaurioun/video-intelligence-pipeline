# R262 — Minimum Local Operational Release Decision

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R262-FIRST-ORDINARY-V2-OPERATIONAL-RELEASE-PREPARATION`
**Disposition:** `MODEL_FREE_IMPLEMENTATION_ACCEPTED / ORDINARY_BUILD_ENTRYPOINT_BLOCKED / OWNER_DECISION_PACKET_READY`

This is a bounded, read-only readiness decision packet. It requests no model,
media, trust, index, admission, network, GUI, production, canonical-main or Gate
operation. The existing execution writer lease remains with this lane.

## 1. Frozen evidence and present state

| Predicate | Status | Evidence and limit |
|---|---|---|
| Historical EG2 technical qualification | `VERIFIED` at historical scope | R223/R233 preserve the accepted model/runtime/profile evidence. This does not grant operational permission or establish real-source retrieval quality. |
| Current serving application binding | `VERIFIED` as a source identity | Frozen substantive candidate `ff0bbbb87ad79583aa082e82f3b4124e11163d36`, tree `cca7a89a423e423d5256193ba78bc0922d9e5741`. Its R261 receipt-only successor does not change the application source tree. This is an application identity update, not a new model qualification. |
| Operational trust deployment | `NOT_OBSERVED` | Fixed config, approved digest, helper, status and protected high-water paths were `NOT_PRESENT` during read-only metadata checks. Repository verifier code does not establish an issuer or operational trust root. |
| Rights for the proposed ordinary persistent index and product serving | `REQUIRES_OWNER_AUTHORIZATION` | Prior R249/R250 authorizations and attestations covered Stage 1 preparation and one `LOCAL_EXPLORATORY` attempt. They do not authorize this distinct ordinary index-and-product-serving purpose. Third-party rights/consent/lineage remain unverified. |
| Executable ordinary V2 build route | `BLOCKED` | The signed ordinary admission and read APIs exist, but no complete ordinary build orchestrator is present. Existing high-level BUILD routes are pilot-scoped or qualification/test-scoped. |
| Ordinary V2 output attestation and admission | `NOT_ESTABLISHED` | Verifier and receipt contracts exist; no operationally trusted independent output approval or real ordinary V2 admission exists. |
| Actual shared product-session retrieval | `REQUIRES_OWNER_AUTHORIZATION` and `BLOCKED` | R261 serving code is model-free accepted. It cannot be used on the proposed source without an ordinary admitted index, a complete trusted release path, exact grants, and source permission. |
| Comparative retrieval superiority | `NOT_ESTABLISHED` | R256 recorded all three candidate groups as relevant under `OWNER_UNBLINDED_EDITORIAL`; this result does not distinguish rankings or constitute independent ground truth. |

No source media, pixels, model weights, credential, private rights record or
trust secret was opened. No runtime bootstrap, signer, status verifier, model,
index writer or inference path was invoked. Metadata-only checks found
`NOT_PRESENT` at `/Library/Application Support/Centaurioun/VIP`,
`operational-trust.json`, `operational-trust.sha256`,
`operational-status.json`, `SourceAuthorityHelper`, and the user high-water
record path.

## 2. W1 — Existing ordinary V2 route, traced to functions

### Existing storage and admission components

The reusable storage path in `experiments/persistent_local_index/video_persistence.py`
is:

1. Create a `VideoBuildSpec` and call `build_video_identity()`.
2. Derive a revision with `video_revision_paths()` and open it using
   `open_video_revision(..., create=True)`.
3. For every authorized `VIDEO_WINDOW`, call the qualified encoder, then
   `append_video_window()` with the actual vector, processor receipt, source
   occurrence bindings and source-native PTS/timebase evidence.
4. Call `begin_video_finalization()` and `resume_video_finalization()` to
   validate coverage, seal the immutable manifest/database/vector output and
   return its seal receipt.
5. An independent verifier must inspect and authenticate the output before
   `publish_ordinary_v2_video_admission()` can verify the signed rights and
   output proofs and publish the ordinary V2 admission receipt.
6. `read_admitted_ordinary_v2_video_revision()` re-verifies those proofs,
   commitment, canonical index root, receipt and sealed artifacts, then returns
   an authenticated snapshot and admission capability.
7. `video_serving.search_admitted_ordinary_v2_video()` (used by the R261
   shared serving layer) consumes the authenticated snapshot/capability with a
   controlled `VIDEO_WINDOW` runtime and the query.

The ordinary admission code at `src/vip_fvs/ordinary_v2_admission.py` verifies
the exact purposes `ORDINARY_V2_SOURCE_RIGHTS` and
`ORDINARY_V2_OUTPUT_ATTESTATION`. Test-only proofs are explicitly rejected by
both ordinary publication and ordinary snapshot reading.

### Missing executable ordinary build boundary

The search for ordinary V2 build entrypoints found only these high-level
alternatives:

- `src/vip_fvs/pilot_index.py:build_actual_pilot_index()` requires a verified
  actual-pilot `PilotRuntime`, a non-test `PilotBuildAuthority`, an actual-pilot
  `BUILD` release and pilot output-evidence processing. It does not publish an
  ordinary V2 admission receipt.
- `src/vip_fvs/pilot_index.py:build_pilot_index()` is synthetic/pilot scoped and
  calls `publish_pilot_video_admission()`.
- `src/vip_fvs/eg2_qualification.py` builds and seals qualification artifacts;
  it is not an ordinary operational index command.
- `experiments/persistent_local_index/cli.py` exposes generic generation
  indexing, not a rights-bound ordinary `VIDEO_WINDOW` builder over
  `video_persistence.py`.

The ordinary persistence, proof, publication, reading and serving functions
are callable primitives, not a complete authorized source-to-ordinary-index
entrypoint. **R262 is not authorized to implement that missing boundary.** A
later Architect-issued, path-bounded engineering assignment must either name an
existing supported ordinary builder that satisfies this chain or authorize the
minimum ordinary-only orchestration needed to consume the prepared windows,
write/seal the V2 revision, and hand the exact output to an independent
verifier. It must not reuse pilot-only admission or weaken production proof
checks.

## 3. W2 — Minimum issuer and proof responsibilities

The smallest defensible local arrangement is one independently governed,
owner-approved local trust configuration, rooted at the existing fixed
deployment loader, with private keys retained by the independent issuer. Do not
create a general registry, PKI, signing service, alternate trust store, or
caller-selected trust path.

Existing interfaces and gap:

- `pilot_trust_config.py` verifies a fixed config only against its independently
  installed digest and fixed helper path. Its current role-config v2 accepts
  `BUILD`, `OUTPUT_ATTESTATION` and `RETRIEVAL` under the Stage 2 trust scope.
- The ordinary V2 proof verifiers accept the exact signed purposes
  `ORDINARY_V2_SOURCE_RIGHTS` and `ORDINARY_V2_OUTPUT_ATTESTATION` through a
  `LocalV2TrustSnapshot`.
- Local V2 startup independently requires purpose `LOCAL_V2_SERVING` and a
  production-classified signed grant.
- The deployment config/status/helper/high-water artifacts are absent, and no
  active deployed mapping from the existing pinned roles to all three ordinary
  source-rights, output-attestation and local-serving purposes was observed.
  Do not assume role-name equivalence or mark the config operational.

Minimum responsibility split:

| Responsibility | Required authority |
|---|---|
| `ORDINARY_V2_SOURCE_RIGHTS` | Yusuf as Project Owner/rightsholder (or the named rights holder/custodian) must authorize ordinary persistent local indexing, source-derived vector storage and local query use for exactly S07 and the frozen workload. The rights holder or its delegated signer supplies this source-rights proof. Provide a private evidence reference for other rights-holder, consent or lineage conditions. This proof does not issue serving authority. |
| `ORDINARY_V2_OUTPUT_ATTESTATION` | A verifier/approver independent of the build process and Controller must inspect the sealed output, rehash it, reconcile it to the exact source/workload/build commitment, and sign only that result. A pre-run release or process-generated digest cannot approve its own output. |
| `LOCAL_V2_SERVING` release/status | A named independent operational issuer must authorize one serving session after rights and ordinary admission are established. It owns current status and revocation updates. It cannot infer source rights merely from its signing key. |
| Issuer identity and key custody | A named independent issuer/trust custodian must establish delegated authority, retain signing keys outside the repository and conversation, own status/revocation updates, and provide out-of-band provenance for its exact public-key fingerprint. The Controller must not generate or receive signing keys. |
| Trust config and verifier identity | The Owner/independent approver must approve one exact config digest and the fixed verifier/helper identity out of band. The installed digest/config/helper/status must be integrity checked and fresh before operation. A file existing locally is not its own trust root. |
| Independent output approval | A reviewer separate from the executing Controller must inspect the sealed output and independently attest the exact index/manifest/database/vector/seal and workload commitments. The process cannot attest to its own output. |
| Serving release | The independent issuer must sign the exact single-session release and current status, with the current application, ordinary admitted index, workload, query, identity, reservation, namespace, validity and resource ceilings bound. |

The Owner's source-rights attestation is not issuer authority. A repository
signature, R254 reservation, R223/R233 qualification receipt, test proof, or
Controller-created trust object cannot substitute for these roles. The
single-user local threat boundary also retains R246's limit: a privileged host
administrator who can replace both software and local trust state is outside
the protection claimed by a plain local file. Until protected deployment state,
provenance, status freshness and role mapping are independently verified, the
system remains fail-closed.

## 4. W3 — Workload and separate proposed budgets

The proposed source/workload is reuse of the prepared S07 only after renewed
Owner authorization for this distinct ordinary-index and product-serving use:

- One source: `R246-S07`; private source locator and digest stay outside Git.
- One query: “Bale barında egzersiz yapan dansçıyı bul.”
- Three ordered `VIDEO_WINDOW` entries, eight retained frames each, 24 prepared
  frames total; private ordered PTS/workload manifest remains outside Git.
- The exact timebase/PTS evidence remains source-native. No nominal-FPS frame
  positions may be inferred.
- The R256 result is only unblinded editorial feedback. It is not independent
  relevance ground truth and does not establish that this query ranks better.

R255 reports R254 exploratory-use observations: one physical model
construction, four encoded inputs (three window inputs and one text query),
three windows/24 prepared frames, 10.684606 seconds total wall-clock, sampled
peak RSS 1,244,430,336 bytes (1.159 GiB), sampled peak MPS driver memory
2,685,358,984 bytes (2.501 GiB), and zero sampled temporary-storage bytes.
These are planning evidence from `LOCAL_EXPLORATORY`, **not measurements of an
ordinary index BUILD or ordinary product-serving session**. They are not
operational ceilings or evidence of continuous monitoring.

Proposed positive ceilings for later review only; neither row authorizes a run:

| Ceiling | Ordinary V2 index BUILD | Subsequent local-serving session | Derivation / limit |
|---|---:|---:|---|
| `max_model_loads` | 1 | 1 | Separate grants and accounting. Do not combine them into a single `max_model_loads=2` release. |
| `max_encoded_inputs` | 3 | 1 | BUILD encodes each of three `VIDEO_WINDOW`s once; SERVE encodes the one frozen text query once. The 24 prepared frames are the per-window content, not 24 distinct encoder calls. |
| `max_wall_clock_seconds` | 120 | 60 | Proposals are respectively about 11.2× and 5.6× the 10.685-second R254 total, allowing unmeasured ordinary persistence and startup overhead. |
| `max_rss_bytes` | 4,294,967,296 (4 GiB) | 2,147,483,648 (2 GiB) | About 3.45× and 1.72× the R254 sampled peak. Not measured for either proposed operation. |
| `max_mps_driver_bytes` | 8,589,934,592 (8 GiB) | 4,294,967,296 (4 GiB) | About 3.20× and 1.60× the R254 sampled peak. Not measured for either proposed operation. |
| `max_temp_bytes` | 268,435,456 (256 MiB) | 67,108,864 (64 MiB) | Explicit storage reserves, not R254 observations: BUILD reserve is >10× the 24 MiB R246 derivative cap for the small SQLite/WAL/index workflow; SERVE reserve is >2.6× that cap. Actual temporary use is unknown. |

These are conservative planning defaults only. A Stage 1/host plan and
Architect plus independent issuer must review or replace every value before
any release. The six values are separate for BUILD and SERVE; the BUILD row
does not grant query inference and the SERVE row presupposes a separately
verified ordinary admission. Final index retention/storage and output review
are also separately bounded in the Owner's data-handling decision; a temporary
storage ceiling does not authorize external publication or unbounded retention.

## 5. W4 — Current application identity, separate from model identity

| Identity | Frozen value | Meaning |
|---|---|---|
| Current serving implementation candidate | Commit `ff0bbbb87ad79583aa082e82f3b4124e11163d36`; tree `cca7a89a423e423d5256193ba78bc0922d9e5741` | Exact R261 substantive code candidate; separate receipt-only commit does not alter it. |
| Current `eg2_model_loader.py` | SHA-256 `f504c918b3862c65bdfd895a1dc290dbddd48133060082b702adfe0008a4d4af` | Includes the R261 V2 controlled-loader path; differs from historical R233 implementation SHA `2f6f7be6243199f95d55f22181fa25cdcd58d4d4d060342e2f9241666a6c82b3`. |
| Current R261 session implementation | SHA-256 `9a7cc3a5760ef60a1ad50b359a40ef92ec0d548f7450fdab4c5e22aca65e3821` | Binds the current supervised lifecycle; not part of R233 historical qualification digest set. |
| Current ordinary-admission implementation | SHA-256 `37676d0b54022ac35b934122611d52b7ebd24ef9701a62ff2178bbc361377ac6` | Current V2 proof/admission source identity. |
| Current product serving implementation | SHA-256 `9f890b5a3b0e47ab981272533b50b5d532f2cccd46bb7b190d916cf97181c399` | Current shared admitted-video serving source. |
| Unchanged historical model/runtime | Runtime `eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`; model revision `f9972ac22e696a105c482202646979e33e4b5a1e`; weights SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` | Reused recorded R233 identity only; no model weights were reopened or loaded. |
| Historical profiles/config | POINT `92e14dca9cf186049b29ba1964bcd01a5c754720ac550102c4b61aa7eedd2754`; VIDEO_WINDOW `b2f9f5baa81332b4ced3e859b863496dae1740933e52448ed9f58a5f5832c51f`; modality config `67e097ea8b5057adf58d6e7b639d9ae81c6a0839df89cd31901c8b72509fc5f2` | Preserved R233 identity values. Any operation must bind these to the final serving candidate without restating historical R223/R233 as a new empirical qualification. |

At a future release boundary the application commit/tree and required
implementation digests must be pinned to the then-current accepted substantive
candidate. The model/runtime/profile identities remain separate commitments.

## 6. W5 — Concrete Owner decision request

### Yusuf için karar

Şu an hiçbir model veya gerçek indeks işlemi başlatılmıyor. Lütfen aşağıdaki
kararları tek yanıtla verin; bir madde reddedilirse o madde beklemede kalır:

1. **Kaynak ve kullanım:** R246-S07 için, mevcut özel olarak hazırlanmış üç
   pencere/24 kare üzerinde, yalnızca yerel ve tek bir sıradan V2 indeks
   oluşturma ile bir yerel ürün oturumunda belirtilen tek sorguyu çalıştırma
   amacıyla yenilenmiş hak/izin veriyor musunuz? Bu, R254'ün süresi dolmuş
   keşif izninden ayrıdır. Kaynak sahibi/performansçı izni veya soy zinciri için
   ek koşul varsa, özel kanıt referansını ve koşulu belirtin. `Evet` tek başına
   model çalıştırma izni sayılmayacak.
2. **Veri işlemi:** Varsayılan olarak indeks ve sonuçlar yerel kalacak, sadece
   Yusuf'un erişimine açık olacak ve oluşturuldukları tarihten itibaren 14 gün
   tutulacak. Bu kapsamı onaylıyor musunuz, yoksa hangi alıcı/inceleyici ve
   saklama süresini istiyorsunuz? Dışarıya aktarım varsayılmıyor.
3. **Güven ve imzalayan roller:** Kaynak işleme hakkını Yusuf/rightsholder
   (veya yetkili temsilcisi) verir. Sealed index çıktısını kim bağımsız olarak
   doğrulayıp `ORDINARY_V2_OUTPUT_ATTESTATION` imzalayacak? Tek oturumluk
   `LOCAL_V2_SERVING` release ve durum/iptal bilgisini hangi bağımsız issuer
   yönetecek? Issuer/key-custodian Controller'dan ayrı olmalı; özel anahtarını
   kendisi saklamalı; public-key kökenini, yetkisini, durum sorumluluğunu ve
   sabit doğrulayıcı kimliğini kanıtlamalı. Yusuf tam public-key/config
   digest'ini güvenilir kanal dışında onaylayacak. Kişi veya yetki henüz
   belirlenmediyse bunu açıkça belirtin.

Teknik blokaj çözülmeden, bağımsız issuer kurulmadan, exact uygulama kimliği ve
altı kaynak-türetilmiş tavan incelenmeden hiçbir çalıştırma yapılmayacak.
Daha sonra BUILD ve SERVE için ayrı, attempt/namespace'e bağlı tek-seferlik
izinler ve Architect adjudication gerekir; bu paket böyle bir izin üretmez.

### Required sequence after a decision

1. Owner confirms exact source/process rights, local handling, reviewers and
   retention; any external rights/consent condition is evidenced.
2. Architect issues a narrow implementation grant for the missing ordinary
   V2 build orchestrator, or identifies an existing supported route. No
   changes are authorized by R262.
3. Independent issuer/custodian provenance, key custody, exact approved config
   digest, verifier/helper identity, status freshness/revocation and protected
   anti-rollback state are established and independently verified.
4. The ordinary index output is sealed, independently rehashed and attested;
   only then may ordinary V2 admission be published and read.
5. A separate serving grant pins the admitted snapshot, application/runtime,
   exact query, one attempt/reservation, local namespace, expiry/stop policy
   and the reviewed SERVE ceilings.
6. Actual model/index/retrieval activity requires its applicable explicit
   authorization. No ordinary admission becomes production, export, canonical
   main integration or Gate promotion by this chain.

## 7. Scope, holds and evidence sources

No keys, credentials, trust configs, helpers, grants or status records were
created, installed or activated. No media was inspected or reprocessed. No
model load, inference, provider call, download, ordinary index build, real
admission, GUI activation, production activation, canonical-main integration
or Gate promotion occurred. R254's one-attempt exploratory grant is consumed
and cannot be reused. R261's substantive implementation candidate is frozen;
this packet does not authorize R261-R3 or further general hardening.

Primary repository evidence consulted: `R249_FIRST_PILOT_ACTIVATION_DECISION_PACKET.md`,
`R250_FIRST_PILOT_PREPARATION_AND_AUTHORIZATION_DECISION.md`,
`R255_R254_REAL_SOURCE_EXPLORATORY_EXECUTION_RECEIPT.md`,
`R233_LIVE_IDENTITY_PREFLIGHT.json`, `R246_OPERATIONAL_TRUST_DESIGN.md`,
`R240_OPERATIONAL_COMPOSITION_CONTRACT.md`, and the function/source locations
listed above. Restricted source/media data and private preparation manifests
were not opened.

```text
R261_MODEL_FREE_IMPLEMENTATION = ACCEPTED
R261_SUBSTANTIVE_CANDIDATE = ff0bbbb87ad79583aa082e82f3b4124e11163d36
R262_ORDINARY_V2_BUILD_ROUTE = BLOCKED
R262_TRUST_DEPLOYMENT = NOT_OBSERVED
R262_S07_ORDINARY_USE = REQUIRES_OWNER_AUTHORIZATION
R262_OUTPUT_ATTESTATION_AND_ORDINARY_ADMISSION = NOT_ESTABLISHED
R262_RESOURCE_CEILINGS = PROPOSED_ONLY
ACTUAL_MODEL_EXECUTION = NOT_AUTHORIZED
TRUST_PROVISIONING_OR_ACTIVATION = NOT_AUTHORIZED
REAL_INDEX_BUILD_OR_ADMISSION = NOT_AUTHORIZED
ALL_OPERATIONAL_HOLDS = PRESERVED
R193_GOAL_COMPLETE = FALSE
CONTINUE_EXECUTION = TRUE
END_TURN_AUTHORIZED = FALSE
```
