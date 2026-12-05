# Performans Çekim, Onay ve Oturum Lojistiği Kontrol Listesi
*(Çekim Koordinatörleri, Stüdyo Ortakları, Fotoğrafçılar ve Kameramanlar İçin)*

> **Kapı Uyarısı (`GATE_G1_CLOSED`):** Kapı G1 şu an **KAPALIDIR**. Bale uzmanı (`01_*`) onayını, hukuk/onam belgelerini, `RETENTION-POLICY-V1` onayını ve Proje Sahibi'nin yazılı yetkisini almadan **hiçbir dış iletişim, dansçı anlaşması, çekim, kişisel veri toplama veya harcama başlatılamaz**.

**Bu Kontrol Listesinin Amacı:**  
Hukuka uygun, saygılı ve yalnızca yetişkin (`18+`) katılımcılardan oluşan temiz bir bale pilot veri seti oluşturmak için **her fotoğraf veya video oturumu**, kamera açılmadan önce, çekim sırasında ve dosyalar aktarıldıktan hemen sonra aşağıdaki dört adımı eksiksiz geçmek zorundadır.  
Bu listeyi uygulamak için yazılım mühendisliği bilgisi gerekmez. Her kutuyu sırayla işaretleyin ve dosya adlarına veya tablolara **asla** dansçının gerçek adını yazmayın.

> **Sert Güvenlik Kuralları (İstisna Yoktur):**
> 1. **Yalnızca Yetişkinler (`18+`):** Kameraya giren herkesin çekim gününde **18 yaş ve üzeri** olduğu doğrulanmalıdır. **Kimlik fotoğrafı, taraması veya kopyası KESİNLİKLE alınmaz ve saklanmaz** — yalnızca yüz yüze bakılarak kontrol edilir ve yaş-kontrol satırı imzalanır.
> 2. **Çekim Öncesi Açık Yazılı Onam:** Her dansçı ve fotoğrafçı/kameraman çekim başlamadan önce yazılı izin formunu imzalar (ticari yazılım/YZ araştırması, değerlendirme ve eğitilmiş model ağırlıkları dahil; değerlendirme-only `Stage 1A` ile ilerideki olası eğitim hakları açıkça ayrıştırılır).
> 3. **Dansçıları Test Grupları Arasında Ayrı Tutun:** Her dansçıya (`performer_group_id`) ve her stüdyo oturumuna (`session_id`) gerçek isim yerine **opak bir kod numarası** verilir. Aynı dansçının veya aynı çekim gününün (`group_id`) tüm fotoğrafları tek bir bağımsız grup olarak birlikte tutulur; böylece değerlendirme ve ilerideki eğitim setleri arasında asla sızıntı olmaz.

---

## Bölüm A — Çekim Günü Öncesi (Koordinatör ve Hukuk Hazırlığı)

- [ ] **1. Bale Kavram Formu Onaylandı:** Bale alan uzmanının `01_bale_uzmani_kavram_inceleme_formu_tr.md` formunu imzaladığını ve Kapı G1'in açıldığını doğrulayın.
- [ ] **2. Önceden Opak Kod ID'leri Atayın (Sıfır Gerçek İsim):**
  - Her dansçıya bir **Performans Kodu** atayın (`performer_group_id`, örnek: `perf_pilot_001`, `perf_pilot_002`).
  - Her çekim oturumuna bir **Oturum Kodu** atayın (`session_id`, örnek: `sess_pilot_001`).
  - Her mantıksal gruba / güne bir **Grup Kodu** atayın (`group_id`, örnek: `grp_pilot_001`).
  - **Gerçek isim–kod eşleştirme anahtarını kilitli/ayrı bir gizli klasörde saklayın**; bu anahtarı ASLA veri seti klasörünün, CSV'lerin veya JSON manifestlerin içine koymayın.
