# Video Intelligence Pipeline (VIP) — Genel Proje Analizi, Eksik Kalanlar ve Tamamlanma Yol Haritası

- **Tarih:** `2026-11-23`
- **Durum:** `DOCS_ONLY_GAP_ANALYSIS` (Bu belge yeni bir yürütme, gerçek medya erişimi, model indirme, harici AI çağrısı, render/export veya Gate terfisi yetkisi **vermez**.)
- **Dayanak Referanslar:**
  - `origin/main` tabanı: `770741ac93c4a44f61370acb23acfbff81194577`
  - Konsolide M0–M8 Sentetik Portföy Taslak PR'ı: [PR #309](https://github.com/Centaurioun/video-intelligence-pipeline/pull/309) (`teamwork/vip-mega-goal-20261122@19a1147088b2343a2e635b8ec1103748813a036f`)
  - Ürün Hedefi & Mimari Kararlar: `PRODUCT.md`, `docs/decisions/ADR-0004-owner-reels-outcome-and-ai-assisted-review.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`

---

## 1. Genel Durum: Projede Şu Ana Kadar Ne Tamamlandı?

VIP, **yerel-öncelikli (local-first), kanıt-koruyucu (evidence-preserving) ve insan-denetimli** bir sahne sanatları video arşivi -> düzenlenebilir Reels kaba kurgu asistanıdır.

### 1.1 `main` Üzerinde Kurulu Çekirdek Altyapı
- **Gate-0 (`src/gate0/`):** Deterministik envanter, kaynak kimliği, policy/custody zarfları, D-1 `authorized_local` hazırlık yazılımı (gerçek yürütme kapısı varsayılan olarak kapalı: `authorized_local_execution_gate_open=False`), kör inceleyici zarf hazırlayıcısı ve config-freeze doğrulayıcısı.
- **Gate-2:** Yerel kalıcı indeksleme (`experiments/persistent_local_index/`), kurtarma günlüğü ve sentetik güvenilirlik test paketi.
- **Gate-3 (`src/gate3/`):** Kaynak-doğal tamsayı PTS (`PtsTable`), rasyonel zaman tabanı (`Rational`, `TimeBase`), VFR süreksizlik ve son-kare (`tail_end`) semantiği, `EditorialDecision`, `EditPlanRevision`, `TimelinePlacement` ve QC sözleşmeleri.

### 1.2 PR #309 (`teamwork/vip-mega-goal-20261122`) ile Tamamlanan Sentetik Dikey Dilim (`M0–M8`)
- **M0 / W0:** Donmuş paylaşılan Reels sözleşmeleri (`src/vip_fvs/reels_contracts.py` — 2.386 satır) ve kontrat test paketi.
- **M1:** 6-yollu provenance doğrulamalı çoklu kaynak oluşum (`occurrence`) & akış (`stream`) atıfı (`v1` 11-alanlı uyumluluk + eklemeli `v1.1`, `stream_attribution_state`, kaynak silmeden sunum-amaçlı duplicate gruplama: `src/vip_fvs/candidate_quality.py`).
- **M2:** Kaynak-doğal PTS ve bağlam tutamaçları (`head/tail handles`) ölçümü (`src/vip_fvs/temporal_handles.py`).
- **M3:** Çoklu varyantlı, bağlayıcı olmayan Reels kaba kurgu öneri motoru (`src/vip_fvs/reels_proposal.py`: 5 farklı varyant, 10-varyant kapasite, dürüst `INSUFFICIENT_DIVERSITY`, Gate-3 `SYNTHETIC_HUMAN` `EditPlanRevision` köprüsü).
- **M4:** Tam rasyonel zaman çizelgesi değişim katmanı ve sınırlı OTIO adaptörü (`src/vip_fvs/timeline_interchange.py`: Erratum A + Bağlayıcı Açıklama A & B).
- **M5:** Çevrimdışı 5+5 AI panel değerlendirme altyapısı (`experiments/retrieval_quality/ai_panel_review.py` + `PROSPECTIVE_5PLUS5_AI_PANEL_PROTOCOL.md`, `human_gold_accepted=false`).
- **M6:** 6 aşamalı üretilmiş-medya CLI operatör yolculuğu ve deterministik kesinti kurtarma (`src/vip_fvs/cli_reels_journey.py` + rehber).
- **M7 & M8:** Çapraz aşama adversarial güvenlik & tarihsel uyumluluk testleri, 6 turlu inceleme (`SIX_CYCLE_ADVERSARIAL_REVIEW.md`) ve Bağımsız `Success Auditor` `APPROVE` (`1682` + `186` + `299` test geçişi, canlı M6 CLI duman testi `exit 0`).

> **Kritik Gerçeklik Ayrımı:** Yukarıdaki başarıların tamamı **sentetik/üretilmiş medya ve sahte gömme (fake embedder) kapsamındadır**. Gerçek arşiv videoları, gerçek AI arama kalitesi, gerçek NLE ithalatı, 400 saatlik ölçekleme ve insan kabulü henüz kanıtlanmamıştır (`NOT_OBSERVED`).

