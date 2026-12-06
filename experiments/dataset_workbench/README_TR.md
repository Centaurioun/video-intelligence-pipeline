# VIP Dataset Workbench (`FT1-SILVER`) — Türkçe Kullanım Kılavuzu

Yerel öncelikli, **API anahtarsız** ve harici paket kurulumu gerektirmeyen çok modlu veri kümesi kürasyon ve değerlendirme çalışma tezgahı.

> **Epistemik Güvenlik Duvarı (`GOLD_ACCEPTED=false` / `human_gold_accepted=false`):**  
> Bu çalışma tezgahı tarafından üretilen tüm AI konsensüs etiketleri ve dışa aktarılan paketler **`SILVER_EXPLORATORY`** düzeyindedir. `DatasetBundle.human_gold_accepted` alanı her zaman **`false`** olarak sabitlenmiştir; AI konsensüsü (`AI_CONSENSUS_PROVISIONAL`) **asla** insan uzman altın standardı (`FT1-GOLD` / SME $\kappa \ge 0.75$) yerine geçmez ve `eval_harness.compare_arms` üzerinde yeterlilik iddiası (`accepted_efficacy_claim=false`) oluşturamaz.

---

## 0. Hızlı Başlangıç (Tek Komut)

Depo kök dizininden doğrudan aşağıdaki tek komutu çalıştırarak çalışma tezgahını başlatabilirsiniz (mevcut çalışma alanını sıfırlamaz, yalnızca `127.0.0.1` loopback üzerinde çalışır ve tarayıcıyı açar):

```bash
./experiments/dataset_workbench/launch_workbench.sh
```

- **Sentetik Demo Çalışma Alanı (gerçek veri alanından ayrı):**
  ```bash
  ./experiments/dataset_workbench/launch_workbench.sh --demo
  ```
- **Özel Çalışma Alanı / Port:**
  ```bash
  ./experiments/dataset_workbench/launch_workbench.sh --workspace ~/vip_workbench/ballet_silver_01 --port 8765
  ```
- **Yerel Tarayıcı Adresi:** `http://127.0.0.1:8765/`

---

## 1. Kesin macOS Başlatma Komutları

Aşağıdaki komutları depo kök dizininde (`/Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/dataset_workbench_research` veya kendi çalışma ağacınız) çalıştırın. Tüm çalışma alanları (`--workspace`) Git dışındaki bir klasörde tutulmalıdır (ör. `~/vip_workbench/ballet_silver_01`).

### A. Birincil Hafif Ortam (`vip07-python314`, sıfır `torch`/`transformers`)

```bash
# 1) Çalışma alanını başlat (ballet_v2 veya özel JSON profili ile)
PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python \
  -m dataset_workbench.cli init --workspace ~/vip_workbench/ballet_silver_01 --profile ballet_v2

# 2) Yerel Web Arayüzünü başlat (yalnızca 127.0.0.1 loopback)
PYTHONPATH=experiments:src /Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python \
  -m dataset_workbench.cli serve --workspace ~/vip_workbench/ballet_silver_01 --host 127.0.0.1 --port 8765
```

Ardından çıktıda basılan `http://127.0.0.1:8765/` adresini tarayıcıda açın.

### B. İsteğe Bağlı MediaPipe Geometri Danışmanı Ortamı (`.venv`)

Yalnızca MediaPipe 2B poz/görünürlük danışma bayrakları çalıştırılacaksa:

```bash
PYTHONPATH=experiments:src /Users/yusuf/Repos/vip-embeddinggemma2-mediapipe-spike/.venv/bin/python \
  -m dataset_workbench.cli rules --workspace ~/vip_workbench/ballet_silver_01 --mediapipe
```

*(MediaPipe kurulu değilse veya model yolu verilmezse sistem güvenli biçimde `NOT_OBSERVED` döner; hiçbir hata vermez.)*

### C. Başsız (Headless) CLI Eşdeğer Alt Komutları

```bash
PY=/Users/yusuf/VIP-Workspace/environments/vip07-python314/bin/python
WS=~/vip_workbench/ballet_silver_01

PYTHONPATH=experiments:src $PY -m dataset_workbench.cli import --workspace "$WS" --folder /yol/aday_gorseller
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli dedup --workspace "$WS"
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli set-rights --workspace "$WS" --all --eval-eligible true --third-party-ai true --minors-excluded true --license-ref owner_manual_eval_01
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli gallery --workspace "$WS" --query "arabesk"
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli sheet --workspace "$WS" --grid 6 --seed seed_1
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli prompt --workspace "$WS" --sheet-id sht_...
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli ingest-review --workspace "$WS" --sheet-id sht_... --provider-family openai_chatgpt --response-file yanit.json --allow-partial
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli consensus --workspace "$WS" --panel-profile adaptive_1x1_starter
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli rules --workspace "$WS"
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli queue --workspace "$WS" --audit-seed audit_v1
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli split --workspace "$WS" --split-mode three_split --seed split_v1
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli mine-triplets --workspace "$WS" --batch-size 4
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli stats --workspace "$WS"
PYTHONPATH=experiments:src $PY -m dataset_workbench.cli export-eg2 --workspace "$WS" --bundle-id ft1-silver-v1 --split-mode three_split
```

---

## 2. 5 Ekranlı Görsel İş Akışı

