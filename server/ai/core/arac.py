"""BÖRÜ - Araç simülasyonu (metin tabanlı).

Gerçek araç değil, durum makinesi. Niyetleri alır, araç durumunu günceller,
Türkçe cevap döndürür. Kalıcı değil — uygulama kapanınca sıfırlanır.
"""

from server.ai.core.matcher import normalize


class Arac:
    def __init__(self):
        self.motor = False
        self.hiz = 0
        self.vites = "bos"
        self.el_freni = True
        self.yon = "ileri"
        self.konum = 0

    def handle(self, intent: str, text: str) -> str:
        if intent == "arac_calistir":
            return self.calistir()
        if intent == "arac_durdur":
            return self.durdur()
        if intent == "arac_hizlan":
            return self.hizlan()
        if intent == "arac_fren":
            return self.fren()
        if intent == "arac_don":
            return self.don(text)
        if intent == "arac_durum":
            return self.durum()
        return "Bunu anlayamadım."

    def calistir(self) -> str:
        if self.motor:
            return "Motor zaten çalışıyor. 🚗"
        self.motor = True
        self.vites = "1"
        self.el_freni = True
        return "Motor çalıştı. Vites 1'de, el freni çekili. Hazırım. 🚗"

    def durdur(self) -> str:
        if not self.motor:
            return "Motor zaten kapalı."
        if self.hiz > 0:
            return f"Önce durmam lazım. Şu an {self.hiz} km/s hızla gidiyorum. 'fren yap' de."
        self.motor = False
        self.vites = "bos"
        self.el_freni = True
        return "Motor durduruldu. Park halindeyim. 🅿️"

    def hizlan(self) -> str:
        if not self.motor:
            return "Önce motoru çalıştır: 'araba çalıştır'."
        if self.el_freni:
            self.el_freni = False
            return "El frenini indirdim. Şimdi gaza basabilirsin."
        self.hiz += 20
        if self.hiz > 120:
            self.hiz = 120
            return "Maksimum hız 120 km/s. Daha fazla gitmiyorum. 🚗💨"
        self.vites = str(min(5, 1 + self.hiz // 20))
        self.konum += self.hiz // 10
        return f"Hız {self.hiz} km/s. Vites {self.vites}. İlerliyorum. 🚗"

    def fren(self) -> str:
        if not self.motor:
            return "Motor çalışmıyor, fren yapacak bir şey yok."
        if self.hiz == 0:
            return "Zaten duruyorum."
        self.hiz = max(0, self.hiz - 30)
        if self.hiz == 0:
            self.el_freni = True
            self.vites = "1"
            return "Durdum. El freni çekili. 🛑"
        return f"Yavaşlıyorum. Hız {self.hiz} km/s."

    def don(self, text: str) -> str:
        if not self.motor:
            return "Motor çalışmıyor, dönemem."
        if self.hiz == 0:
            return "Durduğum yerde dönemem. Önce ilerle."
        low = normalize(text)
        if "sag" in low:
            self.yon = "sag"
            return "Sağa dönüyorum. Direksiyon sağa kırıldı. ➡️"
        if "sol" in low:
            self.yon = "sol"
            return "Sola dönüyorum. Direksiyon sola kırıldı. ⬅️"
        if "geri" in low:
            self.yon = "geri"
            self.hiz = 0
            self.vites = "R"
            return "Geri vitese geçtim. Geri gidiyorum."
        return "Hangi yöne döneceğimi anlayamadım. 'sağa dön' veya 'sola dön' de."

    def durum(self) -> str:
        if not self.motor:
            return "Motor kapalı. Park halindeyim. 🅿️"
        fren = "çekili" if self.el_freni else "indirilmiş"
        return (
            f"Motor: açık | Hız: {self.hiz} km/s | Vites: {self.vites} | "
            f"El freni: {fren} | Yön: {self.yon} | Konum: {self.konum} m"
        )
