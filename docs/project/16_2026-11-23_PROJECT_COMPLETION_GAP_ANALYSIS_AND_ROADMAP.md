# Video Intelligence Pipeline (VIP) — Kapsamlı Proje Tamamlama Analizi, 7 Ana Eksik Blok ve Master Yol Haritası

- **Tarih:** `2026-11-23`
- **Belge Durumu:** `DOCS_ONLY_MASTER_GAP_ANALYSIS_AND_ROADMAP` *(Bu belge tek başına gerçek medya erişimi, model ağırlığı indirme/çalıştırma, harici ChatGPT/Gemini çağrısı, üretim render/export, Gate terfisi veya `main` birleştirmesi yetkisi **vermez**.)*
- **Temel Referanslar:**
  - `origin/main` tabanı: `770741ac93c4a44f61370acb23acfbff81194577`
  - Konsolide M0–M8 Sentetik Portföy Taslak PR'ı: [PR #309](https://github.com/Centaurioun/video-intelligence-pipeline/pull/309) (`teamwork/vip-mega-goal-20261122@19a1147088b2343a2e635b8ec1103748813a036f`)
  - Ürün Hedefi & Mimari Kararlar: `PRODUCT.md`, `docs/decisions/ADR-0004-owner-reels-outcome-and-ai-assisted-review.md`, `docs/superpowers/specs/2026-11-22-vip-editorial-product-goal-and-ai-evaluation-design.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
  - Mega-Goal Şablon Referansı: `docs/agent-runs/2026-11-22-vip-antigravity-teamwork-mega-goal-01.md`

---

## 0. Nihai Ürün Vizyonu ve Mevcut Gerçeklik Çizgisi

VIP'nin Owner tarafından onaylanmış nihai ürün amacı (`PRODUCT.md`, `ADR-0004`):

> Kullanıcının (Owner) yaklaşık **400 saatlik** bir dans / bale / sahne sanatları video arşivinde doğal dilde sorgu yaparak (ör. *"bale öğrencilerinin bar çalışmasında senkronize döndüğü enerjik anlar, 30–45 saniyelik Reels"*), **birden fazla kaynak videodan** anlamlı anları bulması; sistemin bu anlardan **5 ila 10 adet birbirinden gerçekten farklı, kaynak-atıflı, başlangıç/bitiş bağlam tutamaçlı (`head/tail handles`) ve gerçek bir video kurgu programında (NLE: Premiere Pro / DaVinci Resolve / Final Cut Pro) açılıp düzenlenebilir Reels kaba kurgu taslağı** önermesi; Owner'ın ise bu taslakları NLE içinde kısaltıp sıralayıp müzik ekleyerek son onayı vermesidir.

### Bugün Elimizde Ne Var? (`VERIFIED — SYNTHETIC_ONLY`)
1. **`main` üzerindeki temel mimari:** Gate-0 envanter/politika/custody çekirdeği (`src/gate0/`), Gate-2 kalıcı indeks/kurtarma temeli (`experiments/persistent_local_index/`), Gate-3 kaynak-doğal tamsayı PTS/VFR/plan/QC çekirdeği (`src/gate3/`).
2. **`PR #309` ile tamamlanan M0–M8 sentetik uçtan uca dikey dilim:**
   - Donmuş sözleşmeler (`src/vip_fvs/reels_contracts.py`),
   - 6-yollu `occurrence`/`stream` atıfı ve sunum-amaçlı duplicate gruplama (`M1`),
   - Kaynak-doğal PTS ve `head/tail` tutamaç ölçümü (`M2`),
   - 5–10 farklı varyantlı bağlayıcı olmayan Reels öneri motoru ve Gate-3 `SYNTHETIC_HUMAN` köprüsü (`M3`),
   - Tam rasyonel zaman çizelgesi değişim katmanı ve sınırlı OTIO adaptörü (`M4`),
   - Çevrimdışı 5+5 AI panel değerlendirme altyapısı (`M5`),
   - 6 aşamalı CLI operatör yolculuğu ve kesinti kurtarma (`M6`),
   - Çapraz aşama adversarial güvenlik & tarihsel uyumluluk testleri (`M7`),
   - 6 turlu portföy incelemesi ve Bağımsız `Success Auditor` `APPROVE` (`M8`).

### Bugün Henüz Kanıtlanmamış Olan Nedir? (`NOT_OBSERVED`)
Tüm bu yazılım hattı **yalnızca üretilmiş/sentetik videolar ve sahte vektörlerle (fake embedder)** doğrulanmıştır. Aşağıdaki **7 ana blok**, bu güçlü sentetik mühendislik çekirdeğini **gerçek dünyada çalışan, 400 saatlik arşivde güvenilir, gerçek NLE'de açılan bir ürüne** dönüştürmek için kalan tüm işleri ayrıntılı biçimde tanımlar.

