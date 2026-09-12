# Video Intelligence, Semantic Archive Search ve Otomatik Reel Üretim Pipeline'ı
## Kapsamlı Tasarım ve Karar Raporu — v1.0
**Tarih:** 7 Eylül 2026  
**Durum:** Mimari karar / PoC hazırlık dokümanı  
**Amaç:** Google Drive'da bulunan büyük video arşivini yerel veya düşük maliyetli AI ile indekslemek, doğal dille aramak, tekrar/benzer videoları ayıklamak, sosyal medya için kullanılabilir klipleri seçmek ve Premiere/FFmpeg tabanlı kurgu akışına aktarmak.

---

# 1. Yönetici Özeti

Bu çalışma boyunca ulaşılan ana sonuç şudur:

**Tek bir “video AI uygulaması” aramak yerine, birbirinden bağımsız modüllerden oluşan bir Video Intelligence pipeline'ı kurmak en doğru yaklaşımdır.**

Pipeline'ın ana görevleri:

1. Google Drive / yerel arşivi envanterlemek.
2. Teknik video metadatasını deterministik olarak çıkarmak.
3. Aynı, yakın, crop edilmiş, yeniden encode edilmiş veya uzun videodan kesilmiş kopyaları tespit etmek.
4. Gereksiz tekrarları canonical (ana) dosyalara bağlamak.
5. Videoları editoryal olarak anlamlı zaman pencerelerine bölmek.
6. Segmentler için multimodal embedding üretmek.
7. Doğal dil, referans görsel veya referans video ile arama yapmak.
8. Aday segmentleri daha güçlü bir VLM ile ayrıntılı analiz etmek.
9. Hook, crop, kalite, hareket, son plan gibi editoryal özellikleri puanlamak.
10. Reel / short-form edit planı oluşturmak.
11. OTIO/EDL/FFmpeg aracılığıyla kurguya aktarmak.
12. Render sonrası AI kalite kontrolü yapıp gerekiyorsa kurguyu revize etmek.

Bu sistem için üç ana çalışma modu önerilmektedir:

### A. LOCAL FREE
Tamamen yerel çalışır; bulut API maliyeti yoktur.

- Video Duplicate Finder (VDF)
- FFmpeg / ffprobe
- lokal multimodal embedding modeli
- lokal VLM
- Whisper / whisper.cpp
- Qdrant veya benzeri lokal vector DB
- SQLite metadata/veri tabanı
- OTIO / FFmpeg
- mevcut Google Video Analyzer UI'ın lokal backend ile adapte edilmiş sürümü

Bu modun temel avantajı sıfır API maliyeti, mahremiyet ve vendor lock-in olmamasıdır. Dezavantajı ilk indekslemenin daha yavaş olmasıdır.

### B. DEEPSEEK HYBRID
Lokal pipeline aynen korunur; görsel açıklama, yapılandırılmış metadata, query decomposition ve editoryal değerlendirme için DeepSeek kullanılır.

DeepSeek'in güncel Vision API'si native video değil **image input** kabul eder. Bu nedenle video kareleri lokal FFmpeg ile zaman kodlu olarak çıkarılır ve DeepSeek'e multi-image request olarak gönderilir. Bu sınırlama aynı zamanda avantajdır: hangi karelerin gerçekten modele gösterildiğini tam olarak biliriz.

DeepSeek'in fiyatı çok düşüktür ve arşivin tamamı yerine yalnız aday/kararsız segmentlerde kullanılırsa maliyet birkaç dolar–onlarca dolar seviyesinde tutulabilir.

### C. GEMINI HYBRID
Gemini 3.8 Flash gerçek video input kabul eder; File API ile videonun kendisi gönderilebilir ve custom FPS sampling desteklenir.

Bu mod:

- en kolay native-video semantic analysis,
- ses + görüntünün aynı model tarafından yorumlanması,
- zaman kodu üretimi,
- hızlı aday klip doğrulaması

açısından güçlüdür.

En uygun kullanım şekli yine tüm 400 saati körlemesine analiz etmek değil, lokal indeksin bulduğu candidate windows üzerinde yüksek kaliteli doğrulama/enrichment yapmaktır.

### Nihai öneri

**Local-first + optional cloud enrichment.**

Başlangıçta tüm arşiv:

> VDF → FFmpeg → local multimodal embedding → local vector DB

ile indekslenir.

Daha sonra yalnız ihtiyaç halinde:

> DeepSeek Vision → ucuz ayrıntılı frame analysis

veya

> Gemini 3.8 Flash → native-video analysis

çalıştırılır.

Böylece TwelveLabs kalitesine yaklaşan bir sistem kurulabilirken maliyet ve vendor lock-in büyük ölçüde azaltılır.

---

# 2. Projenin Gerçek Hedefi

Ana problem video edit etmek değildir.

Asıl problem:

> “Yüzlerce saatlik video arşivinde istediğim 2–5 saniyelik görüntüyü nasıl bulacağım?”

Örneğin kullanıcı şu sorguları yapabilmelidir:

- “Öğretmenin öğrencinin kol pozisyonunu düzelttiği görüntüleri bul.”
- “Üç öğrencinin senkron zıpladığı en güçlü sahneleri getir.”
- “Bale barresinde çalışan çocukların dikey crop'a uygun görüntülerini bul.”
- “Bu referans fotoğrafa benzeyen çekimleri bul.”
- “Bu kısa klibin arşivdeki orijinal uzun videosunu bul.”
- “Daha önce Reel'de kullandığımız çekimlerin tekrarlarını göster.”
- “20 saniyelik enerjik bale Reeli için sekiz farklı source clip öner.”
- “Açılış için hook değeri yüksek görüntü bul.”
- “Son kare/end-card öncesi sakin bitiş görüntüsü bul.”

Bu nedenle sistemin kalbi **video semantic retrieval** olmalıdır.

Kurgu motoru bunun son aşamasıdır.

---

# 3. Bu Çalışma Boyunca Elde Edilen Temel Bulgular

## 3.1 Google Drive içindeki Gemini testi

İlk testlerde Google Drive arayüzündeki Gemini'nin video görüntüsünü gerçekten analiz etmediği ortaya çıktı.

Model açıkça:

- kareleri görmediğini,
- metadata ve Readme gibi metinsel kaynaklardan çıkarım yaptığını,
- segment sınırlarının tahmini olduğunu

belirtti.

Bu nedenle:

**Google Drive Gemini arşiv metadata yardımcısı olabilir, fakat gerçek Video Intelligence Index motoru değildir.**

---

## 3.2 Google AI Studio Video Analyzer farklı çıktı verdi

Google Video Analyzer uygulamasında gerçek video dosyası Gemini API'ye gönderildiğinde 8 saniyelik bale videosunun içeriği doğru biçimde:

- oturan dansçılar,
- butterfly stretch,
- sağa camera pan,
- barre yanındaki boş alan,
- diğer öğrenci grubu

