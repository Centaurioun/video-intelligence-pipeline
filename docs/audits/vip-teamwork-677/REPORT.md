# VIP Post-#677 / #678 Implementation Campaign — Final Evidence & Handoff Report

**Campaign Brief:** [`docs/audits/vip-teamwork-677.md`](https://github.com/Centaurioun/video-intelligence-pipeline/pull/678) at PR `#678` (`9707762b52d083cb10d02ebd38479fa3cb0523d0`)
**Swarm Audit Reference:** [`docs/audits/vip-swarm-d80949e19/`](https://github.com/Centaurioun/video-intelligence-pipeline/pull/677) at PR `#677` (`a07f0f197c8b629d0334044c1ed7999acb2b1eaf`)
**Audit Baseline `main`:** [`d80949e19277580417ff2f52105d217fe2743fc7`](https://github.com/Centaurioun/video-intelligence-pipeline/commit/d80949e19277580417ff2f52105d217fe2743fc7) (tree `fc2ca936a8372010c8a37887380b33f5d758cee0`)
**Rebased Campaign `main`:** [`6bec59b05417ff858b4e18d36bb0e5047161336e`](https://github.com/Centaurioun/video-intelligence-pipeline/commit/6bec59b05417ff858b4e18d36bb0e5047161336e) (tree `b6d68ab67819326f2997908b6d2363d9f812ffa9`, via merged PRs `#714`, `#715`, and `#716`)
**Combined Gate-1 Integration Verification Commit:** `1ce279e724f19e51913ea0c8976026994991bd5f` (merge-base `6bec59b05417ff858b4e18d36bb0e5047161336e`)
**Disposition Matrix:** [`disposition.json`](./disposition.json) (`28/28` findings reconciled: `12 P1` + `16 P2`)

---

## 1. Türkçe Yönetici Özeti (Turkish Executive Summary)

Bu rapor, GitHub PR [`#678`](https://github.com/Centaurioun/video-intelligence-pipeline/pull/678) (`9707762b52d083cb10d02ebd38479fa3cb0523d0`) kapsamında tanımlanan ve PR [`#677`](https://github.com/Centaurioun/video-intelligence-pipeline/pull/677) (`a07f0f197c8b629d0334044c1ed7999acb2b1eaf`) Swarm denetiminde yer alan **`28` bulguyu (`12 P1`, `16 P2`)** kapsayan doğruluk, güvenilirlik, hijyen ve CodeScene iyileştirme kampanyasının nihai kanıt ve devir paketidir.

### Referans SHA Güncellemesi (`d80949e19` -> `6bec59b05`)
- Denetim başlangıç tabanı `main` [`d80949e19277580417ff2f52105d217fe2743fc7`](https://github.com/Centaurioun/video-intelligence-pipeline/commit/d80949e19277580417ff2f52105d217fe2743fc7) idi. Kampanya yürütülürken `origin/main`, birleştirilen **PR `#714`** (`5429b8e4f529dd47279ab2e7ce2871c0136eae87`), **PR `#715`** (`63af2d6c643ebf1b5333054987f07f781632c2fe`) ve **PR `#716`** (`6bec59b05417ff858b4e18d36bb0e5047161336e`) ile **`6bec59b05417ff858b4e18d36bb0e5047161336e`** (tree `b6d68ab67819326f2997908b6d2363d9f812ffa9`) seviyesine ilerlemiştir.
- Tüm aktif kampanya dalları bu güncel `main` tabanına yeniden oturtulmuş (rebase) ve doğrulamalar `6bec59b05` üzerinde tekrarlanmıştır. PR `#677` (`a07f0f197`) ve PR `#678` (`9707762b5`) değiştirilmemiştir; hiçbir PR birleştirilmemiş, onaylanmamış veya kapatılmamıştır.

### Açılan 9 Taslak (Draft) PR Özeti (`#717`–`#725`)
1. **PR `#717` (`WP-01` / `TP-001`):** <https://github.com/Centaurioun/video-intelligence-pipeline/pull/717> — `ordinary_v2_output_evidence.py` içindeki `_read_stable`, `_read_stable_bounded` ve satır içi `database_fd` okumalarını `st_ctime_ns`, `st_nlink == 1` (sadece kilitli `ordinary-build-evidence.json` için sınırlı `output_lock_held=True` istisnası) ve okuma sonrası `os.lstat` kimlik doğrulaması ile güçlendirir; CI tarafından seçilen yeni `vip-fvs-unit` test modülünü ekler.
2. **PR `#718` (`WP-02` / `DB-001`, `DB-002`, `DB-003`):** <https://github.com/Centaurioun/video-intelligence-pipeline/pull/718> — `VIPDesktop` Swift paketinde `DiscoveryModel.select(_:)` yarış durumu korumasını, `DesktopSettingsStore` (`O_NOFOLLOW`, `fstat`, `0o600` atomik kayıt) I/O güvenliğini ve `MCPAccessPanel` çalışma alanı değişiminde yeniden yüklemeyi (`+18` Swift XCTest) uygular.
3. **PR `#719` (`WP-03` / `RM-01`, `RM-04`):** <https://github.com/Centaurioun/video-intelligence-pipeline/pull/719> — Ayrıntılı tüketici izlemesi sonucunda üretim `VIDEO` modunun (`library_search`, `discover_similar`, `persistent_local_index/search.py`) `top_k` öncesinde zaten video başına gruplama yaptığı, `video_retrieval.py` ve `personal_local_library_search.py` uç noktalarının ise pencere düzeyinde (`VIDEO_WINDOW`) olduğu kanıtlanmıştır; gereksiz/tüketilmeyen bayrak eklenmeden 6 test dosyasına 5-kaynak `VIDEO` vs `MOMENT` ve `RM-04` tam sayı PTS/timebase regresyon testleri eklenmiştir.
4. **PR `#720` (`RM-05` Eksik Alt-Katman Deltası):** <https://github.com/Centaurioun/video-intelligence-pipeline/pull/720> — `main` ile çakışan tarihi PR `#612` kopyalanmadan, yalnızca `main` üzerinde eksik kalan alt katman `include_relative_path: bool = False` kapısı (`personal_library_publication.search` ve `LibraryManagement._dispatch`) fail-closed olarak eklenmiştir.
5. **PR `#721` (`WP-04a` / `CC-001` Ürün + `IR-01`):** <https://github.com/Centaurioun/video-intelligence-pipeline/pull/721> — `src/vip_fvs/` ve `experiments/persistent_local_index/` altındaki 6 modüldeki 10 alt süreç çağrısını açık zaman aşımları ve temizlikle sınırlar; `IR-01` (`producer_source_tree_sha256`) dönüşünü belgeler. (`#725` bu PR üzerine yığılıdır.)
6. **PR `#722` (`WP-04b` / `CC-001` Gate-2 + Donmuş Gate-0 İstisnası):** <https://github.com/Centaurioun/video-intelligence-pipeline/pull/722> — `src/gate2/runner.py` içindeki 2 `git` çağrısını `15.0`s ile sınırlar. Gate 2 incelemesinde `WP-04b` ilk adayında tespit edilen `EXPECTED_GATE0_TREE_HASH` bozulması onarılmış ve `src/gate0/` altındaki 3 çağrı donmuş ağaç-özeti istisnası olarak korunmuştur.
7. **PR `#723` (`M3-A` / `QG-002`):** <https://github.com/Centaurioun/video-intelligence-pipeline/pull/723> — `src/gate2/verify.py` içindeki ölü `policy_path` ve yinelenen `candidate`/`deps` kontrollerini kaldırır; `cs 1.0.58` skoru **`4.07 -> 6.82`**, kritik bulgu **`4 -> 0`** olur.
8. **PR `#724` (`M3-B` — `src/vip_fvs/source_adapter.py`):** <https://github.com/Centaurioun/video-intelligence-pipeline/pull/724> — Genel API/imza ve gözetim değişmezlerini koruyarak `source_adapter.py` karmaşıklığını çözer; `cs 1.0.58` skoru **`2.20 -> 9.09`**, kritik bulgu **`10 -> 0`** olur.
9. **PR `#725` (`WP-06` / `IR-03`, `IR-01` — `#721` üzerine yığılı):** <https://github.com/Centaurioun/video-intelligence-pipeline/pull/725> — `experiments/persistent_local_index/storage.py:WriterLock.__enter__` kilidini `os.O_NOFOLLOW`, `O_DIRECTORY | O_NOFOLLOW` ebeveyn dizin açılışı, `flock` öncesi `S_ISREG` / `st_nlink == 1` kontrolü ve sıfır dosya tanımlayıcısı sızıntısı ile sertleştirir.

### Kapatılan / `#714` ile Birleştirilen Öğeler (Tekrarlanmayan İşler)
- **`TP-002` (`#675` -> kapalı, `#714` ile `main`'de):** `src/vip_fvs/ordinary_v2_build.py` modülerleştirildi (`cs 1.0.58`: **`1.02 -> 8.81`**, `0` kritik).
- **`TP-003` (`#604` -> kapalı, `#714` ile `main`'de):** `scripts/vip_controller/local_registry.py` ayrıştırıldı (`cs 1.0.58`: **`2.68 -> 8.81`**, `0` kritik).
- **`M3-C` (`src/vip_fvs/actual_pilot_search_transport.py`):** `#714` ile `main`'de iyileştirildi (`cs 1.0.58`: **`1.13 -> 7.21`**, `0` kritik) — gereksiz tekrar PR'ı açılmadı.
- **`M3-D` (`src/vip_fvs/bridge.py`):** `#714` ile `main`'de iyileştirildi (`cs 1.0.58`: **`1.38 -> 9.68`**, `0` kritik) — gereksiz tekrar PR'ı açılmadı.
- **`IR-04` (`experiments/persistent_local_index/video_persistence.py`):** `#714` ile `cs 1.0.58` skoru **`1.07 -> 3.44`** (`0` kritik) düzeyine yükseldi; kalan bölme işlemi `IR-01` köken karmaşıklığı nedeniyle ertelendi.
- **Hazır Mevcut PR'lar (Tekrarlanmadı):** **PR `#673`** (`RM-03`, `c087f98cd`) ve **PR `#634`** (`QG-001`, `5426596b5`) temiz/birleştirilebilir ve tüm yerel/CI testlerinden geçmiş durumdadır.

### Önemli Test ve CodeScene Sonuçları
- **Birleşik Gate-1 Entegrasyon Koşumu (`Python 3.13.18`, `pytest 8.3.3`, FFmpeg `9.0.2`, Swift `6.4.4`):**
  - `tests/vip_fvs/unit`: **3243 passed, 5 skipped**
  - `tests/vip_fvs/integration`: **472 passed**
  - `tests/vip_fvs/adversarial` + `tests/contracts`: **252 passed, 1 xfailed**
  - `tests/vip_fvs` top-level + `tests/retrieval_quality`: **29 + 49 = 78 passed**
  - `experiments/persistent_local_index/tests`: **487 passed**
  - `tests/gate0`: **1248 passed** | `tests/gate1`: **211 passed** | `tests/gate2`: **876 passed**
  - `tests/vip_controller`: **160 passed** (`tests/vip_controller` + `tests/scripts`: **605 passed, 1 pre-existing historical `manual-qualification` blocker** — `test_bounded_admission_workflow_contract.py::test_existing_synthetic_smoke_selection_is_unchanged`)
  - CI Manifest Denetimi: **`369/369` aktif test modülü sınıflandırıldı** (`0` sınıflandırılmamış/bozuk giriş)
  - `apps/macos/VIPDesktop` (`xcrun swift test`, Swift `6.4.4`): **513 passed, 11 skipped (fiziksel/üretilmiş fikstür rezervasyonu), 0 failed**
  - `Python 3.11.15` hedefli çapraz matris: **53 passed**; `Python 3.14.9` yerel sanal ortamı ise eksik `numpy`/`ci-synthetic.lock` bağımlılıkları nedeniyle **kurulum/ortam hatası (`NOT_OBSERVED`)** verdi (ürün hatası değildir).

### Kalan Riskler, `NOT_OBSERVED` Alanlar ve Sahip (Owner) İçin Sonraki Adımlar
- **Kalan Riskler / `NOT_OBSERVED`:** Canlı macOS GUI pencere yürütmesi (`VIPDesktop`), gerçek medya arşivi / model ağırlığı / canlı sağlayıcı çağrıları, `src/gate0/` içindeki 3 donmuş `subprocess.run` çağrısı (`EXPECTED_GATE0_TREE_HASH`), barındırılan Python `3.14` CI matrisinin yerel karşılığı ve park edilmiş `tests/gate3/` paketi kapsam dışıdır (`NOT_OBSERVED`). Ayrıca GitHub üzerinde barındırılan `CodeScene Code Health Review` kalite kapısı `#717`–`#721` ve `#723`–`#725` PR'larında çoğunlukla test dosyası uzunluğu/bütünlüğü/tekrarı uyarıları nedeniyle `FAILURE` döndürmüştür (üretim kodunda kritik bulgu artırılmamıştır; `#722` tüm 6 CodeScene kapısını geçmiştir).
- **Sahip (Owner) Sonraki Adımlar:**
  1. GitHub Actions CI kontrollerinin (`#717`–`#724`) tamamlanmasını doğrulayın; `#717`–`#724` bağımsız olarak `main`'e birleştirilebilir.
  2. Sıralı yığın kuralına uyun: Önce **PR `#721` (`WP-04a`)** birleştirilmeli, ardından **PR `#725` (`WP-06`)** `main`'e rebase edilip hedef dalı `main` yapılarak CI çalıştırıldıktan sonra birleştirilmelidir (`IR-01` `producer_source_tree_sha256` bağımlılığı).
  3. Mevcut hazır PR'lar **PR `#673`** (`RM-03`, SHA-256 dönüşü notuyla) ve **PR `#634`** (`QG-001`) doğrudan incelenip birleştirilebilir; çakışan tarihi PR **`#612`** ise PR `#720` sonrasında kapatılabilir.
  4. `WP-05` (`MH-003`) temizliği olarak hâlâ açık kalan 4 ata PR (`#573`, `#598`, `#624`, `#625`) ve onların 12 çakışan yığılı bağımlısı için kapatma/rebase kararı verilmelidir.

---

## 2. Reference SHAs, Baseline Advance & Package-to-PR Table

| Reference / Package | Branch / Ref | Base / Parent | Verified Head SHA | Tree SHA / Merge Commit | Live State & URL |
| --- | --- | --- | --- | --- | --- |
| Audit Baseline `main` | `main` (`d80949e19`) | — | `d80949e19277580417ff2f52105d217fe2743fc7` | Tree `fc2ca936a8372010c8a37887380b33f5d758cee0` | Historical audit baseline |
| PR `#677` (Swarm Audit) | `audit/vip-swarm-d80949e19-20261228` | `main` | `a07f0f197c8b629d0334044c1ed7999acb2b1eaf` | — | `OPEN` (unchanged) — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/677> |
| PR `#678` (Campaign Brief) | `codex/vip-teamwork-677` | `main` | `9707762b52d083cb10d02ebd38479fa3cb0523d0` | — | `OPEN` (unchanged) — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/678> |
| PR `#714` | `codex/vip-integrate-identity` | `main` | `6d20086e733fed6402857527c206a7dd51eed494` | Merge `5429b8e4f529dd47279ab2e7ce2871c0136eae87` | `MERGED` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/714> |
| PR `#715` | `codex/vip-index-recovery-guidance` | `main` | `0565dd48b5dd78f999bce0d129cbb659772eb98b` | Merge `63af2d6c643ebf1b5333054987f07f781632c2fe` | `MERGED` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/715> |
| PR `#716` (Campaign Base) | `codex/vip-mcp-refusal-pagination` | `main` | `29fe06b3407f6d12018a90493a097f5946866aa0` | Merge `6bec59b05417ff858b4e18d36bb0e5047161336e` / Tree `b6d68ab67819326f2997908b6d2363d9f812ffa9` | `MERGED` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/716> |
| **`WP-01`** (`TP-001`) | `tw678/wp01-tp001-stable-read` | `main` (`6bec59b05`) | `d57e7ea07e8c19fb026cd82f59607e773d226b75` | — | `DRAFT` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/717> |
| **`WP-02`** (`DB-001..003`) | `tw678/wp02-desktop-selection-settings-mcp` | `main` (`6bec59b05`) | `01b28cfa824559664066a333ef82ae486c128262` | — | `DRAFT` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/718> |
| **`WP-03`** (`RM-01`, `RM-04`) | `tw678/wp03-rm01-video-diversity` | `main` (`6bec59b05`) | `fbf08f0889b4a39675ac6b2eafa7de761734b0f9` | — | `DRAFT` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/719> |
| **`RM-05` Delta** (`RM-05`) | `tw678/rm05-include-relative-path-delta` | `main` (`6bec59b05`) | `e4159b1b1a1257ab29b727e1e7396194fb308f48` | — | `DRAFT` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/720> |
| **`WP-04a`** (`CC-001`, `IR-01`) | `tw678/wp04a-subprocess-timeouts-product` | `main` (`6bec59b05`) | `d8e043c662e39315bded90d20e8b094f121816c3` | — | `DRAFT` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/721> |
| **`WP-04b`** (`CC-001` gates) | `tw678/wp04b-subprocess-timeouts-gates` | `main` (`6bec59b05`) | `64375b3202a5d57e48cd9639da99b45712661747` | — | `DRAFT` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/722> |
| **`M3-A`** (`QG-002`) | `tw678/m3-qg002-gate2-verify` | `main` (`6bec59b05`) | `bd711d3910e13fac5cb3108fe2fbddffd7aba751` | — | `DRAFT` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/723> |
| **`M3-B`** (`source_adapter.py`) | `tw678/m3-source-adapter-health` | `main` (`6bec59b05`) | `2000df0f48ca048aba2e4966124714a21fdf22d5` | — | `DRAFT` — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/724> |
| **`WP-06`** (`IR-03`, `IR-01`) | `tw678/wp06-ir03-writer-lock` | **PR `#721`** (`tw678/wp04a-subprocess-timeouts-product`) | `3e6b2e5652a54f6dae732a0983d517ac5ed1fc51` | — | `DRAFT` (stacked) — <https://github.com/Centaurioun/video-intelligence-pipeline/pull/725> |

### Required Merge / Stack Order
1. **Independent PRs against `main` (`6bec59b05417ff858b4e18d36bb0e5047161336e`, tree `b6d68ab67819326f2997908b6d2363d9f812ffa9`):** PRs **`#717` (`WP-01`)**, **`#718` (`WP-02`)**, **`#719` (`WP-03`)**, **`#720` (`RM-05` Delta)**, **`#721` (`WP-04a`)**, **`#722` (`WP-04b`)**, **`#723` (`M3-A`)**, and **`#724` (`M3-B`)** modify strictly disjoint file sets (with `docs/testing/ACTIVE_SYNTHETIC_CI_MANIFEST.json` touched only by `#717`) and can be merged into `main` in any order after CI green confirmation.
2. **Dependent Stack (`#721` -> `#725`):** **PR `#721` (`WP-04a`) MUST be merged into `main` first**, then **PR `#725` (`WP-06`)** must be rebased/retargeted onto `main` so GitHub Actions `pull_request` workflows execute against `main` and `IR-01` `producer_source_tree_sha256` rotations (`98f7dd17...` -> `dc001ba0...` -> `5e47ba7c...`) remain monotonic and fail-closed.
3. **Existing Open Ready PRs (Do Not Duplicate):** PR **`#673`** (`RM-03`) and PR **`#634`** (`QG-001`) target `main` cleanly (`MERGEABLE` at `d80949e19`); coordinate PR **`#674`** against PR `#717` before any future rebase of `#674` so `st_ctime_ns` in `_read_fd_unbounded`, `st_nlink == 1`, and post-read `os.lstat` checks are not regressed.

### Live GitHub CI & Check Snapshot (Draft PRs `#717`–`#725`)
*Note: GitHub Actions workflows for `#717`–`#724` were queued/in progress at report freeze (`2026-12-29T07:22Z`); `#725` targets non-`main` parent `tw678/wp04a-subprocess-timeouts-product`, so only CodeScene delta analysis ran on `#725`.*

| PR | Head SHA | GitHub Actions Checks (`24` workflow jobs) | Hosted CodeScene PR Check (`project 86915`) |
| --- | --- | --- | --- |
| `#717` | `d57e7ea07` | `10` passed, `1` skipped (canonical history), `13` pending, `0` failed | `FAILURE` — prod `ordinary_v2_output_evidence.py` improved `1.40 -> 1.45`; failed on test-file `Low Cohesion`/`LoC`/`Code Duplication` and pre-existing `Complex Method` (`_verify_stable_path_read`) |
| `#718` | `01b28cfa8` | `11` passed, `1` skipped, `12` pending, `0` failed | `FAILURE` — 5/6 gates passed; failed 1 advisory (`Code Duplication` in `MediaWorkspaceIntegrationTests.swift`) |
| `#719` | `fbf08f088` | `12` passed, `1` skipped, `11` pending, `0` failed | `FAILURE` — tests-only PR; failed on test-file `LoC`/`Large Method`/`Complex Method`/`Low Cohesion` |
| `#720` | `e4159b1b1` | `12` passed, `1` skipped, `11` pending, `0` failed | `FAILURE` — `personal_library_management.py` improved `6.06 -> 6.25` (5/6 gates passed); failed 1 advisory (`Large Method` in `test_personal_library_publication_rcs.py`) |
| `#721` | `d8e043c66` | `10` passed, `1` skipped, `13` pending, `0` failed | `FAILURE` — `cli_multi_source.py`, `coordinator.py`, `eg2_qualification.py` improved (5/6 gates passed); failed 3 advisories in `test_multi_source_cli.py`, `test_media_pts.py`, `eg2_qualification.py` (`Complex Method`) |
| `#722` | `64375b320` | `13` passed, `1` skipped, `11` pending, `0` failed | **`SUCCESS`** — **6/6 Quality Gates Passed** |
| `#723` | `bd711d391` | `10` passed, `1` skipped, `13` pending, `0` failed | `FAILURE` — `verify.py` improved `4.08 -> 6.82`; failed on `test_verify.py` (`LoC`) and pre-existing `Complex Method` on `_check_expected_contract` |
| `#724` | `2000df0f4` | `13` passed, `1` skipped, `10` pending, `0` failed | `FAILURE` — `source_adapter.py` improved `2.21 -> 9.10` (4/6 gates passed); failed on `test_source_adapter.py` (`Low Cohesion`, `LoC`) |
| `#725` | `3e6b2e565` | Not triggered (base is `#721`, not `main`) | `FAILURE` — `storage.py` unchanged; failed on `test_storage.py` (`Low Cohesion`, `Large Method`, `Excess Number of Function Arguments`) |

---

## 3. Actual Test Commands, Tool Versions & Counts

### Verified Local Toolchain
- **Primary Python:** Python `3.13.18` with `pytest 8.3.3` (`PYTHONPATH=src:experiments:scripts`, isolated non-sticky `--basetemp`)
- **Matrix Python 3.11:** Python `3.11.15` with `pytest 8.3.3`
- **Matrix Python 3.14:** Python `3.14.9` with `pytest 8.3.3` (standalone venv lacking `requirements/ci-synthetic.lock` packages such as `numpy`)
- **FFmpeg / FFprobe:** `9.0.2`
- **Swift:** Apple Swift `6.4.4` (`swiftlang-6.4.4.3.6`, target `arm64-apple-macosx27.0.0`)
- **CodeScene CLI:** `cs 1.0.58` (`b2580d71be8fbfd6a496d7a007062c0c81cd2b60`, `CS_DISABLE_VERSION_CHECK=1`)
- **Secret Scanner:** `gitleaks 8.30.1`

### Combined Gate-1 Integration Verification (`tw678_integration`, HEAD `1ce279e724f19e51913ea0c8976026994991bd5f`)
Combined integration merged all active candidate branches cleanly onto `6bec59b05417ff858b4e18d36bb0e5047161336e` with zero conflicts and zero product failures:

| Check / Suite | Exact Command Pattern (`PYTHONPATH=src:experiments:scripts`) | Passed | Failed | Skipped | Xfailed | Notes / Classification |
| --- | --- | --- | --- | --- | --- | --- |
| Workspace verifier | `bash scripts/verify-workspace.sh --feature-worktree --expected-head 1ce279e724f19e51913ea0c8976026994991bd5f` | PASS | 0 | 1 | 0 | `reference-pack` source/map check `SKIPPED / NOT_OBSERVED` in isolated worktree |
| CI manifest audit | `python scripts/audit_active_synthetic_ci_manifest.py audit --repo-root .` | PASS | 0 | 0 | 0 | `369/369 active test modules classified` (`linux-synthetic-fast`: 222, `linux-synthetic-media`: 49, `linux-dedicated-workflow`: 69, `macos-native`: 2, `manual-qualification`: 27) |
| Git hygiene | `git diff --check 6bec59b05417ff858b4e18d36bb0e5047161336e HEAD` | PASS | 0 | 0 | 0 | Exit `0` |
| `tests/vip_fvs/unit` | `python -m pytest -q -rs --basetemp=... tests/vip_fvs/unit` | 3243 | 0 | 5 | 0 | Skips: `test_ordinary_v2_build.py:1292` (1, missing R233 preflight), `test_personal_local_retrieval_capability.py:283` (1, requires explicit evidence root), `test_personal_motion.py:64` (3, missing timing fixture) |
| `tests/vip_fvs/integration` | `python -m pytest -q -rs --basetemp=... tests/vip_fvs/integration` | 472 | 0 | 0 | 0 | Clean pass (includes `macos-native` & `manual-qualification`) |
| `tests/vip_fvs/adversarial` + `tests/contracts` | `python -m pytest -q -rs --basetemp=... tests/vip_fvs/adversarial tests/contracts` | 252 | 0 | 0 | 1 | Clean pass |
| `tests/vip_fvs` top-level + `tests/retrieval_quality` | `python -m pytest -q -rs --basetemp=... tests/vip_fvs/test_*.py` + `tests/retrieval_quality` | 78 | 0 | 0 | 0 | `29` top-level + `49` retrieval quality |
| `experiments/persistent_local_index/tests` | `VIP_REQUIRE_FFMPEG=1 python -m pytest -q -rs --basetemp=... experiments/persistent_local_index/tests` | 487 | 0 | 0 | 0 | Clean pass with FFmpeg `9.0.2` |
| `tests/gate0` | `python -m pytest -q -rs --basetemp=... tests/gate0` | 1248 | 0 | 0 | 0 | Clean pass |
| `tests/gate1` | `python -m pytest -q -rs --basetemp=... tests/gate1` | 211 | 0 | 0 | 0 | Clean pass |
| `tests/gate2` | `python -m pytest -q -rs --basetemp=... tests/gate2` | 876 | 0 | 0 | 0 | Clean pass (non-sparse `.orchestration/` checkout) |
| `tests/vip_controller` | `python -m pytest -q -rs --basetemp=... tests/vip_controller` | 160 | 0 | 0 | 0 | Clean pass |
| `tests/vip_controller` + `tests/scripts` | `python -m pytest -q -rs --basetemp=... tests/vip_controller tests/scripts` | 605 | 1 | 0 | 0 | **Pre-existing historical blocker (`manual-qualification`):** `test_bounded_admission_workflow_contract.py::test_existing_synthetic_smoke_selection_is_unchanged` (unchanged from `main` `6bec59b05`) |
| CI shard `adversarial-and-scripts` | `python -m pytest -q -rs --basetemp=... <42 manifest modules>` | 712 | 0 | 0 | 1 | Clean pass |
| CI shard `linux-synthetic-media` | `VIP_REQUIRE_FFMPEG=1 python -m pytest -q -rs --basetemp=... <23 manifest modules>` | 329 | 0 | 0 | 0 | Clean pass |
| Swift `VIPDesktopTests` | `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path ...` | 513 | 0 | 11 | 0 | `524 executed, 0 failed, 11 skipped` (pre-existing physical-child & external FFmpeg edit-list/VFR/nonzero-origin fixture skips) |
| Cross-Python `3.11.15` targeted matrix | `python3.11 -m pytest -q -rs tests/vip_fvs/unit/{test_ordinary_v2_output_evidence_read_stability,test_personal_library_publication_rcs,test_video_retrieval}.py` | 53 | 0 | 0 | 0 | Clean pass |
| Cross-Python `3.14.9` standalone venv | `python3.14 -m pytest -q -rs ...` | 0 | 0 | 0 | 0 | **SETUP ERROR (`NOT_OBSERVED`):** `ModuleNotFoundError: No module named 'numpy'` (standalone 3.14 venv lacks `requirements/ci-synthetic.lock`); not a product defect |

### Per-PR Focused & Challenger Verification Counts
- **`WP-01` (`#717`):** `test_ordinary_v2_output_evidence_read_stability.py` (`20 passed`, `vip-fvs-unit` CI shard); 8-module output-evidence + downstream digest-allowlist suite (`194 passed, 1 skipped` in Py3.11; `188 passed, 1 skipped` on initial review in Py3.13; `55 passed` in Py3.14 evidence modules).
- **`WP-02` (`#718`):** `xcrun swift test` (`524 executed, 0 failed, 11 skipped`, including `+18` new selection/settings/MCP tests; `522 executed` pre-rebase).
- **`WP-03` (`#719`):** `227 passed` across 6 changed test files + `test_pilot_authorization.py` (Py3.11 & Py3.14), plus `93 passed` + `47 passed` downstream retrieval/MCP suites.
- **`RM-05` Delta (`#720`):** `293 passed` across 13 modules (Py3.11), `175 passed` across 6 core/MCP/parity modules (Py3.13), `45 passed` across 3 core modules (Py3.14).
- **`WP-04a` (`#721`):** `518 passed` (owned + full `persistent_local_index/tests`), `65 passed, 1 skipped` (`test_ordinary_v2_build.py`), `15 passed` (`test_personal_local_video.py`), `21 passed` (frozen contracts), plus real hung-child challenger probes (`39 + 48 passed` across Py3.11/3.13/3.14).
- **`WP-04b` (`#722`):** `61 passed` across all 6 `EXPECTED_GATE0_TREE_HASH` tests, `16 passed` (`test_artifact_writer_confinement.py`), `864 passed` (worktree `tests/gate2`) / `876 passed` (full checkout `tests/gate2`), `38 passed` across Py3.11/3.13/3.14 challenger suite.
- **`M3-A` (`#723`):** `498 passed` (`tests/gate2/unit`), `863 passed` / `876 passed` (`tests/gate2`), `67 passed` (`test_verify.py` across Py3.11/3.13/3.14) + 247-bundle differential equivalence challenger.
- **`M3-B` (`#724`):** `45 passed` (`test_source_adapter.py` across Py3.11/3.13/3.14), `576 passed` across all 40 downstream `source_adapter` modules, `21 passed` (frozen contracts).
- **`WP-06` (`#725`):** `487 passed` (`experiments/persistent_local_index/tests`, incl. `48/48` `test_storage.py`), `75 passed` downstream `WriterLock`/attestation tests (`230 passed, 1 skipped` + `149 passed` extended suites).

### Synthetic vs. Real-Media / Native GUI Boundaries
- All automated Python and Swift checks above used synthetic/generated fixtures or controllable async/IO test doubles.
- **Real media archives, model weight downloads, live external providers, and live macOS GUI window rendering remain `NOT_OBSERVED`.**

---

## 4. CodeScene (`cs 1.0.58`) Before / After Reconciliation

Per `MH-001` and `MH-004`, **local `cs review --output-format json` (`cs 1.0.58`)**, **CodeScene Cloud project `86915` PR delta checks**, and **historical PR `#599` cloud averages** are kept strictly distinct (at audit baseline `d80949e19`, `310/338` seed rows differed by `>0.001` between local `cs 1.0.58` and cloud `86915`, and `#599` job `9082987` is cloud-only `NOT_OBSERVED` locally).

| File / Hotspot | Package / Source | Local `cs 1.0.58` Before | Local `cs 1.0.58` After | Criticals (`ind==3`) Before -> After | Remaining Critical / Advisory Rules & Reasons |
| --- | --- | --- | --- | --- | --- |
| `src/gate2/verify.py` | `M3-A` (`#723`) | `4.07` | **`6.82`** (`+2.75`) | **`4 -> 0`** (`Bumpy Road` 2, `Deep Nested` 2 -> `0`) | `0` criticals. Remaining advisories: `Overall Code Complexity`, `Complex Method` x10 (max `cc=14`) retained intentionally to avoid triggering `Number of Functions in a Single Module` or extra files. |
| `src/vip_fvs/source_adapter.py` | `M3-B` (`#724`) | `2.20` | **`9.09`** (`+6.89`) | **`10 -> 0`** (`Bumpy Road` 8, `Deep Nested` 2 -> `0`) | `0` criticals. Remaining advisories: `Lines of Code in a Single File` (1,121 LoC) and `Excess Number of Function Arguments` (3 functions) preserved to keep public/internal API signatures backwards-compatible within single-file ownership. |
| `src/vip_fvs/ordinary_v2_output_evidence.py` | `WP-01` (`#717`) | `1.39` | **`1.45`** (`+0.06`) | Pre-existing `Bumpy Road Ahead` retained (`read_persistent_personal_local_video_snapshot` bumps `6 -> 4`) | `WP-01` scoped strictly to `TP-001` correctness without duplicating PR `#674`'s broad refactor; pre-existing `Complex Method` / `Bumpy Road` outside `_read_stable` left for `#674` coordination. |
| `src/vip_fvs/personal_library_management.py` | `RM-05` (`#720`) | `6.06` | **`6.24`** (`+0.18`) | `0` new criticals (1 pre-existing `Bumpy Road` category) | Only added `_allow_relative_path` gate on `_dispatch`; pre-existing file advisories untouched. |
| `src/vip_fvs/personal_library_publication.py` | `RM-05` (`#720`) | `6.13` | `6.13` | `0` new criticals | Added strict `include_relative_path: bool = False` check with zero added complexity. |
| `src/vip_fvs/cli_multi_source.py` | `WP-04a` (`#721`) | `6.25` | **`6.27`** (`+0.02`) | `0` new criticals | Minimal timeout helpers; pre-existing file advisories out of `CC-001` scope. |
| `src/vip_fvs/coordinator.py` | `WP-04a` (`#721`) | `4.64` | **`4.67`** (`+0.03`) | `0` new criticals | Minimal timeout capture; pre-existing complexity out of `CC-001` scope. |
| `src/vip_fvs/eg2_qualification.py` | `WP-04a` (`#721`) | `1.94` | **`1.99`** (`+0.05`) | `0` new criticals | Pre-existing `run_with_process_watchdog` `Complex Method` and file-level complexity intentionally left outside `CC-001`. |
| `src/vip_fvs/local_v2_authority.py` | `WP-04a` (`#721`) | `4.30` | `4.30` | `0` new criticals | Unchanged score; timeout validation helper added cleanly. |
| `experiments/persistent_local_index/generation_provenance.py` | `WP-04a` (`#721`) | `8.28` | `8.28` | `0` new criticals | Unchanged score. |
| `experiments/persistent_local_index/media.py` | `WP-04a` (`#721`) | `7.17` | `7.17` | `0` new criticals | Unchanged score. |
| `src/gate2/runner.py` | `WP-04b` (`#722`) | `4.40` | `4.40` | `0` new findings (cloud `6/6` passed) | Pre-existing file complexity untouched outside `CC-001`. |
| `experiments/persistent_local_index/storage.py` | `WP-06` (`#725`) | `6.65` | `6.65` | `1 -> 1` (0 new findings) | Pre-existing `Bumpy Road Ahead` on `_reject_sibling_generation_with_other_space` untouched; `WriterLock` methods clean. |
| `apps/macos/VIPDesktop/Sources/{DiscoverySearch,DesktopSettingsStore,MCPAccess}.swift` | `WP-02` (`#718`) | `10.0` (all 3) | **`10.0`** (all 3) | `0 -> 0` | All 3 Swift source files remain `10.0` (`MediaWorkspaceIntegrationTests.swift` `3.51 -> 3.60`). |
| `src/vip_fvs/ordinary_v2_build.py` | `#714` (`TP-002`) | `1.02` (`d80949e19`) | **`8.81`** (`6bec59b05`) | **`8 -> 0`** | Remediated on `main` via PR `#714`; PR `#675` closed. |
| `scripts/vip_controller/local_registry.py` | `#714` (`TP-003`) | `2.68` (`d80949e19`) | **`8.81`** (`6bec59b05`) | **`10 -> 0`** | Remediated on `main` via PR `#714`; PR `#604` closed. |
| `src/vip_fvs/actual_pilot_search_transport.py` | `#714` (`M3-C`) | `1.13` (`d80949e19`) | **`7.21`** (`6bec59b05`) | **`14 -> 0`** | Remediated on `main` via PR `#714`; `M3-C` superseded/dropped. |
| `src/vip_fvs/bridge.py` | `#714` (`M3-D`) | `1.38` (`d80949e19`) | **`9.68`** (`6bec59b05`) | **`10 -> 0`** | Remediated on `main` via PR `#714`; `M3-D` superseded/dropped. |
| `src/vip_fvs/real_preview_receipt.py` | `#714` | `3.84` (`d80949e19`) | **`9.68`** (`6bec59b05`) | **`4 -> 0`** | Remediated on `main` via PR `#714`. |
| `experiments/persistent_local_index/video_persistence.py` | `#714` (`IR-04`) | `1.07` (`d80949e19`) | **`3.44`** (`6bec59b05`) | **`0 -> 0`** | Improved in `#714`; further splitting deferred (`IR-01`). |
| `src/vip_fvs/personal_local_search_session.py` | `#673` (`RM-03`) | `3.36` (`d80949e19`) | **`9.38`** (PR `#673`) | **`3 -> 0`** | Ready in open PR `#673` (`c087f98cd`); 2 minor advisories remain. |

---

## 5. Adversarial Gate-2 Review & Challenger Verdicts

Every active work package underwent cold-start Gate-2 code review AND empirical challenger probing against base `6bec59b05`:

| Package | Gate-2 Reviewer Verdict | Empirical Challenger Verdict | Key Caught / Verified Behaviors |
| --- | --- | --- | --- |
| `WP-01` (`#717`) | **PASS** (0 blocking, 1 advisory) | **PASS** | Base `6bec59b05` accepted post-open `os.replace`, `os.unlink`, symlink swap, `os.chmod`, hardlinked `manifest.json`/`index.sqlite`/`ordinary-build-evidence.json` (`output_lock_held=False`), and leaked 5 fds on `os.fstat` error; `#717` rejects all of them with 0 fd leaks while preserving `output_lock_held=True` hardlink publication. |
| `WP-02` (`#718`) | **PASS** (0 blocking, 2 minor advisories) | **PASS** | Verified delayed `A`-after-`B` selection, context/section switches, cancellation, `O_NOFOLLOW` / `fstat` / `0o600` temp-file `save()`, and `A -> B -> A` workspace resets across 524 Swift XCTests (`0` failures). |
| `WP-03` (`#719`) | **PASS** (0 blocking, 1 advisory) | **PASS** | Confirmed production `VIDEO` mode (`library_search`, `discovery_service`, `persistent_local_index/search.py`) groups per source before `top_k`; 5-source probe verified `MOMENT` (`5` x `occ-a`) vs `VIDEO` (`occ-a..occ-e`), tie-breaks, same-basename separation, and `RM-04` integer PTS/timebase preservation. |
| `RM-05` (`#720`) | **PASS** | **PASS** | Base `6bec59b05` leaked `relative_path` on `pub.search()` and `LibraryManagement._dispatch(..., scope=...)`; `#720` omits `relative_path` by default, rejects non-bools with `LIBRARY_QUERY_INVALID`, and preserves `desktop()` playback access. |
| `WP-04a` (`#721`) | **PASS** (0 blocking, 2 minor advisories) | **PASS** | Real hung child processes (`time.sleep(30)` with `0.08s–0.15s` timeouts) verified wall-clock termination, process-group grandchild reaping (`eg2_qualification`), partial PNG cleanup (`media.py`), partial `.mp4` cleanup (`cli_multi_source`), and `_ORDINARY_V2_BUILD_HELPER_DEADLINE` clipping across Py3.11/3.13/3.14. |
| `WP-04b` (`#722`) | **CAUGHT DEFECT -> REPAIRED -> PASS** | **PASS** | **Caught blocking defect:** initial candidate `8948b4432` edited `src/gate0/stages/preflight.py` and `macos_stage_b_evidence_constants.py`, mutating frozen `EXPECTED_GATE0_TREE_HASH` (`44443c59... -> 74516434...`) and breaking 5 CI tests. Repaired in `64375b320`: `src/gate0/` and `tests/gate0/` restored identically to `6bec59b05`, 61/61 frozen hash tests pass, and both `src/gate2/runner.py` git calls reject hung children cleanly with zero orphan outputs. |
| `M3-A` (`#723`) | **PASS** (0 blocking) | **PASS** | Differential fuzzing across `247` `verify_evidence` bundles (`2` valid, `45` targeted mutations, `200` randomized fuzz bundles) and `6` YAML policies confirmed exact accept/reject equivalence (minus only the 2 intentionally deduplicated `QG-002` error messages) + strict type-safety fix on malformed `dependency_heads`/`repetitions=True`. |
| `M3-B` (`#724`) | **PASS** (0 blocking) | **PASS** | AST check confirmed 0 removed public APIs/signatures; differential probing across valid v1/v1.1 manifests, symlinks, hardlinks, tampered digests, duplicate-key/non-finite JSON, path escape, NUL bytes, and quota exceeded confirmed identical outputs and errors across Py3.11/3.13/3.14. |
| `WP-06` (`#725`) | **PASS** (0 blocking, 0 advisories) | **PASS** | Verified `os.O_NOFOLLOW` enforcement, symlink/dangling-symlink/symlink-parent/FIFO/directory/hardlink refusal before `flock`, bounded 3-attempt `ENOENT` retry, zero fd leaks across all 5 error modes, and `IR-01` `producer_source_tree_sha256` rotation (`dc001ba0... -> 5e47ba7c...`). |

---

## 6. Duplicate PR & Open PR Reconciliation Evidence (`WP-05` / `MH-003`)

1. **Audit Baseline `d80949e19` Open PR Population (`219` open PRs inspected at campaign start):**
   - Exact `30` `ANCESTOR` PRs (`#573`, `#591`–`#598`, `#600`, `#601`, `#623`–`#625`, `#631`, `#633`, `#640`, `#642`, `#648`, `#650`, `#652`, `#653`, `#656`–`#659`, `#661`–`#664`): `git merge-base --is-ancestor` == `0`, empty `git diff d80949e19...<head>`, `0` deleted files (`LANDED` via `#665`).
   - Exact `12` open non-ancestor PRs stacked on those `30` ancestors (`#608`, `#610`, `#612`–`#614`, `#617`–`#618`, `#628`–`#629`, `#632`, `#637`, `#641`): all `12/12` showed `git merge-tree` conflicts against `main` (`6` `PARTIALLY_SUPERSEDED + CONFLICTING`, `6` `CONFLICTING`).
2. **Post-`#714`/`#715`/`#716` Live Reconciliation (`6bec59b05`, `230` open PRs at report freeze):**
   - **`26` of the `30` ancestor PRs are now `CLOSED` on GitHub** (`#591`–`#597`, `#600`, `#601`, `#623`, `#631`, `#633`, `#640`, `#642`, `#648`, `#650`, `#652`, `#653`, `#656`–`#659`, `#661`–`#664`); only **`4` remain `OPEN`** (`#573`, `#598`, `#624`, `#625`) as base branches for the `12` stacked PRs.
   - **PR `#675` (`TP-002` — `ordinary_v2_build.py`):** `CLOSED` (`f3266cab6`); superseded/integrated onto `main` via **PR `#714`**.
   - **PR `#604` (`TP-003` — `local_registry.py`):** `CLOSED` (`30f575f50`); superseded/integrated onto `main` via **PR `#714`**.
   - **PR `#673` (`RM-03` — `personal_local_search_session.py`):** Still `OPEN` (`c087f98cd032e11f423775fd855d64bd9c71e50c`, `CLEAN`/`MERGEABLE`, 24/25 CI pass, `cs 1.0.58` `3.36 -> 9.38`, 37/37 session + 72/72 unit + 5/5 integration MCP tests pass in clean worktree). Ready to merge with intentional `current_personal_local_search_session_implementation_sha256()` rotation (`9aa9dba9... -> 38a99904...`). **Not duplicated.**
   - **PR `#634` (`QG-001` — `gate1/ranking.py`, `gate1/verify.py`):** Still `OPEN` (`5426596b57a0a10cfd31fc5c252470d1a82e5869`, `CLEAN`/`MERGEABLE`, 24/25 CI pass, `229/229` Gate-1 tests pass, keeps `CC-003` `1e-12`/`1e-4`/`1e-6` tiers distinct). Ready to merge. **Not duplicated.**
   - **PR `#612` (`RM-05` — `3f5996341`, base `#573`):** Still `OPEN` and **conflicting** with `main`; public MCP surfaces on `main` already redacted `relative_path`, so only the missing lower-layer `include_relative_path` gate was delivered cleanly in **PR `#720`**.
   - **PR `#674` (`TP-001` — `0acf8bffa`):** Still `OPEN`; PR `#717` fixed the live `st_ctime_ns`/`st_nlink`/`os.lstat` gap minimally without duplicating `#674`'s refactor.

---

## 7. Rollback Commands & Residual Risks

### Per-PR Rollback Commands
- **PR `#717` (`WP-01`):** `git revert d57e7ea07e8c19fb026cd82f59607e773d226b75`
- **PR `#718` (`WP-02`):** `git revert --no-commit 6bec59b05417ff858b4e18d36bb0e5047161336e..01b28cfa824559664066a333ef82ae486c128262` (or revert its merge commit on `main`)
- **PR `#719` (`WP-03`):** `git revert fbf08f0889b4a39675ac6b2eafa7de761734b0f9`
- **PR `#720` (`RM-05` Delta):** `git revert e4159b1b1a1257ab29b727e1e7396194fb308f48`
- **PR `#721` (`WP-04a`):** `git revert d8e043c662e39315bded90d20e8b094f121816c3` *(revert `#725` first if both merged)*
- **PR `#722` (`WP-04b`):** `git revert 64375b3202a5d57e48cd9639da99b45712661747`
- **PR `#723` (`M3-A`):** `git revert bd711d3910e13fac5cb3108fe2fbddffd7aba751`
- **PR `#724` (`M3-B`):** `git revert 2000df0f48ca048aba2e4966124714a21fdf22d5`
- **PR `#725` (`WP-06`):** `git revert 3e6b2e5652a54f6dae732a0983d517ac5ed1fc51`

### Residual Risks & Explicit `NOT_OBSERVED` Boundaries
1. **Frozen `src/gate0/` subprocesses (`CC-001`):** Three `subprocess.run` calls (`src/gate0/stages/preflight.py:78-79` and `src/gate0/feasibility/macos_stage_b_evidence_constants.py:279`) remain unbounded due to `EXPECTED_GATE0_TREE_HASH` (`44443c59...`) protection.
2. **Provenance digest rotation (`IR-01`, `RM-03`):** Merging `#721` + `#725` rotates `producer_source_tree_sha256` (`98f7dd17... -> dc001ba0... -> 5e47ba7c...`) and merging `#673` rotates `current_personal_local_search_session_implementation_sha256()` (`9aa9dba9... -> 38a99904...`); pre-merge v2 provenance receipts and session authorization records will fail closed until regenerated.
3. **Hosted CodeScene vs. Functional CI:** Hosted CodeScene PR delta checks (`project 86915`) flag test-file length/cohesion/duplication advisories on `#717`–`#721` and `#723`–`#725` while production files improved or held steady; `#725` also awaits `main`-targeted GitHub Actions CI after `#721` merges.
4. **Unobserved Domains (`NOT_OBSERVED`):** Live macOS GUI window rendering (`VIPDesktop`), real user media footage, model weights, live external providers, local Python `3.14` execution under `requirements/ci-synthetic.lock` (pending hosted CI completion), external `reference-pack` integrity inside sparse feature worktrees, and parked Gate-3 (`tests/gate3/`) execution.
