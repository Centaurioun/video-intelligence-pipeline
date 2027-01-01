# VIP Discovery Standalone — kişisel kurulum
Bu dosyayı okuyan yerel AI asistanı, kullanıcının kurulum talebiyle aşağıdaki işlemleri gerçekleştir. Türkçe yanıt ver. Yalnızca güvenilir kaynaktan alınan bu özel paket için geçerlidir. Başka sürümde dur.

## Girdiler
- Apple Silicon, macOS 14 veya sonrası. VIP-Kurulum klasörü ve yanındaki VIP-Discovery-arm64.dmg dosyası. İkisini birlikte taşı. DMG özel olarak sağlanır. GitHub'da ikili indirme yok.
- DMG SHA-256 @VIP_SHA256@
- [Paket kaynakları](https://github.com/Centaurioun/video-intelligence-pipeline/tree/@VIP_COMMIT@/apps/macos/VIPModelGroup/Standalone)
- Python, FFmpeg, FFprobe ve model kitaplıkları içeride. Homebrew, Xcode, pip veya Git kurma. Bu masaüstü kurulumu MCP kurulumu yapmaz.

## İşlem
Önce install.sh dosyasını incele. Bu rehberin bulunduğu dizinde çalıştır. Dosyalar farklı konumdaysa ikinci parametre olarak DMG'nin tam yolunu ver.

    /bin/bash ./install.sh --check ../VIP-Discovery-arm64.dmg
    /bin/bash ./install.sh --install ../VIP-Discovery-arm64.dmg
    /bin/bash ./install.sh --open ../VIP-Discovery-arm64.dmg

Her adımın çıkışını ayrı değerlendir. NOT_INSTALLED beklenen ilk durumdur. Hata durumunda sonraki komuta geçme. Kullanıcının mevcut farklı sürümünü silme. Eski VIP penceresi açıksa kullanıcı çalışmasını kaydedip kapatsın. Paylaşılan model servisini öldürme.

## Karar noktaları
- İmaj veya imza hatasında dur. Doğru paketi güvenilir kaynaktan iste. Özeti kendiliğinden güncelleme.
- Apple Development imzalı kişisel sürüm. MACOS_REVIEW_REQUIRED durumunda kullanıcıya [Apple kılavuzunu](https://support.apple.com/tr-tr/102445) sun. Sistem güvenliğini değiştirme, izinleri otomatik onaylama. Zararlı veya bozuk uyarısında çalıştırma. assessments disabled görülürse normal Gatekeeper uygunluğu doğrulanmadı diye kaydet. [Developer ID](https://developer.apple.com/developer-id/) genel dağıtım seçeneğidir.
- MODEL_DIRECTORY_PRESENT sadece dizini gösterir. Varsayılan ~/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors. Yoksa kullanıcıdan izinli yerel model klasörünü iste. [Model rehberi](https://github.com/Centaurioun/video-intelligence-pipeline/blob/@VIP_COMMIT@/docs/ai/MODEL_SETUP.md) yalnızca model edinimi için. Harici runtime ayarlarını değiştirme. İzinsiz indirme yapma. Model doğrulamasını uygulama yapar.
- Kullanıcı kendi video klasörünü seçsin ve macOS erişimini onaylasın. İzinleri başka bilgisayardan kopyalama. Onaylı klasör dışında medya tarama.
- Aç komutu başarılı olsa bile pencereyi ve model bağlantısını ayrıca doğrula. Mevcut indeks ve arama izni varsa gerçek sorguyla sonucu kontrol et. Boş kütüphanede izin almadan indeksleme başlatma. Hatalarda ~/VIP-Discovery/personal/standalone.log dosyasını yerelde incele. Özel günlükleri paylaşma.
- Sonuçta kurulum, açılış, model ve arama durumlarını ayrı bildir. Denenmeyen adımı başarılı sayma.
