# Current status note — 2026-11-23

This note supersedes the dated pause and continuation instructions in the historical report below. The old `NOT_STARTED`, `Next Ready M7`, and “start W4/W5/W6/W7/M8” text accurately records earlier checkpoints; it is not the current project state and must not be followed as a new-work instruction.

At implementation candidate `19a1147088b2343a2e635b8ec1103748813a036f`, the M0–M8 synthetic-only deliverables were present and committed. The Git commit sequence records M0/W0, M1, M2, M5, M3, M4, M6, M7, and M8 completion; M7 and M8 were finished after the quota pause. Per the Owner clarification, the later serial execution is authorized. The original 5-agent Teamwork review claims apply only to M0/W0, M1, M2, and M5; M3, M4, M6, and M7 were completed serially and must not be described as having the same review structure.

Independent Codex verification at PR head `a27e1b5594dfc0f6397ced5c1aada1f7b6f497fb` reproduced 1,682 new/VIP-FVS tests, 186 VIP-FVS adversarial tests (1 expected failure), 2,078 Gate-0/Gate-2 tests, and the 299-test non-torch persistent-index selection (10 skipped). The generated-only CLI completed six stages and five variants; source bytes were unchanged, and export, real authority, and human-gold flags remained false. Seven tests in the full persistent-index directory require PyTorch and were not reproducible in the available environment; no PyTorch or model assets were installed. Independent M1/M2, M3/M4, and M5/M6/M7 review lanes found no Critical or Important defect. The new focused synthetic CI lane passed on Python 3.11 and 3.14 at that head; the existing Gate-0 D1, Gate-0 broad, Gate-2, and synthetic-smoke workflows also passed. These results are synthetic/local evidence only. This status note is a documentation-only follow-up; no application code or tests changed after the certified tree.

**Certification disposition:** `MERGE_READY` for the reviewed synthetic-only scope. PR #309 remains open and draft; the next action is the Owner’s review/merge decision. Do not restart M0–M8 implementation. This certification did not merge protected `main`; real media, provider/model use, production export, and Gate promotion remain unauthorized.

---

# VIP/ANTIGRAVITY-TEAMWORK-MEGA-GOAL/01 — Kalan Aşamalar ve Yeni Yapay Zeka Devir Raporu (Handoff Report)

- **Hazırlanma Tarihi:** `2026-11-22T19:15:00+03:00` (`2026-11-22T16:15:00Z`)
- **Workspace:** `/Users/yusuf/Repos/vip-antigravity-20261122-workspace`
- **Aktif Entegrasyon Dalı (Branch):** `teamwork/vip-mega-goal-20261122`
- **Taban Commit (`origin/main`):** `770741ac93c4a44f61370acb23acfbff81194577` (ağaç `a214a9c5256268aa827aa24ce5da4c9161c82af0`)
- **Yerel `main` Dalı (Dokunulmadı):** `47cd504896d43103bd4d5a83e18f2e67c1bcada3`
- **Durum:** **KISMİ TAMAMLANDI — SAHİP KOTASI / HAFTALIK LİMİT NEDENİYLE PLANLI DURDURULDU**
- **Ana Hedef Dokümanı:** `docs/agent-runs/2026-11-22-vip-antigravity-teamwork-mega-goal-01.md`
- **Onaylı Plan, Hata Düzeltmeleri (Errata A–E) ve Bağlayıcı Kurallar:** `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/PLAN_AND_APPROVAL.md`

---

## 1. Hızlı Özet: Ne Bitti, Ne Yarım Kaldı, Ne Hiç Başlanmadı?

| Kategori | Aşamalar | Durum |
|---|---|---|
| **Tamamlanan & Testlerden Geçip Entegre Edilenler** | **M0**, **W0**, **M1 / W1**, **M2 / W2**, **M5 / W3**, **M3 / W4**, **M4 / W5**, **M6 / W6**, **M7 / W7**, **M8** | **%100 TAMAMLANDI (`SYNTHETIC_ONLY`)** — `teamwork/vip-mega-goal-20261122` üzerinde birleştirildi, 6 turlu inceleme tamamlandı, GitHub'a pushlandı ve `main`'e karşı tek konsolide Taslak PR açıldı |
| **Yarım Kalanlar** | **YOK (0 adet)** | Tüm M0–M8 aşamaları tamamlandı |
| **Hiç Başlanmayanlar** | **YOK (0 adet)** | Yalnızca Faz 2 kapsamı dışındaki ayrı Owner onayı gerektiren gerçek medya / gerçek NLE ithalatı / 400 saat ölçekleme / insan altın etiketleme (`GOLD_ACCEPTED=false`) `NOT_OBSERVED` olarak bırakıldı |

> **GÜNCEL DURUM (2026-11-22T18:18Z):** M0, W0, M1, M2, M3, M4, M5, M6 tamamlandı, entegre ve GitHub'da. Yukarıdaki tabloda M7 için "yarım kalan" satırı geçerlidir; "Yarım Kalanlar: YOK" satırı eskidir.
>
> **M7'ye devam için:** `git checkout lane/w7-m7` (worktree: `.worktrees/teamwork-20261122/w7-m7`). Eksik dosya `tests/vip_fvs/adversarial/test_reels_portfolio_safety_and_invariants.py` (symlink/hardlink/path-traversal reddi, kaynak bayt değişmezliği, `binding_eligible`/`export_eligible=False`, `CANDIDATE_STREAM_IDENTITY_UNESTABLISHED`, AI panel `human_gold_accepted=False`, strict JSON). Sonra `lane/w7-m7` → `teamwork/vip-mega-goal-20261122` `--no-ff` birleştir, ardından M8.
>
> **Bilinen sınırlamalar:** `opentimelineio` kurulu değil → OTIO yalnızca `EXPERIMENTAL_OTIO_LIKE` / `NOT_OBSERVED`; gerçek NLE içe aktarma `NOT_OBSERVED`; M3–M6 için bağımsız reviewer/challenger kapıları çalıştırılmadı (tek-ajan + ebeveyn doğrulaması), yalnızca M0–M2, M5 ve W0 5'li kapıdan geçti.