---

## 1. Blok 1 — Entegrasyon, `main` Senkronizasyonu ve Açık PR / Dal Hijyeni

### 1.1 Mevcut Durum ve Kök Neden
- `PR #309` (`teamwork/vip-mega-goal-20261122@19a114708`) 36 dosya ve ~23.000+ satır yeni kod/test/dokümantasyon içeriyor ancak şu an `DRAFT` halinde; yani `main` dalı hâlâ M0–M8 öncesi (`770741ac9`) durumdadır.
- Ek olarak repoda geçmiş çalışmalardan kalma açık taslak PR'lar bulunmaktadır (ör. Gate-0 D-2/D-3 girdi paketi `#182`, eski dal adayları `#214–#217`, 2026-11-18 devamlılık taslağı `#305`). Yeni bir geliştirme oturumu açıldığında hangi PR'ın güncel, hangisinin tarihsel olduğu belirsizlik yaratabilir.

### 1.2 Yapılması Gerekenler
1. **PR #309 İnceleme ve `main` Birleştirmesi:**
   - GitHub Actions CI koşularının (Python 3.11 & 3.14) `PR #309` üzerinde yeşil geçtiğinin doğrulanması.
   - `PR #309` Owner onayıyla `Ready for review` yapılıp `main`'e birleştirilmesi (`protect-main-canonical` kurallarına uygun merge commit).
2. **Eski Açık PR'ların Durum Tasnifi (Silmeden / Tarihçeyi Bozmadan):**
   - `#182`, `#214–#217`, `#305` gibi açık PR'ların üzerine güncel durum yorumu düşülerek geçersiz/yerine yenisi gelmiş olanların kapatılması (`SUPERSEDED_BY_PR_309` veya `HISTORICAL_OPEN`).
3. **`01_CURRENT_STATE_AND_HANDOFF.md` ve `docs/INDEX.md` Güncellemesi:**
   - `PR #309` merge edildikten sonra canonical `main` SHA'sının ve yeni M0–M8 modüllerinin proje ana indeksine işlenmesi.

### 1.3 Somut Örnek
- **Bugün:** Yeni bir AI veya geliştirici `main` dalını çektiğinde `src/vip_fvs/reels_proposal.py`, `timeline_interchange.py` ve `cli_reels_journey.py` dosyalarını göremiyor çünkü henüz `PR #309` içinde bekliyor.
- **Tamamlandığında:** `main` çekildiğinde tek komutla (`python -m vip_fvs.cli_reels_journey`) tüm sentetik Reels hattı çalışır ve CI her PR'da bu 1.682+ testi otomatik koşar.

### 1.4 Kabul Kriteri (DoD)
- `PR #309` `main`'e merge edilmiş, `main` CI 100% yeşil, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` güncel `main` SHA'sıyla senkronize, eski PR'ların statüsü netleştirilmiş.

---

## 2. Blok 2 — Gerçek Medya ve Gerçek Model Doğrulaması (Gate-0 D-2/D-3 & Gate-1 SigLIP2)

### 2.1 Mevcut Durum ve Kök Neden
- **Gate-0:** `src/gate0/execution.py` içinde `authorized_local_execution_gate_open() -> False` sabitidir. Gerçek medya girdileri (`D-2`: 60–120 dk yetkili arşiv kesiti, 40 editör sorgusu, 2 bağımsız insan inceleyici + 3. hakem, lisanslı model ağırlıkları) sağlanmadığı ve `D-3` gerçek yürütme izni verilmediği için Gate-0 deney raporu `NOT_RUN` durumundadır.
- **Gate-1 (SigLIP2):**
  - Ana `.venv` ortamında `torch` ve `transformers` kurulu değildir (`experiments/persistent_local_index/tests/test_embedding.py` ve `test_siglip2_session.py` içindeki 7 test bu yüzden atlanmaktadır).
  - `Gate B` halen `NO_GO_BLOCKED` durumundadır.
  - `G1.2.3` (`docs/migrations/siglip2-post-completion/32_PROVISIONAL_SIGLIP2_TOKENIZER_PROCESSOR_POOLING_CONTRACT.md`) içinde tokenizer kelime dağarcığı (`0..31999` vs `256000`) ve pooling sözleşmesi çelişkisi kapanmamıştır.