şeklinde zaman kodlarıyla tanımlandı.

Bu test, gerçek video input ile metadata-only yaklaşım arasındaki farkı doğruladı.

Bu uygulamanın UI'ı korunabilir; backend'i provider-independent hale getirilmelidir.

---

## 3.3 Modelin “video görmesi” frame-accurate edit anlamına gelmez

Bir model videoyu anlayabilir ancak:

> “hareket tam frame 137'de başladı”

bilgisini güvenilir biçimde vermeyebilir.

Bu yüzden iki ayrı katman zorunludur:

### Semantic AI
“Ne oluyor?”

### Deterministic video processing
“Tam olarak hangi frame / PTS?”

Final Premiere kesimleri ikinci katmana dayanmalıdır.

---

# 4. Pipeline'ın Tasarım İlkeleri

## 4.1 Provider-independent olmalı

Core database ve edit workflow hiçbir API sağlayıcısına bağlı olmamalıdır.

Örnek:

```text
AnalyzerProvider
├── LocalProvider
├── DeepSeekProvider
├── GeminiProvider
└── OptionalTwelveLabsProvider
```

Provider değişse bile şu veriler değişmemelidir:

- video_id
- source_path
- source_hash
- canonical_id
- start_sec
- end_sec
- embedding
- transcript
- description
- quality
- edit score
- source provenance

---

## 4.2 Model çıktıları ile ölçülmüş veriler birbirine karıştırılmamalı

Her alanın bir evidence class'ı olmalıdır.

### MEASURED
Makine tarafından ölçülmüş:

- duration
- FPS
- resolution
- codec
- frame count
- timestamps
- file hash

### MATCHED
VDF gibi deterministik/benzerlik sistemi tarafından eşleştirilmiş:

- duplicate
- altered copy
- partial clip
- source offset

### VISUALLY_OBSERVED
VLM gerçekten gösterilen video veya karelerden gördü:

- people
- actions
- pose
- camera movement
- objects

### EDITORIAL_INFERENCE
AI değerlendirmesi:

- hook_score
- highlight_score
- emotional_value
- ending_score
- crop suitability

Bu ayrım hallucination riskini ciddi biçimde azaltır.

---

## 4.3 Full archive için pahalı VLM kullanılmamalı

Mimari iki aşamalı olmalıdır:

```text
CHEAP RETRIEVAL
       ↓
TOP CANDIDATES
       ↓
EXPENSIVE / SMART ANALYSIS
```

Bu fikir TwelveLabs'ın Marengo/Pegasus ayrımına benzer; ancak tamamen kendi pipeline'ımızda uygulanır.

---

# 5. Ana Bileşenler ve İncelenen Repolar

## 5.1 Video Duplicate Finder
Repository:
https://github.com/0x90d/videoduplicatefinder

### Rolü
Pipeline'ın ilk büyük pre-processing katmanı.

Güncel VDF:

- exact duplicates
- near duplicates
- resolution/FPS değişmiş kopyalar
- watermark
- crop
- mirror
- zoom
- heavily edited copy
- audio fingerprint partial clip detection
- DINOv2/ONNX AI matching
- sessiz videolarda visual partial detection
- CLI
- JSON/CSV output
- Mac/Windows/Linux

desteklemektedir.

### Pipeline'daki yeri

```text
RAW ARCHIVE
    ↓
VDF
    ↓
duplicate graph
    ↓
canonical archive
```

### Önemli sonuç

Aşağıdaki dört dosya:

```text
A_original.mov
A_1080_export.mp4
A_reel_crop.mp4
A_7sec_clip.mp4
```

tek bir canonical source'a bağlanabilir.

Bu sayede aynı footage AI tarafından dört kez indekslenmez.

### VDF'nin yapmadığı şey

VDF:

> “Bu aynı/benzer footage mı?”

sorusunda güçlüdür.

Ancak:

> “Öğretmen öğrencinin kolunu düzeltiyor mu?”

gibi natural-language semantic search sistemi değildir.

Dolayısıyla VDF bir **dedupe / provenance motoru**, semantic index değil.

### Kullanım stratejisi

İlk PoC'de doğrudan CLI kullanılmalı:

```bash
vdf-cli scan-and-compare \
  --include /archive \
  --ai-matching \
  --ai-partial \
  --partial-clip-detection \
  --format json \
  --output vdf-results.json
```

GUI'yi otomatikleştirmek gerekmez.

---

# 6. İncelenen TwelveLabs Örneklerinden Alınacak Mimari Fikirler

TwelveLabs hedef sistemin zorunlu sağlayıcısı değildir. Ancak sample app/repolar çok değerli mimari referanslardır.

## 6.1 Twelve-Labs-Content-Recommendation

Değerli fikir:

```text
video embedding
↓
vector database
↓
natural-language similarity search
```

Repo Marengo embedding + Qdrant yaklaşımı kullanmaktadır.

Eksik yanı asset-level embedding yaklaşımının zaman kodlu clip retrieval için yetersiz kalabilmesidir.

Biz:

**clip-level multimodal embeddings + timestamps**

kullanacağız.

---

## 6.2 SAGE
Repository:
https://github.com/aahilshaikh-twlbs/SAGE

SAGE en değerli referanslardan biridir.

Ana fikir:

```text
video
↓
2-sec clip embeddings
↓
timestamped vectors
↓
video-to-video comparison
```

Bizim sistemde iki kullanım alanı vardır:

1. “Bu klibe benzeyen footage'u bul.”
2. duplicate/version QC.

Bu konsept lokal Qwen multimodal embeddings ile yeniden uygulanabilir.

---

## 6.3 multi-modal-video-search

Resmî TwelveLabs örneğinin en önemli fikri:

Her segment için ayrı modality vector:

```text
visual
audio
transcription
```

Daha sonra query'ye göre ağırlıklandırma.

Örneğin:

```text
"three dancers jumping"
visual = 0.9
audio = 0.05
transcript = 0.05
```

ve:

```text
"teacher says one more time"
visual = 0.2
audio = 0.1
transcript = 0.7
```

Bu yaklaşım lokal pipeline için çok uygundur.

---

## 6.4 Creator Discovery

Alınacak fikirler:

- text → video
- image → video
- video → video
- exact time-range preview
- metadata filters
- vertical/horizontal filter
- heatmap
- segment preview UI

---

## 6.5 Crop & Seek

En önemli fikir:

**reference-image search.**

Kullanıcı Instagram'dan veya kendi arşivinden bir kare verir:

```text
reference image
↓
embedding
↓
archive
↓
visually similar clips
```

Özellikle:

- benzer kadraj
- kostüm
- poz
- stüdyo
- ışık
- grup kompozisyonu

aramasında faydalıdır.

---

## 6.6 Recurser

Asıl kullanım alanımız AI video üretimi değil.

Alınacak pattern:

```text
CREATE
↓
ANALYZE
↓
SCORE
↓
FIX
↓
CREATE AGAIN
```