1. **Ekran 1 — Galeri, İçe Aktarma & 4 Bayraklı Hak Yönetimi (`Gallery & Import`):**
   - Klasördeki görselleri salt-okunur (`0o444`) kasa (`vault/originals/ast_<32hex>.<ext>`) içine alır; `.heic`/`.heif` dosyalarını `/usr/bin/sips` üzerinden dönüştürür; EXIF/IPTC/XMP bilgisini önizleme ve dışa aktarımlardan sıyırır.
   - 4 katmanlı tekilleştirme (`SHA-256`, kanonik piksel, `pHash`/`dHash`) orijinal `group_id`/`performer_group_id` soyunu **bozmadan** yalnızca `dup_cluster_id` üretir.
   - 4 bağımsız hak bayrağı (`catalogue_eligible`, `eval_eligible`, `third_party_ai_processing_eligible`, `training_eligible`): `training_eligible=true` için `minors_excluded`, `derived_artifact_cleared` ve `retention_deletion_ref` zorunludur.
2. **Ekran 2 — Kontak Sayfalar & Kör İstem (`Contact Sheets & Prompts`):**
   - Yalnızca `third_party_ai_processing_eligible=true` ve `pii_redacted=true` görsellerden `4/6/9/12` numaralı (`T01..T12`) kırpmasız (`#808080` mat) kontak sayfası üretir.
   - `1+1 Starter`, `3+3 Silver Min` veya `5+5 Silver Target` yoğunluğunda oturum başına deterministik permütasyonlu sayfalar ve sızıntı denetimli kör istem (`_scan_no_leakage`) üretir.
3. **Ekran 3 — AI JSON İçe Aktarma & Tam Çözünürlük Takip (`AI JSON Import & Follow-Up`):**
   - ChatGPT / Gemini JSON yanıtlarını yapıştırın (markdown ```json çitleri otomatik temizlenir, ham baytlar `reviews/raw/` altına `0o444` olarak saklanır).
   - Yinelenen JSON anahtarlarını, `NaN` değerlerini, uydurma `T13` slotlarını veya durgun karede yasaklı `FT2_DYNAMIC_VIDEO` kavramlarını reddeder; `Allow Partial Recovery` seçiliyse geçerli karoları kaydeder (`PARTIAL_RECOVERED`).
4. **Ekran 4 — 5 Katmanlı Kuyruk & Kör İnsan İncelemesi (`Queue & Full-Res Audit`):**
   - `P1` (karşıt aile çatışması), `P2` (aile içi kararsızlık / anatomik kural çelişkisi), `P3` (belirsiz / örtülü / MediaPipe uyarısı), `P4` (zor-negatif çarpışması) ve `P5` (`%15–20` tohumlu rastgele konsensüs denetimi) kuyruğunu listeler.
   - **Blind Mode:** İnsan kararını kaydetmeden önce AI oylarını ve dosya adını gizler. Yakınlaştırma (`Fit / 100% / 150% / 200%`) ve klavye kısayolları (`S`=`STRICT`, `B`=`BROAD_ONLY`, `I`=`IRRELEVANT`, `U`=`UNKNOWN`, `Enter`=Kaydet) desteklenir.
5. **Ekran 5 — İstatistikler, 7 Eksenli Bölme, MNRL & EG2 Dışa Aktarım (`Build, Split & EG2 Export`):**
   - Canlı kapsama oranı, epistemik çekimserlik, aile içi $\kappa_f$/$H_f$, aileler arası **PABAK**, Krippendorff $\alpha$, denetim Wilson %95 güven aralığı ve `assess_statistical_power` uyarılarını gösterir.
   - 7 eksenli (`dup_cluster_id` dahil) sızıntısız bölme (`eval_only` veya `three_split`), `BROAD_ONLY`/`UNKNOWN` dışlayan MNRL üçlü paketleme ve `exports/eg2_bundles/<bundle_id>/` altına **6 tipli gümüş yan dosya** (`silver_rights_ledger.json`, `silver_dedup_clusters.json`, `silver_contact_sheets.json`, `silver_ai_sessions.jsonl`, `silver_consensus_and_metrics.json`, `silver_mediapipe_advisories.jsonl`) ile sürümlü `manifest.json` üretir.

---

## 3. Açık Kısıtlar ve Hatırlatmalar

- **`GOLD_ACCEPTED=false`:** Tüm gümüş çıktılarda `human_gold_accepted=false` sabittir. `FT1-SILVER` ile `FT1-GOLD` hiçbir zaman karıştırılmaz.
- **Doğrulanmamış Varsayılan Eşikler:** `modal_share_threshold=0.80`, `escalation_entropy_threshold=0.50`, `audit_rate=0.20` ve durdurma eşikleri (`>0.10` genel / `>0.15` kavram) insan-altın üzerinde doğrulanmamış araştırma parametreleridir (`thresholds_validated_on_human_gold=false`).
- **Ağ & Eğitim Yok:** Çalışma tezgahı dış AI API çağrısı yapmaz, model indirmez, ince ayar/eğitim başlatmaz ve `torch`/`transformers` içe aktarmaz.
- **Yalnızca Loopback Güvenliği:** Sunucu yalnızca `127.0.0.1` arayüzüne bağlanır; `Host`, `Origin`, `X-Workbench-Token`, `SameSite=Strict` medya çerezi, `O_NOFOLLOW`, `10 MiB` gövde sınırı ve `textContent`-yalnızca DOM uygular.