### 2.2 Yapılması Gerekenler
1. **Kilitli ML Çalışma Ortamı (`requirements/ml-local.lock`):**
   - Apple Silicon (`mps`) ve CPU üzerinde deterministik çalışan kilitli `torch`, `transformers`, `safetensors`, `sentencepiece` sürümlerinin izole bir ortamda doğrulanması; `test_embedding.py` ve `test_siglip2_session.py` testlerinin gerçek `torch` ile `PASS` vermesi.
2. **`G1.2.3` Tokenizer / Processor / Pooling Sözleşmesinin Kapatılması:**
   - Seçilen gerçek SigLIP2 Base (`google/siglip2-base-patch16-224` veya Owner'ın onayladığı alternatif) modelinin yerel `tokenizer.json` / `config.json` dosyalarından gerçek `vocab_size`, `max_length` padding ve L2-normalize çıktı sözleşmesinin deneysel olarak doğrulanıp dondurulması.
3. **Dar Kapsamlı Gerçek Video Pilotu (3–5 İzinli Gerçek Dans/Bale Videosu):**
   - 400 saate geçmeden önce Owner'ın seçip izin verdiği **3–5 gerçek video** (mümkünse biri VFR telefon çekimi, biri CFR kamera çekimi, biri aynı içeriğin farklı klasördeki kopyası) üzerinde:
     - Gerçek `ffprobe` PTS/timebase/stream çıkarımı,
     - Gerçek SigLIP2 görsel gömme (embedding) üretimi ve yerel SQLite/FAISS-benzeri indeksleme,
     - Türkçe ve İngilizce gerçek doğal dil sorgularıyla (`"bale öğrencileri bar çalışması"`, `"sahnede solo dönüş"`, `"prova başlangıcı"`) çoklu-video arama kalitesi ölçümü.
4. **Gate-0 D-2 / D-3 Kararı:**
   - Owner'ın `D-2` girdi paketini (60–120 dk kesit + 40 sorgu) sağlayıp `D-3` iznini vermesiyle Gate-0 tanı deneyinin gerçek veride çalıştırılıp raporlanması (veya ADR ile kapsamının güncellenmesi).

### 2.3 Somut Örnek
- **Bugün:** `cli_reels_journey.py` sahte (renkli kareler üreten) sentetik MP4'ler ve deterministik sahte vektörlerle çalışır. Gerçek bir bale videosunda *"sahnede zıplayan öğrenciler"* arandığında ne kadar isabetli sonuç döndüğü `NOT_OBSERVED`.
- **Tamamlandığında:** 5 gerçek bale provası videosu yerel olarak SigLIP2 ile indekslenir; *"sahnede solo dönüş"* sorgusu 3 farklı videodan gerçek ilgili saniyeleri `occurrence_id` ve `selected_stream_index` kanıtıyla getirir, ardından M2 gerçek `ffprobe` PTS tablosuyla kesim sınırlarını ölçer.

### 2.4 Gereken Owner Onayları & Kabul Kriteri
- **Gereken Onay:** İzinli 3–5 gerçek video listesi + yerel SigLIP2 ağırlık indirme/yükleme izni + (isteğe bağlı) Gate-0 `D-2`/`D-3` onayı.
- **Kabul Kriteri:** `test_embedding.py` & `test_siglip2_session.py` dahil tüm `persistent_local_index` testleri yeşil; 3–5 gerçek videoda indeksleme + sorgu + M2 PTS ölçümü makbuzlu olarak `VERIFIED`; `G1.2.3` kapalı.

---

## 3. Blok 3 — Gerçek 5+5 AI Değerlendirme Çalıştırması ve İnsan Altın Etiketleme (`GOLD_ACCEPTED`)

### 3.1 Mevcut Durum ve Kök Neden
- **Tarihsel 177 Hücrelik Protokol (`QUERY_AND_LABEL_PROTOCOL.md`):** 59 örneklenmiş kare × 3 niyet = 177 hücre için 2 bağımsız insan inceleyici + 3. hakem değerlendirmesi hâlâ `PENDING` (`GOLD_ACCEPTED=false`).
- **İleriye Dönük 5+5 AI Paneli (`M5` / `ai_panel_review.py`):** Kör paket üretici, kısıtlı kaynak köprüsü, 12-alanlı kapalı yanıt ithalatçısı, aile içi/aileler arası anlaşmazlık metrikleri (`TVD`, `JSD`, `OPPOSED_EXTREME`), tohumlu rastgele uzlaşma denetimi ve 5 katmanlı kör insan inceleme kuyruğu yazılım olarak **%100 hazır**, ancak henüz **yalnızca simüle edilmiş JSON yanıtlarıyla** çalıştırıldı. Gerçek ChatGPT + Gemini oturumlarıyla hiç denenmedi.

### 3.2 Yapılması Gerekenler
1. **Gerçek Blind Değerlendirme Paketi Üretimi:**
   - Blok 2'deki 3–5 gerçek pilot videodan çıkan gerçek karelerden (düşük çözünürlüklü 90×160 thumbnail'leri upscale etmeden, okunabilir yetkili çözünürlükte) `build_blind_eval_packet(...)` ile dondurulmuş bir blind paket üretmek (sıfır dosya yolu, sıfır skor/sıra sızıntısı).