Bizde:

```text
EDIT V1
↓
RENDER
↓
LOCAL/GEMINI QC
↓
ISSUES
↓
EDIT V2
```

olacaktır.

---

## 6.7 video2reel

Alınacak fikirler:

- highlight timestamp
- source range extract
- 9:16 output
- captions
- reel rendering

Değiştirilmesi gerekenler:

- center crop yerine subject-aware crop
- tek videodan 20–60 sec highlight yerine çok kaynaklı 1–4 sec montage
- MoviePy ağırlıklı render yerine FFmpeg
- MP4-only yerine OTIO/Premiere export

---

## 6.8 Indexing-Tooling

Alınacak operasyonel patternler:

- batch queue
- retry
- progress
- chunking
- failed task handling
- resume
- logging

Eski TwelveLabs SDK/YouTube kodu core pipeline'a alınmamalıdır.

---

## 6.9 Content Intelligence

Değerli fikir:

**structured video intelligence schema.**

Örneğin:

```json
{
  "description": "...",
  "actions": [],
  "camera_motion": "...",
  "quality": 0.9,
  "hook": 0.8,
  "vertical_crop": 0.7
}
```

Bu yaklaşım bizim candidate QC/enrichment katmanımıza uygundur.

---

## 6.10 Video DeepResearch

Core pipeline için gerekli değildir.

İleride:

- trend research
- dış web içeriğiyle karşılaştırma
- sosyal medya metni
- içerik açıklaması

gibi enrichment işlemlerinde kullanılabilir.

---

## 6.11 TwelveLabs Claude Code Plugin / MCP

Önemli mimari referans.

Resmî MCP:

- index
- batch folder index
- Drive folder
- text search
- image search
- entity search
- analysis
- embeddings

gibi agent tool'larını sunmaktadır.

Bizim kendi lokal MCP/CLI tasarımımız için güçlü bir interface örneğidir.

Ancak hedef pipeline'ın cloud dependency'si olmak zorunda değildir.

---

## 6.12 Video Embeddings Evaluation Framework

Production dependency değil.

Ama bizim benchmark sistemimiz için önemlidir.

Ölçülebilecek metrikler:

- Recall@5
- Recall@10
- Precision@5
- MRR
- temporal IoU
- human preference
- candidate relevance

Local vs DeepSeek vs Gemini kıyaslamasını objektif yapmamızı sağlar.

---

# 7. MOD 1 — TAMAMEN LOKAL / FREE PIPELINE

## 7.1 “Free” tanımı

Bu raporda FREE:

**yeni API kullanım ücreti = 0**

anlamına gelir.

Mevcut Mac, disk ve elektrik maliyeti hariçtir.

Codex runtime için zorunlu değildir. Codex geliştirme ve orkestrasyon kolaylığı sağlar ancak core pipeline Codex olmadan da CLI/UI olarak çalışabilmelidir.

---

# 8. Local Free Stack

## 8.1 Archive access

Google Drive for Desktop.

Analiz edilecek klasörler gerektiğinde offline/cache'e alınır.

Master dosyalar Drive'da kalabilir.

---

## 8.2 Inventory

FFprobe:

```text
duration
fps
avg_frame_rate
time_base
frame count
resolution
codec
pix_fmt
audio channels
creation metadata
```

verilerini çıkarır.

Önemli:

VFR kaynaklarda yalnız:

```text
frame / fps
```

hesabına güvenilmez.

PTS/timebase bilgisi saklanmalıdır.

---

## 8.3 Duplicate / provenance

Video Duplicate Finder.

Database:

```text
duplicates
altered copies
partial copies
clip offsets
canonical groups
```

saklar.

Otomatik delete önerilmez.

Canonical mapping oluşturulur.

---

## 8.4 Proxy generation

4K/çok yüksek bitrate dosyalar için analiz proxy'si üretilebilir:

```text
720p H.264 analysis proxy
```

Ancak final frame refinement her zaman original source üzerinde yapılır.

Proxy'nin original timestamp mapping'i korunur.

---

# 9. Local Semantic Embedding

Burada önceki tasarıma göre önemli yeni fırsat vardır:

## Qwen3-VL-Embedding

Güncel Qwen3-VL-Embedding ailesi:

- text
- image
- screenshot
- video
- multimodal combinations

desteklemektedir.

2B ve 8B modelleri vardır.

Bu model local Marengo alternatifi olarak çok uygundur.

Önerilen PoC:

### Fast Index
Qwen3-VL-Embedding-2B

### Quality Benchmark
Qwen3-VL-Embedding-8B veya MLX 4-bit sürümü

Video processor varsayılan olarak 2 FPS sampling desteğine sahiptir; uzun videolar chunk edilmelidir.

---

# 10. Local Segment Strategy

Tek seçenek olarak rigid 2-second segment kullanılmamalıdır.

Dans footage için ideal hybrid segmentation:

## Stage A — scene boundaries
Shot/cut tespiti.

## Stage B — motion-aware windows
Kesinti olmayan uzun prova görüntülerinde:

```text
2–6 sec windows
```

## Stage C — overlap
Hareket segment sınırında kesilmesin diye:

```text
20–30% overlap
```

Örnek:

```text
0–4 sec
3–7 sec
6–10 sec
```

Bu özellikle:

- jump
- pirouette
- teacher correction
- group movement

gibi olaylarda recall'ı artırır.

---

# 11. Local Vector Database

Öneri:

### Qdrant
veya embedded alternatif olarak LanceDB.

Metadata için ayrıca SQLite kullanılabilir.

Temel tablo:

```text
videos
segments
duplicates
transcripts
analyses
edit_history
```

Vector DB yalnız embedding/search için kullanılır.

---

# 12. Local Audio / Transcript

whisper.cpp veya eşdeğer lokal Whisper implementation.

Çıktı:

```json
{
  "start": 31.4,
  "end": 33.0,
  "text": "Bir daha."
}
```

Böylece:

> “Öğretmenin ‘bir daha’ dediği sahne”

gibi aramalar yapılabilir.

---

# 13. Local VLM Enrichment

Bütün 400 saat büyük VLM'ye gönderilmez.

Yalnız retrieval'ın bulduğu adaylar analiz edilir.

Örnek lokal modeller:

- Qwen3-VL 4B 4-bit
- Qwen3-VL 8B 4-bit
- diğer MLX-VLM destekli video/image modelleri

Görev:

```text
description
actions
people_count
camera movement
pose
shot type
quality
vertical crop suitability
hook
ending
text-safe area
```

---

# 14. Local Free Workflow

```text
GOOGLE DRIVE
    ↓
FFPROBE INVENTORY
    ↓
VDF DEDUPE
    ↓
CANONICAL ARCHIVE
    ↓
SEGMENT / WINDOW
    ↓
QWEN MULTIMODAL EMBEDDING
    ↓
QDRANT
    ↓
TEXT / IMAGE / VIDEO SEARCH
    ↓
TOP 20–50 SEGMENTS
    ↓
LOCAL VLM
    ↓
RERANK
    ↓
EDIT PLAN
    ↓
FRAME REFINE
    ↓
OTIO / FFMPEG
    ↓
PREMIERE
```

