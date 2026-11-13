# Video Intelligence Pipeline — Yeni ChatGPT Handoff: Ürün Tamamlama, Kalan İşlerin Tespiti ve Google Antigravity Teamwork Hazırlığı

**Sürüm:** VIP-CHATGPT-TEAMWORK-READINESS-2026-11-13-v1.0.0  
**Tarih:** 13 Kasım 2026 (Europe/Istanbul).  
**Hedef okuyucu:** Projeyi devralacak yeni ChatGPT oturumu; ardından Owner'ın ayrı kararıyla Antigravity Teamwork hazırlığı.  
**Yetki:** Tarihli, GitHub kanıtına dayanan **bağlam ve yönlendirme belgesi**. Tasarım onayı, kaynak yazma, Teamwork çalıştırma, canlı medya/model kullanımı, GitHub main entegrasyonu veya Gate terfisi yetkisi **VERMEZ**.  
**Ürün otoritesi:** https://github.com/Centaurioun/video-intelligence-pipeline  
**LAB / Google AI Studio geçmişi:** https://github.com/Centaurioun/video-intelligence-pipeline-2  
**Belgenin amacı:** Uzun eski sohbeti yeniden anlatmadan gerçek ürün işine dönmek. Bu metin bir icra promptu değildir.

> **YENİ CHATGPT İÇİN KESİN İLK GÖREV:** Bu belgeyi ve aşağıda belirtilen canlı Canonical/LAB kaynaklarını oku; nelerin yapıldığını, ürünün hangi aşamada olduğunu, kalan gerçek ürün bloklarının neler olduğunu **Türkçe ve kısa ama kanıta dayalı biçimde anlat**. Önce Owner'ın anladığını doğrulamasını bekle. **Henüz Codex/Antigravity promptu, uygulama planı, yeni agent dispatch'i veya geliştirme yürütmesi başlatma.** Kullanıcı “sonraki aşamaya geçelim” dediğinde Superpowers brainstorming + ilgili tetiklenen beceriler + Six-Cycle Iterative Refinement ile Teamwork için bir tasarım ve sonrasında onaya sunulacak çalıştırılabilir prompt üret.

---

## 1. Kullanıcının güncel niyeti — önce bunu anla

Owner'ın önceliği artık **Video Intelligence Pipeline'ı somut, çalışan bir ürün olarak tamamlamak**. Gereksiz yan operasyon, sürekli yeniden inceleme, çoklu minik pilot, genişleyen bürokrasi ve tekrarlanan uzun prompt dizileri istemiyor.

Yakın teslimi bir seferde büyük ölçüde tamamlayabilecek **Google Antigravity Teamwork** işbirliğini değerlendirmek istiyor. Ancak iki aşama kesinlikle ayrıdır:

- **Aşama I — ANLAMA / TESPİT:** Yeni ChatGPT, GitHub Canonical/LAB gerçek durumunu okur; bugüne kadar doğrulanmış iş, eksik ürün blokları, gerçek bağımlılıklar, karar gerektiren sınırlar ve önerilen en kısa tamamlanma hattını raporlar. Bu aşamada yalnızca okuma/analiz vardır.
- **Aşama II — TASARIM / TEAMWORK:** Owner “sonraki aşama” izni verirse Superpowers brainstorming yürütülür, seçenekler ve ürün bitiş çizgisi karara bağlanır, Six-Cycle iyileştirme uygulanır, ardından Antigravity Teamwork'e verilecek kapsamlı tek bir başlangıç isteği hazırlanır. Teamwork kendi kapsam röportajını yapar, sorularını Owner'a yöneltir, gözden geçirilebilir prompt/proje planı üretir; **Owner onayı gelmeden uygulama başlamaz**.

Owner'ın ilerideki isteği: mümkün olan en büyük, gerçekten birbirinden bağımsız yazılım parçalarını **tek kontrollü Teamwork kampanyasında** yürütmek. Bu, teknik/yetki bakımından henüz hazır olmayan her Gate'in otomatik tamamlanacağı iddiası değildir.