2. **Sınırlı Gerçek 5+5 Oturum Toplama (Ayrı Egress Onayı ile):**
   - 5 bağımsız ChatGPT oturumu + 5 bağımsız Gemini oturumundan 12-alanlı JSON yanıtlarının toplanması, ham baytların değiştirilmeden (`raw_bytes_sha256`) arşivlenmesi ve `import_panel_responses(...)` ile ithal edilmesi.
3. **Owner Kör İnceleme Kuyruğu (Tier 1–5 Triage):**
   - `evaluate_panel_diagnostics(...)` + `build_human_review_blind_queue(...)` çıktısından yalnızca:
     - **Tier 1:** ChatGPT 5/5 vs Gemini 5/5 zıt uzlaşmalar (`OPPOSED_EXTREME`),
     - **Tier 2:** Aile içi kararsızlıklar (3/2 bölünme) ve komşu sınıf farkları,
     - **Tier 3:** Belirsiz/okunamayan kareler,
     - **Tier 5:** `AI_CONSENSUS_PROVISIONAL` havuzundan tohumlu rastgele denetim örneklemi
     Owner tarafından AI oylarını görmeden etiketlenir.
4. **Hata Analizi ve Arama İyileştirme Kararı:**
   - Gerçek insan kararlarıyla AI panelinin ve SigLIP2 aramasının gerçek isabet/kapsama/sıralama metrikleri ayrı eksenlerde (`candidate_coverage`, `rank/relevance`, `edit_utilization`) raporlanır.

### 3.3 Somut Örnek
- **Bugün:** 10/10 uzlaşan bir AI çıktısının gerçek bale karelerinde ne sıklıkla yanıldığı (ör. öğretmeni öğrenci sanması veya boş sahneyi prova sanması) bilinmiyor.
- **Tamamlandığında:** Owner 1.000 kareyi tek tek etiketlemek zorunda kalmadan, yalnızca en riskli anlaşmazlıkları ve rastgele denetim örneklemini (~30–50 kare) inceleyerek arama motorunun gerçek güçlü/zayıf yönlerini net kanıtla görür.

### 3.4 Gereken Owner Onayları & Kabul Kriteri
- **Gereken Onay:** İzinli pilot karelerin ChatGPT/Gemini oturumlarına yüklenmesi için açık egress onayı + Owner'ın kör inceleme kuyruğunu puanlaması.
- **Kabul Kriteri:** Gerçek 5+5 yanıt ithali `CLOSED_DIAGNOSTIC`, `human_gold_accepted=false` kuralı bozulmadan Owner kararlarının ayrı insan-onaylı kayıt olarak saklanması ve gerçek arama metrik raporu.

---

## 4. Blok 4 — Gerçek `opentimelineio` Kütüphanesi ve Gerçek NLE İthalatı (Premiere / Resolve / FCP)

### 4.1 Mevcut Durum ve Kök Neden
- `src/vip_fvs/timeline_interchange.py` (M4) iki katmanlı mimariyi kurdu:
  - Katman 1: Tam rasyonel `EditableTimelineInterchange` (`vip_fvs.editable_timeline_interchange.v1`),
  - Katman 2: OTIO JSON adaptörü (`export_otio_timeline_dict` / `import_otio_timeline_dict`).
- Ancak Python 3.14 (macOS arm64) için PyPI üzerinde hazır `opentimelineio` binary wheel bulunmadığı doğrudan gözlendi (`No matching distribution found for opentimelineio`). Bu yüzden şu an `otio_schema_mode="EXPERIMENTAL_OTIO_LIKE"`, `otio_library_verification="NOT_OBSERVED"` ve `external_nle_import="NOT_OBSERVED"` durumundadır.
- Ayrıca Adobe Premiere Pro, DaVinci Resolve ve Final Cut Pro'nun her birinin `.otio`, `.fcpxml`, `.xml` (FCP7 XML) ve `.edl` destek seviyeleri farklıdır (ör. DaVinci Resolve 18.5+ doğrudan `.otio` açabilirken Premiere Pro sürümlerine göre FCP7 XML veya eklenti gerektirebilir).

