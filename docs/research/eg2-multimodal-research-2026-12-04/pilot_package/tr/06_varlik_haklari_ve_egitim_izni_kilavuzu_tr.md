# Varlık Hakları ve Eğitim İzni Kılavuzu (`06_asset_rights_and_training_permission_checklist.csv` Rehberi)
*(Hukuk Sorumluları, Veri Sorumluları ve Çekim Koordinatörleri İçin)*

> **Kapı Uyarısı (`GATE_G1_CLOSED`):** Kapı G1 şu an **KAPALIDIR**. Tüm izin metinleri, KVKK/GDPR aydınlatma ve geri çekme süreçleri ile `RETENTION-POLICY-V1` onaylanıp Proje Sahibi yetki verene kadar hiçbir gerçek varlık hak kaydı veya kişisel veri toplanamaz.

**Bu Kılavuzun Amacı:**  
Bir fotoğraf veya videonun üzerindeki `CC0` / `CC BY` telif etiketini tek başına "yapay zekâ modelinde kullanılabilir" saymak hukuken yanlıştır; aynı şekilde sadece fotoğrafçının iznini alıp dansçının onamını veya `18+` yaş doğrulamasını atlamak da yasaktır.  
Bu nedenle `06_asset_rights_and_training_permission_checklist.csv` tablosundaki her satır, varlıkları **dört birbirinden bağımsız boyut** üzerinden denetler ve yalnızca tüm boyutlar netleştiğinde kullanım izni verir.

---

## 1. Dört Bağımsız Hak ve İzin Boyutu

| Boyut | Neyi Güvenceye Alır? | İlgili CSV Sütunları (`06_*`) | Zorunlu Güvenlik Kuralı |
|---|---|---|---|
| **1. Telif Hakkı (Copyright)** | Fotoğraf/video dosyasının mülkiyeti, çekim sözleşmesi veya açık lisans kapsamı; platform kazıma/TDM yasağı bulunmaması ve `CC BY-SA` gibi bulaşıcı lisans riski olmaması. | `copyright_license_ref`, `rights_cleared`, `training_cleared`, `license_or_grant_ref` | Kayıt sözleşmesi veya açık lisans referansı boş bırakılamaz. |
| **2. Dansçı Onayı (Performer Consent)** | Tanınabilir yetişkin dansçının; görüntü kaydı, değerlendirme ve makine öğrenmesi modeli eğitimi için fotoğrafçıdan **bağımsız** kendi yazılı rızası. | `performer_consent_verified`, `consent_doc_ref` | Canlı kişi yoksa (ör. boş sahne kontrolü) `NOT_APPLICABLE_NO_LIVING_PERSON` yazılır; aksi halde imzalı dansçı onay belgesi şarttır. |
| **3. Gizlilik, KVKK / GDPR ve `18+` Doğrulama** | Yetişkin (`18+`) yaş doğrulaması, çocuk/reşit olmayan bireylerin kesin dışlanması, KVKK/GDPR Madde 9 açık rıza / Madde 13 bilgilendirme / Madde 17 silme hakkı, kişisel bilgilerin gizlenmesi ve bulut aktarım tercihi. | `age_verified_18_plus`, `minors_excluded`, `gdpr_art9_consent`, `cloud_transfer_cleared`, `pii_redacted` | **Kimlik fotoğrafı/kopyası KESİNLİKLE alınmaz ve saklanmaz** (`age_verified_18_plus = true` yalnızca yüz yüze görsel kontrol sonrası koordinatör tarafından işaretlenir). |
| **4. Proje Politikası (Project Policy)** | Projenin vazgeçilmez teknik ve yönetişim kuralları: türetilmiş model ağırlıkları için açık izin ve sürümlü saklama/silme politikası bağı. | `derived_artifact_cleared`, `retention_deletion_ref` *(ör. `RETENTION-POLICY-V1`)* | `derived_artifact_cleared = false` veya `retention_deletion_ref` boşsa varlık **eğitim setine (`train`) ASLA giremez**. |

---

## 2. CSV Sütunları ve Veri Tipleri

