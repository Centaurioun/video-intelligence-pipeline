# VIP — arka planda an bulma ve istek üzerine oynatma

28 Aralık 2026 · B2 · Tasarım · #593 / 51cabc0f210e

## Kullanıcı kararı

Codex veya başka bir istemci, bir yaratıcı brief için videoları ve kullanılabilecek zaman aralıklarını kendisi bulur. Arama, kare inceleme, karşılaştırma ve alternatif üretimi pencere açmaz ve ses çıkarmaz. Kullanıcı açıkça bir anı görmek isterse bilgisayarında o an duraklatılmış olarak açılır. Kesme, dışa aktarma, render ve Premiere kontrolü bu kapsamın dışında.

## Yaklaşımlar

Önerilen küçük bağımsız AVPlayer, ana uygulama kapalıyken de çalışır. Paketleme ve süreç yönetimi gerektirir. Ana uygulamaya yönlendirme mevcut ekranları kullanır ancak açılış ve seçim durumuna bağlıdır. Varsayılan oynatıcı kolay açılır fakat konum doğrulaması oynatıcıya göre değişir. Kullanıcı ilk yaklaşımın davranışını onayladı. Uygulama ayrıntıları geliştiriciye bırakıldı.

## İlk teslimat

- Yerel MCP sunucusunda ayrı izinle sunulan library_open_moment aracı, library_id, generation, occurrence_id ve window_fingerprint alır. İstemciden yol, URL, komut veya serbest saniye almaz. Mevcut dört aracın çağrıları oynatıcı başlatamaz. Aracın yerel yan etkisi açıklanır. İstemci yalnız doğrudan açma isteğinde çağırır. Sunucu sohbet metninden niyeti çıkaramaz.
- İzin, kütüphane kapsamı, yayın, kaynak revizyonu ve bağlama uygunluğu yeniden doğrulanır. DeliveryService.library_playback ve mevcut zaman dönüşümü kullanılır. Kaynak yolu yalnız yerel süreçler arasında kalır. Eski kurulu indeksler mevcut V1 okuyucuyla, yeni biçim kendi doğrulayıcısıyla açılır. Uyumsuzlukta otomatik geçiş yok.
- Seçilen pencerenin başlangıcı varsayılandır. Kaynak PTS, akış başlangıcı, timebase ve edit listesi üzerinden oynatıcı zamanı hesaplanır. Kesin hareket başlangıcı iddiası yoktur. Oynatıcı sessiz ve duraklatılmış kalır. Hazırlık, seek ve çözülen görüntü doğrulanmadan başarı bildirilmez. AVPlayerItemVideoOutput üzerinden gösterilen örneğin zamanını, istenen konumu ve gerçekleşen zamanı ayır. Aynı öğe ve istek için örnek eşlemesi doğrulanamazsa ayrı doğrulanamadı durumu döndür.
- Hatalar sınırlı kodlarla döner. İptal, eski istek, yetki reddi, değiştirilmiş dosya, desteklenmeyen akış, geçersiz eşleme ve zaman aşımında yeni pencere bırakılmaz. Eşzamanlı açma istekleri tek sahipli çalışır. Testler pencere göstermeden yapılır. Görünür oynatıcı yalnız kullanıcı isterse denenir.
- Kabul için zaman başlangıcı sıfır olmayan, değişken kare hızlı ve edit listeli örneklerde istenen anı sunum zamanına eşle. Gerçek arama sonucunda gösterilen örneğin ilgili zaman aralığına düştüğünü doğrula. Eski nesil, yabancı kütüphane, yanlış pencere, yol girdisi ve zaman aşımını reddet. Dört eski aracın davranışını ve sessiz çalışmayı tekrar dene. Yeni yeteneği kapatınca eski bağlantı korunur.

## Arama ve değerlendirme

