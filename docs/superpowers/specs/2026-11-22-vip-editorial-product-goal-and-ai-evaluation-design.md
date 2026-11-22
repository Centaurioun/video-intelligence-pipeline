# VIP — Owner Product Goal & AI-Assisted Evaluation: Birleşik Nihai Tasarım ve Altı Döngülü İnceleme

> **Owner decision recorded 2026-11-22 — PRODUCT DIRECTION APPROVED; DOCS-ONLY ADOPTION AUTHORIZED.**
> The original design below is preserved as the approved starting point, including its pre-approval history. Owner confirmed the local-first, multi-source, human-editable Reels objective and the proposed 5 ChatGPT + 5 Gemini blind-repeat evaluation direction, with disagreement, uncertainty, high-impact and random consensus audit routing. The authorization here is **only** to reconcile documentation through a reviewable branch and draft PR. It does **not** approve new evaluator code, AI/browser/provider calls, media processing, upload/egress, model work, rendering, export, Gate promotion, or merging into `main`.
> Frozen `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md` and its historical results remain unchanged; `GOLD_ACCEPTED=false`. The operational 5+5 method is a **prospective design**, not a completed experiment or a human-gold substitute. See `docs/decisions/ADR-0004-owner-reels-outcome-and-ai-assisted-review.md` for the scoped decision.


**Tarih:** 2026-11-22  
**Sürüm:** v1.0 — `DRAFT_FOR_OWNER_REVIEW`  
**Kaynak gerçeklik:** `Centaurioun/video-intelligence-pipeline`, doğrulanan `main@8fc4569b95ed4cde7e30111176806c9722531c4a` (18 Kasım 2026).  
**Belge türü:** Owner'ın önceki ve bu görüşmedeki açık ürün hedeflerinin yeniden ifade edilmesi; doğrulanmış repo durumuyla eşleştirilmiş brainstorming tasarımı.  
**Yetki sınırı:** Bu belge repo değişikliği, model çıkarımı/eğitimi, korunmuş/gerçek arşiv işlemesi, bulut veri aktarımı, edit/export, Gate promotion, commit, merge veya üretim çalıştırma izni **vermez**. Bu görüşmede `main` değiştirilmemiştir.

## 0. Kısa karar

**VIP'nin nihai başarısı:** Yaklaşık 400 saatlik dans/bale/gösteri arşivini kullanıcıya görünmeyen, yerel-öncelikli ve kaynak-kimliği korunmuş bir indeks hâline getirip doğal dildeki Reels isteğinden farklı kaynak videolarda ilgili anları bulan; uygun kaynak bağlamını koruyan; birden fazla, gerçekten farklı, gereğinden dar kesilmemiş, düzenlenebilir kurgu taslağı öneren; bunları kullanıcı tarafından seçilecek kurgu iş akışına hazırlayan; nihai editoryal karar, son düzeltme, yayın ve hak kontrolünü **insanda** bırakan asistan.

**Değerlendirme yaklaşımı:** Owner'ın yüzlerce kareyi tek tek etiketlemesi varsayılan operasyon olmamalı. Önceden dondurulmuş aynı değerlendirme paketini, farklı kör oturumlarda **5 ChatGPT + 5 Gemini** değerlendirir; lokalde sonuçlar karşılaştırılır. Model-aile-içi tutarlılık, aileler-arası uzlaşma, ayrışma, kararsızlık ve eksiklik kaydedilir. Anlaşmazlıklar ve **uyuşma havuzundan rastgele denetim örnekleri** insana yönlendirilir. Bu, `AI_CONSENSUS_PROVISIONAL` üretir; tek başına `HUMAN_GOLD_ACCEPTED` değildir. Mevcut 177 satırlık insan işi ürünün tüm geliştirmeleri için blokaj sayılmaz.

**Önerilen bir sonraki repoya yazma yöntemi:** Kullanıcının sonraki turdaki açık talebini takiben, `main`'den izole dalda, kapsamı belgelerle sınırlı, denetlenebilir **draft PR**; bağımsız diff/atıf denetimi ve insan merge kararı. Doğrudan protected `main`'e yazma önerilmez.

---

## 1. Kaynakların kapsamı ve gerçeklik ayrımı

### 1.1 Owner tarafından bu konuşmada açıkça belirtilen gereksinimler (`OWNER_CONFIRMED`)