---

# 15. FREE MODE'un Avantajları

- API maliyeti yok.
- Arşiv bilgisayardan çıkmaz.
- Çocuk/öğrenci footage'u açısından privacy avantajı.
- Vendor lock-in yok.
- Query başına ücret yok.
- İndeks bir kez oluşturulur.
- Yeni video geldiğinde incremental indexing yapılır.
- Kendi scoring sistemimizi kurabiliriz.
- Premiere pipeline tamamen kontrolümüzde olur.

---

# 16. FREE MODE'un Dezavantajları

- İlk indexing cloud'a göre daha yavaş.
- Model/runtime kurulumu gerekir.
- Apple Silicon optimizasyonu gerekir.
- Yerel VLM retrieval kalitesi mutlaka benchmark edilmelidir.
- Büyük batch'lerde thermal/performance sınırı olabilir.
- Background indexing saatler/günler sürebilir.
- Güçlü motion semantics için basit image embeddings yetersiz kalabilir.

Bu nedenle 400 saate başlamadan önce 10 saat benchmark zorunludur.

---

# 17. MOD 2 — DEEPSEEK HYBRID

## 17.1 Kritik teknik gerçek

DeepSeek'in güncel:

`deepseek-v4-flash-vision-exp`

modeli **image + text** input desteklemektedir.

Native video input API'si değildir.

Dolayısıyla:

```text
video
↓
FFmpeg
↓
timestamped frames
↓
DeepSeek Vision
```

kullanılır.

Bu aslında bizim için avantajdır çünkü modele hangi karelerin gösterildiği tamamen bilinmektedir.

---

# 18. DeepSeek Frame Pipeline

Örnek:

8 saniyelik video, 2 FPS:

```text
00.0
00.5
01.0
01.5
...
08.0
```

Her frame dosyasının yanında gerçek timestamp tutulur.

Prompt:

```text
Frame 1 = 00:00.000
Frame 2 = 00:00.500
Frame 3 = 00:01.000
...
```

Modelden:

```json
{
  "segments": [...]
}
```

istenir.

Modelin çıkardığı zamanlar yalnız verilen frame grid'ine dayanmalıdır.

Final edit frame'i daha sonra source video üzerinde refine edilir.

---

# 19. DeepSeek'in Ölçek Avantajı

DeepSeek Vision:

- request başına 600 image'a kadar,
- image başına en fazla yaklaşık 384 token,
- OpenAI-compatible API,
- JSON output

desteklemektedir.

Bu nedenle provider adapter çok basit olabilir.

---

# 20. DeepSeek Rollerini İkiye Ayırmak

## DeepSeek Vision
`deepseek-v4-flash-vision-exp`

Görevler:

- candidate frames
- scene description
- actions
- crop analysis
- visual QC

## DeepSeek Text
`deepseek-v4-flash`

Görevler:

- query decomposition
- metadata cleanup
- JSON normalization
- Reel planning
- clip ordering
- social text planning
- scoring synthesis

V4 Pro bu proje için başlangıçta gerekli değildir.

---

# 21. DeepSeek Maliyet Modeli — 400 Saat İçin Kaba Üst Sınır

DeepSeek Vision image token upper bound:

**384 token/image**

400 saat:

```text
1,440,000 seconds
```

### 0.25 FPS
1 kare / 4 saniye

- 360,000 image
- en fazla 138.24M input token
- off-peak input ≈ **$30.41**
- peak input ≈ **$60.83**

### 0.5 FPS
1 kare / 2 saniye

- 720,000 image
- en fazla 276.48M input token
- off-peak ≈ **$60.83**
- peak ≈ **$121.65**

### 1 FPS

- 1.44M image
- en fazla 552.96M input token
- off-peak ≈ **$121.65**
- peak ≈ **$243.30**

Bunlar **worst-case image-token input tahminidir**; gerçek image token sayısı daha düşük olabilir.

Text prompt/output maliyeti eklenir.

---

# 22. DeepSeek Output Kaba Senaryosu

Örneğin her 4 saniye için yaklaşık 80 output token üretilirse:

400 saat:

```text
360,000 segments
× 80 token
= 28.8M output token
```

DeepSeek output:

- off-peak ≈ **$19**
- peak ≈ **$38**

Dolayısıyla full-archive:

### 0.5 FPS + orta detaylı JSON

yaklaşık:

- off-peak: **~$80**
- peak: **~$160**

gibi bir büyüklük mertebesinde olabilir.

Bu kesin teklif değil; sampling, frame resolution, output uzunluğu ve cache kullanımına bağlıdır.

---

# 23. DeepSeek'te En Mantıklı Kullanım

Full 400 saat bile ucuz görünse de ideal kullanım:

```text
LOCAL EMBEDDING INDEX
↓
candidate retrieval
↓
DeepSeek only for top 5–20%
```

Örneğin arşivin yalnız %10'u cloud enrichment alırsa:

0.5 FPS + orta JSON:

yaklaşık:

- off-peak **~$8**
- peak **~$16**

büyüklüğüne düşebilir.

Bu nedenle DeepSeek bu sistemin **en ekonomik cloud enrichment provider'ı** olmaya çok uygundur.

---

# 24. DeepSeek'in Eksileri

- Vision modeli experimental.
- Native video/audio yok.
- Motion temporal reasoning Gemini kadar doğrudan olmayabilir.
- Frame sampling pipeline'ını bizim yapmamız gerekir.
- Ses için ayrı Whisper transcript gerekir.

Ancak fiyat avantajı çok yüksektir.

---

# 25. MOD 3 — GEMINI 3.8 FLASH HYBRID

Gemini 3.8 Flash:

- text
- image
- video
- audio
- PDF

input desteklemektedir.

Native video bizim işimiz için önemli avantajdır.

---

# 26. Gemini Video Sampling

Default video processing yaklaşık:

**1 FPS**

görüntü sampling kullanmaktadır.

Hızlı bale/dans hareketlerinde bu detay kaçırabilir.

Gemini 3.8 Flash static processing'de custom FPS desteklemektedir.

Örneğin:

```text
0.5 FPS
1 FPS
2 FPS
5 FPS
```

benchmark edilebilir.

Ayrıca video window:

```text
start_offset
end_offset
```

ile yalnız belirli candidate range analiz edilebilir.

---

# 27. Gemini Maliyet Kaba Hesabı

2026 sonuna kadar Gemini 3.8 Flash:

- input: $0.75 / 1M token
- output: $3.75 / 1M token

Google'ın video token hesabında:

- low media resolution frame ≈ 66 token
- standard frame ≈ 258 token
- audio ≈ 32 token/sec

bulunmaktadır.

400 saat için kaba input:

### 0.25 FPS