Owner Teamwork'ün **Canonical main üzerinde doğrudan geliştirme yapmasını istemiyor**. Teamwork kampanyasının kendisine ait izole Git çalışma alanı ve görev branch'i olmalı. Açılan branch/çalışma dizinleri ile bunların göreve ve commit'e bağlı kimlikleri kısa bir kampanya envanterinde izlenmeli. **Yeni bir Git yaşam döngüsü aracı, temizlik altyapısı veya ayrı otomasyon projesi kurma.** Kampanya kaynaklarının listelenmesi basit bir şeffaflık koşuludur; bu belge hiçbir kaynak silme izni vermez.

## 2. Ürünün ne olduğu ve hangi çizgide “tamam” sayılacağı

Arşiv: büyük bale, dans, müzik ve sahne sanatları video koleksiyonu. Yerel öncelikli/seçici hibrit süreç:

`kaynak/arşiv → deterministik envanter/provenans → doğal dil ile faydalı an bulma → kaynak-native zamansal inceltme → ölçülmüş PTS/frame delili → insan editoryal kararı → sürümlü kurgu planı → render/export → teknik ve editoryal QC`.

Ancak **uzun dönem dört-Gate vizyonu** ile **hemen teslim edilebilecek minimum kullanışlı ürün** ayrı tanımlanmalıdır.

### Yakın ürün bitişi: QUERY_DRIVEN_SEMANTIC_REPORT_V1

Tarihli 6/11 Kasım handoff'larında belirtilen dar bitiş çizgisi:

- Owner'ın **açıkça izin verdiği tek bir yerel video** ve kullanıcının **metin sorgusu**.
- **Gerçek, yerel görsel semantik model inference**; fake embedder veya sahte test sonucuyla “tamam” kabul edilmez.
- Sorguyla ilişkili yararlı video anlarının sıralanmış aday olarak bulunması; adayların kaynak occurrence/revision/stream kimliği ile doğru bağlanması.
- Kaynak-native rational PTS/timebase, teknik ölçümün semantik/MATCHED konumdan ayrılması. Semantic timestamp ≠ kesin kurgu kesim noktası.
- Açık sınırlamalar, durum/error/exit-code semantiği, sürümlü ve provenance-bağlı JSON çıktı; no-clobber, kaynak değişmezliği ve bağımsız kabul delili.
- Canonical ortamda reproducible test ve bir **gerçek yetkili uçtan uca kabul**.

Bu hedef **otomatik, sorgusuz tüm sahneleri doğal dille caption'lama** değildir. Eğer kullanıcı böyle bir özellik isterse farklı model/modality ve ayrı ürün kararı gerekir. İlk teslim için UI, tüm arşiv taraması, üç-modelli benchmark, gerçek edit/render/export, prodüksiyon ve tüm Gate'lerin bilimsel sonlandırılması zorunlu değildir.

**Mevcut gözlem: CORE_CLI_PRODUCT_COMPLETE = NOT_VERIFIED.** Gerçek tek video + gerçek model + izinli uçtan uca kabul bu GitHub denetiminde gözlenmedi. Uzun ürün hedefi korunur; yakın teslimin başarı ölçütü düşürülmez.

## 3. 13 Kasım 2026'da bağımsız GitHub doğrulaması

| Varlık | Doğrulanan gözlem | Sınır |
| --- | --- | --- |
| Canonical `main` | `3bfcc2ba221b36df6773e630b44479ec961d630a` | Güncel ürün ve kontrat baseline |
| LAB `main` | `5eab58ea2a5424424cb95f2690654b91395425df` | Google AI Studio/CORE sentetik adayları; doğrudan Canonical main değildir |
| Canonical açık PR | 16 | İçlerinde draft, farklı base'lere zincirlenmiş PR'ler var; hiçbiri otomatik entegre edilmez |
| Canonical `main` Actions | 5 Kasım'daki dört seçili synthetic workflow, tam `3bfcc2ba…` üzerinde SUCCESS | Bütün yerel testler, gerçek model/medya ve ürün kabulü anlamına gelmez |
| LAB `main` Actions | Run `42170532090`: SUCCESS, tam `5eab58ea…` üzerinde | Synthetic CORE-02 doğrulaması; gerçek tek video kabulü değil |
| B-first hosted tool-identity | Run `42339608944`, commit `54b8f945…`: FAILURE | Güvenilir FFmpeg/FFprobe binary hash çifti elde edilmiş değil |
| 11 Kasım yerel onarım commit'i | `28121ef3b8e134b32eb3f80015397d7a7c541407`: Canonical GitHub commit sorgusu 422 “No commit found” | Yalnızca eski Codex'in yerel raporudur; remote/PR olarak mevcut olduğu ileri sürülemez |

