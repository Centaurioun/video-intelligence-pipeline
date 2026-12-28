# VIP Post-#665 Repository & CodeScene Audit Report (`d80949e19`)

## Türkçe Yönetici ve Karar Özeti

Bu rapor, GitHub PR [#676](https://github.com/Centaurioun/video-intelligence-pipeline/pull/676) (`681dc2544041f6d1a26585085f1c681fd0d0099a`) yönergesi uyarınca, birleştirilmiş PR [#665](https://github.com/Centaurioun/video-intelligence-pipeline/pull/665) sonrası `main` (`d80949e19277580417ff2f52105d217fe2743fc7`, ağaç `fc2ca936a8372010c8a37887380b33f5d758cee0`) üzerinde gerçekleştirilen **salt-okunur**, çok-işçili ve bağımsız doğrulamalı denetimin çıktısıdır. Hiçbir ürün veya test kodu değiştirilmemiş, hiçbir PR birleştirilmemiş, `#676` üzerinde değişiklik yapılmamıştır.

- **Kapsam ve uzlaştırma:** `git ls-files` toplamı `2,808` dosya. `inventory.csv` içinde `1,003` benzersiz satır (PR `#676` kaynaklı `338/338` seed satırı + tüm birinci taraf kod, test, script, şema, Swift/native ve CI workflow dosyaları) yer alır; kalan `1,805` belge/referans/orkestrasyon/yapılandırma dosyası aşağıda sınıf bazında uzlaştırılmıştır (`1,003 + 1,805 = 2,808`).
- **Bulgular ve bağımsız doğrulama:** Toplam **`28` benzersiz bulgu** (`0 P0`, `12 P1`, `16 P2`; `28 CONFIRMED`, `0 DISPUTED`, `0 WITHDRAWN`, `0 UNVERIFIED`). Tüm P1 bulgular ve önerilen Dalga 1 adayları bağımsız doğrulayıcılar (`verifier-core`, `verifier-surface`) tarafından doğrudan kaynak kod ve sentetik testlerle tekrar kontrol edilmiştir.
- **Öne çıkan en kritik 3 doğrulanmış bulgu:**
  1. **`RM-01` (P1 — Arama çeşitliliği):** `src/vip_fvs/video_retrieval.py:_score_video_window_snapshot` global skor sıralamasından sonra doğrudan `scored_rows[:top_k]` kesmesi yaptığı için tek video dominasyonu oluşuyor (sentetik kontrolde `top_k=5` için `5/5` `src_a`).
  2. **`TP-001` (P1 — Dosya kimlik bütünlüğü):** `src/vip_fvs/ordinary_v2_output_evidence.py` içindeki `_read_stable` (sınırsız okuma) `st_ctime_ns` kontrolünü atladığı için açılış sonrası dosya değiştirme (`replace`) senaryosunu hem `main` hem de PR `#674` üzerinde kaçırıyor (`bounded` mod tespit ediyor).
  3. **`DB-001` (P1 — Masaüstü yarış durumu):** `apps/macos/VIPDesktop/Sources/DiscoverySearch.swift` içindeki `DiscoveryModel.select(_:)` başlatma bağlamı, ayar veya işlem belirteci kontrolü olmadan `Task` çalıştırıp seçim/oynatıcı durumunu mutasyona uğratıyor (statik inceleme; canlı GUI runtime `NOT_OBSERVED`).
- **Stitch `#673` / `#674` / `#675` ve açık PR'lar:** `217` açık PR incelendi (`30` tanesi `d80949e19` atası olarak zaten inmiş durumda). `#673` CodeScene puanını `3.36 -> 9.38` iyileştiriyor ancak `personal_local_search_session.py` kendi SHA-256 özetini döndürdüğü için kontrollü entegrasyon gerektiriyor (`RM-03`). `#674` yalnızca kendi üst yığınındaki regresyonu düzeltiyor (`main` üzerindeki `replace` boşluğu devam ediyor). `#675` (`ordinary_v2_build.py`) CodeScene puanını `1.0216 -> 8.54` düzeyine çekiyor ancak `CodeScene main FAILURE` durumunda.
- **Sonraki karar:** Uygulama için bu rapordaki [`implementation.md`](implementation.md) Dalga 1 paketlerinden ayrı bir sahip onayıyla başlanması önerilir. Park edilmiş Gate 3 / Reels / kurgu / dışa aktarım kapsamına dokunulmamıştır.

---

## 1. Scope, Immutable Git SHAs & Verification Context

| Artifact | Value |
| --- | --- |
| Instruction PR | [#676](https://github.com/Centaurioun/video-intelligence-pipeline/pull/676) (`codex/vip-swarm-audit-brief`, head `681dc2544041f6d1a26585085f1c681fd0d0099a`) |
| Instruction files read | `docs/audits/vip-swarm-brief.md` (40 lines), `docs/audits/vip-swarm-seed.csv` (338 data rows) |
| Analyzed `main` SHA | [`d80949e19277580417ff2f52105d217fe2743fc7`](https://github.com/Centaurioun/video-intelligence-pipeline/commit/d80949e19277580417ff2f52105d217fe2743fc7) (merge of PR [#665](https://github.com/Centaurioun/video-intelligence-pipeline/pull/665)) |
| Analyzed tree SHA | `fc2ca936a8372010c8a37887380b33f5d758cee0` |
| PR `#665` head SHA | `f48ae968ff1d28c5b21ee342caeb52aad55714a3` (verified identical tree `fc2ca936a8372010c8a37887380b33f5d758cee0`) |
| Prior `main` before `#665` | `6fd926cbeae016047fdaf4d3acd2397c49795fed` |
| Historical CodeScene audit PR `#599` | `e637e7a1f33a72da13fec052dec8509189bd80e8` (CodeScene job `9082987`) |
| Report branch | `audit/vip-swarm-d80949e19-20261228` |
| Analysis timestamp | `2026-12-28` (Europe/Istanbul) |
| Local toolchain | Python `3.13.18`, `pytest 8.3.3`, CodeScene CLI `cs 1.0.58`, `gitleaks` |

---

## 2. Repository File & Denominator Reconciliation

At `d80949e19277580417ff2f52105d217fe2743fc7`, `git ls-files` reports **`2,808`** tracked paths:

- **Included in `inventory.csv`:** **`1,003`** unique paths (`338/338` seed CSV rows + all first-party tracked files under `src/`, `apps/`, `experiments/`, `scripts/`, `tests/`, `schemas/`, `.github/`, `native/`).
- **Explicitly excluded non-code / reference / orchestration buckets (`1,805` paths; `1,003 + 1,805 = 2,808`):**

| Bucket | Tracked Paths | Reason |
| --- | ---: | --- |
| `docs/` | 1,322 | Documentation, specs, historical audit logs (except 3 Python scripts included via seed CSV) |
| `.orchestration/` | 409 | Historical controller ledgers and lane state |
| `reference-pack/` | 41 | Curated external reference files (11 source files included via seed CSV) |
| `prototypes/` | 15 | Preserved legacy prototype snapshot (2 files included via seed CSV) |
| `<root>` | 7 | Root markdown/ignore/env example files |
| `requirements/` | 5 | Pinned Python lockfiles |
| `.codex/` | 2 | Local tool metadata |
| `.trail/` | 2 | Metadata |
| `config/` | 2 | Configuration files |
| **Total excluded** | **1,805** | Reconciled cleanly with `inventory.csv` (`1,003`) = **`2,808`** |

### CodeScene Metric Sources Kept Strictly Distinct

| Source | Scope / Denominator | Key Reported Values | Notes |
| --- | --- | --- | --- |
| Project `86915` Seed CSV (`#676`) | 338 rows from 887 cloud entries (`f48ae968f` = tree `fc2ca936a8`) | 337 `< 9.0` + 1 hotspot `mcp_server.py` (`9.6882`); 9 hotspots; 17 uplift targets; 187,416 LOC | Unweighted avg `6.3269`, LOC-weighted avg `5.2757`; 9 hotspots `6.5065` unweighted / `6.1026` LOC-weighted |
| Local `cs 1.0.58` review (`d80949e19`) | 915 scorable extensions; **884 scored**, 29 null, 2 CLI errors | Unweighted avg (884) = **`8.4965`**; 335 scored `< 9.0` (0 missing from seed) | 310/338 seed rows differ `> 0.001` vs cloud engine calibration; do not mix sources in trends |
| Local `cs 1.0.58` delta (`6fd926cbe..d80949e19`) | 315 commits (64 merges, 251 non-merges); 430 added, 86 modified | 439 checked, 217 with findings (`766` introduced, `61` unchanged, `36` improved, `30` fixed, `12` degraded) | Stacked-branch merge inflates introduced count relative to true regressions |
| Historical PR `#599` (job `9082987`) | 557 System Map files / 155,119 LOC | Dashboard avg `7.2`, hotspot health `4.7`, 18 targets | Historical pre-`#665` snapshot; unauthenticated cloud trends/couplings are `NOT_OBSERVED` |
| PR `#665` Delta check (`9094332`) | PR `#665` changed files | Conclusion `FAILURE` | Distinct from full-scan health |

Language breakdown from local `cs 1.0.58` (`884` scored): `.py` `763` (avg `8.3229`, `318 < 9`), `.swift` `110` (avg `9.6363`, `12 < 9`), `.tsx` `8` (avg `9.0600`, `4 < 9`), `.ts` `3` (avg `9.3600`, `1 < 9`).

**Critical-rule (`indication == 3`) coverage beyond seed:** Local `cs 1.0.58` found **`256`** total `indication == 3` files, including **`25` scoring `>= 9.0` outside the 338 seed rows** (10 active `src/`/`apps/`/`scripts/`, 2 parked `src/gate3/`, 9 tests, 4 historical/reference; recorded in `MH-002` and cross-referenced by `crosscutting`).

---

## 3. Open PR Portfolio & Stitch `#673` / `#674` / `#675` Revalidation

Of **`217` open GitHub PRs** (`100` draft, `117` non-draft; `93` targeting `main`):
- **`30`** PRs are already `ANCESTOR` of `d80949e19` (landed via `#665` stacked lineage).
- **`164`** are `NOT_ANCESTOR`.
- **`23`** are `OBJECT_NOT_LOCAL` (unfetched historical heads).

### Targeted Stitch Revalidation

| PR | Head SHA | File(s) | Local `cs 1.0.58` Change | Audit Verdict |
| --- | --- | --- | --- | --- |
| `#673` | `c087f98cd032e11f423775fd855d64bd9c71e50c` | `src/vip_fvs/personal_local_search_session.py` | `3.36 -> 9.38` | `24/25` checks `SUCCESS`. Rotates `current_personal_local_search_session_implementation_sha256()` (`9aa9dba9b1ffd207...` -> `38a9990412e58909...`); 18/19 in-process tests pass, 1 subprocess test hits expected `SESSION_IMPLEMENTATION_MISMATCH` against base disk file (`RM-03`). Adopt only with coordinated digest bump. |
| `#674` | `0acf8bffaf2df1a151679549a1791435acb72a7d` | `src/vip_fvs/ordinary_v2_output_evidence.py` | `1.39 -> 9.09` | Both base `d80949e19` and PR `#674` catch `append` and `overwrite_same_size` (bounded + unbounded) and `replace` (bounded only). Unbounded `_read_stable` omits `st_ctime_ns`, missing `replace` in both (`TP-001`). PR `#674` fixes a regression only relative to its stacked parent. |
| `#675` | `801139e98add9aaa2690cfea6676bc6021250dcf` | `src/vip_fvs/ordinary_v2_build.py` | `1.0216 -> 8.54` (max cc=9) | `23/25` checks `SUCCESS`; `CodeScene main FAILURE`. Extracts `_unlink_pending_if_owned` preserving inode-match + `fsync_directory_nofollow`. Reconcile before landing (`TP-002`). |

### Post-Open File Mutation Experiment (`#674` — `ordinary_v2_output_evidence.py`)

Bounded synthetic test mutating a temporary file immediately after `_open_regular_nofollow`:

| Variant | Mode | Mutation | Detected? | Exception / Outcome |
| --- | --- | --- | --- | --- |
| `base_d80949e19` | `unbounded` | `append` | Yes | `OUTPUT_FILE_CHANGED_DURING_READ` |
| `base_d80949e19` | `unbounded` | `replace` | **No** | Returned `{"v": 1}` (missing `st_ctime_ns`) |
| `base_d80949e19` | `unbounded` | `overwrite_same_size` | Yes | `OUTPUT_FILE_CHANGED_DURING_READ` |
| `base_d80949e19` | `bounded` | `append` / `replace` / `overwrite_same_size` | Yes | `OUTPUT_FILE_CHANGED_DURING_READ` |
| `pr674_0acf8bffa` | `unbounded` | `append` | Yes | `OUTPUT_FILE_CHANGED_DURING_READ` |
| `pr674_0acf8bffa` | `unbounded` | `replace` | **No** | Returned `{"v": 1}` (missing `st_ctime_ns`) |
| `pr674_0acf8bffa` | `unbounded` | `overwrite_same_size` | Yes | `OUTPUT_FILE_CHANGED_DURING_READ` |
| `pr674_0acf8bffa` | `bounded` | `append` / `replace` / `overwrite_same_size` | Yes | `OUTPUT_FILE_CHANGED_DURING_READ` |

---

## 4. Verified Findings Summary (`28` Total: `0 P0`, `12 P1`, `16 P2`)

All 28 findings in [`findings.json`](findings.json) were independently verified as **`CONFIRMED`** (`0 DISPUTED`, `0 WITHDRAWN`, `0 UNVERIFIED`). Full details, counterevidence, invariants, and rollback procedures live in `findings.json`.

| ID | Pri | Track | Path (Pinned Permalink) | Summary |
| --- | --- | --- | --- | --- |
| `CC-001` | P1 | crosscutting | [`src/vip_fvs/cli_multi_source.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/src/vip_fvs/cli_multi_source.py#L102-L289) | 15 `subprocess.*` calls without `timeout=` across 9 source files. |
| `CC-002` | P1 | crosscutting | [`src/vip_fvs/mcp_server.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/src/vip_fvs/mcp_server.py#L1-L40) | High-churn coupling: `mcp_server.py` (25 commits) <-> `personal_delivery.py` (22 commits) co-changed 11x (Jaccard `0.31`). |
| `DB-001` | P1 | desktop-bridge | [`apps/macos/VIPDesktop/Sources/DiscoverySearch.swift`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/apps/macos/VIPDesktop/Sources/DiscoverySearch.swift#L106-L123) | `DiscoveryModel.select(_:)` launches an untracked `Task` without context/settings/token guards before mutating UI state. |
| `IR-01` | P1 | index-recovery | [`experiments/persistent_local_index/generation_provenance.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/experiments/persistent_local_index/generation_provenance.py#L250-L286) | `_producer_source_tree_sha256` hashes every non-hidden `.py` under `experiments/persistent_local_index/`; moving helpers invalidates v2 receipts. |
| `MH-001` | P1 | metrics-history | [`AGENTS.md`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/AGENTS.md#L1-L20) | Denominator/tool-calibration reconciliation across local `cs 1.0.58` (884), cloud `86915` (887), seed CSV (338), and `#599`. |
| `MH-002` | P1 | metrics-history | [`AGENTS.md`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/AGENTS.md#L1-L20) | 25 `indication == 3` critical-rule files scoring `>= 9.0` outside the 338 seed rows (cross-ref `crosscutting` `CC-006`). |
| `MH-003` | P1 | metrics-history | [`AGENTS.md`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/AGENTS.md#L1-L20) | 217 open PR reconciliation (`30` already landed by ancestry; `#675` CS failure). |
| `QG-001` | P1 | qualification-gates | [`src/gate1/verify.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/src/gate1/verify.py#L350-L358) | Gate-1 L2 norm tolerance `1e-9` diverges from `src/vip_fvs` float32 `1e-6` (overlaps open PR `#634` proposing `1e-4`). |
| `QG-003` | P1 | qualification-gates | [`src/vip_fvs/cli.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/src/vip_fvs/cli.py#L378-L383) | Parked Gate-3 boundary clean across discovery/MCP/Gate 0–2; only 5 lazy function-scoped CLI imports remain. |
| `RM-01` | P1 | retrieval-mcp-cli | [`src/vip_fvs/video_retrieval.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/src/vip_fvs/video_retrieval.py#L186-L220) | `_score_video_window_snapshot` truncates `scored_rows[:top_k]` globally with no per-source grouping (`5/5` single-video dominance in synthetic check). |
| `RM-03` | P1 | retrieval-mcp-cli | [`src/vip_fvs/personal_local_search_session.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/src/vip_fvs/personal_local_search_session.py#L1-L40) | Stitch PR `#673` rotates `current_personal_local_search_session_implementation_sha256()`. |
| `TP-001` | P1 | trust-previews | [`src/vip_fvs/ordinary_v2_output_evidence.py`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/d80949e19277580417ff2f52105d217fe2743fc7/src/vip_fvs/ordinary_v2_output_evidence.py#L737-L802) | `_read_stable` omits `st_ctime_ns`, missing post-open `replace` in both `main` and PR `#674`. |

Plus 16 `CONFIRMED` P2 findings (`CC-003`..`CC-005`, `DB-002`, `DB-003`, `IR-02`..`IR-04`, `MH-004`, `QG-002`, `QG-004`, `RM-02`, `RM-04`, `RM-05`, `TP-002`, `TP-003`) recorded in [`findings.json`](findings.json) and mapped in [`implementation.md`](implementation.md).

---

## 5. Swarm Coverage, Test & Benchmark Receipts

All checks ran read-only from repository root `.` using Python `3.13.18` / `pytest 8.3.3` with `PYTHONPATH=src:experiments:scripts` (no personal media, no models, no cloud calls, no live GUI launch).

| Track | Verifier | Command / Check | Result |
| --- | --- | --- | --- |
| `index-recovery` | `verifier-core` | `pytest -q experiments/persistent_local_index/tests/` + 6 paired `tests/vip_fvs/` files | `581 passed, 0 failed` (`477` + `104`) |
| `trust-previews` | `verifier-core` | `pytest -q` (5 unit/integration/adversarial suites) + `#674` post-open mutation harness | `199 passed, 1 skipped` (7.86s) |
| `retrieval-mcp-cli` | `verifier-surface` | `pytest -q` (14 suites) + synthetic ambiguous-jump & repeated-top-hit checks | `283 passed, 0 failed` (22.68s) |
| `desktop-bridge` | `verifier-surface` | `pytest -q` (6 Python bridge suites) | `97 passed, 0 failed` (5.08s); native GUI runtime `NOT_OBSERVED` |
| `qualification-gates` | `verifier-surface` | `audit_active_synthetic_ci_manifest.py audit` + `pytest -q` (Gate 1/2/3/scripts) | Manifest `359/359 PASS`; `723 passed, 7 sparse-checkout FileNotFoundError` (31.84s) |
| `crosscutting` | `verifier-core` | Synthetic catalog re-read micro-benchmark (`N=25`, 2,000 items, 432,937 bytes) | Full JSON re-read: median `6.708 ms`, p95 `8.040 ms`, peak `2,000.4 KB`; cached: `<0.001 ms`, `0.0 KB` |
| `metrics-history` | `verifier-core` | `cs review --output-format jsonl` (`884` scored) + `cs delta` + 217 open PR reconciliation | Complete; 2 CLI errors documented (sparse-checkout missing file + `[...path]` glob) |

---

## 6. Limitations & Next Decisions

- **Cloud CodeScene access:** Unauthenticated environment; cloud dashboard trends, historical 56 ignored-finding justifications, and official coupling graphs beyond local git history remain `NOT_OBSERVED`.
- **Native macOS GUI runtime:** Per W06 isolation rules, `VIPDesktop` was not launched and host user collection DBs were not accessed. Swift findings (`DB-001`..`DB-003`) are static source reviews.
- **Sparse-checkout manifest failures:** The 7 `FileNotFoundError` entries in `qualification-gates` come from absent `.orchestration/remaining-work/` files in the linked checkout, not product defects.
- **Synthetic checks ≠ real-world relevance:** Repeated-top-hit and ambiguous-jump tests prove behavioral invariants only.
- **Owner decisions required before implementation:** Approve Wave 1 packages in [`implementation.md`](implementation.md), confirm PR `#673` digest-rotation sequencing, and decide disposition of the `30` already-landed open PRs.