---

## 2. Projenin Gerçek Ürüne Ulaşması İçin Kalan 7 Ana Eksik Blok

### Blok 1 — Entegrasyon ve PR Temizliği (`main` Senkronizasyonu)
- **Eksik:** [PR #309](https://github.com/Centaurioun/video-intelligence-pipeline/pull/309) şu an `DRAFT` durumundadır ve `main` dalına birleştirilmemiştir. Ayrıca repoda daha eski açık taslak PR'lar (`#182`, `#214–#217`, `#305` vb.) bulunmaktadır.
- **Tamamlanma Kriteri:** PR #309'un Owner tarafından incelenip `main`'e birleştirilmesi ve eski/geçersiz taslak PR'ların durumlarının kapatılarak netleştirilmesi.

### Blok 2 — Gerçek Medya & Gerçek Model Doğrulaması (Gate-0 D-2/D-3 ve Gate-1)
- **Eksik 2A (Gate-0 D-2 / D-3):**
  - Yetkili gerçek arşiv kesiti (60–120 dk), 40 editör sorgusu, 2 bağımsız insan inceleyici + 3. hakem, lisanslı model ağırlıkları ve `authorized_local` gerçek yürütme izni (`D-3`) henüz verilmedi; Gate-0 deney raporu `NOT_RUN` durumundadır.
- **Eksik 2B (Gate-1 / SigLIP2 Base & SO400M):**
  - Ana `.venv` ortamında `torch` / `transformers` kilitli bağımlılıkları yoktur (`experiments/persistent_local_index/tests/` içinde 7 torch testi atlanmaktadır).
  - `Gate B` halen `NO_GO_BLOCKED` ve `G1.2.3` (tokenizer/vocabulary `0..31999` vs `256000` çelişkisi) açıktır. Gerçek sahne sanatları videoları üzerinde SigLIP2 çoklu-video arama kalitesi (`Recall@K`, `nDCG`, kapsama oranı) henüz ölçülmemiştir.
- **Tamamlanma Kriteri:** Kilitli `torch`/`transformers` çalışma ortamı, `G1.2.3` sözleşme kapanışı, ayrı Owner yetkisiyle dar kapsamlı gerçek video pilotu (ör. 3–5 gerçek dans/bale videosu) üzerinde gerçek SigLIP2 indeksleme ve sorgu kalitesi ölçümü.

### Blok 3 — Gerçek 5+5 AI Değerlendirme Çalıştırması ve İnsan Altın Etiketleme (`GOLD_ACCEPTED=false`)
- **Eksik:**
  - Tarihsel 59 kare × 3 niyet = **177 hücrelik** insan doğrulaması (`QUERY_AND_LABEL_PROTOCOL.md`) halen `PENDING` (`GOLD_ACCEPTED=false`).
  - M5 ile kurulan 5 ChatGPT + 5 Gemini kör değerlendirme altyapısı yalnızca simüle yanıtlarla test edildi; gerçek bir blind paket ile gerçek oturumlardan toplanan yanıtların ithali ve Tier 1–5 insan inceleme kuyruğunun kapatılması yapılmadı.
- **Tamamlanma Kriteri:** Ayrı yetkilendirilmiş gerçek/izinli görsel paketiyle 5+5 panel çalıştırması, anlaşmazlıkların + rastgele uzlaşma denetim örnekleminin Owner tarafından kör kuyrukta incelenmesi ve arama kalitesi eşiklerinin gerçek veride raporlanması.

### Blok 4 — Gerçek `opentimelineio` Kütüphanesi ve Gerçek NLE İthalatı Doğrulaması
- **Eksik:**
  - Python 3.14 (macOS arm64) için PyPI üzerinde hazır `opentimelineio` binary wheel bulunmadığı doğrudan gözlendi (`pip install --dry-run --only-binary=:all: opentimelineio` -> `No matching distribution found`). Bu nedenle M4 şu an `otio_schema_mode="EXPERIMENTAL_OTIO_LIKE"` ve `otio_library_verification="NOT_OBSERVED"` durumundadır.
  - Üretilen zaman çizelgelerinin gerçek bir NLE (**Adobe Premiere Pro, DaVinci Resolve veya Final Cut Pro**) içine aktarılıp (`import`) kaynak dosya bağlantısı, başlangıç/bitiş PTS'leri, `head/tail` tutamaçları, sıralama ve boşlukların (`Gap`) çalıştığının doğrulanması (`external_nle_import`) henüz `NOT_OBSERVED`.
- **Tamamlanma Kriteri:** Python 3.11/3.12 izole ortamında (veya Python 3.14 wheel yayınlandığında) gerçek `opentimelineio` kütüphanesiyle `otio_library_verification="VERIFIED"` geçişi + seçilen hedef NLE'de (Premiere/Resolve) en az 1 çoklu-kaynaklı kaba kurgunun açılıp elle kısaltılabildiğinin doğrulanması (gerekirse FCPXML/AAF/EDL adaptörü eklenmesi).

### Blok 5 — Gate-3 Açık Mimari Kararları ve Gerçek Render / Export / QC
- **Eksik:**
  - Gate-3 açık karar kalemleri: **`A-7`** (FFprobe akış indeksi <-> ISO `tkhd.track_ID` pozitif eşleme kuralı), **`IT-6`** (terminal son-kare `P2m` kabul politikası), **`A-1`**, **`A-5`**, **`A-6`**, **`A-12`** ve **`IT-8`**.
  - Gerçek medya üzerinde insan onaylı (`plan_scope="REAL"`) `EditPlanRevision` üretimi, yetkili FFmpeg render/export çalıştırması ve ayrı gözlemlenen teknik + görsel/editoryal + ses QC makbuzları henüz `NOT_OBSERVED`.
- **Tamamlanma Kriteri:** Açık Gate-3 kararlarının Owner tarafından kapatılması ve tek bir gerçek/izinli pilot kaba kurguda insan onayı -> render -> teknik/görsel/ses QC zincirinin doğrulanması.

### Blok 6 — ~400 Saatlik Arşiv Ölçekleme ve Gate-2 Operasyonel Güvenilirlik
- **Eksik:**
  - `PRODUCT.md` hedefi olan `~400 saatlik` dans/bale arşivi için gerçek indeksleme süresi, disk/VRAM/RAM tüketimi, artımlı yeni video ekleme/taşıma performansı, uzun süreli kesinti kurtarma ve sorgu gecikmesi henüz ölçülmedi (`Gate-2` gerçek iş yükü `NOT_OBSERVED`).
- **Tamamlanma Kriteri:** Kademeli ölçek testi (ör. 5 saat -> 50 saat -> 400 saat) ile gerçek depolama, indeksleme throughput'u ve sorgu gecikmesi ölçümleri; darboğaz görülürse kanıta dayalı indeks/önbellek iyileştirmesi.

### Blok 7 — Operatör Arayüzü (UI Kararı), Müzik/Telif ve Teknik Borç
- **Eksik 7A (UI Kararı — Açık Owner Kararı):** `PRODUCT.md` `Platform: web` dese de nihai arayüz (CLI-only mi, yerel web arayüzü mü, native masaüstü mü?) henüz seçilmedi ve onaylanmadı.
- **Eksik 7B (Müzik & Telif Akışı):** Reels kurgularında müzik eşleştirme ve telif hakları kontrolü ürün hedefinde anılmakla birlikte henüz tasarlanmadı.
- **Eksik 7C (CodeScene Bakım Borcu):** `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` içinde kayıtlı **17 dosya / 23 bulguluk** tarihsel CodeScene bakım borcu bir sonraki fonksiyonel dokunuşlarda kademeli temizlenmeyi beklemektedir.

---

## 3. Önerilen Tamamlama Sırası (Faz A -> Faz E)

| Faz | Odak | Bağımlılık / Gereken Owner Onayı | Somut Çıktı |
|---|---|---|---|
| **Faz A** | **PR #309 Birleştirme + NLE & OTIO Doğrulama** | PR #309 onayı; hedef NLE seçimi (Premiere / Resolve / FCP) | `main` güncel; Python 3.11/3.12 izole venv'de gerçek `opentimelineio` `VERIFIED` + ilk gerçek NLE import testi |
| **Faz B** | **Dar Kapsamlı Gerçek Video Pilotu (3–5 Video, SigLIP2)** | Ayrı gerçek medya + model ağırlık/çalıştırma onayı (`D-2`/`D-3`, `G1.2.3`) | Gerçek dans/bale videolarında SigLIP2 indeksleme -> sorgu -> 5 farklı Reels taslağı -> NLE'de açma kanıtı |
| **Faz C** | **Gerçek 5+5 AI Panel + İnsan Triage** | Ayrı AI değerlendirme / görsel paketi onayı | Gerçek arama kalitesi teşhisi, anlaşmazlık + rastgele denetim insan kararları |
| **Faz D** | **Gate-3 Karar Kapanışı (`A-7`, `IT-6`) + Ölçekleme (50 -> 400 Saat)** | Gate-3 karar onayları + arşiv ölçekleme izni | 400 saatlik arşivde gerçek hız/bellek/kurtarma ölçümleri ve gerçek render/QC |
| **Faz E** | **Minimal Yerel Operatör Arayüzü (İsteğe Bağlı) & Bakım Borcu** | UI platform kararı (CLI vs yerel Web/Desktop) | Operatörün sorgu yazıp 5 taslağı karşılaştırıp NLE'ye aktarabildiği en sade yerel arayüz |