Low:
- ≈69.84M token
- **~$52**

Standard:
- ≈138.96M
- **~$104**

### 0.5 FPS

Low:
- ≈93.6M
- **~$70**

Standard:
- ≈231.84M
- **~$174**

### 1 FPS

Low:
- ≈141.12M
- **~$106**

Standard:
- ≈417.6M
- **~$313**

Bunlar kaba input tahminleridir.

---

# 28. Gemini Output Maliyeti

Aynı varsayımla:

4 saniyelik bir segment için ortalama 80 output token:

```text
28.8M output token
```

Gemini:

```text
28.8 × $3.75
≈ $108
```

output maliyeti üretir.

Dolayısıyla tüm 400 saat için exhaustive rich JSON:

**yüzlerce dolar** seviyesine çıkabilir.

---

# 29. Gemini İçin En Mantıklı Kullanım

Gemini'yi tüm arşivin ana embedding motoru yapmak yerine:

```text
LOCAL SEARCH
↓
TOP CANDIDATE WINDOWS
↓
GEMINI VIDEO ANALYSIS
```

şeklinde kullanmak daha mantıklıdır.

Arşivin yalnız %10'u analiz edilirse:

0.5 FPS low + orta output:

yaklaşık:

**~$18**

standard media:

**~$28**

seviyesine düşebilir.

---

# 30. Gemini'nin En Büyük Avantajı

DeepSeek'e göre:

```text
native video
+
native audio
+
timestamps
+
custom fps
```

aynı request içinde bulunabilir.

Bu nedenle:

- hızlı hareket,
- audio + visual interaction,
- timeline QA

için Gemini daha güçlü validation provider'ıdır.

---

# 31. Google Video Analyzer'ın Yeni Rolü

Mevcut Google Video Analyzer çöpe atılmamalıdır.

Tam tersine sistemin UI'ı olabilir.

Backend refactor:

```text
UI
↓
Provider
├── LOCAL
├── DEEPSEEK
└── GEMINI
```

---

# 32. Video Analyzer'a Eklenecek Modlar

## Archive Fast
- low sampling
- description
- embedding
- inexpensive

## Semantic Detailed
- higher sampling
- structured JSON

## Candidate Refine
- only selected time range
- 2–10 FPS or dense local frames

## Frame Accurate
- FFmpeg / source frame inspection
- no generative timestamp guessing

---

# 33. Video Analyzer'a Eklenecek UI Alanları

- Provider
- Analysis profile
- FPS/sample rate
- start/end
- output schema
- estimated cost
- index status
- evidence source
- Save to Archive
- Search Similar
- Add to Reel
- Open source
- Export JSONL
- Export OTIO

---

# 34. Ortak Segment JSON Şeması

Önerilen canonical kayıt:

```json
{
  "segment_id": "SEG_001234",
  "video_id": "VID_00042",
  "canonical_video_id": "VID_00042",

  "source": {
    "path": "...",
    "drive_id": "...",
    "sha256": "...",
    "fps": 30,
    "vfr": false,
    "width": 1080,
    "height": 1920
  },

  "timing": {
    "start_sec": 31.2,
    "end_sec": 34.8,
    "start_pts": null,
    "end_pts": null,
    "precision": "semantic-window"
  },

  "semantic": {
    "description": "Three ballet students perform synchronized jumps.",
    "actions": ["jumping", "synchronized movement"],
    "subjects": ["ballet students"],
    "camera_motion": "static"
  },

  "editorial": {
    "hook_score": 0.91,
    "highlight_score": 0.94,
    "ending_score": 0.35,
    "vertical_crop_score": 0.90,
    "quality_score": 0.88
  },

  "evidence": {
    "technical": "MEASURED",
    "visual": "VISUALLY_OBSERVED",
    "editorial": "EDITORIAL_INFERENCE",
    "provider": "local",
    "evidence_frames": [31.0, 31.5, 32.0, 32.5, 33.0]
  },

  "duplicate_group": null,
  "embedding_id": "..."
}
```

Bu schema provider değişse bile korunur.

---

# 35. Search Architecture

Arama tek skorla sınırlı olmamalıdır.

## Vector score
Semantic similarity.

## Metadata score
- client
- city
- discipline
- orientation
- date

## Quality score

## Duplicate penalty

## Editorial relevance

Final:

```text
final_score =
semantic
+ quality
+ editorial
+ metadata
- duplicate penalty
```

---

# 36. Query Decomposition

Örnek:

> “Senkron zıplayan çocukların enerjik, dikey videoya uygun sahneleri”

sistem bunu:

```text
semantic:
synchronized ballet jumps

metadata:
discipline=ballet

visual:
multiple dancers

editorial:
high motion
high hook
vertical-friendly
```

şeklinde parçalar.

Local LLM, DeepSeek Flash veya Gemini bunu yapabilir.

---

# 37. Search Türleri

Pipeline en az dört retrieval modu desteklemelidir.

## 1. Text → Video
“synchronized jump”

## 2. Image → Video
referans kare

## 3. Video → Video
referans clip

## 4. Transcript → Video
“bir daha”

Bu dört mod bir araya geldiğinde TwelveLabs tarzı arşiv deneyimine yaklaşılır.

---

# 38. Reranking

İlk vector search:

```text
top 100
```

döndürür.

Daha sonra:

```text
top 20
```

lokal VLM veya cloud VLM ile rerank edilir.

Bu maliyet/kalite açısından full generative indexing'den daha doğrudur.

---

# 39. Edit Pipeline

Kullanıcı:

> “20 saniyelik enerjik bale Reeli hazırla.”

dediğinde:

```text
SEARCH
↓
50 candidates
↓
rerank
↓
8 clips
↓
frame refine
↓
edit planner
↓
OTIO
```

---

# 40. Final Frame Refinement

AI:

```text
31–35 sec
```

adayı bulabilir.

Final sistem:

```text
original source
↓
dense frames
↓
motion/onset detection
↓
actual in/out
```

yapar.

Örnek:

```text
semantic:
31.0–35.0

refined:
31.433–33.267
```

Bu decimal değerler ancak deterministic kaynak frame/PTS'den hesaplandıysa kabul edilir.

---

# 41. Premiere

Ana export formatı:

**OpenTimelineIO (OTIO)**

ve gerektiğinde:

- EDL
- XML
- JSON edit plan

olabilir.

Premiere içinde:

```text
OTIO
↓
sequence
↓
relink originals
↓
manual final polish
```

---

# 42. Reel Rendering

Quick preview:

FFmpeg.

Final:

Premiere.

İstenirse tamamen otomatik:

```text
FFmpeg
+
captions
+
reframe
```

oluşturulabilir.

Ancak marka/sanat hesabı için final Premiere polish mantıklıdır.

---

# 43. Subject-Aware 9:16 Crop

video2reel'deki center crop yeterli değildir.

Dansçı:

```text
right side
```

ise center crop kişiyi kesebilir.

Gerekli:

```text
person / motion bounding region
↓
crop trajectory
↓
9:16
```

Bu lokal CV/VLM ile uygulanabilir.

---

# 44. Render Sonrası QC

Recurser pattern:

```text
REEL.mp4
↓
VLM
↓
QC REPORT
```

Kontroller:

- foot/hand crop
- face crop
- repeated shot
- low resolution jump
- black frame
- text overlap
- bad cut
- excessive camera shake
- weak first 2 sec
- weak ending

Output:

```json
{
  "status": "revise",
  "issues": [
    {
      "time": 4.2,
      "issue": "Dancer's foot is cropped."
    }
  ]
}
```

Codex/edit planner buna göre V2 üretir.

---

# 45. Codex'in Rolü

Codex ana video inference motoru değildir.

En uygun rol:

**orchestrator + software engineer + creative planner**

Codex:

- repository'yi geliştirir
- CLI'ları çalıştırır
- queue yönetir
- VDF output parse eder
- DB schema migration yapar
- semantic search tool'larını çağırır
- DeepSeek/Gemini provider seçer
- OTIO üretir
- QC sonucuna göre edit planı değiştirir

Ağır frame/video computation local subprocess veya provider API tarafından yapılır.

Core runtime Codex'siz de çalışmalıdır.

---

# 46. Önerilen Repo / Kod Yapısı

```text
video-intelligence/
│
├── apps/
│   └── analyzer-ui/
│
├── services/
│   ├── inventory/
│   ├── dedupe/
│   ├── segmentation/
│   ├── embeddings/
│   ├── transcription/
│   ├── analysis/
│   ├── search/
│   ├── editing/
│   └── qc/
│
├── providers/
│   ├── local/
│   ├── deepseek/
│   └── gemini/
│
├── db/
│   ├── archive.sqlite
│   └── qdrant/
│
├── schemas/
│   ├── video.json
│   ├── segment.json
│   └── edit_plan.json
│
├── cli/
│
└── tests/
```

---

# 47. CLI Tasarımı

```bash
video-intel inventory /archive
```

```bash
video-intel dedupe /archive
```

```bash
video-intel index /archive --provider local
```

```bash
video-intel search \
  "three ballet students performing synchronized jumps"
```

```bash
video-intel analyze SEG_1029 --provider deepseek
```

```bash
video-intel analyze SEG_1029 --provider gemini
```

```bash
video-intel reel \
  "20 second energetic ballet reel"
```

```bash
video-intel export reel_001 --format otio
```

---

# 48. State / Resume

400 saatlik arşiv nedeniyle her işlem idempotent olmalıdır.

Video state:

```text
DISCOVERED
HASHED
DEDUPED
PROXIED
SEGMENTED
EMBEDDED
TRANSCRIBED
ENRICHED
READY
FAILED
```

Bir crash sonrası baştan başlanmamalıdır.

---

# 49. Hash / Incremental Index

Her video için:

```text
size
mtime
SHA256 / fast hash
```

saklanır.

Dosya değişmediyse tekrar analiz edilmez.

Yeni video geldiğinde yalnız yeni footage indexlenir.

---

# 50. Google Drive Workflow

Google Drive arşivi “master source” olabilir.

Pipeline:

```text
Drive
↓
local cache
↓
analysis proxy
↓
index
```

Final edit:

```text
index result
↓
original Drive file
```

kullanır.

---

# 51. Üç Modun Karşılaştırması

| Kriter | Local Free | DeepSeek | Gemini |
|---|---|---|---|
| API maliyeti | 0 | Çok düşük | Düşük/orta |
| Native video | Local modele bağlı | Hayır | Evet |
| Audio understanding | Whisper/local | Whisper/local | Native |
| Frame evidence kontrolü | En yüksek | Çok yüksek | Orta/yüksek |
| Privacy | En yüksek | Cloud frames | Cloud video |
| İlk kurulum | En zor | Orta | En kolay |
| Full archive cost | $0 API | ~$30–$300 ölçeği | ~$50–$500 ölçeği |
| Candidate-only cost | $0 | Çok düşük | Düşük |
| Motion semantics | Modele bağlı | frame sampling | Güçlü |
| Vendor lock-in | Yok | Düşük | Düşük |
| Önerilen rol | Core | Cheap enrichment | Premium validator |

---

# 52. Önerilen Gerçek Production Stratejisi

En güçlü maliyet/kalite dengesi:

```text
LOCAL CORE
+
DEEPSEEK BULK ENRICHMENT
+
GEMINI DIFFICULT CASE VALIDATION
```

### Local
Arşivin %100'ü.

### DeepSeek
Belirsiz veya editorial metadata gereken %5–20.

### Gemini
Hızlı hareket / audio-visual / kritik seçimin %1–5'i.

Bu sayede cloud maliyeti çok düşük kalır.

---

# 53. TwelveLabs'ın Yeni Konumu

TwelveLabs artık zorunlu production dependency değildir.

Üç rolde tutulabilir:

## Benchmark
Local retrieval'a karşı altın standart.

## Difficult fallback
Çok zor semantic search.

## Future enterprise
Self-managed/private deployment ekonomik çıkarsa.

---

# 54. TwelveLabs Segment Fiyatlandırması Hakkında Korunması Gereken Not

Pegasus Segment API'de:

```text
billable duration =
video window
×
segment definition count
```

Paid planlarda geçerlidir.

Önemli:

**returned temporal segment sayısı bu çarpanı oluşturmaz.**

Çarpan `segment definition` sayısıdır.

Bu nedenle gelecekte TwelveLabs Segment kullanılırsa:

- mümkün olduğunca tek definition,
- çok sayıda custom field

tercih edilmelidir.

---

# 55. TwelveLabs Clip Embedding ile Segment API Karıştırılmamalıdır

Marengo clip embeddings:

```text
video
↓
multiple clip vectors
```

ile Pegasus Segment definitions aynı şey değildir.

SAGE örneğindeki:

```text
2-sec clip embedding
```

yaklaşımı Segment API multiplier mantığına tabi değildir.

Bu ayrım korunmalıdır.

---

# 56. Optional GPU Rental

Local pipeline ilk indexing'de yetersiz kalırsa geçici GPU kiralanabilir.

Hostinger güncel örnek:

- RTX 4090 24GB: ~18.40 TL/saat
- RTX PRO 6000 96GB: ~29.06 TL/saat

GPU şu işlerde hız kazandırabilir:

- Qwen embeddings
- Qwen VLM
- batch frame analysis
- video transcoding

Ancak VDF README'ye göre mevcut AI matching CPU/ONNX tabanlıdır; VDF kiralık GPU'dan otomatik faydalanmayacaktır.

GPU rental core tasarım değil, accelerator'dır.

---

# 57. PoC Planı — 10 Saat

400 saate doğrudan başlanmamalıdır.

## Dataset

10 saat:

- ballet rehearsal
- dance
- teacher/student
- static scenes
- fast motion
- vertical/horizontal
- duplicate exports
- short clips from long videos

karışımı.

---

# 58. Ground Truth Query Set

En az 50 sorgu.

Örnek:

1. synchronized ballet jump
2. teacher correcting student's arm
3. students sitting in butterfly stretch
4. camera pan across studio
5. dancers at ballet barre
6. group pirouette
7. child smiling after exercise
8. empty studio floor
9. applause
10. instructor says “bir daha”
11. similar shot to reference image
12. find original source of this short clip
13. vertical-friendly group shot
14. strong first-second hook
15. calm ending shot

---

# 59. Benchmark

Her provider için:

- Recall@5
- Recall@10
- Precision@5
- temporal overlap
- duplicate accuracy
- edit usefulness
- processing time
- API cost
- human preference

ölçülmelidir.

---

# 60. Acceptance Criteria

PoC başarılı sayılırsa:

### Retrieval
Aranan sahne top-10 içinde ≥%90.

### Duplicate
Bilinen duplicate setlerinin ≥%95'i yakalanmalı.

### Partial clip
Orijinal source mapping güvenilir olmalı.

### Timestamp
Semantic candidate ±2 saniye içinde doğru olmalı.

### Final refine
Frame/PTS-level cut doğru olmalı.

### Cost
Local $0 API.
DeepSeek/Gemini candidate mode kabul edilebilir bütçede kalmalı.

---

# 61. Riskler

## False duplicate
Aynı provanın iki farklı take'i yanlış duplicate sayılabilir.

Çözüm:
VDF gruplarını otomatik silmemek.

---

## Sampling miss
Hızlı jump 1 FPS'de kaçabilir.

Çözüm:

- motion-aware sampling
- overlapping windows
- candidate high-FPS refinement

---

## VLM hallucination
Model görmediği aksiyonu yazabilir.

Çözüm:

- evidence_frames
- confidence
- OBSERVED vs INFERRED

---

## VFR
Frame number/timecode drift.

Çözüm:
PTS/timebase saklamak.

---

## Drive cloud-only files
Random access yavaş olabilir.

Çözüm:
batch local cache/offline.

---

## DB büyümesi
Segment sayısı yüz binlere çıkar.

Çözüm:
vector DB + incremental storage; bu boyut normaldir.

---

## Model değişimi
DeepSeek/Gemini sürümü değişebilir.

Çözüm:
provider adapters + model_version field.

---

# 62. Kaydedilecek Provenance

Her AI sonucu:

```text
provider
model
model_version
prompt_version
sampling_rate
source frames
analysis date
schema version
```

ile kaydedilmelidir.

Bu future reindex ve karşılaştırma için önemlidir.

---

# 63. Prompt Versioning

Prompt repo içinde:

```text
prompts/
  semantic-v1.md
  semantic-v2.md
  editorial-v1.md
```

şeklinde tutulmalıdır.

Bir prompt değişince hangi segmentlerin eski prompt ile analiz edildiği bilinmelidir.

---

# 64. Cost Guardrails

Cloud provider için:

```text
max_daily_cost
max_video_minutes
max_segments
candidate_only
```

ayarları olmalıdır.

Bir kullanıcı yanlışlıkla:

```text
400h → Gemini high FPS
```

çalıştıramamalıdır.

Önce estimated cost gösterilmelidir.

---

# 65. Önerilen Varsayılan Profil Ayarları

## LOCAL_ARCHIVE_FAST
- adaptive 2–6 sec windows
- local multimodal embedding
- no generative full analysis

## DEEPSEEK_ARCHIVE_ENRICH
- candidate/batch frames
- 0.25–0.5 FPS
- concise JSON

## GEMINI_VIDEO_VERIFY
- selected video window
- 1–2 FPS initial
- higher FPS only if motion requires

## FRAME_REFINE
- local FFmpeg
- source video
- deterministic

---

# 66. Kullanıcı Deneyimi

Kullanıcı sonunda teknik pipeline görmemelidir.

UI:

```text
SEARCH ARCHIVE
[ teacher helping a ballet student ]
```

Sonuç kartı:

```text
Sakarya_2026_04_21_017.mov
01:31.2 – 01:35.0
92% match

Teacher adjusts student's arm position.
Vertical: Good
Quality: 0.87

[Preview]
[Similar]
[Add to Reel]
[Open Source]
```

---

# 67. Reel Builder UI

Selected clips:

```text
1 Hook
2 Group movement
3 Close interaction
4 Wide movement
5 Emotional shot
6 Ending
```

AI:

- order suggestion
- duration
- crop
- text space

sunabilir.

Kullanıcı manual override yapabilir.

---

# 68. Neden Pipeline, Tek Program Değil?

Tek monolit:

- güncellenmesi zor,
- provider değişiminde kırılır,
- VDF/FFmpeg gibi güçlü araçları yeniden yazmaya zorlar.

Modüler pipeline:

```text
VDF CLI
FFmpeg
Embedding service
Analyzer service
DB
UI
Edit exporter
```

daha sürdürülebilirdir.

Google Video Analyzer yalnız front-end olabilir.

---

# 69. Kodları Nasıl Yeniden Kullanmalıyız?

En iyi yaklaşım:

**wrapper + adapter + selective rewrite.**

VDF:

> binary/CLI kullan.

SAGE:

> architecture öğren, local embedding layer'a uygula.

video2reel:

> edit flow'u yeniden uygula.

Indexing Tooling:

> queue/retry pattern.

Content Recommendation:

> vector retrieval pattern.

Creator Discovery:

> UX/search filters.

Crop & Seek:

> image search.

Recurser:

> QC loop.

Google Analyzer:

> UI shell.

Bu yaklaşım upstream değişikliklerden daha az etkilenir.

---

# 70. Lisans Konusu

Bu sistem kişisel kullanım için planlanmaktadır ve ticari dağıtım hedeflenmemektedir.

Bununla birlikte public GitHub repository = otomatik olarak unrestricted reuse anlamına gelmez.

Pratik olarak:

- binary/CLI kullanmak,
- API'lerini çağırmak,
- mimari pattern'leri yeniden implement etmek

en güvenli ve sürdürülebilir yaklaşımdır.

Distribution planlanırsa lisanslar yeniden incelenmelidir.

---

# 71. Six-Cycle Iterative Refinement — Uygulanan Kontrol Boyutları

Bu v1.0 rapor altı ayrı kontrol geçişiyle rafine edilmiştir:

1. **Accuracy:** video vs image API, timestamp ve segmentation kavramları ayrıştırıldı.
2. **Completeness:** bütün incelenen repo ve araçların pipeline'daki rolü eklendi.
3. **Architecture:** monolit yerine provider-neutral workflow tasarlandı.
4. **Economics:** Local / DeepSeek / Gemini maliyet modelleri ayrı hesaplandı.
5. **Reliability:** evidence provenance, VFR, hallucination, sampling ve duplicate riskleri eklendi.
6. **Usability:** PoC, benchmark, acceptance criteria ve uygulanabilir roadmap oluşturuldu.

