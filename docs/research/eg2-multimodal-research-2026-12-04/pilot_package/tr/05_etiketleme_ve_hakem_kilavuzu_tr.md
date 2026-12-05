# Etiketleme ve Hakem Kılavuzu (`05_annotation_and_adjudication_template.csv` Rehberi)
*(Veri Seti İnceleyicileri ve Bale Alan Uzmanı Hakemler İçin)*

> **Kapı Uyarısı (`GATE_G1_CLOSED`):** Gerçek medya etiketlemesi henüz başlamamıştır. Bu kılavuz, Kapı G1 açıldıktan sonra doldurulacak `05_annotation_and_adjudication_template.csv` tablosunun nasıl kullanılacağını açıklar.

**Temel Kural — Tablo Kodları İngilizce Kalır:**  
İnceleme sırasında kullanacağınız asıl veri tablosu (`pilot_package/05_annotation_and_adjudication_template.csv`) otomatik doğrulama yazılımı tarafından okunur. Bu nedenle **`relevance_state`**, **`evidence_class`** ve **`evidence_status`** sütunlarındaki sistem kodları **Türkçeye çevrilmeden İngilizce kod biçimiyle yazılmalıdır** (`STRICT`, `UNKNOWN`, `VISUALLY_OBSERVED`, `OBSERVED` vb.). Açıklama ve tereddüt notlarını ise Türkçe veya sade biçimde `uncertainty` ve `reviewer_notes` sütunlarına yazabilirsiniz.

---

## 1. CSV Sütunlarının Türkçe Açıklamaları

