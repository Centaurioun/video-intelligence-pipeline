# Pozitif, Sınır, Zor Negatif ve Belirsiz Değerlendirme Matrisi
*(Veri Seti İnceleyicileri ve Hakemler İçin Hızlı Masaüstü Rehberi — Teknik Bilgi Gerektirmez)*

**Bu Rehber Nasıl Kullanılır?**  
`05_annotation_and_adjudication_template.csv` dosyasındaki her satırı değerlendirirken tek bir soruyu yanıtlarsınız:  
**"Bu fotoğraf, arama sorgusunun istediği şeyi açıkça gösteriyor mu?"**

Değerlendirmede **dört aktif karar** vardır (henüz incelemediğiniz satırlar ise `UNJUDGED` olarak kalır):

| Seçenek (`relevance_state`) | Sayısal Not (`grade`) | Sade Türkçe Anlamı |
|---|---|---|
| **`STRICT`** | `3` | **Evet — Tartışmasız Tam Eşleşme.** Zorunlu vücut ipuçlarının tamamı açıkça görünüyor ve karıştırılabilecek tüm tuzaklar elenmiş. |
| **`BROAD_ONLY`** | `1` veya `2` | **Kısmen / Geniş Anlamda İlgili, Ama Tam Değil.** Klasik bale veya ilgili genel aile açıkça var, ancak aranan kesin kuraldan biri eksik (ör. *attitude derrière* aranırken *attitude devant* görünmesi, ya da belirli bir poz aranırken genel bale stüdyosu görünmesi). |
| **`IRRELEVANT`** | `0` | **Açıkça Bu Kavram Değil.** Vücudu veya sahneyi yeterince net görüyoruz ve bunun başka bir şey olduğundan eminiz (kasıtlı zor negatif tuzaklar dahil!). |
| **`UNKNOWN`** | *(Hücreyi BOŞ bırakın!)* | **Anlaşılamıyor / Kısmen Gizli / Geçiş Anı.** Ayaklar kesilmiş, arka diz etek/kişi arkasında kalmış, ışık çok karanlık veya kare hareket arası bulanık. **"Anlaşılamıyor" için ASLA `0` yazmayın!** |

---

## 6 Temel Statik Poz İçin Görsel Karar Matrisi

| Sorgu Kavramı | `STRICT` (`grade = 3`) — Mutlaka Görünmeli | `BROAD_ONLY` (`grade = 1` veya `2`) — Yakın / Geniş Eşleşme | `IRRELEVANT` (`grade = 0`) — Açık Zor Negatif Tuzaklar | `UNKNOWN` *(Not hücresi BOŞ kalmalı!)* — Ne Zaman Çekinilir? |
|---|---|---|---|---|
| **1. `arabesque`** | • Taşıyıcı bacak yerde.<br>• Çalışan bacak arkaya kalkık.<br>• **Arka diz açıkça düz**.<br>• Herhangi bir klasik kol (1.–4.) uygundur. | • Klasik bale olduğu kesin bir prova/sahne karesinde ilişkili klasik uzanış (ör. çok alçak *tendu derrière* kalkışı veya disiplin kesin ama yüksekliği sınırda kare, `grade=1`). | • **Attitude derrière** (arka diz açıkça bükülü).<br>• **Arabesk müzik** konser şarkıcısı/orkestrası.<br>• Tütüyle düz ayakta duruş.<br>• Spor esnetmesi / bale dışı hamle. | • Arka bacak veya diz kadraj dışı, tütü/etek arkasında kalmış veya tam önden çekim nedeniyle diz düzlüğü seçilemiyor.<br>• Düz mü bükülü mü anlaşılamayacak kadar karanlık/bulanık. |
| **2. `attitude_derriere`** | • Tek bacak dengesi.<br>• Gövde arkasında kalkık bacakta **belirgin diz bükümü**.<br>• Dışa dönük klasik hat. | • *Attitude devant* (öne) veya *attitude à la seconde* (yana) — açıkça bir *attitude*, ama *derrière* değil (`grade=2`). | • **Arabesque** (arka bacak açıkça düz).<br>• **Retiré** (ayak dizde, arkaya uzanım yok).<br>• Bale dışı yoga/jimnastik pozu. | • Kamera açısı arka bacağın bükülü mü düz mü olduğunu gizliyor.<br>• Arka bacak üzerinde yoğun hareket bulanıklığı veya gölge var. |
| **3. `retire`** | • Tek bacak dengesi.<br>• Dışa dönük (*turnout*) çalışan uyluk.<br>• **Pointli ayak taşıyıcı dizde/yanında açıkça sabit**. | • Sabit alçak *sur le cou-de-pied* (ayak bilek hizasında) veya tartışmasız klasik tek bacak dönüş hazırlığı (`grade=1..2`). | • **Plié** (iki ayak zeminde).<br>• **Arabesque** / **Attitude**.<br>• Dışa dönüşsüz paralel "flamingo" esnetmesi.<br>• Barda nötr duruş. | • Ayağın bir tekme/dönüş için içinden geçtiği geçiş anı (*passé* / `mouvement_ambigu`) gibi görünüyor veya taşıyıcı diz kapalı/gizli. |
| **4. `plie`** | • **Her iki diz açıkça bükülü** ve **dışa dönük (*turnout*) bale duruşunda** (1., 2., 4. veya 5.).<br>• Ayaklar zeminde görünür. | • Kısmi/açılı dışa dönüşlü ama klasik bale ısınması olduğu kesin diz bükümü (`grade=1`). | • **Bale dışı spor squat'ı** (paralel ayak/diz, *turnout* yok).<br>• **Retiré** (tek bacak tutuş).<br>• Gergin düz dizle ayakta duruş. | • Dizler veya ayaklar alt kenardan kesilmiş ya da uzun etek diz bükümünü tamamen örtmüş. |
| **5. `tendu`** | • Düz çalışan bacak dışa uzanmış.<br>• **Pointli ayak/parmak ucu zemine açıkça değiyor**.<br>• Taşıyıcı bacak ağırlık taşıyor. | • Bale formu açık olan çok alçak uzanış veya tam uzanış öncesi klasik hazırlık konumu (`grade=1`). | • **Havada duran ayak (*dégagé* yüksekliği)**: pointli ayak ucu ile zemin arasında açık boşluk görünüyor!<br>• **Plié**.<br>• 1. pozisyonda düz duruş. | • Zemin çizgisi kadrajdan kesilmiş, sahne sisi/perdeyle örtülmüş veya gölge nedeniyle parmak ucunun yere değip değmediği seçilemiyor. |
| **6. `pointe_demi_pointe`** | • Ağırlık açıkça **pointe ayakkabı ucunda** (`en pointe`) VEYA **topukları yerden kalkmış yüksek parmak köklerinde** (`demi-pointe`) taşınıyor. | • Etek/açı nedeniyle bir topuğun yüksekliği kısmen örtülü olsa da düz taban olmadığı kesin bale dengesi (`grade=1`). | • **Pointe ayakkabıyla düz taban basış** (topuklar yerde!).<br>• Topukları yerde *plié*.<br>• Bale dışı yalınayak yürüyüş. | • Ayak bilekleri/ayaklar kesilmiş ya da topukların yerden kalkıp kalkmadığını göremeyecek kadar karanlık. |