- Ürün amacı: 400 saatlik arşivin indekslenmesi, farklı videolardan uygun anların bulunması, doğal dilde ChatGPT/Codex üzerinden talimat verilmesi, birden fazla **düzenlenebilir Instagram Reels taslağı** üretilmesi; manuel kurgu yükünün azaltılması.
- Yaklaşık 30/45/60 saniyelik istekler hedef sürelerdir; taslak, insanın kesip düzenleyebilmesi için **bilinçli şekilde daha geniş materyal** içerebilir. Örneğin 30 saniye istenince 30 saniyeye tam sıkıştırılmış kusursuz bir videonun zorunlu olması istenmiyor.
- Klipler mümkünse farklı kaynak videolardan gelir; tek uzun videodan otomatik kolaj yeterli değil. Birden çok (ör. 5–10) yaratıcı alternatif istenir; alternatif sayısı kullanıcı tercihi ve kaynak uygunluğuna bağlıdır.
- Orijinal kaynaklar korunur; uygun anların nerede olduğu ve çevresindeki bağlam bulunur; kesin in/out kesimleri semantik zaman tahmininden türetilmez.
- Son kurgu, müzik, geçişler, kırpma ve yayın **insanın kontrolündedir**. Program içindeki proje/timeline açılabilir ve yeniden düzenlenebilir olmalıdır. Hedef NLE/program (Hyperframes, Premiere vb.) henüz teknik olarak doğrulanmış/adopte edilmiş değil.
- İndeksleme ve etiketleme ürün hedefine hizmet eder; kendi başına sonsuz puanlama projesine dönüşmez.
- Owner yalnız gerekli çelişki, karar, ara sıra doğrulama ve son editörlükte devreye girmek istiyor. Owner'ın müdahalesi operasyonel gecikme doğurabileceğinden otomatik olanlar önceden tamamlanmalı; fakat insan tamamen dışlanmamalı.
- 5+5 oturum önerisi **10 bağımsız insan uzman** iddiası değildir. Tek model ailesinin farklı oturumlarda değişken karar verip vermediğini ve iki model ailesinin nasıl ayrıştığını görme amacıdır. Fazla tekrar, otomatik olarak daha fazla doğruluk demek değildir ama ölçülebilir *karar-kararlılığı verisi* sağlar.
- Yalnız anlaşmazlıkların değil, uzlaşılan örneklerin **rastgele bir bölümünün de insan tarafından** kontrol edilmesi isteniyor.
- Geniş yaş aralıklarındaki bale öğrencileri için 'çocuklar' sözcüğü kullanıcı dili olarak kullanılabiliyor; teknik değerlendirme sırf sözcüğe bakıp kesin yaş çıkarsamamalı.
- Kullanıcı arşivin mevcut sosyal medya kullanımı için gerekli izin/onayların bulunduğunu beyan etti. Bu beyan üçüncü taraf bulut-AI işleme kapsamı veya her gelecekteki aktarım için otomatik mutlak yetki sayılmaz; ayrı veri aktarımı değerlendirmesi korunur.

### 1.2 Repo tarafından doğrulanan teknik ve tarihsel kanıt (`VERIFIED_REPO`, ilgili sınırlarla)

- İlk rapor `Video_Intelligence_Pipeline_Raporu_v1.0.md` (7 Eylül 2026) başlığında otomatik Reel üretimini anıyor; çok kaynaklı klip, Reel planner, OTIO/Premiere, müzik ve QC fikri başlangıç vizyonunda var.
- `PRODUCT.md`, henüz Owner-approved olmayan tasarım bağlamı olarak, odağı kanıtlı retrieval/editorial handoff'a daraltıyor ve otonom reel generator'ı kapsam dışı ifade ediyor. Bu, Owner'ın daha açık üst-seviye hedefiyle **doküman uyumsuzluğu**; otomatik olarak frozen mimari kararı geçersiz kılmıyor.
- `docs/project/00_PROJECT_CHARTER.md`, local-first/seçici hybrid, source-native PTS/timebase, immutable source, insan editoryal kararı, Gate 0–3 temellerini koruyor.
- `docs/agent-runs/vip-retrieval-quality-01/RESULTS_SUMMARY.md`: tek kabul edilmiş generation için 59 thumbnail × 3 intent = 177 *AI-only* geçici karar; iki bağımsız insan değerlendiricili frozen protokolün kabulü hâlâ PENDING. 12 sorgu üretildi; insan onaylı retrieval kalite iddiası yok.
- `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md`: frozen değerlendirme iki bağımsız değerlendirme, üçüncü anlaşmazlık çözümü, strict ve broad relevance, körlük, kaynak/generation identity, tamamlanmamış havuz, hiç pozitif bulunmaması durumunda metrik semantiği gerektiriyor. Geçmişi yeniden yazma.
- `docs/experiments/video-retrieval-evidence/2026-11-15-three-track/04_COMPARATIVE_EVIDENCE_MATRIX.md`: SigLIP2 Base tek-video deneyinde sahne/stüdyo sorgu karışması ve bazı yanlış sıralamalar; 4,5 saniyelik örnekleme; otomatik olarak tüm arşive genelleme iddiası yok.
- Çoklu kaynak identity/query ve bazı edit plan/preview/QC zinciri **sentetik oluşturulmuş fixture** ortamında sınandı; gerçek arşivden NLE'ye birden fazla tamamlanmış Reel varyantının uçtan uca kabul edilmiş gerçek-media çalışması `NOT_OBSERVED`.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` ve `docs/INDEX.md` güncel merge'lerle tamamen senkron değil; 14 PR sonrası state reconciliation gerekiyor. Açık, birleşmemiş handoff PR #305 ayrıca değerlendirilmelidir.

### 1.3 Değiştirilemeyen/korunacak ilkeler