| Sütun Adı | Ne Yazılır? | Örnek Değer / Zorunlu Kural |
|---|---|---|
| `query_id` | Değerlendirilen arama sorgusunun kodu. | `q_template_arabesque_fr`, `q_arabesque_tr` |
| `sample_id` | Fotoğrafın opak kimlik kodu (**asla gerçek isim veya dosya yolu yazmayın**). | `smp_p001_0001` (`/` veya `\` içeremez) |
| `reviewer_id` | İnceleyicinin opak kodu. | `rev_01`, `rev_02` |
| `relevance_state` | Görsel uygunluk kararı (**İngilizce kod olarak korunur**). | `STRICT`, `BROAD_ONLY`, `IRRELEVANT`, `UNKNOWN`, `UNJUDGED` |
| `grade` | Sayısal puan. **Kritik kural:** `UNKNOWN` ve `UNJUDGED` satırlarında **kesinlikle BOŞ bırakılır; asla `0` yazılmaz!** | `STRICT` -> `3`<br>`BROAD_ONLY` -> `1` veya `2`<br>`IRRELEVANT` -> `0`<br>`UNKNOWN` / `UNJUDGED` -> *(BOŞ)* |
| `evidence_class` | Kanıt sınıfı (**İngilizce kod olarak korunur**). | İnsan gözle karar verdiyse: `VISUALLY_OBSERVED`<br>Henüz incelenmemiş (`UNJUDGED`) satır ise: `EDITORIAL_INFERENCE` |
| `evidence_status` | Gözlem durumu (**İngilizce kod olarak korunur**; kanıt sınıfı değildir). | İncelendiyse: `OBSERVED`<br>Henüz incelenmediyse: `NOT_OBSERVED` |
| `rubric_version` | Kullanılan değerlendirme kılavuzu sürümü. | `ballet_v2_pending_sme` (SME onayı sonrası güncel sürüm kodu) |
| `uncertainty` | Kararsızlık veya sınır durumu nedeni (isteğe bağlı kısa kod/not). | `feet_cropped_floor_contact_occluded`, `front_not_derriere` |
| `adjudication_ref` | Kıdemli SME hakem karar numarası. Anlaşmazlık yoksa `adj_none` yazılır. | `adj_none`, `adj_s1a_001` |
| `reviewer_notes` | İnceleyicinin kısa açıklaması (**kişisel ad ve dosya yolu yasak**). | `Profil görünüm; arka diz açıkça düz.` |

---

## 2. Sistem Uyumu İçin Korunması Zorunlu Kodlar (Enum Sözlüğü)

### A. `relevance_state` ve `grade` Eşleşmesi
- **`STRICT`** (`grade = 3`): Pozun tüm zorunlu anatomik ipuçları net görünür, yakın zor negatifler elenmiştir.
- **`BROAD_ONLY`** (`grade = 1` veya `2`): Klasik bale veya ilgili genel aile açıkça vardır ama sorgunun kesin koşullarından biri eksiktir (ör. *attitude derrière* yerine *attitude devant*).
- **`IRRELEVANT`** (`grade = 0`): Görsel nettir ve aranan kavram olmadığı kesindir (ör. *arabesque* sorgusunda *attitude derrière*, *tendu* sorgusunda havada *dégagé* ayak veya *arabesk* müzik konseri).
- **`UNKNOWN`** (**`grade` = BOŞ!**): Ayak, zemin teması, arka diz veya ortam ipucu gizli/karanlık/bulanık/kadraj dışı olduğu için kesin karar verilemiyor. **Bu durumda `grade` hücresine asla `0` yazmayın; hücreyi boş bırakın.**
- **`UNJUDGED`** (**`grade` = BOŞ!**): Satır henüz hiçbir inceleyici tarafından değerlendirilmemiş (`evidence_class = EDITORIAL_INFERENCE`, `evidence_status = NOT_OBSERVED`).

### B. `evidence_class` ve `evidence_status` Ayrımı
Projenin tüm raporlarında 5 kanıt sınıfı (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) durum bilgisi olan `NOT_OBSERVED`'dan ayrı tutulur:
- İnceleyici fotoğrafa bakıp `STRICT`, `BROAD_ONLY`, `IRRELEVANT` veya `UNKNOWN` kararı verdiğinde: `evidence_class = VISUALLY_OBSERVED` ve `evidence_status = OBSERVED`.
- Satır henüz incelenmek üzere sırada bekliyorsa (`UNJUDGED`): `evidence_class = EDITORIAL_INFERENCE` ve `evidence_status = NOT_OBSERVED`.

---

## 3. Kör İkili Değerlendirme (`kappa >= 0.75`, `alpha >= 0.75`) ve Hakem (`adjudication_ref`) İş Akışı

Stage 1A'da etiket kalitesini kanıtlamak ve kimsenin birbirini etkilemesini önlemek için şu adımlar izlenir:

1. **Tam Kör Birincil İnceleme (Model Tahmini Yok):** Birincil inceleyici (`reviewer_id = rev_01`) model puanlarını görmeden tüm `(query_id, sample_id)` satırlarını `04_pozitif_ve_zor_negatif_degerlendirme_matrisi_tr.md` kurallarına göre puanlar.
2. **Kör İkili Değerlendirme (Dual Review):**
   - Rastgele seçilmiş **`%20` katmanlı örneklem** + tüm **sınır/zor-negatif çiftlerinin `%100`'ü** ikinci bir inceleyici (`rev_02`) tarafından, ilk inceleyicinin notlarını **görmeden** tamamen kör biçimde yeniden değerlendirilir.
3. **Uyum Ölçümü (Kapı G2 Koşulu):**
   - İki inceleyici arasındaki uyum **her statik poz kavramı için `Cohen's kappa >= 0.75`** ve **`Krippendorff's alpha >= 0.75`** düzeyine ulaşmalıdır. Eğer bir kavramda uyum `0.75` altına düşerse, daha fazla çekim yapılmadan önce `01_*` ve `04_*` kılavuzları bale SME ile netleştirilir.
4. **Kıdemli Bale SME Hakem Kararı (`adjudication_ref`):**
   - İki inceleyicinin farklı `relevance_state` verdiği veya birinin `uncertainty` işaretlediği her satır kıdemli bale alan uzmanına (SME) yönlendirilir.
   - SME her iki inceleyicinin gerekçesini okuyarak nihai kararı verir ve satıra benzersiz bir **`adjudication_ref`** kodu (ör. `adj_s1a_014`) yazar. Nihai kabul edilen karar, orijinal inceleyici kayıtlarını silmeden hakem kaydıyla birlikte saklanır.