---

## Ortam, Kostüm ve Bale-Dışı Kontroller İçin Görsel Karar Matrisi

| Sorgu Kavramı | `STRICT` (`grade = 3`) | `BROAD_ONLY` (`grade = 1` veya `2`) | `IRRELEVANT` (`grade = 0`) | `UNKNOWN` *(Boş Not!)* |
|---|---|---|---|---|
| **`studio_de_danse`** | Bar, boy aynası, marley zemin veya bale sınıfı düzeni görünen prova salonu. | Dans kıyafeti veya prova ipucu bulunan iç mekân (`grade=1`). | Tiyatro perdeli gösteri sahnesi (`theatre`), açık hava park, konser salonu. | Yalnızca yüz/üst gövde gösteren çok yakın çekim (mekân ipucu yok). |
| **`theatre`** | Yükseltilmiş sahne, tiyatro perdeleri/kulis, sahne spotları veya seyirci salonu. | Sahne ışık düzeneği bulunan prova salonu (`grade=1`). | Bar ve aynalı aydınlık gündüz prova stüdyosu (`studio_de_danse`). | Arka planı hiç görünmeyen yakın çekim. |
| **`tutu`** | Açıkça **yapısal katmanlı tül tütü** (klasik tabak tütü veya baldır boyu romantik tütü). | Bale ortamında yumuşak bale eteği/kostümü (`grade=1` yalnızca geniş kostüm sorgusunda; katı `tutu` için `IRRELEVANT`). | Sade mayo + tayt, şeffaf bağlamalı etek, günlük/spor kıyafet. | Bel yukarısından aşırı kırpılmış kare. |
| **`barre_practice`** | Stüdyo ahşap/metal **barı açıkça görünür** ve dansçı(lar) barı kullanıyor veya yanında çalışıyor. | Bar görünmeyen ama ayna/marley zemini açık bale stüdyosu (`grade=1`). | Bar bulunmayan orta sahne veya dış mekân; içkili mekan ("bar")! | Arka plan ekipmanının görünmediği yakın kadraj. |
| **`danse_non_ballet`** | Açıkça bale-dışı etkinlik (hip-hop, caz, yoga, yürüyüş, basketbol, konser şarkıcısı). | Klasik bale tekniği içermeyen belirsiz çağdaş hareket (`grade=1`). | Klasik bale pozu (*arabesque*, *plié*, *tendu* vb.) veya bale bar dersi. | Kişinin ne yaptığı anlaşılamayacak kadar karanlık/kesik. |
| **`arabesk_music`** | Türkçe *arabesk* müzik şarkıcısı/çalgıcısı konser sahnesi (sıfır bale). | Bale dışı müzik konser sahnesi (`grade=2`). | Klasik bale *arabesque* pozu (ışıklı bir tiyatro sahnesinde bile!). | Enstrüman veya poz ipucu vermeyen karanlık bulanık siluet. |

---

## Her Satırı Kaydetmeden Önce İnceleyici Öz-Denetim Listesi

1. Aslında *"ayakları/dizi/zemini göremiyorum"* demek istediğim bir satıra yanlışlıkla `0` yazdım mı? -> Hemen `UNKNOWN` olarak düzeltin ve **`grade` hücresini tamamen BOŞ bırakın**!
2. `sample_id` veya `reviewer_notes` alanına gerçek bir kişinin adını ya da bilgisayar dosya yolunu yazdım mı? -> Silin! Yalnızca opak ID kullanın (`smp_...`, `rev_...`).
3. Tereddüt veya sınır durumu var mı? -> `uncertainty` sütununa kısa ve sade bir not yazın ve kıdemli bale SME hakem değerlendirmesi (`adjudication_ref`) için işaretleyin.