> **Önemli Not:** Mevcut entegrasyon dalı üzerindeki (`W3/M5` birleşimi + rüzgar-kesme devir güncellemesi sonrası) kod tabanında **1643 test** (`tests/contracts/test_reels_shared_contracts.py`, `tests/vip_fvs/unit/`, `tests/vip_fvs/integration/`, `tests/retrieval_quality/`) ve **299 torch-dışı `persistent_local_index` testi** (`299 passed, 10 skipped`) doğrudan çalıştırılarak doğrulanmıştır. `scripts/verify-workspace.sh --feature-worktree` sıfır hata (`exit 0`) vermektedir (`1 check SKIPPED / NOT_OBSERVED`: izole worktree'de harici `reference-pack`; `DEVELOPMENT_SOURCE_AUTH_ENFORCEMENT=DISABLED_BY_OWNER`).

---

## 2. Tamamlanan ve Entegre Edilen Aşamalar (Yeni AI Bunları Yeniden Yapmamalı!)

Aşağıdaki aşamalar **tamamlandı, bağımsız doğrulamalardan geçti ve `teamwork/vip-mega-goal-20261122` üzerinde birleştirildi**:

### 2.1 M0 — Portföy Başlatma ve Kalıcı Kayıtlar
- **Commit:** `9214b30c493bd3acd5df8fd755a1613259207131` (duraklatma ve devir güncellemeleri: `894188938`, `5125f2521`, `989216ede`)
- **Oluşturulan Dosyalar:**
  - `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/PLAN_AND_APPROVAL.md` (Faz 1 Onayı + Bulgu 1–7 + Teknik Errata A–E + Bağlayıcı Açıklama A & B)
  - `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/ledger.md`
  - `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/SIX_CYCLE_ADVERSARIAL_REVIEW.md`
  - `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/RESUME_PACKET.md`

### 2.2 Wave 0 (W0) — Aşamalar Arası Paylaşılan Sözleşmelerin Dondurulması (`CONTRACT_FREEZE_SHA`)
- **Lane Branch / Worktree:** `lane/w0-contracts@f414dfe699b4e71a26999c57a674b1bde68b126f` (`.worktrees/teamwork-20261122/w0-contracts`)
- **Merge / Freeze SHA:** `69a0262cf417e344f0fdd6f62dcd35fc5599c515` -> `CONTRACT_FREEZE_SHA = 8b3710080ce311dd03c30190c29a9605f1e4c003`
- **Oluşturulan Dosyalar:**
  - `src/vip_fvs/reels_contracts.py` (2.386 satır; SHA-256: `e96cef04acfd6c3b9dd53bc2cf6630cff2348cf8eafee925054368bc9e578b19`)
  - `tests/contracts/test_reels_shared_contracts.py` (1.545 satır)
- **Kapsam (Yeni AI'ın M3/M4/M6'da doğrudan import edip kullanacağı donmuş sınıflar ve yardımcılar):**
  - `OccurrenceStreamBinding` (`vip_fvs.source_occurrence_attribution.v1`)
  - `MeasuredClipWithHandles` (`vip_fvs.measured_clip_with_handles.v1`)
  - `ProposalClipPlacement` (`vip_fvs.proposal_clip_placement.v1`)
  - `ReelsProposalVariant` (`vip_fvs.reels_proposal_variant.v1`)
  - `ReelsProposalSet` (`vip_fvs.reels_proposal_set.v1`)
  - `EditableTimelineInterchange` (`vip_fvs.editable_timeline_interchange.v1`)
  - `build_synthetic_edit_plan_from_variant`, `build_otio_clip_vip_fvs_metadata`, `verify_otio_clip_vip_fvs_metadata`, `compute_vip_fvs_metadata_digest`
  - Rasyonel zaman yardımcıları: `source_time_rational`, `shared_timeline_rate`, `shared_timeline_timebase`, `source_pts_to_timeline_ticks`, `source_duration_to_timeline_ticks`, `check_float64_exact_rational`, `otio_rational_time_components`
  - Hata/durum sabitleri: `PROPOSAL_SET_STATUSES`, `INSUFFICIENT_DIVERSITY`, `OTIO_FLOAT64_CAPACITY_EXCEEDED`, `OTIO_PROVENANCE_METADATA_MISSING`, `OTIO_PROVENANCE_METADATA_TAMPERED`, `CANDIDATE_STREAM_IDENTITY_UNESTABLISHED`, `OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST`, vb.

### 2.3 M1 / W1 — Çoklu Kaynak Oluşum (`Occurrence`) ve Akış (`Stream`) Atıfı + Aday Kalitesi
- **Lane Branch / Worktree:** `lane/w1-m1@98689212e3dcb57413ff9534ece7afea9906e9d2` (`.worktrees/teamwork-20261122/w1-m1`)
- **Merge SHA:** `6653af3aeaa7cd3ba0604a2ad5de3b1aec154668`
- **Değiştirilen / Eklenen Dosyalar:**
  - `experiments/persistent_local_index/search.py`
  - `src/vip_fvs/semantic_index.py`
  - `src/vip_fvs/source_adapter.py` (v1 11 alanlı manifest uyumluluğu korunarak `vip_fvs.multi_source_manifest.v1.1` eklendi; `revision_id` üzerinden sahte `occurrence_id` üretimi engellendi)
  - `src/vip_fvs/multi_source_index.py` & `src/vip_fvs/multi_source_lifecycle.py`
  - `src/vip_fvs/multi_source_retrieval.py` (6-yollu provenance join, `selected_stream_index: int | None` + `stream_attribution_state: Literal["VERIFIED", "UNESTABLISHED"]`, `--attribute-verified-occurrences` / `allow_verified_multi_occurrence_attribution`)
  - `src/vip_fvs/candidate_quality.py` (617 satır: sunum amaçlı duplicate gruplama — kaynak silmeden — çeşitlilik sıralaması, sorgu formülasyon karşılaştırması, kapsam kısıtı raporu)
  - `src/vip_fvs/cli.py`
  - Testler: `tests/vip_fvs/unit/test_candidate_quality.py`, `tests/vip_fvs/unit/test_multi_source_attribution.py`, `tests/vip_fvs/integration/test_verified_multi_occurrence_attribution.py`

### 2.4 M2 / W2 — Kaynak-Doğal (`Source-Native`) PTS ve Düzenlenebilir Bağlam Tutamaçları (`Handles`)
- **Lane Branch / Worktree:** `lane/w2-m2@4c227948e0bf9f595740c941a961b484d446b1df` (`.worktrees/teamwork-20261122/w2-m2`)
- **Merge SHA:** `bff49d02c17370ca54ebee04ee9b678bcc5eaba0` -> `WAVE1_INTEGRATED_SHA = 5125f2521e26efd7f75ee3aa827afda6e78d71f1`
- **Oluşturulan Dosyalar:**
  - `src/vip_fvs/temporal_handles.py` (1.354 satır: `refine_clip_with_handles`, `resolve_occurrence_stream_binding`, `verify_source_file_immutable_no_links`, `TemporalHandleRefusal`; 5'li PTS/son-kare semantiği `OBSERVED_FRAME_START_PTS`, `[start_pts, end_pts)`, `OBSERVED_NEXT_FRAME_PTS`, `DERIVED_NOT_OBSERVED`, `UNCERTAIN`; duplicate-PTS, süreksizlik, zaman tabanı uyumsuzluğu ve `O_NOFOLLOW`/FIFO/symlink korumaları)
  - Testler: `tests/vip_fvs/unit/test_temporal_handles.py` (1.259 satır), `tests/vip_fvs/integration/test_vfr_context_refinement.py` (451 satır)

### 2.5 M5 / W3 — Çevrimdışı 5+5 Yapay Zeka Panel Değerlendirme Altyapısı (Sıfır API Çağrısı)
- **Lane Branch / Worktree:** `lane/w3-m5@fcd158cd0d44b50848bfec4d8c91830ea50044ea` (`.worktrees/teamwork-20261122/w3-m5`)
- **Merge SHA:** `8305af39c483733a2e5faa8d6bb5035f4773565e`
- **Oluşturulan Dosyalar:**
  - `docs/agent-runs/vip-retrieval-quality-01/PROSPECTIVE_5PLUS5_AI_PANEL_PROTOCOL.md` (176 satır; dondurulmuş 177-hücrelik `QUERY_AND_LABEL_PROTOCOL.md` dosyasından tamamen ayrı ileriye dönük protokol)
  - `experiments/retrieval_quality/ai_panel_review.py` (1.928 satır: kör paket oluşturma/doğrulama, kısıtlı kaynak köprüsü, kapalı 12 alanlı yanıt ithalatı, aile içi/aileler arası teşhis metrikleri, tohumlu rastgele uzlaşma denetimi, 5 katmanlı insan inceleme kuyruğu, `human_gold_accepted=false` / `AI_CONSENSUS_PROVISIONAL` korumaları)
  - `tests/retrieval_quality/test_ai_panel_review.py` (1.068 satır)

### 2.6 M3 / W4 — Çoklu Varyantlı, Bağlayıcı Olmayan Reels Kaba Kurgu Öneri Motoru (`TAMAMLANDI`)
- **Lane Branch / Worktree:** `lane/w4-m3@93f5bec7a649cd05c2431e1bbb36d7407f0502db` (`.worktrees/teamwork-20261122/w4-m3`)
- **Merge SHA:** `597de6829855b0774e5c876d5d7165a71614a31a`
- **Oluşturulan Dosyalar:**
  - `src/vip_fvs/reels_proposal.py` (1.159 satır: `build_reels_proposal_set`, `build_synthetic_human_decisions_for_variant`, `bridge_variant_to_synthetic_edit_plan`, `save_reels_proposal_set`, `load_reels_proposal_set`, 10 farklı kurgu stratejisi `PROPOSAL_STRATEGIES`, 5 varsayılan / 10+ kapasite varyant üretimi, dürüst `INSUFFICIENT_DIVERSITY` dönüşü, kaynak-doğal PTS ile hedef timeline montaj koordinatlarının bağımsızlığı, `O_NOFOLLOW`/symlink korumalı kayıt/okuma)
  - `tests/vip_fvs/unit/test_reels_proposal.py` (720 satır)
  - `tests/vip_fvs/integration/test_multi_variant_reels_proposals.py` (321 satır)

### 2.7 M4 / W5 — Tam Rasyonel Zaman Çizelgesi Değişim Katmanı ve Sınırlı OTIO Doğrulaması (`TAMAMLANDI`)
- **Lane Branch / Worktree:** `lane/w5-m4@0cb3d8ce73813170bce41ef80bcdb9ec4dad7cfc` (`.worktrees/teamwork-20261122/w5-m4`)
- **Merge SHA:** `912360f5fe030b66d49f601add8935f540989627`
- **Oluşturulan Dosyalar:**
  - `src/vip_fvs/timeline_interchange.py` (1.421 satır: `build_editable_timeline_interchange`, `interchange_to_variant`, `export_otio_timeline_dict`, `import_otio_timeline_dict`, `save_editable_timeline_interchange`, `load_editable_timeline_interchange`, `save_otio_timeline_json`, `load_otio_timeline_json`, `is_opentimelineio_available`, `TimelineInterchangeRefusal`; Erratum A ve Bağlayıcı Açıklamalar A & B tam uyumu; `external_nle_import="NOT_OBSERVED"`, `otio_schema_mode="EXPERIMENTAL_OTIO_LIKE"`, `otio_library_verification="NOT_OBSERVED"`)
  - `tests/vip_fvs/unit/test_timeline_interchange.py` (558 satır)
  - `tests/vip_fvs/integration/test_proposal_interchange_roundtrip.py` (367 satır)

### 2.8 M6 / W6 — Sentetik / Üretilmiş-Medya Uçtan Uca Operatör Yolculuğu ve Kesinti Kurtarma (`TAMAMLANDI`)
- **Lane Branch / Worktree:** `lane/w6-m6@ee6e2cbb4964b6048851bb98b3e7a9c5812deee0` (`.worktrees/teamwork-20261122/w6-m6`)
- **Merge SHA:** `2baa570d0e1ac55ffa9755cb8953b196d4c07af3`
- **Oluşturulan / Güncellenen Dosyalar:**
  - `src/vip_fvs/cli_reels_journey.py` (1.424 satır: 6 aşamalı `run_generated_reels_journey`, CLI `main`, `vip_fvs.reels_journey_journal.v1`, `vip_fvs.reels_journey_receipt.v1`, `--stop-after-stage` / `--resume` deterministik kurtarma, `O_NOFOLLOW` güvenlik ve `ReelsJourneyRefusal` kontrolleri)
  - `src/vip_fvs/multi_source_recovery.py` (`_preflight_batch` için `v1.1` `schema_version` iletimi)
  - `docs/guides/vip-fvs-generated-reels-rough-cut-journey.md` (118 satır)
  - `tests/vip_fvs/integration/test_generated_reels_operator_journey.py` (551 satır: 10 uçtan uca ve kesinti kurtarma testi)

---

## 3. Bilinen Eksikler, Ortam Durumu ve Teknik Dikkat Noktaları

Hiçbir kodlama aşaması yarım kalmamış olsa da sonraki aşamalara başlamadan önce bilinmesi gereken somut teknik boşluklar şunlardır:

1. **Ürün Kritik Yolu Henüz Kurulmadı (`M3` + `M4` + `M6` yok):**
   - Şu anda çoklu kaynak arama + provenance + PTS/handle ölçümü (`M1` + `M2`) ve çevrimdışı 5+5 AI panel altyapısı (`M5`) mevcut, ancak **kullanıcıya yönelik birden fazla farklı Reels kaba kurgu önerisi üreten motor (`M3`)**, **rasyonel zamanlı düzenlenebilir zaman çizelgesi değişim katmanı / OTIO adaptörü (`M4`)** ve **uçtan uca CLI yolculuğu + yeniden başlatma kurtarma (`M6`)** henüz yazılmamıştır.
2. **`opentimelineio` Paketi Ana `.venv` İçinde Kurulu Değil:**
   - `/Users/yusuf/Repos/vip-antigravity-20261122-workspace/.venv/bin/python` (Python 3.14.9) içinde `pytest`, `numpy`, `pillow`, `jsonschema`, `attrs` mevcuttur, fakat `opentimelineio` yoktur.
   - **Erratum C kuralı:** `opentimelineio` doğrulaması yapılacaksa ana `.venv` kirletilmemeli; `.worktrees/teamwork-20261122/venvs/w5-m4` yolunda izole sanal ortam kurulmalıdır. Python 3.14 üzerinde `opentimelineio` wheel'i yoksa veya derlenemiyorsa sahte başarı raporlanmamalı; M4 çıktısında `EXPERIMENTAL_OTIO_LIKE` ve `otio_library_verification = "NOT_OBSERVED"` açıkça işaretlenmelidir.
3. **`torch` ve `open_clip` Ana `.venv` İçinde Yok:**
   - Gerçek model yükleme/çalıştırma zaten kapsam dışı ve yasaktır. `experiments/persistent_local_index/tests/test_embedding.py` ve `test_siglip2_session.py` (`7` test) doğrudan `import torch` yaptığı için torch-dışı regresyon çalıştırmalarında `--ignore` ile hariç tutulmuştur (`299 passed, 10 skipped`).
4. **M1 -> M6 Kurtarma Uyumluluk Notu (`src/vip_fvs/multi_source_recovery.py`):**
   - W1 geliştirme aşamasında tespit edilen teknik not: `src/vip_fvs/multi_source_index.py` içindeki `_preflight_batch(...)` fonksiyonu `schema_version` çıkarımı yaparken tüm girişlerin `v1` (`occurrence_id=None`) ya da tümünün `v1.1` (`occurrence_id is not None and occurrence_identity_state == "VERIFIED"`) olmasını bekler. Ancak `src/vip_fvs/multi_source_recovery.py` (satır 85–90 ve 216–221) `_preflight_batch(...)` çağrısında `schema_version=current.schema_version` parametresini açıkça geçmemektedir. M6 sırasında `v1.1` veya sonradan çözümlenmiş (`resolved`) manifestlerle `multi_source_recovery.start_or_resume` kullanılacaksa bu çağrıya `schema_version` geçirimi ve ilgili test eklenmelidir.
5. **Pre-existing Base Test Notu (`tests/scripts/`):**
   - W0 tam regresyon taramasında `tests/scripts/` altında ana daldan (`main`) devralınan 1 adet önceden var olan başarısızlık ve 1 xfailed gözlenmiştir (`scripts/verify-workspace.sh` ve `contracts`/`vip_fvs`/`retrieval_quality` paketlerinden bağımsızdır).

---

## 4. Kalan Aşamalar (`M4`, `M6`, `M7`, `M8`) — (`M3 / W4` Tamamlandı!)

### 4.1 M3 / W4 — Çoklu Varyantlı, Bağlayıcı Olmayan Reels Kaba Kurgu Öneri Motoru *(TAMAMLANDI & ENTEGRE EDİLDİ — `597de6829`)*
- `src/vip_fvs/reels_proposal.py`, `tests/vip_fvs/unit/test_reels_proposal.py` ve `tests/vip_fvs/integration/test_multi_variant_reels_proposals.py` tamamlandı ve `teamwork/vip-mega-goal-20261122` dalına birleştirildi. Sıradaki adım: **M4 / W5**.
- **Bağımlılıklar:** `WAVE1_INTEGRATED_SHA` + `CONTRACT_FREEZE_SHA` (ikisi de şu an `teamwork/vip-mega-goal-20261122` üzerinde hazır). `M4 (W5)` ile eşzamanlı geliştirilebilir.
- **Sahiplenilecek Dosyalar (Özel Yazma Alanı):**
  - `src/vip_fvs/reels_proposal.py` *(yeni)*
  - `tests/vip_fvs/unit/test_reels_proposal.py` *(yeni)*
  - `tests/vip_fvs/integration/test_multi_variant_reels_proposals.py` *(yeni)*
- **Yeniden Kullanılacak Mevcut Kod / Donmuş Sözleşmeler:**
  - `src/vip_fvs/reels_contracts.py`: `ProposalClipPlacement`, `ReelsProposalVariant`, `ReelsProposalSet`, `MeasuredClipWithHandles`, `PROPOSAL_SET_STATUSES`, `INSUFFICIENT_DIVERSITY`, `build_synthetic_edit_plan_from_variant`, `shared_timeline_rate`, `source_duration_to_timeline_ticks`
  - `src/vip_fvs/temporal_handles.py`: `MeasuredClipWithHandles` doğrulaması ve ölçüm kapıları
  - `src/vip_fvs/editorial_plan.py` & `src/gate3/{editorial.py, plan.py, placement.py}` *(salt okunur köprü; `src/gate3/` içine DOKUNULMAZ)*
- **Gereksinimler ve Kabul Kriterleri:**
  1. Birden fazla doğrulanmış `source occurrence` havuzundan gelen `MeasuredClipWithHandles` kliplerini kullanarak deterministik (`seed`, `inputs_digest`, `contracts_digest` sabitli) kaba kurgu varyantları üretmek.
  2. Varsayılan hedef olarak **5 adet maddi olarak farklı** (`clip` seçimi, sırası, yapı/tempo/ritim açılarından ölçülebilir biçimde ayrışan; yalnızca `variant_id` veya etiket değiştirmeyen) varyant üretmek ve kapasite testlerinde **10 varyant** desteğini doğrulamak.
  3. Hedef süre (`30s`, `45s`, `60s` vb.) yumuşak hedef olmalı; sert kırpma zorunluluğu gibi davranmamalı, bağlamsal `head/tail` tutamaçlarını (`handles`) ve kaynak atıfını (`revision_id`, `occurrence_id`, `selected_stream_index`, `source_sha256`, tam PTS/timebase) korumalıdır.
  4. Kaynak havuzu gerçek çeşitlilik için yetersizse (ör. tek kaynak, tekrarlayan/yetersiz klip) sahte 5 kopya üretmek yerine dürüstçe `status="INSUFFICIENT_DIVERSITY"` (veya `CONSTRAINED`) ile ayrım gerekçesi döndürmelidir (`fail-closed`).
  5. Tüm öneriler `binding_eligible=False` ve `export_eligible=False` olarak kalmalıdır. Yalnızca açık bir `SYNTHETIC_HUMAN` `EditorialDecision` sağlandığında Gate-3 `EditPlanRevision` köprüsü (gerçek üretim yetkisi olmadan, `SYNTHETIC_FIXTURE` kapsamında) kurulabilmelidir.
  6. `CANDIDATE_STREAM_IDENTITY_UNESTABLISHED`, `OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST` veya ölçülmemiş/`is_binding_eligible=False` klipleri reddetmelidir.
  7. **Zorunlu Test Senaryoları:** 5 farklı varyant doğrulaması, 10-varyant kapasite testi, tek kaynak / yetersiz havuz `INSUFFICIENT_DIVERSITY` testi, deterministik tekrar oynatma (`replay`), rekabetçi klipler, eksik/bozuk kontrat reddi, sahte insan kararı olmadan export engeli.

### 4.2 M4 / W5 — Tam Rasyonel Zaman Çizelgesi Değişim Katmanı ve Sınırlı OTIO Doğrulaması *(HEMEN BAŞLANABİLİR — `READY`)*
- **Bağımlılıklar:** `CONTRACT_FREEZE_SHA` + `WAVE1_INTEGRATED_SHA`. `M3 (W4)` ile eşzamanlı geliştirilebilir (`ReelsProposalVariant` kontratını `src/vip_fvs/reels_contracts.py` içinden alır).
- **Sahiplenilecek Dosyalar (Özel Yazma Alanı):**
  - `src/vip_fvs/timeline_interchange.py` *(yeni)*
  - `tests/vip_fvs/unit/test_timeline_interchange.py` *(yeni)*
  - `tests/vip_fvs/integration/test_proposal_interchange_roundtrip.py` *(yeni)*
  - *(İsteğe bağlı izole ortam)* `.worktrees/teamwork-20261122/venvs/w5-m4`
- **Yeniden Kullanılacak Mevcut Kod / Donmuş Sözleşmeler:**
  - `src/vip_fvs/reels_contracts.py`: `EditableTimelineInterchange`, `ProposalClipPlacement`, `ReelsProposalVariant`, `source_time_rational`, `shared_timeline_rate`, `shared_timeline_timebase`, `source_pts_to_timeline_ticks`, `source_duration_to_timeline_ticks`, `check_float64_exact_rational`, `otio_rational_time_components`, `build_otio_clip_vip_fvs_metadata`, `verify_otio_clip_vip_fvs_metadata`
  - `src/gate3/{rational.py, timeline.py}` *(salt okunur)*
- **Zorunlu Teknik Kurallar (Erratum A + Bağlayıcı Açıklamalar A & B):**
  1. **İki Katmanlı Mimari:**
     - Katman 1 (Yetkili / Authoritative): Tam rasyonel `EditableTimelineInterchange` (`vip_fvs.editable_timeline_interchange.v1`). Tamsayı PTS/pay-payda (`Rational`) verisi her zaman tek yetkili kaynaktır.
     - Katman 2 (OTIO Adaptörü): `opentimelineio` izole `w5-m4` venv içine kurulabilir ve test geçerse `otio_compatibility="VERIFIED"` + `otio_library_verification="VERIFIED"`, kurulamaz/mevcut değilse `EXPERIMENTAL_OTIO_LIKE` + `otio_library_verification="NOT_OBSERVED"` raporlanmalıdır. Üçüncü parti NLE ithalatı (`external_nle_import`) her durumda **`"NOT_OBSERVED"`** kalmalıdır (Premiere/Resolve uyumluluğu iddia edilmez).
  2. **Kaynak Zamanı vs. Zaman Çizelgesi Yerleşimi Bağımsızlığı (Bağlayıcı Açıklama A):**
     - Kaynak-doğal koordinatlar (`core_start_pts`, `core_end_pts`, `handle_start_pts`, `handle_end_pts`, `source_timebase = num/den`) ile hedef montaj yerleşim koordinatları (`timeline_core_start_ticks`, `timeline_core_end_ticks`, `timeline_timebase = 1/R_tl`, burada `R_tl = lcm(sadeleştirilmiş_paydalar)`) birbirinden tamamen bağımsız tutulmalıdır.
     - Sıfır olmayan bir kaynak PTS değerini hedef zaman çizelgesi tick'ine çevirip klibin otomatik montaj başlangıç pozisyonu olarak atamak **KESİNLİKLE YASAKTIR**. Kasıtlı boşluklar (`gaps`) ve sıralı montaj yerleşimleri ayrı alanlarda korunmalıdır.
  3. **OTIO `RationalTime` ve Float64 Hassasiyet Doğrulaması (Erratum A + Bağlayıcı Açıklama B):**
     - `p` PTS ve `n_k / d_k` zaman tabanı `Fraction(p * n_k, d_k)` saniyeyi temsil eder (ör. `1001/30000` zaman tabanında `PTS=30` -> `1.001` saniyedir, `0.001` değil!).
     - OTIO `RationalTime(value, rate)` dönüşümünde `value = float(p * n_k)`, `rate = float(d_k)` kullanılmalı ve `2**53 = 9_007_199_254_740_992` IEEE-754 tam tamsayı kapasite sınırı (`MAX_FLOAT64_EXACT_INT`) kontrol edilmelidir.
     - Tamsayı olmayan float `RationalTime` değerlerini asla `int()` ile sessizce budama (`truncate`). Tam rasyonel eşitlik (`Fraction(rt.value) / Fraction(rt.rate) == T_src`) sağlanamıyorsa kesinlik iddia edilmemeli (`otio_float64_exact=False` / katı modda `OTIO_FLOAT64_CAPACITY_EXCEEDED`).
     - Her OTIO klibinde `clip.metadata["vip_fvs"]` ve SHA-256 özeti doğrulaması bulunmalı; eksikse `OTIO_PROVENANCE_METADATA_MISSING`, değiştirilmişse `OTIO_PROVENANCE_METADATA_TAMPERED` ile fail-closed durmalıdır.
  4. **Zorunlu Testler:** `1/25`, `1/1000`, `1001/30000` zaman tabanları; karma zaman tabanlı çok kaynaklı timeline (`lcm`); `PTS > 2**53` taşma sınırı testi; sıfır-olmayan kaynak PTS + sıralı montaj yerleşimleri ve kasıtlı boşluklar; eksik veya kurcalanmış `vip_fvs` metadata reddi; dosya yolu güvenli yazma (`O_NOFOLLOW`/containment).

### 4.3 M6 / W6 — Sentetik / Üretilmiş-Medya Uçtan Uca Operatör Yolculuğu ve Kesinti Kurtarma
- **Bağımlılıklar:** `WAVE2_REELS_INTEGRATED_SHA` (`M3/W4` + `M4/W5` birleşimi tamamlanır tamamlanmaz başlar; `W3/M5` zaten bitmiş durumda).
- **Sahiplenilecek Dosyalar (Özel Yazma Alanı):**
  - `src/vip_fvs/cli_reels_journey.py` *(yeni; mevcut `cli_multi_source.py`, `source_adapter.py`, `multi_source_index.py`, `multi_source_retrieval.py`, `candidate_quality.py`, `temporal_handles.py`, `reels_proposal.py`, `timeline_interchange.py` modüllerini yeniden kullanır)*
  - *(Gerekirse küçük uyumluluk düzeltmesi)* `src/vip_fvs/multi_source_recovery.py` içinde `_preflight_batch(..., schema_version=...)` geçimi
  - `docs/guides/vip-fvs-generated-reels-rough-cut-journey.md` *(yeni operatör çalıştırma rehberi)*
  - `tests/vip_fvs/integration/test_generated_reels_operator_journey.py` *(yeni)*
- **Gereksinimler ve Kabul Kriterleri:**
  1. Tekrarlanabilir, salt-üretilmiş (`generated-only` / `SYNTHETIC_ONLY`) uçtan uca akışı bağlayan sade CLI / Python orkestratör giriş noktası:
     - Çok kaynaklı sentetik video üretimi (en az 3 oluşum, ikisi aynı baytlara sahip farklı konumlarda ve karma/VFR zaman tabanlı) -> envanter / v1.1 manifest / indeksleme -> çoklu sorgu ve 6-yollu provenance doğrulamalı aday getirimi -> `M2` kaynak-doğal PTS + bağlam tutamaç ölçümü -> `M3` 5 farklı bağlayıcı olmayan Reels önerisi -> `M4` tam rasyonel değişim dosyası + (mevcutsa/uygunsa) OTIO dışa aktarım ve `SYNTHETIC_HUMAN` Gate-3 `EditPlanRevision` önizleme/QC makbuzları.
  2. **Deterministik Yeniden Başlatma ve Kesinti Kurtarma:** Ara adım kesintisi (simüle crash / yarıda kalma), tekrar çalıştırma (idempotent veya açık versiyonlu türetilmiş artifactler), yanlış kaynak referansı ve bozuk ara artifact enjeksiyonu test edilmeli; kaynak dosyaların baytları değişmemeli (`immutable`) ve hiçbir worktree silinmemelidir.
  3. Tüm çıktılarda `synthetic_only=true`, `export_eligible=false`, `external_nle_import="NOT_OBSERVED"`, `human_gold_accepted=false` durumları açıkça korunmalıdır.

### 4.4 M7 / W7 — Portföy Çapında Adversarial Güvenlik, Geriye Dönük Uyumluluk ve Kod Sağlığı Doğrulaması
- **Bağımlılıklar:** `M6 (W6)` + `W3 (M5)` (`W3` zaten tamamlandı) birleştikten sonra başlar.
- **Sahiplenilecek Dosyalar (Özel Yazma Alanı):**
  - `tests/vip_fvs/adversarial/test_reels_portfolio_safety_and_invariants.py` *(yeni)*
  - `tests/contracts/test_mega_goal_historical_compatibility.py` *(yeni)*
  - *(Yalnızca ölçülmüş bir hata bulunursa ilgili modülde sınırlı ve testli düzeltme)*
- **Gereksinimler ve Kabul Kriterleri:**
  1. Tüm portföy sınırlarında symlink / hardlink / `O_NOFOLLOW` / FIFO / yol kaçışı (`path traversal`) ve kaynak medya değişmezliği (`source byte immutability`) saldırı testleri.
  2. Yetki sınırı sızıntı testleri: aday/öneri objelerinin hiçbir şekilde `export_eligible=True` veya `binding_eligible=True` olamaması; M5 AI panel konsensüsünün asla `HUMAN_GOLD_ACCEPTED` üretememesi; sahte `occurrence_id` sentezinin reddi.
  3. Geriye dönük tarihsel uyumluluk (`test_mega_goal_historical_compatibility.py`):
     - Mevcut `vip_fvs.multi_source_manifest.v1` JSON örneklerinin birebir eski özetleriyle (digest) okunmaya devam etmesi.
     - Eski `query_generation` akışının çift konumlu digestlerde hala `SOURCE_OCCURRENCE_AMBIGUOUS` döndürmesi.
     - Dondurulmuş `QUERY_AND_LABEL_PROTOCOL.md` (`2752c2903058ac554e92a8fe8cd0b1029d460f2ae65138d8255c418e94e68f99`), `src/gate0/` ve `src/gate3/` dosyalarının değişmemiş olduğunun doğrulanması.

### 4.5 M8 — 6 Turlu Bağımsız Portföy İncelemesi, Nihai Kayıtlar ve Konsolide Taslak PR
- **Bağımlılıklar:** `M7 (W7)` tamamlandıktan ve tüm portföy testleri temiz geçtikten sonra çalışır.
- **Sahiplenilecek Dosyalar:**
  - `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/SIX_CYCLE_ADVERSARIAL_REVIEW.md` (1'den 6'ya kadar tüm turların gerçek commit SHA, komut, çıktı ve bulgularla doldurulması)
  - `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/ledger.md`
  - `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/RESUME_PACKET.md`
- **6 İnceleme Turu ve Kabul Senaryoları A–J:**
  - `SIX_CYCLE_ADVERSARIAL_REVIEW.md` içinde tanımlı **Cycle 1–6** (`USER VALUE`, `REALITY CHECK`, `TEMPORAL / AUTHORITY`, `PARALLELISM`, `INDEPENDENT VERIFICATION`, `RECOVERY AND SCOPE`) ve `2026-11-22-vip-antigravity-teamwork-mega-goal-01.md` §5 **Senaryo A–J** tek tek gerçek test çıktılarıyla doğrulanmalıdır.
  - Başarısız tur olursa hata geçmişi silinmeden korunur, düzeltilir (en fazla 3 tamir nesli) ve yeniden doğrulanır.
- **Yayın ve PR Adımı (Son Teslim):**
  1. `env -u GIT_CONFIG_COUNT bash scripts/verify-workspace.sh --feature-worktree --expected-head "$(env -u GIT_CONFIG_COUNT git rev-parse HEAD)"` çalıştır ve gizli bilgi taramasının temiz olduğunu doğrula.
  2. `teamwork/vip-mega-goal-20261122` dalını `origin`'e pushla (**asla `--force` kullanma**, **asla `main` dalına merge etme**).
  3. `gh pr create --draft --base main --head teamwork/vip-mega-goal-20261122` ile **tek bir konsolide Taslak PR (Draft PR)** aç; gövdesinde `VERIFIED`, `PARTIAL`, `BLOCKED` ve `NOT_OBSERVED` listesini, tüm test komutlarını/sonuçlarını ve sonraki gerçek-medya / gerçek-NLE / insan doğrulama adımlarını açıkça belirt.

---

## 5. Korunan Sınırlar ve Yasaklar (Yeni AI Asla İhlal Etmemeli)

- **Dokunulmaz Dosyalar / Referanslar:**
  - `src/gate0/` (59 dosya — SHA-256 ağaç özeti: `ea46f41a05ce168607d88fb5516b4e8f3cd30c71af88ef4252e24b4f58ac599d`)
  - `src/gate3/` (33 dosya — SHA-256 ağaç özeti: `a25978c99d86ac0d86efd30c38bc832b4f649d6676fa1cd4a0a2b74e4fe17e0d`)
  - `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md` (`2752c2903058ac554e92a8fe8cd0b1029d460f2ae65138d8255c418e94e68f99`, `GOLD_ACCEPTED=false`)
  - `src/vip_fvs/reels_contracts.py` (Wave 0 donmuş sözleşme dosyası; yeni Owner onayı olmadan değiştirme)
  - Yerel/uzak `main` dalı (otomatik merge yasak)
- **Yasak İşlemler:**
  - Gerçek veya korumalı arşiv videolarına erişmek, yeni yapay zeka model ağırlıkları indirmek/çalıştırmak, ChatGPT/Gemini API veya tarayıcı üzerinden harici AI değerlendirmesi yapmak.
  - AI panel uzlaşmasını `HUMAN_GOLD_ACCEPTED` olarak etiketlemek veya sahte insan onayı üretmek.
  - Gerçek video dışa aktarma (`render/export`) veya Gate 0/1/2/3 terfisi yapmak.
  - Açık kaynak projelerden çekirdek mantık kopyalamak veya mevcut testlere bakarak yalnızca teste özel hileli kod yazmak.
  - Git üzerinde `--prune`, `git worktree prune`, `git reset --hard`, `git clean`, `git push --force` çalıştırmak veya eski worktree/dalları silmek. Tüm git komutlarını `env -u GIT_CONFIG_COUNT git ...` ile çalıştır.

---

## 6. Başlangıç İçin Doğrulama Komutları ve Yeni Yapay Zekaya Verilecek Hazır Başlatma İstemi

### 6.1 Mevcut Durumu Doğrulama Komutları
```sh
cd /Users/yusuf/Repos/vip-antigravity-20261122-workspace
env -u GIT_CONFIG_COUNT git status --short --branch
env -u GIT_CONFIG_COUNT PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/scripts" \
  .venv/bin/python -m pytest -q \
  tests/contracts/test_reels_shared_contracts.py tests/vip_fvs/unit/ tests/vip_fvs/integration/ tests/retrieval_quality/
env -u GIT_CONFIG_COUNT PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/scripts" \
  .venv/bin/python -m pytest -q experiments/persistent_local_index/tests/ \
  --ignore=experiments/persistent_local_index/tests/test_embedding.py \
  --ignore=experiments/persistent_local_index/tests/test_siglip2_session.py
env -u GIT_CONFIG_COUNT bash scripts/verify-workspace.sh --feature-worktree --expected-head "$(env -u GIT_CONFIG_COUNT git rev-parse HEAD)"
```

### 6.2 Başka Yapay Zekaya Doğrudan Kopyalayıp Verebileceğin Devir İstemi
> Repo: `/Users/yusuf/Repos/vip-antigravity-20261122-workspace`, aktif dal: `teamwork/vip-mega-goal-20261122`.
> Önce `AGENTS.md`, `docs/agent-runs/2026-11-22-vip-antigravity-teamwork-mega-goal-01.md`, `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/PLAN_AND_APPROVAL.md`, `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/RESUME_PACKET.md` ve `docs/agent-runs/vip-antigravity-teamwork-mega-goal-01/NEXT_AI_HANDOFF_REPORT.md` dosyalarını oku.
> `M0`, `W0`, `M1/W1`, `M2/W2` ve `M5/W3` tamamlanmış ve mevcut dala entegre edilmiştir — bunları sıfırdan tekrar yapma. Kalan aşamalar olan **M3 (`src/vip_fvs/reels_proposal.py`)**, **M4 (`src/vip_fvs/timeline_interchange.py` + Erratum A & C)**, **M6 (`src/vip_fvs/cli_reels_journey.py` + rehber + restart/recovery)**, **M7 (adversarial güvenlik ve geriye dönük uyumluluk testleri)** ve **M8 (6 turlu portföy incelemesi + tek bir konsolide draft PR against `main`)** görevlerini TDD ile, `src/vip_fvs/reels_contracts.py` donmuş kontratlarına ve tüm Errata/yasaklara uyarak tamamla.
