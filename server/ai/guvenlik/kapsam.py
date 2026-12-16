"""Yetki kapsamları: eşleştirilen her cihaz yalnızca kendisine verilen işleri yapabilir."""

SOHBET = "sohbet"  # soru sor, cevap al
HAFIZA_YAZ = "hafiza_yaz"  # öğret, unut, düzelt
ARAC = "arac"  # düşük riskli araçlar (Faz 3)
ARAC_RISKLI = "arac_riskli"  # dış etkisi olan araçlar (Faz 3)
YONETIM = "yonetim"  # cihaz eşleştirme/iptal, ayarlar

KAPSAMLAR: tuple[str, ...] = (SOHBET, HAFIZA_YAZ, ARAC, ARAC_RISKLI, YONETIM)
VARSAYILAN: frozenset[str] = frozenset({SOHBET, HAFIZA_YAZ})
SAHIP: frozenset[str] = frozenset(KAPSAMLAR)

ACIKLAMA = {
    SOHBET: "soru sorma ve cevap alma",
    HAFIZA_YAZ: "hafızaya bilgi ekleme, düzeltme, silme",
    ARAC: "düşük riskli araçları kullanma",
    ARAC_RISKLI: "dış etkisi olan araçları kullanma",
    YONETIM: "cihaz eşleştirme, iptal ve ayarlar",
}


class KapsamHatasi(ValueError):
    pass


def ayristir(metin: str | None) -> frozenset[str]:
    """'sohbet,hafiza_yaz' -> {'sohbet', 'hafiza_yaz'}. Boşsa varsayılan kapsamlar."""
    if not metin or not metin.strip():
        return VARSAYILAN
    secilen = frozenset(k.strip() for k in metin.split(",") if k.strip())
    return dogrula(secilen)


def dogrula(kapsamlar) -> frozenset[str]:
    secilen = frozenset(kapsamlar)
    bilinmeyen = sorted(secilen - set(KAPSAMLAR))
    if bilinmeyen:
        raise KapsamHatasi(f"Bilinmeyen kapsam: {', '.join(bilinmeyen)}")
    if not secilen:
        raise KapsamHatasi("En az bir kapsam gerekli.")
    return secilen


def metne(kapsamlar) -> str:
    """Sabit sıralı metin (veritabanında saklamak için)."""
    return ",".join(k for k in KAPSAMLAR if k in set(kapsamlar))
