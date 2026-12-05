# Stage 1A Türkçe Operasyonel Paket — Genel Bakış ve Kılavuz
*(Tüm Ekip, Proje Yöneticileri, Bale Eğitmenleri, Çekim Ekipleri ve Veri İnceleyiciler İçin)*

> **KRİTİK YETKİ VE KAPI UYARISI — KAPI G1 KAPALI (`GATE_G1_CLOSED`):**  
> Bu paket **yalnızca hazırlık ve kurum içi inceleme** içindir. **Kapı G1 şu an KAPALIDIR (`GATE_G1_CLOSED`).**  
> Aşağıdaki dört koşul yazılı olarak tamamlanıp Proje Sahibi (Owner) tarafından açıkça onaylanana kadar:
> 1. **Hiçbir dış kurum/stüdyo veya dansçı ile iletişime geçilemez** (dış iletişim ve dansçı temini yasaktır).
> 2. **Hiçbir çekim siparişi verilemez, sözleşme imzalanamaz ve medya toplanamaz.**
> 3. **Hiçbir gerçek kişiye ait kişisel veri, kimlik kontrolü kaydı veya izin belgesi toplanamaz.**
> 4. **Hiçbir mali harcama yapılamaz.**
>
> **Kapı G1 Açılış Koşulları:** (a) Bale alan uzmanı (SME) `01_bale_uzmani_kavram_inceleme_formu_tr.md` formunu imzalar; (b) Hukuk/izin formları ve `RETENTION-POLICY-V1` (saklama ve silme politikası) onaylanır; (c) Açıkta hak/gizlilik boşluğu kalmaz; (d) Proje Sahibi yazılı onay verir.

---

## 1. Stage 1A Nedir ve Neden Küçük Başlıyoruz?

Bu projenin ilk gerçek medya adımı olan **Stage 1A**, yeni bir model eğitmeden önce elimizdeki mevcut arama sistemlerinin gerçek yetişkin bale fotoğraflarında nasıl çalıştığını ölçmek için tasarlanmış **yalnızca değerlendirme (`test`) amaçlı, keşifsel (exploratory)** bir ölçüt setidir.

| Aşama | Bağımsız Yetişkin (`18+`) Grup Sayısı | Hedef Fotoğraf Sayısı | Kullanım Amacı | Mevcut Durum |
|---|---|---|---|---|
| **Stage 1A (Yalnızca Değerlendirme)** | **`12–15` grup** (`test` bölümü; `0` `train`, `0` `val`) | **`~72–120` sabit fotoğraf** *(grup başına ~6–8 net kare)* | Bale kavram tanımlarını kilitlemek, gerçek çekim/onam akışını doğrulamak, kör ikili inceleyici uyumunu (`kappa >= 0.75`, `alpha >= 0.75`) ölçmek ve mevcut sistemlerin boşluğunu görmek. | **HAZIRLIK AŞAMASI (`GATE_G1_CLOSED`)** |
| Stage 1B / Tier 1 *(İleride, G2 sonrası)* | `44–48` grup (`train` + `val` + `test`) | `~180–280` sabit fotoğraf | Teknik eğitim boru hattını (`FT1`) doğrulamak (hâlâ keşifsel). | Yetkilendirilmedi |
| Koşullu Tier 2 *(İleride, G3 sonrası)* | `105–145` grup | `~750–1.080` sabit fotoğraf | Yeterli istatistiksel güç doğrulanırsa tam ölçekli etkinlik testi. | Yetkilendirilmedi |

### Önemli Bilimsel Sınırlar (Sade Özeti)
- **Keşifsel Ölçüt İlkesi:** Stage 1A (`12–15` grup, `~72–120` fotoğraf), yalnızca **`test`** amaçlı bir keşif setidir. İleride kesin etkinlik (`+0.10` gibi) iddiası için tek başına istatistiksel güce sahip değildir ve kavram/eşik geliştirmede kullanılırsa bağımsız doğrulama testi olarak yeniden kullanılamaz.
- **Fotoğraf Odaklı Stage 1A vs. Video Gerektiren `P3`:** Stage 1A **yalnızca sabit fotoğraflardan** (`6` duruş pozu + ortam/kostüm/bale-dışı kontroller) oluşur. Hareketli adımlar ve zamansal bağlam için planlanan sonraki **`P3`** değerlendirmesi, ayrıca çekilecek insan etiketli gerçek **video klipleri** gerektirir; bu nedenle `P3`, Stage 1A fotoğraf seti tamamlansa bile ayrı video verisi olmadan açılamaz.
- **Kişisel Veri ve Şeffaflık:** Hiçbir aşamada `18` yaş altı birey yer almaz; kimlik belgesinin **fotoğrafı veya fotokopisi kesinlikle alınmaz**; dosyalarda gerçek isim değil yalnızca opak kodlar (`performer_group_id`, `session_id`, `group_id`) kullanılır.

---

## 2. Türkçe Paket Dosya İndeksi ve Rol Dağılımı