---

# 72. Uygulama Roadmap'i

## Phase 0 — Repository
Yeni private repo:

```text
video-intelligence-pipeline
```

---

## Phase 1 — Inventory + VDF

- Drive folder
- ffprobe
- hash
- VDF CLI
- canonical mapping
- SQLite

Bu aşamada AI yok.

---

## Phase 2 — Local Embedding MVP

- segmentation/windows
- Qwen3-VL-Embedding 2B
- Qdrant
- text search
- image search
- video search

Hedef:
10 saatlik arşivde semantic retrieval.

---

## Phase 3 — Local VLM

- Qwen3-VL 4B/8B
- structured segment analysis
- candidate reranking
- editorial fields

---

## Phase 4 — DeepSeek Provider

- frame extraction
- Files API / image requests
- concise JSON
- cost tracker
- off-peak batch scheduler

---

## Phase 5 — Gemini Provider

- Video File API
- custom FPS
- range analysis
- candidate validation

---

## Phase 6 — Video Analyzer UI

- provider dropdown
- archive browser
- timeline
- search
- candidate review

---

## Phase 7 — Editing

- edit_plan.json
- OTIO
- Premiere
- FFmpeg preview

---

## Phase 8 — QC Loop

- rendered reel analysis
- issue list
- auto revision suggestions

---

# 73. Nihai Mimari

```text
                           GOOGLE DRIVE
                                │
                                ▼
                       FFPROBE INVENTORY
                                │
                                ▼
                  VIDEO DUPLICATE FINDER
                                │
                                ▼
                      CANONICAL ARCHIVE
                                │
                                ▼
                    ADAPTIVE SEGMENTATION
                                │
                                ▼
                  LOCAL MULTIMODAL EMBEDDING
                         Qwen3-VL
                                │
                                ▼
                        LOCAL VECTOR DB
                                │
          ┌─────────────────────┼─────────────────────┐
          ▼                     ▼                     ▼
      TEXT QUERY            IMAGE QUERY           VIDEO QUERY
          │                     │                     │
          └─────────────────────┼─────────────────────┘
                                ▼
                           CANDIDATES
                                │
       ┌────────────────────────┼────────────────────────┐
       ▼                        ▼                        ▼
 LOCAL VLM               DEEPSEEK VISION           GEMINI VIDEO
 $0 API                  cheapest cloud           native video
       │                        │                        │
       └────────────────────────┼────────────────────────┘
                                ▼
                        STRUCTURED METADATA
                                │
                                ▼
                            RERANK
                                │
                                ▼
                          REEL PLANNER
                                │
                                ▼
                       FRAME-ACCURATE REFINE
                                │
                      ┌─────────┴─────────┐
                      ▼                   ▼
                   FFMPEG                OTIO
                                           │
                                           ▼
                                       PREMIERE
                                           │
                                           ▼
                                        RENDER
                                           │
                                           ▼
                                       AI QC LOOP
```

---

# 74. Son Karar

Bugünkü bilgiyle ilk production target olarak TwelveLabs'a bağımlı sistem önerilmemektedir.

Önerilen sıra:

## 1.
**Ücretsiz local core'u kur.**

## 2.
10 saatlik dataset üzerinde benchmark et.

## 3.
Local retrieval yeterliyse 400 saate ölçekle.

## 4.
Semantic enrichment için önce DeepSeek ekle.

DeepSeek fiyat/performans açısından bulk enrichment için en cazip cloud katmandır.

## 5.
Gemini'yi özellikle:

- high-motion,
- native audio/video,
- zor aday doğrulaması,
- ayrıntılı timeline

için premium validator olarak kullan.

## 6.
TwelveLabs'ı benchmark / fallback / future self-managed alternatif olarak sakla.

Bu yaklaşımda en değerli asset herhangi bir API'deki index değil:

> **Bizim canonical segment database + embeddings + provenance + edit history'mizdir.**

Böylece gelecekte:

DeepSeek değişir,
Gemini değişir,
TwelveLabs değişir,
başka model çıkar,

ama arşiv workflow'u ve verimiz korunur.

---

# 75. Kaynaklar ve Referans Projeler

## Kullanıcı tarafından incelenmesi istenen projeler

- https://github.com/Hrishikesh332/TwelveLabs-Video-DeepResearch
- https://github.com/Hrishikesh332/video2reel
- https://github.com/Hrishikesh332/Indexing-Tooling
- https://github.com/Hrishikesh332/Twelve-Labs-Content-Recommendation
- https://github.com/Hrishikesh332/Twelve-Labs-Content-Intelligence
- https://github.com/aahilshaikh-twlbs/SAGE
- https://github.com/0x90d/videoduplicatefinder

## Diğer önemli referanslar

- https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin
- https://github.com/twelvelabs-io/multi-modal-video-search
- https://github.com/twelvelabs-io/video-embeddings-evaluation-framework
- https://github.com/twelvelabs-io/tl-marengo-bedrock-s3
- https://github.com/mrnkim/crop-seek
- https://github.com/mrnkim/creator-discovery
- https://github.com/mrnkim/brand-integration-assistant-public
- https://github.com/aahilshaikh-twlbs/Recurser

## Resmî model/API kaynakları

- Gemini Video Understanding:
  https://ai.google.dev/gemini-api/docs/video-understanding

- Gemini 3.8 Flash:
  https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash

- Gemini Pricing:
  https://ai.google.dev/gemini-api/docs/pricing

- DeepSeek API:
  https://api-docs.deepseek.com/

- DeepSeek Vision:
  https://api-docs.deepseek.com/guides/vision/

- DeepSeek Pricing:
  https://api-docs.deepseek.com/quick_start/pricing/

- Qwen3-VL-Embedding:
  https://huggingface.co/Qwen/Qwen3-VL-Embedding-8B

- TwelveLabs Sample Apps:
  https://www.twelvelabs.io/sample-apps

- TwelveLabs Pricing:
  https://www.twelvelabs.io/pricing

- Hostinger GPU:
  https://www.hostinger.com/tr/gpu-hosting

---

# 76. v1.0 Sonrası Geliştirilecek Konular

Bu doküman bilinçli olarak v1.0 mimari rapordur.

Bir sonraki revizyonda eklenebilecekler:

- kesin local model benchmark tablosu
- Qwen3-VL 2B vs 8B throughput
- segment length ablation
- VDF threshold benchmark
- DeepSeek 0.25/0.5/1 FPS benchmark
- Gemini 0.5/1/2/5 FPS benchmark
- gerçek 10 saatlik arşiv maliyeti
- local index disk footprint
- final SQLite/Qdrant schema
- MCP tool specification
- OTIO schema
- Codex master implementation prompt
- Test fixtures
- failure recovery plan
- UI wireframe
- social Reel scoring rubric

---

**Rapor sonu — v1.0**