### 4.2 Yapılması Gerekenler
1. **Gerçek `opentimelineio` Kütüphane Doğrulaması (İzole Python 3.11 / 3.12 Ortamı):**
   - Python 3.11 veya 3.12 üzerinde izole `.worktrees/teamwork-20261122/venvs/w5-m4-py312` sanal ortamına resmi `opentimelineio` paketini kurup `otio.adapters.read_from_string(..., "otio_json")` -> `otio.adapters.write_to_string(..., "otio_json")` tam gidiş-dönüş (round-trip) testlerini geçirmek (`otio_library_verification="VERIFIED"`).
2. **Hedef NLE Seçimi (Owner Kararı) ve Format Adaptörü:**
   - Owner'ın fiilen kullandığı NLE'nin belirlenmesi (**DaVinci Resolve**, **Adobe Premiere Pro** veya **Final Cut Pro**).
   - Eğer hedef NLE doğrudan `.otio` desteklemiyorsa, yetkili `EditableTimelineInterchange` üzerinden **FCP7 XML (`.xml`)** veya **FCPXML (`.fcpxml`)** dışa aktarım adaptörünün yazılması (kaynak-doğal PTS/timebase ve `head/tail` tutamaçlarını koruyarak).
3. **Gerçek NLE İthalat ve Düzenlenebilirlik Kanıtı:**
   - Blok 2'deki 3–5 gerçek videodan M3 ile üretilen **5 farklı Reels taslağının** seçilen NLE'de açılması;
   - Her klipte: (a) doğru kaynak dosyaya bağlandığının, (b) tam doğru saniye/karede başladığının, (c) sol/sağ kenardan çekildiğinde `head/tail` bağlam tutamaçlarının gerçekten uzatılabildiğinin, (d) kasıtlı boşlukların (`Gap`) ve sıralamanın bozulmadığının doğrulanması.

### 4.3 Somut Örnek
- **Bugün:** `otio_var_00.otio.json` dosyasını Python içinde kendi yazdığımız parser okuyup doğruluyor; ancak bu dosyayı DaVinci Resolve veya Premiere Pro'ya sürükleyip bıraktığımızda ne olacağı henüz test edilmedi (`external_nle_import="NOT_OBSERVED"`).
- **Tamamlandığında:** Owner `run1/otio_var_00.otio` (veya `.fcpxml`/`.xml`) dosyasını DaVinci Resolve / Premiere Pro'da açar; 5 farklı Reels taslağını ayrı timeline'lar olarak görür, beğendiği taslaktaki bir klibin başını 1.5 saniye uzatır, istemediği bir klibi çıkarır ve 5 dakikada yayına hazır hale getirir.

### 4.4 Gereken Owner Onayları & Kabul Kriteri
- **Gereken Onay:** Hedef NLE seçimi + makinedeki NLE ile manuel/yarı-otomatik açma testi.
- **Kabul Kriteri:** `otio_library_verification="VERIFIED"` (gerçek `opentimelineio` ile) + seçilen gerçek NLE'de en az 1 çoklu-kaynaklı, karma zaman tabanlı (VFR/CFR) taslağın açılıp tutamaçlarıyla düzenlenebildiğine dair görsel/yazılı kanıt kaydı (`external_nle_import="VERIFIED"`).

---

## 5. Blok 5 — Gate-3 Açık Mimari Kararları ve Gerçek Render / Export / QC Zinciri

### 5.1 Mevcut Durum ve Kök Neden
- `src/gate3/` dondurulmuş sözleşme tabanı sağlamdır; ancak `01_CURRENT_STATE_AND_HANDOFF.md` içinde açıkça `PENDING / BLOCKED` olarak kayıtlı dar kapsamlı mimari kararlar hâlâ onay beklemektedir:
  - **`A-7`:** Çoklu video akışı (`trak`) içeren MP4/MOV dosyalarında `ffprobe streams[i].id` ile ISO BMFF `tkhd.track_ID` arasındaki pozitif eşleme kuralı (`P2` önerisi yazıldı ama henüz kabul edilmedi; şu an çoklu-trak durumları fail-closed reddediliyor).
  - **`IT-6` (G-4):** Son video karesinin türetilmiş süresinin (`duration_ts - last_pts`) kabul politikası (`P2m` pinned-certification önerisi bekliyor; şu an `P3` geçici erteleme politikası yürürlükte).
  - **`A-1`, `A-5`, `A-6`, `A-12`, `IT-8`:** Kompozisyon yerleşimi, tüketim-zamanı yeniden doğrulama ve snapshot custody sınır kararları.