İncelenen canlı kaynaklar: `AGENTS.md`; `docs/INDEX.md`; dört temel `docs/project` handoff/protokol dosyası; `12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md`; `.orchestration/remaining-work/atlas/{atlas,progress,contract-registry}.json`; `CONTROLLER_START_HERE.md`; iki depo `main` ref'leri; PR listeleri ve seçili Actions sonuçları. İlk yeni oturum **yeniden güncel ref sorgusu** yapmalı; bu SHA'ları gelecekte değişmez saymamalıdır.

**Önemli tarih ayrımı:** Canonical `01_CURRENT_STATE_AND_HANDOFF.md` ve `02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` içinde daha eski tarihli üst üste eklenmiş “NEXT” notları bulunuyor. Bunları canlı görev kabul etme. Dated 11 Kasım handoff'u daha yakın bağlamdır, fakat o da current main'in veya gerçek testin yerini tutmaz.

## 4. Mevcut ürün delili: dört Gate ve Atlas

### Gate 0 — Diagnostic retrieval
Deterministik envanter/provenans, sentetik retrieval altyapısı, D-1/D-2 hazırlık kodu ve sentetik CI kanıtı var. Ancak gerçek izinli eval corpus, 24 pozitif + 8 absent + 8 development sorgusunun editör kaynaklı dondurulması, bağımsız insan etiketleme, gerçek semantic-vs-metadata ölçümü ve Gate 0 sonuç kararı **tamamlanmış değil**. D-3 gerçek kaynak kapısı açık değil. Sentetik hazırlık ≠ bilimsel Gate 0 PASS.

### Gate 1 — Representation/capability
Temel temsil/sözleşme/sentetik benchmark hazırlıkları bulunuyor. Gerçek yerel model kabulü, kontrollü üç-arm benchmark, objektif model seçimi ve Gate 1 bilimsel sonucu **NOT_OBSERVED / PENDING**. Model tercihi zorla sabitlenmemeli.

### Gate 2 — Reliability/scale
Sentetik workload, restart/recovery ve raporlama/ölçüm scaffolding'i var. **Gerçek ölçek iş yükü, ölçülen teknik darboğazlar ve buna dayalı kalıcı altyapı kararı** yok. Gerçek scale kanıtını sentetik testle ikame etme; queue/vector/cloud hizmeti sırf gelecekte gerekebilir diye inşa etme.

### Gate 3 — Editing/render/QC
Kaynak-native refinement, insan karar sınırı, sürümlü kurgu planı, sentetik render ve QC prototipinin çeşitli doğrulanmış parçaları mevcut. Tarihsel kabul edilen **synthetic functional prototype** gerçek prodüksiyon veya Owner editoryal kararı değildir. Gerçek video edit/export ve Gate 3 production sign-off yetkisi yok.

### Remaining Work Execution Atlas — yalnızca tarihli scheduler/evidence kaydı
`.orchestration/remaining-work/atlas/atlas.json` şu anda 33 H3 task içeriyor: **20 VERIFIED, 2 READY, 1 VERIFY_READY, 10 PLANNED**; top-level H0 `BUILDING`. `progress.json` (2026-10-21 tarihiyle dondurulmuş) `build_green_weight=67`, `verified_weight=64`, `ready_weight=7`, `planned_or_blocked_weight=26` bildiriyor.

