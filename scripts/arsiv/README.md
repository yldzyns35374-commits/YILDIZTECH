# Arşiv: tek seferlik veri betikleri

Bu betikler BÖRÜ'nün niyet verisini (`server/ai/training/intents.json`) ve modelini
V4–V6 sürümlerinde üretmek için **bir kez** çalıştırıldı. Sonuçları zaten
`intents.json` ve `database/model/intent_model.json` içinde. Uygulama bunları
kullanmaz; verinin nasıl oluştuğunu görmek için saklanıyorlar.

| Betik | Ne yaptı |
|---|---|
| `upgrade_data.py` | V4: niyet örneklerini genişletti |
| `upgrade_model.py` | V4: sinir ağını 2 gizli katmana çıkarıp yeniden eğitti |
| `upgrade_v5.py` | V5: araç ve cihaz niyetlerinin örneklerini çoğaltıp modeli büyüttü (128+64 nöron) |
| `upgrade_v6_data.py` | V6: her niyete 50–80 örnek ekleyip modeli yeniden eğitti |
| `fix_pendik.py` | "Pendik" ve "ne anladın" yanlış sınıflandırma düzeltmesi |

**Tekrar çalıştırma.** Gerekmedikçe çalıştırma: `intents.json` dosyasını değiştirir.
Gerekirse proje kökünden çalıştır:

```bash
PYTHONPATH=. python scripts/arsiv/upgrade_v5.py
```

Normal yeniden eğitim için `boru-train` veya sohbette `yeniden eğit` kullan.
