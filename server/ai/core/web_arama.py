"""Canlı web araması: güncel bilgi gereken sorular internette aranarak cevaplanır.

Aramayı Groq'un `groq/compound` sistemi kendi sunucusunda yapar (aynı Groq anahtarı
yeter). BÖRÜ yalnızca son cevabı ve kaynak adreslerini alır; bulunan sayfalardaki
metinler BÖRÜ'ye komut olarak verilmez ve hafızaya kendiliğinden yazılmaz.

Ne zaman aranır (ayarlar.web_arama):
- otomatik (varsayılan): `ara: ...` komutu ve güncel bilgi isteyen sorular
- komutla: yalnızca `ara: ...`
- kapali: hiç
"""

import re

ARA_KALIBI = re.compile(
    r"^(?:ara\s*:|(?:internette|webde|web'de|netten)\s+ara\s*[:,]?|google'?la\s*[:,]?)\s*(.+)$",
    re.IGNORECASE | re.DOTALL,
)

_GUNCEL = re.compile(
    r"\b("
    r"bugün(?:kü)?|dün(?:kü)?|şu an(?:ki)?|şuan(?:ki)?|bu hafta|bu ay|bu sene|bu yıl|"
    r"geçen hafta|son dakika|güncel|en son|son çıkan|yeni çıkan|yakında çıkacak|"
    r"haber(?:ler|i)?|gündem|fiyat(?:ı|ları)?|kaç (?:tl|lira|dolar|euro)|dolar|euro|"
    r"sterlin|altın|gram altın|bitcoin|kripto|borsa|bist|döviz|kur(?:u)?|enflasyon|faiz|"
    r"maç(?:ı|ın)?|skor|puan durumu|kim kazandı|kazanan|seçim|anket|deprem|vizyonda|"
    r"yayınlandı mı|çıktı mı|hâlâ|halen|kimdir şu an|cumhurbaşkanı|başbakan|ceo"
    r")\b",
    re.IGNORECASE,
)
_YIL = re.compile(r"\b20(?:2[5-9]|3\d)\b")


def komut_sorgusu(metin: str) -> str | None:
    """`ara: X` gibi açık bir arama komutuysa X'i döndürür."""
    m = ARA_KALIBI.match(metin.strip())
    return m.group(1).strip() if m else None


def gerekli_mi(metin: str) -> bool:
    """Soru güncel bilgi istiyor mu? (modelin bilgisi eğitim tarihinde kalır)"""
    m = metin.strip()
    if len(m) < 6 or m.endswith(":"):
        return False
    return bool(_GUNCEL.search(m) or _YIL.search(m))


def kaynakli_metin(cevap: str, kaynaklar: list[dict]) -> str:
    """Cevabın sonuna tıklanabilir kaynak listesi ekler."""
    if not kaynaklar:
        return cevap
    satirlar = [f"- {k['baslik']} — {k['url']}" for k in kaynaklar]
    return cevap.rstrip() + "\n\n**Kaynaklar:**\n" + "\n".join(satirlar)