- [ ] **3. Yazılı / Dijital 4 Parçalı İzin Formlarını Hazırlayın (KVKK / GDPR ve Ticari YZ İzinleri):**
  Her dansçının onay formunda aşağıdaki **dört ayrı onay kutucuğunun** bağımsız olarak yer aldığını doğrulayın:
  1. **Telif Hakkı / Kayıt Hakları:** Fotoğrafçı/kameraman ve stüdyo tam ticari + araştırma kullanım lisansı (veya eser sözleşmesi devri) verir (`rights_cleared`).
  2. **Dansçı Onamı ve Model Ağırlıkları:** Dansçı; kayıt alınmasına, sistem değerlendirmesine ve makine öğrenmesi modeli eğitimine (`training_cleared`, `derived_artifact_cleared`) açık rıza verir *(yalnızca değerlendirme izni verildiyse `training_cleared = false`, `HOLD_EVAL_ONLY_NO_TRAINING` olarak işaretlenir)*.
  3. **Bulut İşleme Tercihi (İsteğe Bağlı Ayrı Anahtar — `cloud_transfer_cleared`):** Dansçı şifreli dosyalarının bulut GPU sunucularında işlenip işlenemeyeceği konusunda ayrı olarak **Evet** (`true`) veya **Hayır** (`false`) seçeneğini işaretler. *("Hayır" ise dosyalar kesinlikle yalnızca yerel bilgisayarlarda kalır!)*
  4. **Geri Çekme ve Silme Bildirimi (KVKK & GDPR Madde 13 ve 17):** Dansçıya ham fotoğraf/videolarının silinmesini istediği an nasıl talep edebileceğine dair yazılı talimat verilir; ayrıca önceden eğitilmiş matematiksel model ağırlıklarının tek tek "unutulamayacağı", yalnızca sonraki tüm çalıştırma ve eğitimlerden çıkarılacağı açık ve sade bir dille bildirilir.
- [ ] **4. Stüdyo ve Kostüm Çeşitliliği Kontrolü:**
  - Farklı günler/dansçılar arasında en az **2–3 farklı ışık/arka plan kurulumu** planlayın (gün ışığı alan aynalı/barlı stüdyo, daha koyu sahne tarzı ışıklandırma, sade düz duvar).
  - Dansçılardan **farklı kıyafetler** getirmelerini isteyin (vücuda oturan mayo + tayt, pratik şifon etek, klasik veya romantik tütü, ısınma tozluk/hırkası); böylece model tek bir tütü veya mayo rengini ezberlemek yerine bale anatomisini öğrenir.

---

## Bölüm B — Sette Kamera Açılmadan Hemen Önce

- [ ] **5. Yüz Yüze `18+` Resmi Kimlik Kontrolü (Veri Minimizasyonu):**
  - Koordinatör, dansçının çekim gününde (`YYYY-AA-GG`) **18 yaş ve üzeri** olduğunu doğrulamak için geçerli bir resmi fotoğraflı kimliğe **yüz yüze** bakar.
  - **Kimlik belgesinin fotoğrafını çekmeyin, taramayın, fotokopisini almayın ve saklamayın.**
  - Koordinatör yalnızca dışarıdaki onam kaydına (`06_asset_rights_and_training_permission_checklist.csv`) `age_verified_18_plus = true` ve kendi baş harflerini/rolünü işler.
- [ ] **6. İmzalı Formlar ve İzinsiz Üçüncü Kişi (Ayna) Kontrolü:**
  - Kadraja girebilecek **herkesin (%100 — ayna yansımaları dahil!)** `18+` olduğunu ve imzalı onam verdiğini doğrulayın.
  - Kamera arkasından izinsiz eğitmen, öğrenci veya ziyaretçi geçiyorsa aynaları kapatın veya kadraj açısını değiştirin.
- [ ] **7. Kamera, Kadraj ve Çoklu Açı Kurulumu:**
  - **Tüm Vücut + Zemin Teması Kuralı:** Baştan ayağa kadraj alın ve **ayakların altında mutlaka görünür zemin payı bırakın** (zemin çizgisi *tendu* vs. *dégagé*, *plié* topuk teması ve *pointe/demi-pointe* tespiti için zorunludur).
  - **Açılar:** **Ön (`0°`)**, **çapraz (`45°`)** ve **yan profil (`90°`)** açılardan çekim yapın (özellikle *arabesque* ve *attitude derrière* pozlarında arka dizin düz mü bükülü mü olduğu ancak profil/çapraz açıda netleşir).
  - **Çoklu Kamera Kilidi:** Aynı anda iki kamera çalışıyorsa (ör. ön + yan), başta klaket/alkış kullanın ve eşzamanlı **tüm** kameraları bire bir aynı `session_id` ve `performer_group_id` koduyla etiketleyin.
  - **Kamera Ayarları:** Hareket bulanıklığını önlemek için hızlı enstantane kullanın (ör. `1/500s+`), doğal en-boy oranını koruyun, güzelleştirme filtresi veya yapay zekâ büyütme (*upscaling*) kullanmayın.