- Ayrıca bugüne kadar üretilen tüm `EditPlanRevision` nesneleri `plan_scope="SYNTHETIC_FIXTURE"` ve `export_eligible=False` kapsamındadır; gerçek medya üzerinde insan onaylı (`plan_scope="REAL"`) render/export ve ayrı gözlemlenen teknik/görsel/ses QC hiç çalıştırılmamıştır.

### 5.2 Yapılması Gerekenler
1. **Açık Gate-3 Kararlarının Kapatılması (ADR / Karar Paketi):**
   - Owner'ın `A-7` (`P2` pozitif eşleme) ve `IT-6` (`P2m` terminal-tail) kararlarını onaylayıp `src/gate3/` üzerinde ayrı yetkilendirilmiş bir PR ile uygulamaya açması.
2. **İnsan Onaylı (`REAL`) Plan ve Yetkili Render / Export Akışı:**
   - Owner'ın seçtiği bir taslak için gerçek `EditorialDecision(principal_kind="HUMAN", ...)` kaydıyla `EditPlanRevision(plan_scope="REAL")` oluşturulması.
   - Yetkili yerel FFmpeg render adaptörünün çalıştırılıp çıktı MP4'ünün kaynak-doğal PTS/süre/çözünürlük doğrulamasından geçirilmesi.
3. **Ayrı Gözlemlenen 3-Eksenli QC Makbuzu:**
   - **Teknik QC:** Siyah kare, donmuş kare, ses/görüntü kayması (`A/V sync`), hedef çözünürlük (`1080×1920` dikey Reels), FPS ve süre kontrolü.
   - **Görsel / Editoryal QC:** Owner tarafından izlenip onaylanan görsel akış makbuzu.
   - **Ses QC:** Ses seviyesi (LUFS), kesim noktalarında tıklama/kopma (`click/pop`) kontrolü.

### 5.3 Somut Örnek
- **Bugün:** Bir Reels taslağı yalnızca öneri (`PROPOSAL`) veya sentetik plan (`SYNTHETIC_FIXTURE`) olarak kalır; `export_eligible` her zaman `False`'tur ve gerçek iPhone/kamera çekimi çoklu-trak MOV dosyaları `A-7` nedeniyle reddedilebilir.
- **Tamamlandığında:** Gerçek iPhone/kamera MOV/MP4 dosyaları `A-7` ile güvenle eşlenir; Owner ister NLE'de ister doğrudan onaylı Gate-3 planıyla render alır ve elinde teknik + görsel + ses QC makbuzlu bir çıktı bulunur.

### 5.4 Kabul Kriteri (DoD)
- `A-7` ve `IT-6` kararları kabul edilip testlerle uygulanmış; 1 izinli gerçek pilot video setinden insan onaylı `REAL` plan -> render -> 3-eksenli QC makbuzu başarıyla tamamlanmış.

---

## 6. Blok 6 — ~400 Saatlik Arşiv Ölçekleme ve Gate-2 Operasyonel Güvenilirlik

### 6.1 Mevcut Durum ve Kök Neden
- Mevcut `experiments/persistent_local_index/` (SQLite + NumPy matrisleri) birkaç dakikalık sentetik videolarda milisaniyeler içinde çalışmaktadır; ancak **400 saatlik** gerçek bir arşivde (2 FPS örnekleme ile **~2.88 milyon kare**, 768-boyutlu `float32` vektörlerde **~8.8 GB ham gömme matrisi** + thumbnail/metadata deposu) bellek, disk I/O, indeksleme hızı ve sorgu gecikmesi henüz hiç ölçülmemiştir (`Gate-2` gerçek iş yükü `NOT_OBSERVED`).

### 6.2 Yapılması Gerekenler
1. **Kademeli Ölçek Kıyaslaması (5 saat -> 50 saat -> 400 saat):**
   - Gerçek (veya gerçekçi boyutta yerel) iş yükünde şu metriklerin doğrudan ölçülmesi:
     - Saat başına video indeksleme süresi (Apple Silicon MPS vs CPU),
     - SQLite + vektör deposu toplam disk kullanımı,
     - Sorgu başına RAM kullanımı ve yanıt süresi (`p50`, `p95`, `p99`),
     - Yarıda kesilen 50 saatlik bir indeksleme işinin `multi_source_recovery.py` ile kaldığı yerden kayıpsız devam etme süresi.
2. **Kanıta Dayalı Ölçek İyileştirmeleri (Yalnızca Ölçüm Gerektirirse):**
   - Bellek-eşlemeli (`mmap`) veya parçalı (sharded) vektör okuma,
   - Artımlı indeksleme (arşive yeni 10 video eklendiğinde veya klasör taşındığında mevcut 400 saati baştan taramadan sadece değişenleri güncelleme),
   - İsteğe bağlı yerel ANN indeksi (ör. FAISS / HNSW) — **yalnızca** tam tarama (`exact cosine`) sorgu gecikmesi kabul edilebilir sınırın (ör. >2 sn) üzerine çıkarsa ve doğruluk kaybı ölçülerek.