Ana şablon (`pilot_package/06_asset_rights_and_training_permission_checklist.csv`) üzerindeki mantıksal alanlar (`true` / `false` küçük harf İngilizce yazılır):
- **Kimlik ve Kaynak:** `sample_id` (`/` içermez), `source_id`, `acquisition_path` (ör. `COMMISSIONED_ADULT_STUDIO`, `ASSET_LEVEL_CC0_CONTROL_AUDIT`).
- **4 Boyut Bayrakları (`true` / `false`):** `rights_cleared`, `training_cleared`, `performer_consent_verified`, `age_verified_18_plus`, `minors_excluded`, `gdpr_art9_consent`, `cloud_transfer_cleared`, `pii_redacted`, `derived_artifact_cleared`.
- **Belge ve Politika Referansları (boş bırakılamaz):** `copyright_license_ref`, `consent_doc_ref`, `retention_deletion_ref` (örn. `RETENTION-POLICY-V1`), `license_or_grant_ref`, `reviewer_signoff`, `disposition_status`, `notes`.

> **Stage 1A Değerlendirme Ayrımı Notu:** Stage 1A yalnızca **`test` değerlendirmesi** içindir. Dansçı yalnızca değerlendirme için izin vermişse (`training_cleared = false`, `derived_artifact_cleared = false`), bu varlık `HOLD_EVAL_ONLY_NO_TRAINING` statüsüyle işaretlenir ve ilerideki eğitim (`train`) üçlülerine kesinlikle alınmaz.

---

## 3. Karar Statüleri (`disposition_status`) Nasıl Kullanılır?

| `disposition_status` Kodu | Ne Zaman Verilir? | Sistemde Neye İzin Verilir? |
|---|---|---|
| **`CLEARED_LOCAL_ONLY`** | `rights_cleared=true`, `training_cleared=true`, `derived_artifact_cleared=true`, `minors_excluded=true`, `age_verified_18_plus=true`, `pii_redacted=true`, `retention_deletion_ref=RETENTION-POLICY-V1` — **ancak dansçı bulut işlemeye izin vermemiş (`cloud_transfer_cleared=false`)**. | Yalnızca yerel şifreli kasada ve yerel donanım (`LOCAL_MPS`) üzerinde değerlendirme/eğitim yapılabilir; **bulut GPU'ya veya dış sunucuya aktarılması KESİNLİKLE yasaktır**. |
| **`CLEARED_LOCAL_AND_CLOUD`** | Yukarıdaki tüm hak, `18+` yaş, KVKK/GDPR ve `derived_artifact_cleared=true` koşulları sağlanmış **ve dansçı şifreli bulut GPU işleme onayını açıkça vermiş (`cloud_transfer_cleared=true`)**. | Hem yerel hem de yetkili şifreli bulut işleme ortamlarında kullanılabilir. |
| **`HOLD_EVAL_ONLY_NO_TRAINING`** | Telif ve `18+` değerlendirme izni mevcut olsa bile **`training_cleared=false`** veya **`derived_artifact_cleared=false`** (ya da `gdpr_art9_consent=false`). | **Eğitim setine (`train`) alınması YASAKTIR.** Yalnızca değerlendirme/kontrol amaçlı tutulabilir veya izin tamamlanana kadar bekletilir. |
| **`CLEARED_CONTROL_ONLY`** | Tekil olarak denetlenmiş, içinde **hiçbir yaşayan tanınabilir kişi veya çocuk bulunmayan** `CC0 1.0` / `CC BY 4.0` boş sahne/stüdyo/nesne kontrol görseli (`consent_doc_ref=NOT_APPLICABLE_NO_LIVING_PERSON`, `minors_excluded=true`). | Yalnızca negatif/ortam kontrol varlığı olarak kullanılabilir; insan pozu verisi yerine geçmez. |

---

## 4. `RETENTION-POLICY-V1` Saklama, Geri Çekme ve Silme Kuralı

1. **Ham Medya Kasası:** Tüm ham fotoğraf ve videolar Git deposunun dışında, erişim kontrollü şifreli yerel kasada tutulur (`Stage 1A` toplam ham + türetilmiş depolama sınırı onaylanan tavan içinde kalır).
2. **Silme Talebi (KVKK / GDPR Madde 17):** Bir dansçı onamını geri çekip silme talep ettiğinde, `retention_deletion_ref` (`RETENTION-POLICY-V1`) kapsamında belirlenen süre içinde (hedef `<= 30` gün) ham görseller, türetilmiş kırpmalar ve ilgili veri kümesi kayıtları kalıcı olarak silinir ve yalnızca yasal silme denetim kaydı tutulur.
3. **Önceden Eğitilmiş Ağırlıklar Şeffaflığı:** Stage 1A'da zaten model eğitimi (`0` eğitim adımı) yapılmaz. İlerideki eğitim aşamaları için onam formunda, önceden eğitilmiş model ağırlıklarından tek bir kişinin katkısının geriye dönük çıkarılamayacağı, ancak sonraki tüm eğitim ve çalıştırmalardan çıkarılacağı açıkça belirtilir.