87 kaynak ve 411 pencereli ballet ana örneklemdir. 8 kaynaklı örnek kütüphanesi ayrı tutulur. Türkçe ve İngilizce eşdeğer sorgular için MOMENT ve VIDEO ilk beşini karşılaştır. İlk on sırada benzersiz kaynakları say. Sıra, kaynak ve pencere kimliğiyle aynı görüntüyü iki kez etiketleme. Görünür bar, ayna, el teması, kadraj engeli ve kullanılabilirliği ayrı değerlendir. Yaş ve kimlik çıkarma. Belirsiz veya eksik görüntü olumlu sayılmaz. Hareket için zaman sıralı en az üç ayrı örnek ara. Tek kareden hareket sonucu çıkarma.

Önce mevcut sıralamayı kaydet. Ardından sorgu çeşitlendirme, sıraları birleştirme ve aynı kaynaktan benzer pencereleri azaltmayı karşılaştır. İlk beşte doğrulanmış uygunluk, farklı kaynak sayısı, tekrar oranı, ilk sonuç gecikmesi ve araç çağrı sayısını raporla. Aynı örnekle hem ayarlama hem başarı iddiası yapma. Ayrı sorgularda kalite düşerse önceki varsayılanı koru. Yerel gerçek görüntüler ve yollar PR içeriğine girmez.

## Sonraki teslimatlar

1. MCP ve CLI aynı işlemleri çağırır. Masaüstü aynı sözleşmeleri tüketir. Üç yüzeyde aynı girdinin kaynak, pencere, izin ve hata eşitliğini test et. Kütüphaneler arası arama, yetkili dosya adı, referans kareyle benzerlik ve yan yana karşılaştırma ekle.
2. Koleksiyon yazma ve klasör ekleme, indeksleme, iptal ve yeniden deneme ayrı yetkilerdir. Önce salt okunur keşif, sonra yinelenen isteği tanıyan işlemler ve ilerleme takibi. Kaynak değişikliği yok.
3. 30 veya 45 saniyelik brief için 10–15 farklı aday seçki hedefle. Her aday kaynak kimlikleri, kullanılabilir aralıklar, görsel kanıt, yaklaşık toplam ve eksikleri içerir. Aynı kaynağın örtüşen anlarını tekrarlama. Yeterli çeşitlilik yoksa daha az seçenek ver. Bunlar aday listeleridir. Kurgu zaman çizelgesi veya çıktı dosyası oluşturulmaz.
4. 400 saat ve 1000 video hedefini gerçek ölçüm yapılana kadar ölçek hedefi olarak tut. Soğuk ve sıcak sorgu gecikmesi, bellek, indeks büyüklüğü, yeniden indeksleme maliyeti ve görsel inceleme bütçesini ölç. Stitch için ayrı görevler açmadan önce güncel PR ve dosya sahipliğini denetle. Ortak sözleşmeler tek sahibin kontrolünde kalır. Otomatik merge yok.

## Uygulayıcı kararları ve ölçüm sınırı

Yerel settings.json içindeki playback_library_ids listesi izin kapsamıdır. Varsayılan boş. Kurulu Codex için mevcut iki izinli kütüphaneyle kesişim alınır. Her açma çağrısında yeniden okunur. Eksik, bozuk veya kaldırılmış izin yeni açmayı reddeder. Araç görünürlüğü sunucu yeniden başladığında güncellenir. Açık bir pencere önceki iznin geri alınmasıyla kendiliğinden kapanmaz. MCP istemcisi yalnız kullanıcının belirli sonucu ekranda açma talimatında çağırır. “Bul”, “incele”, “hazırla” veya “Reels öner” bunu tetiklemez. CLI için açık open komutu, masaüstü için oynatma düğmesi aynı niyetin karşılığıdır.

Kalite ölçümünde aynı pencereyi tek kez etiketle ve sıralama bilgisini gizle. Ayrı tutulan sorgular için ölçütleri önceden sabitle. İki değerlendirme arasında görüş ayrılığı varsa belirsiz olarak raporla ve uyumu belirt. İkinci değerlendirme yoksa sonuç keşif amaçlıdır. Görselin engellenmesi, temasın görünmemesi ve hareketin doğrulanamaması ayrı alanlardır. Çeşitlilik kazancı tek başına sıralama değişikliğini haklı çıkarmaz.