Beş evidence class: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` yalnız durumdur. Source bytes immutable. Semantik/provider timestamps edit-boundary değildir; VFR için nominal FPS ile `seconds × fps` kestirimi yasak. Human decision ve production/export authority ayrıdır. Dondurulmuş, hakemli geçmiş deney protokolünün sonuçları/hataları değiştirilmez; yeni deney yeni versiyon/digest alır. Korunmuş medya, egress, provider/model inference, download, prod export, Gate promotion için açık yetki gerekir.

---

## 2. Ürün iş akışı ve tamamlanma ölçütü

### 2.1 Hedef kullanıcı yolculuğu

1. **Envanter/kaynak:** Kaynak, occurrence, revision, hash, hak ve metadata kayıtları. Kaynak isimleri, kopyaları, ilişkileri korunur; otomatik silme yok.
2. **Zamana bağlı indeks:** Kaynak-native PTS/timebase ile alınmış örnek kareler, gerekiyorsa teknik pencereler ve bunların model sürümlü embedding'leri. Genel video metadata ile per-frame/per-window gözlemler ayrı tutulur.
3. **Sorgu:** Kullanıcı Türkçe veya başka bir dilde '30 saniyelik çocukların bale provasından beş farklı Reels taslağı' der. Sistem sorgu, amaç, kaynak çeşitliliği ve süre tercihini kaydeder.
4. **Retrieval:** Görsel, uygun durumlarda izinli audio/transcript/metadata bileşenleri ve kaynak özgünlüğü; her sinyal ayrı identity, score ve ölçüm belirsizliği taşır. Birden fazla sinyali birleştirme (fusion/rerank) ancak değerlendirmeyle gerekçelendirilirse uygulanır; mevcut SigLIP2 cosine tek sinyaldir.
5. **Aday anlar:** Hangi kaynağın hangi yaklaşık bölümünde hedef var? Aynı karelerin tekrarlı dönmesi yerine kaynak ve kompozisyon çeşitliliği dikkate alınabilir; bu kuralın kalitesi ölçülmelidir.
6. **Kaynak bağlamı/handles:** Aranan anın hemen önüne/arkasına ham 'context handles' eklenebilir. Örnek 30–35 saniye adayına 27–38 saniye kaynak bağlamı seçilebilir; bu yalnız **öneri**dir, kesin frame sınırı değildir. Context artırımıyla anlamsız görüntü ve fazladan kaynak okumanın bedeli ölçülmelidir.
7. **Deterministik refinement:** Gerçek klip aralıkları gerekiyorsa seçilmiş stream üzerindeki kaynak-native integer PTS/timebase/frame kanıtı ile doğrulanır. İleri/geri handles ölçülü kaynaktan belirlenir.
8. **Çoklu kurgu önerisi:** Aynı isteğe birden fazla farklı storyboard/klip sırası/uzunluk/kadraj/müzik adayı. '5 varyant' yalnız dosya adını değiştirmek değil, içerik/tempo/kompozisyon farkı olmalı; varyasyonların çeşitliliği denetlenmeli.
9. **İncelenebilir taslak:** Nonbinding proposal/manifest ve uygun yetkiyle oynatılabilir preview; insan görüp seçmeden hiçbir şey `HUMAN_ACCEPTED` veya yayınlanabilir sayılmaz. Edit proposal ile final kabul edilmiş versioned Gate-3 edit planı **farklı nesnelerdir**. NLE projesine aktarım yalnız uyumluluk/otorite doğrulanınca.
10. **Müzik:** Lisans ve sağlayıcı izni mevcut olduğunda müzik adayları temponun ve hedef platformun ihtiyaçlarına göre önerilir; genel 'royalty-free' etiketi her kullanım hakkını garanti etmez. Kullanıcı onayı olmadan ücretli satın alma, abonelik işlemi, otomatik hesap girişi veya yayın yok.
11. **İnsan final:** Kullanıcı varyantları açar, seçer, keser, klipleri birleştirir, müziği veya geçişleri değiştirir, nihai onayı verir.
12. **QC:** Kaynak referans bütünlüğü, siyah kare, teknik codec/çözünürlük, görsel/crop güvenliği, ses, telif ve editoryal kalite ayrıştırılır; ancak gerçek QC için gerçek gözlem gerekir.

### 2.2 Doğru ürün başarısı nasıl ölçülür?

- Kullanıcının doğal dil isteğinden **gerçek kaynak-atıflı ilk düzenlenebilir taslağa** kadar işleyen ve doğrulanmış süreç.
- Editörün ilk aday bulma ve ilk kaba kurgu hazırlama süresinin manuel arşiv aramasına göre farkı (aynı görev ve karşılaştırılabilir kaynaklarda ölçülür).
- Bulunan kliplerin insan tarafından tutulma/çıkarılma oranı, yeniden bulma ihtiyacı, kaynak çeşitliliği, duplicate seçimi, kaçırılan değerli anlar.
- Source/PTS/frame kanıtı ve projenin NLE'de **açılıp düzenlenebilir** olduğu gerçekten doğrulanır; gösterişli fakat düzleştirilmiş MP4 yeterli değil.
- Kullanıcı 30 saniyelik çıktı istese de daha uzun taslak alabilmeli; aşırı uzun/ilgisiz malzeme düzenleme yüküne dönüşmemeli. Fazlalık sınırı kullanıcı tarafından seçilebilir ve ileride ölçülerek önerilebilir.
- 5–10 alternatif, gerçek içerik/kompozisyon çeşitliliği sunabilmeli; aynı görüntünün yeniden sıralanmış kopyaları kabul kriterini tek başına karşılamaz.
- Test PASS, AI score ve arşiv ölçeği gerçek kullanıcı faydası ya da insan kabulü gibi sunulmamalı.

### 2.3 Kapsam dışı/anti-goals

Zorunlu otomatik Instagram paylaşımı; kullanıcının onayı olmadan nihai eser yayımlama; insanın hiç görmediği gerçek medyaya yayın izni üretme; kaynak dosyaları silme/üzerine yazma; semantik saniyeleri kesin frame gibi sunma; hiçbir ölçüm olmadan 400 saati yüksek FPS/VLM ile baştan sona işleme; model-provider seçimini erkenden kalıcı hâle getirme; bütün deneyleri bir tek birleşik 'accuracy %' sayısına indirgeme; insan gold'u AI oyuyla taklit etme.

---

## 3. Çoklu AI değerlendirme — tasarım sözleşmesi

### 3.1 Amaç ve kapsam

- `AI_ASSISTED_DIAGNOSTIC`: değerlendirmeyi otomatikleştirip retrieval, sorgu, sampling, görüntü kanıtı ve model ayrışmasını teşhis eder.
- `HUMAN_GOLD_BENCHMARK`: ayrı, açık onaylı, kör ve insan protokolüne uyan değerlendirmedir; AI-only çıktılar bunu ikame etmez.
- Aynı kare için üç ayrı intent × beş ChatGPT × beş Gemini = 1.770 **run-level karar**. Bunlar 1.770 bağımsız veri noktası değildir; yalnızca 177 aday-intent hücresinin tekrarlı değerlendirmeleridir.
- Tek videolu 177'lik çalışma gelecekteki çoklu-video örnekleri için kalıcı zorunlu bir sayı değildir. Her deneyin kendi örneklem havuzu, soruları, hedefleri ve freeze kimliği olacaktır.

### 3.2 Alternatifler ve karar

| Alternatif | Gücü | Sakınca | Tasarım kararı |
|---|---|---|---|
| A. Owner 177 kararı tek tek versin | İnsan görüşü doğrudan | Tek kişide sıkılma/gecikme, protokol bağımsızlık şartı da karşılanmayabilir | Varsayılan değil |
| B. Her aileden tek AI oturumu | Hızlı, düşük operasyon yükü | Model içi değişkenlik/anomali sınıfları görülemez | Nihai hedef değil |
| C. 5 ChatGPT + 5 Gemini kör ve kayıtlı tekrar + risk/audit yönlendirmesi | Aynı aile değişkenliği, aileler-arası fark, insan yükünü azaltma | Bağımlı oylar, olası ortak yanlışlar, browser limitleri ve aktarım riski | **Önerilen, Owner'ın ifade ettiği yön** |

### 3.3 Dondurulmuş değerlendirme paketi

Görüntüler gerçek kaynak yolları yerine tarafsız `candidate_id` ile verilir. Yerel erişim-kontrollü kaynak köprüsünde `candidate_id → source occurrence/revision, selected stream, integer PTS/timebase, thumbnail provenance` tutulur. Paket şunları içerir:

- `manifest.json`: `eval_id`, frozen config digest, sayılar, hash, sırasız/bağımsız sunum permütasyonları, kaynak kimliğini açığa çıkarmayan aday ID listesi;
- `intents.json`: I01–I03 gibi hedefler, strict/broad kuralları, negatif ve belirsiz örnek politikası; exact text ve varsa sensitivity erişim kontrollü tutulur;
- `instructions.md`: karşılaştırılabilir, kör, sadece görsel kanıta dayalı değerlendirme; lookup/ranking/diğer AI etiketleri gösterilmez;
- `response.schema.json`: her `(candidate_id, intent_id, evaluator_run_id)` için tek durum ve gerekçe;
- `images/`: güvenli, yeterli çözünürlükte **mevcut yetkili türevler**. Tarihsel 90×160 thumbnail'ları yalnız büyütmek çözünürlük kazandırmaz; daha iyi yeni çıkarımın ayrıca yetkilendirilmesi gerekir.
- İsteğe bağlı HTML yalnız paket/inceleme arayüzüdür, değerlendirme verisinin ya da orijinal kaynağın yerini tutmaz.

Paketlerin ZIP, çoklu ayrı dosya veya yerel incelenebilir sayfa olması, **altta yatan donmuş veri ve kapsamı değiştirmez**. Servis limitleri kullanıcı ortamında kısa testle doğrulanır; her sistemin her ZIP'i açtığı varsayılmaz. `file_opened` veya model onayı bütün görüntülerin gerçekten işlendiğini tek başına kanıtlamaz; bütün ID'ler cevapta bulunmalıdır.

### 3.4 AI run davranışı

- Hedef 10 çalışma: ChatGPT aile/run 1–5, Gemini aile/run 1–5. Bunlar özellikle **aynı aile içinde rastgele değişkenliği** ölçmek içindir; '10 bağımsız uzman' olarak raporlanmaz.
- Mümkün olduğu kadar aynı görüntü bytes, sorgu tanımları, rubric, görev amacı ve model konfigürasyonu. Başka model sürümü/plan otomatik seçilirse run kimliğiyle kaydedilir, aynı örneklem gibi sessizce toplanmaz.
- Oturumlar birbirinin kararlarını, AI ilk geçici etiketleri, retrieval sırasını/skorunu, outcome'u ve beklenen altın sınıfı görmemeli. Sunum sırası kör/randomize edilir; randomizasyon seed ve permütasyon kaydedilir.
- Görüntüleri görünür olmayan, eklenemeyen veya çözünürlüğü yetersiz olan model `NOT_ASSESSED` verir; bu durum ilgisiz/0 puan sayılmaz.
- Kullanıcının geniş 'çocuk' sözlüğünü model kesin yaş çıkarma baskısı olarak anlamamalı; `students`, `dancers`, `class`, `barre`, `stage` gibi görünür kategori kriterleri öne çıkarılır. Öğretmen/seyirci rolü kadrajdan çıkarılamıyorsa kesin doğrulanmış denmez.
- Yanıt JSON kontrollü: `eval_id, run_id, provider_family, model_id_if_observed, candidate_id, intent_id, grade, basis, rationale, uncertainty, image_observed, response_hash`; `grade` = `STRICT` / `BROAD_ONLY` / `IRRELEVANT` / `UNCERTAIN` / `UNJUDGED`; confidence ayrı, üreticiye ait öz-bildirimdir ve kalibre edilmiş doğruluk olasılığı değildir.
- Orijinal ham model cevapları byte-hash ile saklanır. Normalize edilen JSON dışa aktarım doğrulanır; eksik/duplicate/undeclared ID, schema drift, JSON injection ve metinsel çıktı kaçırma ya görünür hatadır ya kontrollü tekrar gerektirir. Raw response overwrite edilmez.

### 3.5 Matematik ve analiz

Her `(candidate, intent)` hücresinde `5+5` oy kümesi vardır. Aşağıdaki diagnostikler **iki aile ayrı** ve birleşik olarak raporlanır:

- Modal sınıf ve aile içi modal payı (ör. ChatGPT 4/5 strict, Gemini 5/5 strict).
- Aile içi etiket dağılımı ve entropisi/kararsızlık; tekil yanıt çeşitliliği, tutarlılığı ve cevap-eksikliği ayrı raporlanır.
- Aileler arası modal sınıfın eşleşmesi ve histogram farkı. Karşıt `5 STRICT` / `5 IRRELEVANT` kritik anomali olur.
- Sınıf derecesi farkı (STRICT vs BROAD_ONLY gibi yakınlık vs STRICT vs IRRELEVANT gibi uç ayrılık).
- Yalnız geçerli ve gözlenmiş görüntüler üzerinde hesap yapılır; `UNJUDGED` ve eksik görüntü kimlikleri paydada kaybolmaz.
- Cohen's kappa / Krippendorff alpha gibi metriklerin tekrarlı, bağımlı model-oturumları karşısındaki varsayımları açıklanmadan 'bağımsız hakem güvenilirliği' olarak sunulmaz.
- `ensemble_agreement` veya `ai_consensus` hiçbir zaman `accuracy_probability` olarak adlandırılmaz. 10/10 ortak yanlış mümkün.

**Örnek, henüz onaylı eşik olmayan routing:** iki ailede aynı sınıf en az 4/5 → `AI_CONSENSUS_PROVISIONAL` ve rastgele QC örneklemine uygun; aile modalleri çatışıyorsa veya entropi yüksekse → `NEEDS_ADJUDICATION`; belirsiz/eksik → `NOT_ASSESSED` veya `REVIEW_REQUIRED`. Eşikler pilot sonuçlar ve insan örneklem kalibrasyonu olmadan sabit ürün garantisine dönüşmez.

### 3.6 İnsan rolü ve gecikme yönetimi

- İnsan inceleme kuyruğu `priority`: (1) iki ailede yüksek ancak zıt oy, (2) iki ailede iç kararsızlık, (3) görüntü yetersizliği/semantik belirsizlik, (4) Reels bakımından yüksek etkili örnekler, (5) uyuşma havuzundan rastgele *denetim*.
- Değerlendirme **kare/intent** düzeyinde yapılır; her bir kare için üç intentin ayrı oyları olabilir. Kullanıcı arayüzünde bir kare bir kez gösterilebilir ve hedefler beraber sunulabilir; tarafa özgü mask/rank/AI oylaması kör insan ön incelemesine karışmamalıdır.
- İnsana otomatik olarak yüzlerce iş değil, önceliklendirilmiş kısa batch sunulur. İnceleme hacmi ölçümden çıkar; örn. 3, 10 veya 30 vaka olabilir, **3 olacağı garanti edilmez**. Rastgele örneklemin büyüklüğü mümkünse hedef hata yakalama gücü üzerinden belirlenir; birkaç örnekten kesin doğruluk iddiası çıkmaz.
- Owner çevrimdışı/isteksizse, operasyonel olarak **otomatik ve izinli** teşhis adımları bloke olmaz; `HUMAN_PENDING` görevleri bekler. Ama zorunlu insan Gate acceptance ve gerçek final yayın kararı **AI tarafından vekâleten kabul edilmez**.
- İnsan düzeltmesi kayıt olarak kalır ve gelecekte query/reranker/embedding fine-tuning'i değerlendirmesine destek olur. Bu, o anda otomatik training yapıldığı anlamına gelmez.
- Belgeyi kopyalayan herhangi bir agent, 'human review complete' ibaresini AI çoğunluğuna dayanarak yazamaz.

### 3.7 Sürdürülebilir değerlendirme stratejisi

- Tek 59-kare video retest, aynı görüntüler üzerinde *teşhis kararlılığı* ölçer; corpus genellemesi göstermez.
- Sonraki yetkili deneylerde farklı kaynaklar, sahne/stüdyo/karanlık/sıra dışı açı/grup/negatif örnekler; sampling 4,5 s vs 2 FPS gibi alternatifler predeclared koşullarla karşılaştırılabilir.
- Farklı videoların aynı çekim oturumu, türetilmiş kopya veya ağır örtüşmesi train/dev/test ayrımlarında tespit edilip ayrı tutulur; bilgi sızıntısı önlenir.
- Örnekleme, retrieval ve karar başarısı ayrı ölçülür: `candidate_coverage`, `rank/relevance`, `edit_utilization`. Tek bir `overall AI accuracy` yok.
- Pool incomplete veya no-positive durumunda mevcut frozen metric semantiği korunur: unjudged ≠ irrelevant; recall eksik pool'da hesaplanmaz; pozitif yoksa recall sıfır değil tanımsız.
- Gerçek insan benchmark'ı için frozen iki bağımsız değerlendirici/üçüncü adjudication kuralı ve Owner disposition geçerli kalır veya ayrı, ileriye dönük, açıkça onaylı yeni protokol üretilir; AI only sonuçlar eski protokole retroaktif olarak uydurulmaz.

### 3.8 Operasyon, bütçe ve izin

- ChatGPT ve Gemini **web sohbetleri** üzerinden dosya yükleme ile Codex/Brave/Antigravity otomasyonu teknik olarak uygulanabilir *aday*dır, bu akışın gerçek dosya yükleme/dosya erişim kanıtı `NOT_OBSERVED`. 10 session otomatik açmak, her seferinde doğru hesabı/modu/sekmeyi kullandığını göstermez.
- Her servis için küçük **sentetik** paketle smoke test: ZIP açılabiliyor mu, resimler gerçekten okunuyor mu, JSON eksiksiz mi, oturum limitleri, dosya kısıtları, egress yetkisi, başarısız upload durumları. Kullanıcının geçmişte daha büyük ZIP yükleyebildiği beyanı kayıtlıdır; statik dokümantasyon sınırı tek başına fiilî kabiliyeti kanıtlamaz.
- Browser otomasyonu UI değişimi, captcha, oturum kesintisi, yükleme hatası, rate/size/plan limitleri karşısında fail-closed; kabul edilmeyen ücretli otomatik hesap eylemi yok.
- Egress: 'sosyal medya kullanımına izin var' beyanı kaydedilir, fakat cloud-AI processing ve model sağlayıcıların hizmet koşulları/retention'ı için tam kapsamlı `ALLOW` politikası doğrulanmadan veri gönderilmez. Hassas medya, performer yolları ve özel ID'ler herkese açık Git'e koyulmaz.
- İhtiyaç varsa tamamen yerel VLM değerlendirmesi alternatif olacak; yeni model download/training yetki gerektirir. Kullanıcı local-first'i terk etmiş sayılmaz.
- Tekrar sayıları compute/zaman/bütçe ile sürümlü `evaluation budget` olmalı; 5+5 hedefi, 10 kat etkili bağımsız kanıt varsayımı değildir.

---

## 4. Erken aşama teknik değerlendirmeyle bağlantı

### 4.1 Örnekleme

- Şu anki gerçek kabul edilmiş tek kaynak indeksinde 4,5 saniyelik örnekleme, 59 aday kare var.
- Ayrı Gate-0 profilinde 4-saniyelik pencereler içinde 2 FPS hedefleri tanımlıdır; bunun tüm ürün için varsayılan olduğuna dair kanıt yok.
- Daha sık sampling kısa olayların atlanma riskini azaltabilir, ama action/motion anlamını veya ranking doğruluğunu garanti etmez. Kaynak-native PTS/timing/coverage, maliyet ve missed-event karşılaştırılmadan global yoğun sampling kararı verilmez.

### 4.2 Etiketleme ve embedding

- Video düzeyinde kaynak metadata ve kategori bağlamı, window/frame düzeyinde görsel olaylarla karıştırılmaz. Genel videonun bale olması her karesinin bale olması demek değildir.
- SigLIP2 Base görsel/metin embedding skorunu ve rank'ı verir; bu otomatik olarak per-frame sınıflandırılmış `children/barre/rehearsal` gibi tag seti üretildiği anlamına gelmez.
- Domain ontology/tag katmanı ileride retrieval ihtiyacına dayalı tasarlanabilir, mutlak doğruluk gibi verilmez; yerel embedding vektörleriyle tag kayıtlarının identity/provenance/sürümü ayrıdır.
- Audio/transcript ve görsel sinyal ağırlıkları çoklu modality olduğunda per-modality score ayrı tutulur; normalize edilmemiş farklı encoder skorlarını gelişigüzel toplama yok.
- Video modelini fine-tune/LoRA/RLHF şimdilik önerilmiyor; önce AI-assisted diagnostic, gerekçe, tarafsız kabul edilebilir human test ve küçük kanıtlı kıyas gerekiyor.

### 4.3 Önceliklendirme

Değerlendirme 'hangi ürün hatasını düzeltiyoruz?' sorusuna bağlanmalı. `sample coverage miss`, `retrieval/ranking inversion`, `query wording sensitivity`, `insufficient visual evidence`, `duplicate-source issue`, `temporal refinement issue`, `editorial nonuseful` ayrıştırılır. Özellikle eski sahne/stüdyo rank inversion vakası önceden bilinen araştırma hipotezidir; yeni sayısal başarı iddiasına dönüşmez.

---

## 5. Six-cycle iterative refinement — tasarım inceleme kaydı

| Döngü | İlk risk/varsayım | Adversarial bulgu | Tasarımdaki iyileştirme | Durum |
|---|---|---|---|---|
| 1. Product alignment | Retrieval skorlamak nihai ürün sonucudur | 177 etiket, düzenlenebilir çok kaynaklı Reels değildir; `PRODUCT.md` misalignment | Owner goal, hedef editor workflow ve time-to-editable-draft başarı kriteri ayrı | `PROPOSED`, Owner review |
| 2. Sampling/ground truth | 59 kare × 3 etiket toplam doğruluğu kanıtlar | Tek video, eksik sürekli zaman kapsamı, post-ranking AI-only | Coverage/rank/editoryal fayda ayrımı; cross-video holdout ve no-positive semantiği | `PROPOSED` |
| 3. Ensemble statistics | 5+5 bağımsız çoğunluk gerçeği bulur | Aynı aile korelasyonu, ortak yanlış ve model drift | Family içi modal/entropy + between-family; provisional consensus; blind frozen inputs | `PROPOSED` |
| 4. Human burden | Yalnız uyuşmazlıklar incelemeye gider | Tam uzlaşıda ortak yanlışlar kaçabilir | Anlaşmazlık + risk + **random audit**; owner-gated final; short queues | Owner direction preserved |
| 5. Operations/privacy | ZIP upload, provider, model dosyaları kesin erişilir; sosyal medya izni her bulut kullanımını içerir | Dosya görmeme, rate limit, sahte komplet; cloud egress ayrı | Synthetic smoke, manifest checks, restricted mapping, no egress before exact authorization | `PROPOSED` |
| 6. Change/gate integrity | AI puanı modeli kendiliğinden iyileştirir ve frozen gold'u tamamlar | Değişiklik yok, kanıt sınıfı değiştiriliyor, Gate kabulü sahte | immutable raw runs, observed root-cause → bounded plan; prospective protocol, no retrospective overwrite | `PROPOSED` |

**Altı döngünün sonucu:** Owner'ın 5+5, disagreement+random-audit ve düşük insan iş yükü tercihlerini koru; bunları AI-only teşhis/human benchmark ayrımı, ölçülebilir başarım ve source-native edit-otoritesiyle birbirine bağla. Henüz ürün kodu değiştirme.

---

## 6. Kabul kriterleri — ürün, değerlendirme ve doğrulama

### 6.1 Yalnız tasarım/doküman kabulü (bir sonraki docs-only PR)

- [ ] Owner'ın asıl amaç cümlesi `PRODUCT.md` ve yeni governing design'da açıkça yer alır, 'otonom yayın' ile 'insan düzenlemeli Reel taslağı' karıştırılmaz.
- [ ] İlk tarihsel vizyonu ve geçici ürün daralmasını kaynakla gösterir, eski belgeleri silip 'hep böyleydi' yazmaz.
- [ ] Tek video 59×3=177 AI-only, 12 sorgu ve `GOLD_ACCEPTED=false` açık kalır; iki bağımsız gerçek insan gerektiren frozen protokol başka şeymiş gibi gösterilmez.
- [ ] 5+5 tekrarın her birindeki provenance, model aileleri, egress sınırı, puanlama, anomaly, random audit, invalid/missing states ayrı tasarım gereksinimleri olarak netleşir.
- [ ] Reels taslakları, final Gate3 human decision, gerçek export ve NLE integration ayrı durumlar olarak tanımlanır.
- [ ] Kaynak PTS/timebase, provenance, never overwrite source, versioned scores ve human acceptance ilkeleri açık korunur.
- [ ] Her değişiklik source/decision linkiyle yapılır; stale handoff güncellenir ve PR #305 ile çakışma incelenir.
- [ ] Kod değişikliği, yeni model/medya işleme, provider egress, Gate promotion ve protected main'e merge yok.

### 6.2 Gelecek yeni davranışlar için test-kabul hipotezleri (henüz yetki değil)

- 10 AI oturumundan beklenen hücreler eksiksiz; bilinçli eksik/duplicate/bozuk yanıt durumlarında otomatik sessiz başarı yok.
- Frozen görüntü/rubric/intent kullanımı; hiçbir run sonucunun başka run'a sızmaması; model drift tespit edilmesi.
- '10/10 uyuşma' `AI_CONSENSUS_PROVISIONAL`; '10/10 doğru' veya `HUMAN_ACCEPTED` asla değil.
- Anlaşmazlık/risk kuyrukları ve rastgele uzlaşma kontrolü tekrar üretilebilir seed ile hesaplanır; Owner yokken otomatik teşhis devam, gerçeğe ilişkin insan kabulü bekler.
- Multi-video örneklemde source/session leakage kontrolü; coverage vs rank ayrımı; başarıyı real edit efficiency ile kıyas.
- Çok kaynaklı taslağın her placement'ı gerçek kaynağa ve ölçülmüş edit intervaline bağlı; gerçek onay sonrası açılabilir NLE projesi kendi sürümünü saklar; müzik/hak/Gate kararı olmadan otomatik yayın yok.

---

## 7. Bir sonraki turda repo dosyaları için önerilen değişiklik planı — UYGULANMADI

**Yöntem seçimi:** Fresh `main`'den izole docs-only branch → küçük, okunabilir kapsamlı diff → bağımsız review ve doğrulama → draft PR → kullanıcı değerlendirmesi/ayrı merge kararı. Canlı protected `main`'e doğrudan commit yapılmamalı. PR #305 hâlâ open/unmerged ise tarihsel handoff çakışması mutlaka incelensin; diğer PR'lar kendi kendine merge edilmesin.

| Önerilen dosya | İşlem | Neden |
|---|---|---|
| `docs/superpowers/specs/2026-11-22-vip-editorial-product-goal-and-ai-evaluation-design.md` | **Yeni, Owner tasarım spec** | Bu kararları sürümlü ve kendi başına okunabilir yapmak; kaynak, alternatif, anti-goal ve sınırlara bağlamak |
| `PRODUCT.md` | Dar kapsamlı **revizyon** | Otonom paylaşım değil, AI-assisted multi-source editable Reel proposal hedefini ve insan finalini doğru yazmak; UI platformunu zorunlu seçmemek |
| `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` | Üste tarihli **reconciliation** | 14 merge'ün güncel kanıtı, bugünkü Owner yönü, AI-only 177/real pending; önceki tarihsel kayıtları korumak |
| `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` | Minimal yeni öncelik paragrafı | Product-goal alignment, docs-only PR, ayrı prospective experiment, sonraki planın bağımlılıklarını netleştirmek |
| `docs/INDEX.md` | Güncel yönlendirme | Stale alpha-only banner'ın 'current' etkisini giderip yeni spec / current state / frozen protocol'ü ayrı göstermesi |
| `docs/decisions/...` (yeni ADR, ID tespitinden sonra) | Gerekirse yeni **prospective karar** | `D02/D24/D25` gibi geçmiş kararlar geriye dönük değiştirilmesin; Owner'ın ürün hedefi ve gelecekte proposal-vs-approved plan farkı kararlaştırılsın |
| `docs/project/00_PROJECT_CHARTER.md` | **Yalnız gerekçeli minimal ek** | Mevcut charter retrieval→edit plan→render yolunu zaten kapsıyor; gerçek misalignment kalırsa amaç cümlesini netleştir, tarihsel metni genişletmek için yeniden yazma |
| `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md` / frozen artefaktlar | **Değiştirme** | Üzerinde sonuç elde edilmiş protokole sonradan AI 5+5 uyarlaması yapma; yeni değerlendirme ayrı spec/protokol sürümünde olur |
| `AGENTS.md`, frozen `GATE_0_EXPERIMENT_CONTRACT.md`, `CANONICAL_CONTRACTS.md`, veri/servis kodu | **Bu PR'da değiştirme** | Mevcut safety/canonical contracts korunur; davranış değişimi ayrı owner-approved design + writing-plan + TDD ister |

**Uygulama disiplinleri (ileriki tur için):** `brainstorming` bu belge; Owner tasarım onayından sonra `writing-plans`; kod/değişiklik için izolasyon (`using-git-worktrees`), gerçekten bağımsız işlerde `dispatching-parallel-agents`, kaynak kod davranışı değişirse TDD, arızada systematic debugging, entegrasyon öncesi native code review, tamamlanma iddialarında fresh verification. Docs-only PR'a davranış değişikliği sokulmaz.

---

## 8. İleriye bırakılan kesin kararlar (`PENDING`, tasarımın eksikliği değil)

1. Gerçek kullanım için öncelikli NLE ve import formatı: Premiere, Hyperframes veya başka; gerçekten içeri alınabilir/proje düzenlenebilirliği test edilmeden 'destekleniyor' denemez.
2. Otomatik Reels öneri taslağının ne zaman `PROPOSAL`, ne zaman human-accepted Gate3 plan veya render/export eligible olacağına ilişkin prospective contract tasarımı.
3. ChatGPT/Gemini web tablarının dosya işleme ve güvenilir JSON dönüş pratikleri, plan limitleri, abonelik kapsamı, browser otomasyon operatörü.
4. Somut private arşiv source revision, mevcut owner permission/current egress policy, gerçek-video yeni çalışma, model inference ve veri transferi için tam scope onayı.
5. AI evaluator görüntü çözünürlüğü ve gerekli ise izinli yeni high-res türevlerin üretim yöntemi; 90×160 thumb büyütülerek sahte ayrıntı üretilmez.
6. Çoklu-video korpus seçimi, kaynak family/çekim oturumu split'i, query seti, sampling profili, editoryal fayda testleri.
7. Ensemble routing eşikleri, random-audit oranı, model aileleri / sürümleri ve maliyet sınırı; kullanıcı 5+5 hedefini seçmiş olsa bile koşullar veriyle kalibre edilmelidir.
8. Müzik lisans sağlayıcıları, ticari kullanım hakları, import workflow, akses ve onay işlemleri.
9. Gerçek kullanıcı iş yükü ve taslak kalite KPI kabul eşikleri, insan–AI zaman kıyasını mümkün kılacak adil manuel baseline.

Bu maddeler docs-only tasarım/reconciliation PR'ının hazırlanmasına **engel değildir**; ancak yeni gerçek işlem/feature yürütme izni olarak yanlış okunamaz.

---

## 9. Açık karar ve durum kayıt özeti

| ID | İçerik | Kaynak/otorite durumu |
|---|---|---|
| O-01 | Yerel-öncelikli 400 saatlik video archive → çok kaynaklı düzenlenebilir Reels önerileri | `OWNER_CONFIRMED`; ilk raporla da eşleşir |
| O-02 | Nihai kullanıcı editör, AI öneriler üretir, otomatik yayın yok | `OWNER_CONFIRMED` |
| O-03 | İstek süresi hedef, üzerinde bağlamlı draft kabul, farklı varyantlar | `OWNER_CONFIRMED` |
| O-04 | 5 ChatGPT + 5 Gemini tekrarı ile model aile içi/dışı değişkenlik ölçümü | `OWNER_CONFIRMED`; operasyon kanıtı `NOT_OBSERVED` |
| O-05 | İnsan odağı: anlaşmazlık + rastgele tutarlı kararlardan audit + kritik kararlar | `OWNER_CONFIRMED` |
| O-06 | Çocuk ifadesi geniş kullanıcı dili; katılımcı/ailelerin sosyal medya onayı var | `OWNER_DECLARED`; dışa aktarım bağlamı ayrıca değerlendirilecek |
| P-01 | Frozen 177 insan protokolünü aynen koru; AI çoğunluğu gold değil | `PROPOSED` ve mevcut canonical disiplinle uyumlu |
| P-02 | AI-only diagnostic ve human benchmark ayrı tut | `PROPOSED` |
| P-03 | Ürün taslak önerisi ile Gate3 kabul edilmiş plan ayrımı | `PROPOSED`, prospective contract gerektirebilir |
| P-04 | PR tabanlı docs reconciliation, ardından ayrı coding goals | `PROPOSED`, sonraki kullanıcı onayı beklenecek |
| U-01 | 400 saatlik archive end-to-end ve çoklu düzenlenebilir Reels oluşturuldu | `NOT_OBSERVED`; böyle bir başarı iddiası yasak |
| U-02 | 5+5 browser pipeline gerçek görsellerle çalıştırıldı | `NOT_OBSERVED`; kullanıcı tanımladı ama çalıştırılmadı |
| U-03 | Mevcut 177'lik frozen human study kabul edildi | `PENDING`; `GOLD_ACCEPTED=false` |

### Kaynak yolları (GitHub main)

- `Video_Intelligence_Pipeline_Raporu_v1.0.md`
- `PRODUCT.md`
- `docs/project/{00_PROJECT_CHARTER.md,01_CURRENT_STATE_AND_HANDOFF.md,02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md,STATE_MAINTENANCE_PROTOCOL.md}`
- `docs/agent-runs/vip-retrieval-quality-01/{APPROVED_DESIGN.md,QUERY_AND_LABEL_PROTOCOL.md,RESULTS_SUMMARY.md,REVIEWS.md}`
- `docs/experiments/video-retrieval-evidence/2026-11-15-three-track/04_COMPARATIVE_EVIDENCE_MATRIX.md`
- `docs/architecture/{ASTRA_DECISION_REGISTER.md,GATE_0_EXPERIMENT_CONTRACT.md}`
- `docs/agent-runs/vip-product-delivery-02/OPERATOR_GUIDE.md`

### Son karar

**Bu belge tasarımda inceleme için hazır; uygulama/repoya yazma yapılmadı.** Kullanıcının sonraki mesajında açık onay verildiğinde taze GitHub main/PR #305 ve dosya farkları yeniden doğrulanarak ilk **docs-only draft PR** hazırlanabilir. AI değerlendirme motoru, gerçek bulut aktarımı, çoklu-video işleme ve NLE entegrasyonu **ayrı implementation scopes** olacaktır.