- [ ] **8. Her Çekim Bloğunu Kodla İşaretleyin (Gerçek İsim Yasak):**
  - Blok başında küçük bir tahtaya `session_id` ve poz kodunu yazın veya çekim numaralarını `03_poz_bazli_cekim_listesi_tr.md` listesine göre kaydedin.

---

## Bölüm C — Çekimden Hemen Sonra (Aktarım, Parmak İzi ve Güvenlik)

- [ ] **9. Erişim Kontrollü Yerel Kasaya Aktarım (Herkese Açık Bulut / Git Deposu Yasak):**
  - Ham dosyaları şifreli yerel depolamaya kopyalayın. Ham fotoğraf veya videoları **asla** Git deposuna veya yetkisiz paylaşımlı sürücülere yüklemeyin.
  - Tutulan her kareye `smp_p001_0001` gibi opak bir `sample_id` atayın; dosya adında dansçı adı, stüdyo adresi veya tarih bulundurmayın.
- [ ] **10. SHA-256 Parmak İzi ve Türetilmiş Bağlantı Kaydı:**
  - Her özgün dosyanın SHA-256 özetini hesaplayıp kaydedin (`source_revision_sha256`).
  - İleride bir kareden kırpma/ROI çıkarılırsa üst varlığın ID'sini `derived_from_asset_id` alanına yazın; böylece türetilmiş görsel asla üst varlığından farklı bir veri bölümüne düşmez.
- [ ] **11. Varlık Başına Haklar ve Saklama Politikası Kaydı (`RETENTION-POLICY-V1`):**
  - Onaylanan her varlık için `06_asset_rights_and_training_permission_checklist.csv` dosyasında bir satır doldurun ve sürümlü silme/saklama politikası kimliğini (`retention_deletion_ref`, örn. `RETENTION-POLICY-V1`) işleyin.
- [ ] **12. İnceleyicilere Göndermeden Önce Hızlı Kalite Kapısı:**
  - Kazara göz kırpma, aşırı hareket bulanıklığı veya aynada izinsiz yabancı kişi görünen kareleri ayıklayın.
  - **Kasıtlı** yakın komşu zor negatifleri (pointe ayakkabıda düz taban basış, arkada bükülü vs. düz bacak, yerden kalkık vs. yere değen ayak ucu) koruyun ve kör insan incelemesi bitmeden görsellere hiçbir model tahmini iliştirmeyin.

---

## Set İçi Hızlı İmza ve Onay Kartı (Her Oturum İçin Bir Kart)

| Alan | Kayıt |
|---|---|
| **Oturum Kodu (`session_id`)** | `_____________________` |
| **Performans Kodu / Kodları (`performer_group_id`)** | `_____________________` |
| **Grup Kodu (`group_id`)** | `_____________________` |
| **Çekim Tarihi (`YYYY-AA-GG`)** | `_____________________` |
| **Ortam (`studio_daylight` / `studio_tungsten` / `stage_dark`)** | `_____________________` |
| **`18+` Kimlik Yüz Yüze Bakıldı mı? (Sıfır Kimlik Kopyası!)** | `[ ] EVET (Kontrol Eden Rolü: ___________)` |
| **Yazılı Telif + Performans / Model Ağırlık Onamı İmzalandı mı?** | `[ ] EVET (Ref: ___________)` |
| **Bulut GPU Aktarım İzni (`cloud_transfer_cleared`)?** | `[ ] EVET (true)` / `[ ] HAYIR (false — Yalnızca Yerel Kasa)` |
| **Ayna ve Kadrajda İzinsiz Kişi Yok Kontrolü Tamam mı?** | `[ ] EVET` |
| **Koordinatör Baş Harfleri / İmza** | `_____________________` |