### 6.3 Somut Örnek
- **Bugün:** 400 saatlik arşivin tamamı indekslenmeye çalışıldığında RAM taşması (`OOM`) yaşanıp yaşanmayacağı, indekslemenin 4 saat mi yoksa 40 saat mi süreceği bilinmiyor.
- **Tamamlandığında:** 400 saatlik arşiv kesintisiz ve yeniden başlatılabilir biçimde indekslenir; yeni bir bale gösterisinin 2 saatlik kaydı eklendiğinde sadece o yeni kayıt birkaç dakikada indekse eklenir ve tüm 400 saat üzerinde sorgu <1–2 saniyede döner.

### 6.4 Kabul Kriteri (DoD)
- 5 saat / 50 saat / 400 saat kademeli ölçüm raporu (gerçek throughput, RAM, disk, sorgu gecikmesi, kesinti-kurtarma testi) `Gate-2` kanıtı olarak kaydedilmiş.

---

## 7. Blok 7 — Operatör Arayüzü (UI Kararı), Müzik/Telif Akışı ve Teknik Borç Temizliği

### 7.1 Mevcut Durum ve Kök Neden
1. **Operatör Arayüzü (Açık Owner Kararı):** `PRODUCT.md` kavramsal olarak `Platform: web` (yerel sunulan masaüstü genişliğinde operatör arayüzü) önerse de henüz hiçbir UI teknolojisi veya ekran tasarımı onaylanmadı. Şu an tüm akış CLI (`python -m vip_fvs.cli_reels_journey`) üzerinden çalışıyor.
2. **Müzik ve Telif Hakları Akışı:** Reels üretiminde müzik seçimi, ritme göre kesim ipuçları (`beat alignment` — yalnızca öneri olarak) ve lisans/telif durumu kontrolü henüz tasarlanmadı.
3. **Kayıtlı CodeScene Bakım Borcu:** `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` içinde PR #266'dan kalan **17 dosya / 23 bulguluk** (yüksek fonksiyon karmaşıklığı / uzun modüller) açık teknik borç listesi bulunmaktadır (`src/vip_fvs/cli.py`, `real_source_service.py`, `real_preview_receipt.py`, `core_analysis.py`, `experiments/persistent_local_index/media.py` vb.).

