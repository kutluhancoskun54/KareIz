# Kareİz · Türkçe kılavuz

Windows 11 ve 64 bit Python 3.12 ile çalışır. Ek Python paketi gerekmez. Baslat.cmd dosyasını açıp bir mod seç.

1. **Demo** sentetik karelerle düşüş ve yeniden bağlanma örneğini gösterir.
2. **Sistem** 60 saniye boyunca CPU, System, DPC, ISR, bellek ve varsa NVIDIA ekran kartı sayaçlarını ölçer. Bu mod FPS üretmez.
3. **Oyun + sistem** için Intel PresentMon 2.6.1 gerekir. [Kurulum](README.md#timed-game-capture). Oyunu aç, Görev Yöneticisi → Ayrıntılar bölümünden işlem kimliğini (PID) gir. Süreyi saniye olarak seç. Yalnızca PresentMon için yönetici izni istenir. Onay penceresi odağı alabilir. Ölçümü maçtan önce başlat. Süre bitince rapor açılır. Konsolu erken kapatırsan PresentMon süre dolana veya oyun kapanana kadar çalışabilir.
4. **CSV** var olan bir PresentMon kaydını okur. Birden çok oyun varsa komut satırında --pid kullan.

Konsol odaktayken D düşüşü, R yeniden bağlantıyı işaretler. Önceki ve sonraki 30 saniyede bulunan kareler karşılaştırılır. Alt+Tab, menü ve yükleme süreleri dahildir. Grafik çubuklarının üzerinde bekleyerek zaman aralığını ve FPS değerini görebilirsin.

## Ölçüm yöntemi

En çok kayıt içeren işlem ve sunum zinciri seçilir. Ortalama FPS, 1000'in geçerli kare aralıklarının milisaniye ortalamasına bölümüdür. %1 düşük için en yavaş %1 kullanılır. 100 kareden azsa bu sonuç gösterilmez. P99, aralıkların %99'unun aşmadığı süredir. Grafik, uygulamanın sunduğu kareleri ölçer. Monitörde gösterilen kare sayısı farklı olabilir.

Raporlar runs/ altında ayrı klasörlere yazılır. Ham CSV oyun adı ve PID içerebilir. Ham kayıtları paylaşma. Eksik sensörler boş bırakılır. Sistem ayarı değişmez. Yeni sürümün canlı oyun kaydı henüz uçtan uca doğrulanmadı.
