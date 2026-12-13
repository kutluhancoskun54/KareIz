# Kareİz · Türkçe kılavuz

## Masaüstü önizlemesi · 0.2.0

Windows 11 x64 üzerinde yazılabilir bir klasörden KareIz.exe dosyasını aç. Taşınabilir sürümde Python kurulumu gerekmez. Kaynak koddan başlatmak için `python panel.py` kullan.

- **Sistem** seçip kaydı başlat. Soldaki ölçek CPU, GPU ve RAM yüzdelerini gösterir. Son 60 örnek ekranda kalır.
- **Oyun** açtıktan sonra Yenile düğmesine bas. Dota 2 ve tanınan diğer oyunlar listelenir. Diğer oyunlar için Görev Yöneticisi’ndeki sayısal PID’yi yazabilirsin.
- **FPS** için EXE yanında tools klasöründe doğrulanan PresentMon dosyası ve Windows ETW izni gerekir. Ayrıntılar [İngilizce kılavuzda](README.md#timed-game-capture). Sağdaki ölçek en son iki saniyeye ait kare hızını gösterir. Veri yoksa çizgi boş kalır. Panel kendiliğinden yönetici izni istemez. Erişim yoksa Sistem veya CSV aç seçeneklerini kullanabilirsin.
- **D / R** kısayolları panel odaktayken çalışır. Kaydı bitir ve Raporu aç ile sonuçlara bak. Kayıt en çok dört saat sürer. Raporlar uygulamanın yanındaki runs klasöründe saklanır.

Canlı oyun ölçümü henüz deneysel. Uygulama arka planda servis kurmaz. Ham verileri paylaşma.

## Kaynak sürüm ve komut satırı

Windows 11 ve 64 bit Python 3.12 ile çalışır. Ek Python paketi gerekmez. Baslat.cmd dosyasını açıp bir mod seç.

1. **Demo** sentetik karelerle düşüş ve yeniden bağlanma örneğini gösterir.
2. **Sistem** 60 saniye boyunca CPU, System, DPC, ISR, bellek ve varsa NVIDIA ekran kartı sayaçlarını ölçer. Bu mod FPS üretmez.
3. **Oyun + sistem** için Intel PresentMon 2.6.1 gerekir. [Kurulum](README.md#timed-game-capture). Oyunu aç, Görev Yöneticisi → Ayrıntılar bölümünden işlem kimliğini (PID) gir. Süreyi saniye olarak seç. Yalnızca PresentMon için yönetici izni istenir. Onay penceresi odağı alabilir. Ölçümü maçtan önce başlat. Süre bitince rapor açılır. Konsolu erken kapatırsan PresentMon süre dolana veya oyun kapanana kadar çalışabilir.
4. **CSV** var olan bir PresentMon kaydını okur. Birden çok oyun varsa komut satırında --pid kullan.

Konsol odaktayken D düşüşü, R yeniden bağlantıyı işaretler. Önceki ve sonraki 30 saniyede bulunan kareler karşılaştırılır. Alt+Tab, menü ve yükleme süreleri dahildir. Grafik çubuklarının üzerinde bekleyerek zaman aralığını ve FPS değerini görebilirsin.

## Ölçüm yöntemi

En çok kayıt içeren işlem ve sunum zinciri seçilir. Ortalama FPS, 1000'in geçerli kare aralıklarının milisaniye ortalamasına bölümüdür. %1 düşük için en yavaş %1 kullanılır. 100 kareden azsa bu sonuç gösterilmez. P99, aralıkların %99'unun aşmadığı süredir. Grafik, uygulamanın sunduğu kareleri ölçer. Monitörde gösterilen kare sayısı farklı olabilir.

Raporlar runs/ altında ayrı klasörlere yazılır. Ham CSV oyun adı ve PID içerebilir. Ham kayıtları paylaşma. Eksik sensörler boş bırakılır. Sistem ayarı değişmez. Yeni sürümün canlı oyun kaydı henüz uçtan uca doğrulanmadı.