### 7.2 Yapılması Gerekenler
1. **Minimal Yerel Operatör Arayüzü (Owner Onaylarsa):**
   - Büyük bir SaaS/web uygulaması yerine, tek bir yerel inceleme görevine odaklanan en sade arayüz:
     - Doğal dil sorgu kutusu + kaynak arşivi seçimi,
     - Aday anların kaynak kanıtı (`occurrence_id`, PTS, `MEASURED` vs `NOT_OBSERVED` rozeti) ile yan yana önizlemesi,
     - Üretilen **5 farklı Reels taslağının** klip listesi, süreleri ve `head/tail` tutamaçlarıyla karşılaştırılması,
     - Tek tıkla **"NLE İçin Dışa Aktar (.otio / .fcpxml)"** butonu (gerçek üretim export'u veya kaynak silme butonu **olmadan**).
2. **Müzik / Telif Metadata Katmanı (İsteğe Bağlı):**
   - Kullanıcının kendi lisanslı yerel müzik dosyasını seçip taslak önerisine referans olarak bağlaması (otomatik ücretli müzik satın alma veya harici lisanssız indirme olmadan).
3. **Kademeli CodeScene Teknik Borç Temizliği:**
   - Kayıtlı 17 dosyadaki yüksek karmaşıklıklı fonksiyonların, davranış değiştirmeden mevcut test güvencesiyle sadeleştirilmesi.

### 7.3 Somut Örnek
- **Bugün:** Owner 5 farklı Reels taslağını karşılaştırmak için JSON dosyalarını (`proposal_set.json`, `interchange_*.json`) terminalden veya metin editöründen okumak zorunda.
- **Tamamlandığında:** Owner tarayıcıda `http://127.0.0.1:<port>` (tamamen yerel, internete veri göndermeyen) ekranını açar, sorgusunu yazar, 5 taslağın karelerini ve sürelerini görsel olarak karşılaştırır ve beğendiği 2 taslağı doğrudan DaVinci Resolve / Premiere Pro'ya aktarır.

---

## 8. Önerilen Uçtan Uca Tamamlama Planı (Faz A -> Faz E)

| Faz | Kapsanan Bloklar | Paralel / Sıralı Bağımlılık | Gereken Owner Onayı | Faz Bitiş Kanıtı |
|---|---|---|---|---|
| **Faz A** | **Blok 1** + **Blok 4 (OTIO)** | Hemen başlanabilir (`PR #309` merge + Python 3.11/3.12 izole `opentimelineio` doğrulaması) | PR #309 merge onayı + hedef NLE seçimi | `main` güncel; `otio_library_verification="VERIFIED"` |
| **Faz B** | **Blok 2** + **Blok 4 (Gerçek NLE)** | Faz A sonrası; 3–5 izinli gerçek video ile ilk gerçek dikey dilim | 3–5 gerçek video erişimi + SigLIP2 ağırlık yükleme izni | Gerçek videolardan 5 Reels taslağı -> gerçek NLE'de açma kanıtı (`external_nle_import="VERIFIED"`) |
| **Faz C** | **Blok 3** | Faz B ile paralel veya hemen sonrası | İzinli görsellerle 5+5 AI oturum egress onayı + Owner kör kuyruk puanlaması | Gerçek arama kalitesi ve AI/insan anlaşmazlık raporu |
| **Faz D** | **Blok 5** + **Blok 6** | Faz B sonrası; Gate-3 `A-7`/`IT-6` kapanışı + 5 -> 50 -> 400 saat ölçekleme | Gate-3 karar onayları + 400 saat arşiv okuma izni | 400 saat ölçüm raporu + 1 gerçek insan-onaylı `REAL` render/QC makbuzu |
| **Faz E** | **Blok 7** | Faz B/D sonrası (bağımsız) | UI platform seçimi (CLI vs yerel Web/Desktop) | Sade yerel operatör arayüzü + CodeScene borç temizliği |

---

## 9. Gerçek Ürün Kabul Senaryoları (Ön-Bildirimli S1–S8)

Projenin gerçekten **"bitti"** sayılabilmesi için aşağıdaki 8 gerçek-dünya senaryosunun `VERIFIED` olması gerekir:

- **S1 (Gerçek Çoklu Video Arama):** 3–5 gerçek dans/bale videosunda (biri VFR telefon, biri CFR kamera, biri aynı baytlı kopya) SigLIP2 ile Türkçe/İngilizce sorgu yapıldığında anlamlı anlar doğru `occurrence_id` ve `selected_stream_index` ile döner.
- **S2 (Gerçek NLE Açılışı ve Düzenlenebilirlik):** M3'ün ürettiği 5 farklı Reels taslağı seçilen gerçek NLE'de (Resolve/Premiere/FCP) açılır; klipler doğru kaynak dosyaya bağlanır ve sol/sağ kenardan çekildiğinde `head/tail` tutamaçları gerçekten uzar.
- **S3 (Gerçek 5+5 AI Panel & Kör İnsan Triage):** Gerçek pilot karelerinde 5 ChatGPT + 5 Gemini çıktısı ithal edilir; `OPPOSED_EXTREME` ve rastgele uzlaşma denetim örnekleri kör kuyrukta Owner tarafından puanlanır; `AI_CONSENSUS_PROVISIONAL` asla `HUMAN_GOLD_ACCEPTED` sayılmaz.
- **S4 (Gerçek Çoklu-Trak & Son-Kare Güvenliği):** `A-7` ve `IT-6` kararları sonrası gerçek iPhone/kamera MOV/MP4 dosyalarında yanlış akış eşlemesi veya sahte son-kare kesimi oluşmaz.
- **S5 (400 Saat Ölçek & Artımlı Güncelleme):** ~400 saatlik arşivde indeksleme bellek taşması olmadan tamamlanır, yarıda kesilip yeniden başlatıldığında kayıpsız devam eder, yeni video eklendiğinde sadece yeni dosya indekslenir.
- **S6 (Gerçek İnsan Onaylı Render & 3-Eksenli QC):** Owner onaylı bir `REAL` plan yerel FFmpeg ile dışa aktarılır ve teknik + görsel + ses QC makbuzu üretilir.
- **S7 (Kaynak Değişmezliği & Gizlilik):** Tüm gerçek çalıştırmalar boyunca tek bir kaynak video baytı bile değişmez/silinmez ve açık izin olmadan tek bir kare dışarıya gönderilmez.
- **S8 (Editör Zaman Tasarrufu Kanıtı):** Owner, geleneksel manuel arşiv taramasına kıyasla VIP taslaklarıyla bir Reels kaba kurgusunu ölçülebilir biçimde daha hızlı ve daha az eforla tamamladığını doğrular.