Örnek kalan H3 durumları (tam listeyi canlı Atlas'tan oku):
- `H3-A03 READY`; A04–A07 `PLANNED`.
- `H3-B04 VERIFY_READY`; `H3-B05 READY`.
- `H3-C05 PLANNED`, yakın dönemde benimsenmiş C05 v1.0.2 sözleşmesi olsa da ürün uygulaması kapanmamış.
- `H3-D02`, `H3-D05` ve `H3-G01/G02/G03` `PLANNED`.
- `H3-E01…E05` ve `H3-F01…F03` Atlas'ta `VERIFIED`.

**Karar sınırı:** Atlas tarihli aday durumları, kaynağın Canonical main'e entegre olduğunu veya gerçek model/medya ürün kabulü olduğunu otomatik kanıtlamaz. “33 task'ın geri kalanı = kalan bütün ürün işi” şeklinde hesap yapma. WBS, gerçek kod, PR geçmişi, frozen contracts ve Owner'ın seçtiği yakın bitiş çizgisini uzlaştır.

## 5. Son gerçek geliştirme devam noktası — 11 Kasım bulguları

Aşağıdaki üç konu birbirinden bağımsız; hepsi önemlidir ancak tek bir düzensiz commit'e yığılmamalı.

**T — Gate-0/Gate-2 test izolasyonu.** 11 Kasım Codex raporunda aynı temiz çalışma koşullarında baseline 4.354 collected / 4.336 pass / 7 fail, yerel `28121ef…` adayı 4.355 collected / 4.343 pass / 1 fail. Bu rakamlar **CODEX_REPORTED**, bu oturumda yeniden yürütülmedi. İlk aday iki Gate-0/2 testindeki izolasyon kusurlarını iyileştirmiş olabilir, ancak dört dosyalık bütün commit tam testte yeşil değil ve **GitHub'da yayımlı değil**. En küçük uygulanabilir aday: yalnızca `tests/gate0/unit/test_authorized_local_d1_model_seam.py` ve `tests/gate2/integration/test_synthetic_run_execution.py` değişikliklerini güncel temiz Canonical base'e ayrı seçici çıkarım, tam karşılaştırmalı test, exact-SHA review ve CI ile değerlendir. Atlas dosyasını bu test onarımına ekleme.

**S — Owner source-grant ve verifier/QC producer trust.** `real_source_service.py` bir yapılandırılmış Mapping ve eşleşen yeniden hesaplanabilir digest'i kabul edebilir; bu bir Owner imzası değildir. Mevcut main'de `real_preview_receipt.py` zaten PASS/attempt/artifact digest bağlarını kontrol ediyor. Yapısal doğrulama, byte bütünlüğü ve gerçek üretici/Owner otantisitesi ayrı konular. Trust threat model'i ve doğrulama kökü için Superpowers brainstorming/Owner kararını gerektirir; bir dataclass tipi veya self-consistent checksum'ı otomatik kriptografik yetki sayma.

**A — H3-C05 Atlas consumed-contract uyuşmazlığı.** Main Atlas'ta `H3-C05=PLANNED`; yerel `28121ef` adayının `DIRTY_BY_CONTRACT_DELTA` değişikliği bir eski Gate-0 Atlas testinde yeni hata yarattı. Kabul edilmiş C05 v1.0.2 Core ile tüketilen canlı source fingerprint'leri ve gerçek Atlas durum sözlüğü uzlaştırılmalı. Semantik karar: henüz yazılmamış PLANNED düğüm, stale-contract notuyla mı korunacak, yoksa `DIRTY_BY_CONTRACT_DELTA` durumuna geçebiliyor mu? **Testi yeşile döndürmek için kör durum değişikliği yapma.** H3-B05 READY, H3-E02 VERIFIED, registry/progress bağımsız kanıt olmadan değiştirilmez.

**B-first A2 tool-identity preflight — ayrı blocker.** Canonical design branch `54b8f945…`, GitHub run `42339608944`: hosted guard geçti ama local tool metadata validation reddetti, FFmpeg/FFprobe güvenilir hash çifti yok. `A2_BLOCKED_TOOL_IDENTITY`, A3 NOT_RUN; gerçek strict analyze-local gözlenmedi. Asıl hata kökeni `ROOT_CAUSE_NOT_OBSERVED`. Yeni hosted rerun/fixture issuance için yeni dar Owner yetkisi gerekir. Bu sorun 11 Kasım test izolasyon düzeltmesiyle aynı değildir.

## 6. CORE CLI kaynak kapatma ve seçici entegrasyon

İki-depo yöntemi tarihen şöyledir:
`Google AI Studio/LAB sentetik kaynak üretimi → bağımsız Codex/Python 3.11+3.14/FFmpeg sentetik doğrulama → gerekli ve sözleşmeye uygun blob/testlerin Canonical feature branch'e seçici alınması → exact-SHA review, hosted CI, izinli kontrollü main entegrasyonu → açıkça izinli tek gerçek yerel-video ürün kabulü`.

Mevcut GitHub aday örnekleri:
- Canonical CORE-01 stream/provenance `261319d4ac7f3c2ac80b67a59baea13bba73bfed`.
- Canonical CORE-02 synthetic analyze-local `520ab543c7eb765ce1cba989742dde3abd4bbf4e`.
- Report V1 digest düzeltmesi `215ec88270a2437a746fbab1f4842b83ee11c512`.
- B-first occurrence/fixture düzeltmesi `cac74495d80d9eaa144a12e9aa67eba78ba2f062`.
- LAB `main@5eab58ea…` sentetik CORE-02 başarı kanıtı.

Bunlar Canonical `main`de aynı paket halinde bulunduğu anlamına gelmez. **LAB'ı toptan merge etme**. Kod/kapsam/diff karşılaştırmalı seçici entegrasyon için ayrı izinli milestone gerekir.

Özellikle legacy CORE-01 interval +1 s davranışının, ölçülmemiş semantik POINT'i kesin edit interval'ine dönüştürmemesini koru. VFR için `seconds × nominal FPS` kullanma.

## 7. Kalan ürün parçalarının aday listesi — henüz onaylı uygulama DAG'ı değil

Yeni ChatGPT, **ilk turda read-only** olarak bu alanları güncel kod/test/PR/kontratlara bağlayarak gerçek eksikleri belirlemeli:

| Öncelik adayı | Blok | İlk sorulacak teknik doğrulama |
| --- | --- | --- |
| P0 | CORE CLI tek-video/query-driven ürün kapanışı | Canonical main hangi kaynak/testlerle zaten çalışıyor; LAB/candidate hangi eksik kodu getiriyor? |
| P0 | source identity, stream, PTS/timebase, model/semantic REPORT V1 doğruluğu | Sentetik yeşil ile gerçek çıkarım arasındaki somut boşluk nerede? |
| P0 | GitHub adaylarının seçici entegrasyon hazırlığı | Hangi PR/commit mevcut main'e göre yeni; hangisi eski/çakışan? |
| P0 | Güvenilir araç/fixture ve kaynak yetkilendirmesi | A2 preflight, authenticity/trust root ve gerekli Owner izinleri nasıl ayrılıyor? |
| P1 | Gate-0/2 test izolasyon onarımı + C05 durum kararı | İki test dosyası ile Atlas sözleşme kararı ayrı kapatılabilir mi? |
| P1 | Çok-kaynaklı discovery ve retrieval seam | B04/B05/C05 gerçek main kodu, 33-node Atlas ve kabul edilen contracts hangi durumda? |
| P1/P2 | Gate-3 preview/edit/QC zincirinin ürünle birleşimi | Sentetik G3 çalışması gerçekte hangi interface eksiklerini bırakıyor? |
| Sonraki ayrı bilimsel/operasyonel fazlar | Gerçek Gate-0 evaluation, Gate-1 benchmark, Gate-2 scale, Gate-3 real render/production | Hangi Owner verisi/yetki/kanıt eşiği olmadan yürütülemez? |

Sıralama **hipotezdir**. Önce main'e göre delta ve Owner'ın yakın ürün tanımı ile uzlaştır. Sırf “tek Teamwork çalışması” hedefi için doğrulanmamış, bağımlı veya yetkisiz işleri READY yapma.

## 8. Google Antigravity Teamwork — doğrulanmış çalışma biçimi ve sınır

Resmî güncel belgelendirme: https://antigravity.google/docs/teamwork/ . Teamwork büyük yazılım çalışmalarını bölümleyebilir, bağımsız araştırma/uygulama/eleştiri/audit katmanları kullanabilir, görevleri milestone olarak izler.

**İki faz:**
1. **Scoping interview / prompt crafting:** Teamwork gereksinimleri ve bağımsız acceptance kriterlerini sorar, incelenebilir prompt artifact üretir. Owner bu planı açıkça onaylar.
2. **Approved autonomous execution:** Onaylı kapsam Project Orchestrator/Workers/Critic/Challenger/Auditor/Sentinel/Success Auditor akışına devredilir. Bu, ürün doğruluğunu otomatik garanti etmez; gerçek Git/diff/test/CI ve gerekiyorsa gerçek çalışma delili aranır.

Resmî belgede varsayılan dedicated workspace `~/teamwork_projects/{PROJECT_NAME}` ve ajan scratch dizinleri anlatılıyor; **bunların kendiliğinden izole Git branch'i oluşturduğu garantisi verilmez**. Teamwork'e verilen sonraki prompt açıkça “Canonical main'de yazma yok; exact Canonical base SHA'dan açılan yetkili feature/integration branch; tüm yazan işçiler izole çalışma alanlarında, exclusive file ownership; yalnız kontrollü PR ile main'e öneri” koşulunu koymalıdır. Gerçek uygulamanın bunu sağlayabildiği çalışma başlamadan doğrulanmalıdır. Mevcut local dirty checkout kullanılmaz.

Teamwork komutu resmî güncel sayfada `/teamwork`; bazı eski sürüm/dokümanlarda `/teamwork-preview` görülür. Yeni ChatGPT kullanıcının kurulu Antigravity sürümü ve gördüğü komutu kontrol etmeden yanlış komutta ısrar etmesin.

**Kampanya envanteri (hafif, yalnız şeffaflık):** campaign-id, parent task/milestone, created branch/ref, exact isolated work directory, writer owner, base/head SHA, PR bağlantısı, final disposition. Başlangıçta/sonunda bildirilmesi yeterli; **yeni genel sistem/daemon/skill/temizlik altyapısı inşa edilmesin**.

**Kritik:** Teamwork'ün kendi workspace politikası VIP'nin imza/source/media/PTS/Owner sınırlarını değiştirmez. Takım halinde çalışmak kaynak yetkisi yaratmaz. Kullanıcı onayı gerekmedikçe dış sağlayıcı, model indirme, protected archive, gerçek medya okuma/render ve prodüksiyon yok. Sentetik testlerle mümkün olan işleri toplu ve paralel yürüt, gerçek kabulü yetki/kanıt sınırında beklet.

## 9. Superpowers ve Six-Cycle — bundan sonraki yönlendirme

Kaynak: https://github.com/obra/superpowers . Tetiklenen becerileri kullan, ritüel hâline getirme:

- **brainstorming:** yeni Teamwork çalışma tasarımı, kapsam, neden, alternatifler, reddedilenler; **Owner tasarım onayı önce**.
- **writing-plans:** onaylı kapsamı somut milestonelar, dosya sahipliği, bağımlılıklar, test/kabul ölçütleri ve yürütme iznine çevirme.
- **using-git-worktrees:** yalnız gerçek izolasyon gerekiyorsa, Teamwork'ün kullandığı yerel mekanizma ile uyumlu biçimde.
- **dispatching-parallel-agents:** gerçekten bağımsız ve yetkili görevler için; maksimum ajan sayısı başlı başına hedef değil.
- **test-driven-development:** değişen ürün davranışında anlamlı RED→GREEN.
- **systematic-debugging:** beklenmeyen bug/test/CI hatasında önce kanıt ve kök neden.
- **requesting-code-review / receiving-code-review:** PR ve review kapıları; kör kabul yok.
- **verification-before-completion:** tüm başarı iddialarında exact test/log/SHA ve güncel bağımsız kanıt.

Superpowers'ın Antigravity'de gerçekten kurulu/erişilebilir olduğunu önce denetle. Kurulu değilse “çalıştırdım” iddiası kurma; resmî yöntemi planlamada açıkça uygula ve kurulum ihtiyacını ayrı bildir. Hangi skill'in neden tetiklendiğini kısaca belirt.

**Six-Cycle Iterative Refinement — altı kümülatif geçiş:**
1. **Evidence/scope:** canlı iki-repo kanıtı, Owner'ın kısa ve uzun ürün bitiş çizgisi.
2. **Gap/authority/dependency:** gerçek eksikler, aynı işi tekrar etmeme, özel yetki sınırları.
3. **Alternatives:** tek Teamwork kampanyası, aşamalı kritik yol, reddedilen teknoloji/işler ve reconsideration triggers.
4. **Executable design:** görev/DAG, exclusive ownership, branches/workspaces, kaynak ve kabul testleri.
5. **Adversarial critique:** yanlış pozitif PASS, contract drift, synthetic/authentic karışması, güven kökeni, zaman/PTS ve başarısız yürütme senaryoları.
6. **Independent verification:** Owner prompt/planı, yetki sınırları, PR CI, geçiş şartları ve final acceptance delilleri.

Bu altı geçiş aynı kapsamı altı kez yeniden yazmak değildir; **her tur önceki kararı daraltır, yanlış varsayımı düzeltir ve kanıtı güçlendirir**. Handoff'un bu aşamada uygulanması yalnızca doküman incelemesidir, gerçek ürün testleri veya Teamwork execution değildir.

## 10. Yeni ChatGPT'nin ilk cevabı ve sonraki izin kapısı

**İLK TURDA ŞU ÇIKTIYI VER:**
1. İki Canonical/LAB main SHA'sı, mevcut açık PR ve ilgili CI sonucu (yeniden canlı kontrol).
2. Ürünün ne yapmasının beklendiği ve yakın ürün bitiş tanımı.
3. Bugüne kadar gerçek olarak geliştirilmiş/doğrulanmış ile kod adayı/NOT_OBSERVED ayrımı.
4. Kalan ana ürün bloklarının kısa, önceliklendirilmiş ve kaynak destekli tablosu; blokların bir kısmı sadece Owner/gerçek kaynak iznine bağımlı mı?
5. Sadece en kısa dependency-safe tamamlanma stratejisi ve Teamwork'e hangilerinin birlikte verilebileceği konusunda **tasarım ön hipotezi**.
6. **DUR:** “Projeyi bu şekilde anladım; sonraki aşamaya geçmemi söylediğinde Teamwork tasarımına başlayacağım.” de. Henüz Teamwork promptu yazma, soru yağdırma, execution başlatma veya main'i değiştirme.

**OWNER “SONRAKİ AŞAMA” DEDİĞİNDE:**
- Brainstorming ile gerçek hedefi/alternatifleri netleştir; kullanıcıdan bilineni tekrar isteme.
- Approved design sonrası writing-plans; Six-Cycle ile bağımsız risk/uygunluk denetimi.
- Sonra tek yüksek kaliteli, kopyalanabilir Teamwork başlangıç promptu hazırla: gerçek repo, pinned base, görev blokları, bağımlılıklar, sınırlar, isolated branch/workspaces, test ve kabul kriterleri, plan-approval checkpoint, progress artifacts.
- Teamwork'ün Owner'a yönelttiği kapsam sorularını kullanıcı yeni ChatGPT'ye getirebilir. Her soruda proje kanıtlarını kullanarak önerilen kısa yanıtlar ver; Owner adına bilinmeyen izinleri icat etme.
- Teamwork kendi planını sunduktan sonra kullanıcı onayı ve exact GitHub/source/test doğrulaması yapılmadan başlamasına izin verme.

## 11. Mutlak ürün ve yetki sınırları

- Kaynak medya immutable varsayılır; path/filename/provider/vector ID canonical content identity değildir.
- Assertion evidence sınıfları yalnızca: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`. `NOT_OBSERVED` altıncı sınıf değil, durum belirtecidir.
- Semantik pozisyon kurgu için exact PTS/frame değildir; VFR için nominal FPS ile saniye çarpılmaz. Source stream, occurrence/revision, rational timebase ve measured PTS korunur.
- İnsan editoryal kararları model/ranker/QC kararlarıyla yer değiştirmez.
- Geçerli Owner izni olmayan gerçek/protected media erişimi, model download/inference, dış sağlayıcı/cloud, real render/edit/export, Gate promotion veya production yok.
- Gerçekleşmemiş commit, PR, CI, test, review, rebase, entegrasyon, gerçek inference veya Owner grant sonucu uydurulmaz.
- Canonical main'e doğrudan yazma yok. Ayrı yetkili review/PR entegrasyonu gerekir.
- Yönetim tarihini veya frozen rejected-alternative kararlarını overwrite etme. LAB geçmişini Canonical'a toptan taşıma.
- Gerekçesiz yeni servis/scheduler/UI/model veya fazla agent yaratma. Amaç **çalışan ürünün tamamlanmasıdır**.

## 12. Doğrudan okunacak kaynaklar

**Bu belgeden sonra canlı oku:**
- Canonical: https://github.com/Centaurioun/video-intelligence-pipeline
- LAB: https://github.com/Centaurioun/video-intelligence-pipeline-2
- Canonical AGENTS: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/AGENTS.md
- Current handoff: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/01_CURRENT_STATE_AND_HANDOFF.md
- Orchestration handoff: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md
- Maintenance protocol: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/STATE_MAINTENANCE_PROTOCOL.md
- Four Gate WBS: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md
- Atlas: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/.orchestration/remaining-work/atlas/atlas.json
- 11 Kasım kapsamlı kaynak handoff (tarihli, okunacak): https://github.com/Centaurioun/video-intelligence-pipeline/blob/b56b4f3b3729b7a0aa8353778618a25a53baf8c1/docs/project/2026-11-11_CHATGPT_HANDOFF_CODE_REVIEW_MAIN_RECONCILIATION.md
- LAB CORE closure handoff: https://github.com/Centaurioun/video-intelligence-pipeline-2/blob/5eab58ea2a5424424cb95f2690654b91395425df/docs/project/2026-11-06_CHATGPT_HANDOFF_CORE_CLI_PRODUCT_CLOSURE.md
- Canonical main synthetic Actions: https://github.com/Centaurioun/video-intelligence-pipeline/actions/runs/42113730540
- LAB CORE-02 synthetic Actions: https://github.com/Centaurioun/video-intelligence-pipeline-2/actions/runs/42170532090
- B-first failed preflight: https://github.com/Centaurioun/video-intelligence-pipeline/actions/runs/42339608944
- Antigravity Teamwork resmî: https://antigravity.google/docs/teamwork/
- Superpowers: https://github.com/obra/superpowers

## 13. Bu handoff'un Six-Cycle belge denetimi

| Geçiş | Belgesel kontrol | Sonuç/sınır |
| --- | --- | --- |
| 1 | Canonical/LAB canlı `main`, PR, Actions, gerçek tarihli handoff | VERIFIED (GitHub 13 Kasım kontrolü) |
| 2 | Yakın CORE CLI ürünü ile uzun dönem dört-Gate ve Atlas statülerinin ayrımı | Tutarlı kavramsal ayrım; bütün kodun entegre olduğu iddia edilmedi |
| 3 | 11 Kasım yerel commit ve gerçek runtime kanıtı | GitHub'da bulunmayan commit `NOT_OBSERVED_REMOTE`; gerçek kabul `NOT_VERIFIED` |
| 4 | Trust root, PTS, medya, Gate ve main güvenlik sınırları | Dokümanda açık; hiçbir operasyonel yetki türetilmedi |
| 5 | Aşama-I ANLAMA / Aşama-II TEAMWORK için uygun sıralama | Önce anlama, sonra Owner tasarım onayı, sonra plan/prompt/onay |
| 6 | Yeni oturum usability ve iç tutarlılık | Doğrudan kaynaklar, kararlar, bekleme noktası ve doğrulama talimatı sağlandı; bağımsız yürütücü/code reviewer tarafından henüz denetlenmedi |

**Nihai durum:** `READY_FOR_FRESH_CHAT_READ_ONLY_RECONCILIATION`.  
**Bu belge `PRODUCT_COMPLETE`, `TEAMWORK_PLAN_APPROVED` veya `EXECUTION_AUTHORIZED` anlamına gelmez.**