Bu klasördeki (`pilot_package/tr/`) 7 belge, teknik yazılım bilgisi gerektirmeden sahadaki herkesin kullanabilmesi için hazırlanmıştır. CSV/JSON veri hatlarıyla bire bir uyum için sistem kodları (ör. `arabesque`, `STRICT`, `UNKNOWN`, `RETENTION-POLICY-V1`) Türkçe açıklamaların yanında özgün biçimiyle korunmuştur.

| Türkçe Belge (`pilot_package/tr/`) | İngilizce Kaynak Karşılığı (`pilot_package/`) | Hedef Kullanıcı | Ne İşe Yarar? |
|---|---|---|---|
| `00_STAGE_1A_TR_GENEL_BAKIS_VE_KILAVUZ.md` *(bu dosya)* | `17_LANE_B_PRACTICAL_FT1_PILOT_PACKAGE.md` (özet) | Tüm ekip / Yönetici | Stage 1A kapsamını, **Kapı G1 KAPALI (`GATE_G1_CLOSED`)** kuralını, fotoğraf (`Stage 1A`) ile video (`P3`) ayrımını ve belge haritasını açıklar. |
| `01_bale_uzmani_kavram_inceleme_formu_tr.md` | `01_ballet_sme_concept_review_worksheet.md` | Bale eğitmenleri / Alan uzmanları (SME) | `6` temel statik pozun görünürlük kurallarını, `5` bale ekolü farklarını, tek kareden etiketlenemeyecek dinamik hareketleri, Türkçe arama tuzaklarını (`arabesk`, `pile`, `puant`, `bar`) denetler ve SME onay tablosunu içerir. |
| `02_performans_cekim_ve_onay_kontrol_listesi_tr.md` | `02_performer_capture_checklist.md` | Çekim koordinatörleri, fotoğrafçılar, kameramanlar | `18+` yüz yüze kimlik kontrolü (sıfır kimlik kopyası), 4 parçalı izin/KVKK-GDPR bildirimi, opak kodlama, ayna/yabancı kişi kontrolü, kadraj, SHA-256 ve `RETENTION-POLICY-V1` kontrol kartını sunar. |
| `03_poz_bazli_cekim_listesi_tr.md` | `03_pose_by_pose_shot_list.md` | Fotoğrafçılar, kameramanlar, bale koordinatörleri | `A1`–`A6` statik pozlar, eşleştirilmiş zor negatifler ve `C1`–`C4` ortam/kostüm/bale-dışı kontrolleri için açı (`90°` profil, `45°` çapraz, `0°` ön) ve zemin/diz çizgisi rehberidir. |
| `04_pozitif_ve_zor_negatif_degerlendirme_matrisi_tr.md` | `04_positive_and_hard_negative_matrix.md` | Veri seti hakemleri / inceleyiciler | `STRICT` (`3`), `BROAD_ONLY` (`1`/`2`), `IRRELEVANT` (`0`) ve `UNKNOWN` (**not hücresi BOŞ bırakılır, asla `0` yazılmaz!**) görsel karar kurallarını özetler. |
| `05_etiketleme_ve_hakem_kilavuzu_tr.md` | `05_annotation_and_adjudication_template.csv` kılavuzu | Veri seti inceleyicileri ve SME | Ana İngilizce CSV şablonunun sütunlarını, sistem uyumu için korunması zorunlu enum değerlerini (`relevance_state`, `evidence_class`, `evidence_status`), kör ikili değerlendirmeyi (`kappa >= 0.75`, `alpha >= 0.75`) ve `adjudication_ref` sürecini açıklar. |
| `06_varlik_haklari_ve_egitim_izni_kilavuzu_tr.md` | `06_asset_rights_and_training_permission_checklist.csv` kılavuzu | Hukuk / veri sorumluları ve koordinatörler | 4 bağımsız hak/izin boyutunu, CSV sütunlarını (`derived_artifact_cleared`, `retention_deletion_ref`, `cloud_transfer_cleared`) ve `CLEARED_LOCAL_ONLY` / `CLEARED_LOCAL_AND_CLOUD` / `HOLD_EVAL_ONLY_NO_TRAINING` statülerini açıklar. |

---

## 3. Önerilen İnceleme Sırası (Kapı G1 Açılmadan Önce)

1. **Adım 1 — Bale Alan Uzmanı (SME):** `01_bale_uzmani_kavram_inceleme_formu_tr.md` dosyasını inceler, ekol ve poz notlarını yazar, Bölüm 4'ü imzalar (`APPROVED_AS_WRITTEN`, `APPROVED_WITH_EDITS` veya `REVISION_REQUIRED`).
2. **Adım 2 — Hukuk ve Veri Sorumlusu:** `02_*` ve `06_*` kılavuzlarını KVKK/GDPR Madde 13 & 17, `18+` kimlik kopyasız doğrulama kuralı ve `RETENTION-POLICY-V1` ile uyumlu olacak şekilde onaylar.
3. **Adım 3 — Çekim ve İnceleme Ekibi Ön Okuması:** Fotoğrafçı, koordinatör ve veri inceleyicileri `03_*`, `04_*` ve `05_*` belgelerini yalnızca gözden geçirir; sahaya çıkış için **Proje Sahibi'nin Kapı G1 açılış onayını** bekler.
