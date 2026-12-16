"""boru-guvenlik: cihaz eşleştirme, iptal, denetim kaydı ve TOTP yönetimi.

Bu komut sunucunun kendisinde (sahip cihazında) çalışır; ağ üzerinden erişilemez.
"""

import argparse
import getpass
import sys
from pathlib import Path

from server.ai import anayasa
from server.ai.guvenlik import kapsam, totp
from server.ai.guvenlik.depo import KOD_SURESI_SN, GuvenlikDeposu, TotpHatasi


def _totp_iste(depo: GuvenlikDeposu, neden: str, girilen: str | None) -> bool:
    if not depo.totp_var():
        return True
    kod = girilen if girilen is not None else getpass.getpass(f"TOTP kodu ({neden}): ")
    if depo.totp_dogrula(kod.strip()):
        return True
    print("✗ TOTP kodu geçersiz.")
    return False


def cmd_eslestir(depo: GuvenlikDeposu, a) -> int:
    try:
        secilen = kapsam.ayristir(a.kapsam)
    except kapsam.KapsamHatasi as e:
        print(f"✗ {e}. Geçerli kapsamlar: {', '.join(kapsam.KAPSAMLAR)}")
        return 2
    if kapsam.YONETIM in secilen and not _totp_iste(depo, "yönetim yetkisi", a.totp):
        return 1
    kod = depo.eslestirme_kodu_olustur(a.ad, secilen, sure_sn=a.sure)
    print(f"🔐 Eşleştirme kodu: {kod[:3]} {kod[3:]}")
    print(f"   Geçerlilik: {a.sure // 60} dk, tek kullanımlık.")
    print(f"   Yetkiler: {', '.join(k for k in kapsam.KAPSAMLAR if k in secilen)}")
    print("   Yeni cihazda /c sayfasını aç ve bu kodu gir.")
    return 0


def cmd_cihazlar(depo: GuvenlikDeposu, a) -> int:
    liste = depo.cihazlar(iptal_dahil=a.tumu)
    if not liste:
        print("Eşleştirilmiş cihaz yok.")
        return 0
    for c in liste:
        durum = f"İPTAL {c.iptal}" if c.iptal else f"son görülme: {c.son_gorulme or '-'}"
        print(f"  #{c.id}  {c.ad:<20} [{kapsam.metne(c.kapsamlar)}]  {durum}")
    return 0


def cmd_iptal(depo: GuvenlikDeposu, a) -> int:
    if depo.iptal(a.id, neden=a.neden or "boru-guvenlik"):
        print(f"✓ Cihaz #{a.id} iptal edildi; token'ı artık geçersiz.")
        return 0
    print(f"✗ #{a.id} numaralı etkin cihaz yok.")
    return 1


def cmd_denetim(depo: GuvenlikDeposu, a) -> int:
    for k in depo.denetim(son=a.son):
        cihaz = f" #{k['cihaz_id']}" if k["cihaz_id"] else ""
        ayrinti = " ".join(f"{x}={y}" for x, y in k["ayrinti"].items())
        print(f"  {k['ts']}  {k['olay']}{cihaz}  {ayrinti}".rstrip())
    return 0


def cmd_totp_kur(depo: GuvenlikDeposu, a) -> int:
    mevcut = None
    if depo.totp_var():
        mevcut = a.totp if a.totp is not None else getpass.getpass("Mevcut TOTP kodu: ")
    try:
        gizli = depo.totp_kur(mevcut)
    except TotpHatasi as e:
        print(f"✗ {e}")
        return 1
    print("✓ TOTP kuruldu. Doğrulayıcı uygulamana (Aegis, Google Authenticator…) ekle:")
    print(f"   Anahtar: {gizli}")
    print(f"   Adres:   {totp.kurulum_adresi(gizli)}")
    print("   Bu anahtarı kimseyle paylaşma; ekranda bir daha gösterilmez.")
    return 0


def cmd_totp_dene(depo: GuvenlikDeposu, a) -> int:
    if not depo.totp_var():
        print("TOTP kurulu değil: önce 'boru-guvenlik totp-kur'.")
        return 1
    if not _totp_iste(depo, "deneme", a.totp):
        return 1
    print("✓ Kod geçerli.")
    return 0


def cmd_dur(depo: GuvenlikDeposu, a) -> int:
    yol = anayasa.durdur(a.neden or "")
    depo.denetle("dur", neden=a.neden or "")
    print(f"⛔ DUR bayrağı kondu ({yol}). Otonom işler durur; 'boru-guvenlik devam' ile kaldır.")
    return 0


def cmd_devam(depo: GuvenlikDeposu, a) -> int:
    if not _totp_iste(depo, "otonom işleri yeniden başlatma", a.totp):
        return 1
    if anayasa.devam_et():
        depo.denetle("devam")
        print("✓ DUR bayrağı kaldırıldı.")
    else:
        print("DUR bayrağı zaten yok.")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="boru-guvenlik", description=__doc__.splitlines()[0])
    p.add_argument("--db", help="güvenlik veritabanı (varsayılan: veri klasörü)")
    alt = p.add_subparsers(dest="komut", required=True)

    e = alt.add_parser("eslestir", help="yeni cihaz için tek kullanımlık kod üret")
    e.add_argument("--ad", help="cihaz adı")
    e.add_argument(
        "--kapsam",
        help=f"virgülle ayrılmış yetkiler (varsayılan: {kapsam.metne(kapsam.VARSAYILAN)})",
    )
    e.add_argument("--sure", type=int, default=KOD_SURESI_SN, help="geçerlilik (sn)")
    e.add_argument("--totp", help=argparse.SUPPRESS)
    e.set_defaults(f=cmd_eslestir)

    c = alt.add_parser("cihazlar", help="eşleştirilmiş cihazları listele")
    c.add_argument("--tumu", action="store_true", help="iptal edilenleri de göster")
    c.set_defaults(f=cmd_cihazlar)

    i = alt.add_parser("iptal", help="cihazın erişimini iptal et")
    i.add_argument("id", type=int)
    i.add_argument("--neden")
    i.set_defaults(f=cmd_iptal)

    d = alt.add_parser("denetim", help="denetim kaydının sonunu göster")
    d.add_argument("--son", type=int, default=30)
    d.set_defaults(f=cmd_denetim)

    for ad, f, yardim in (
        ("totp-kur", cmd_totp_kur, "TOTP (iki adımlı doğrulama) kur veya yenile"),
        ("totp-dene", cmd_totp_dene, "bir TOTP kodunu dene"),
        ("devam", cmd_devam, "DUR bayrağını kaldır"),
    ):
        s = alt.add_parser(ad, help=yardim)
        s.add_argument("--totp", help=argparse.SUPPRESS)
        s.set_defaults(f=f)

    s = alt.add_parser("dur", help="acil durdurma: otonom işleri durdur")
    s.add_argument("--neden")
    s.set_defaults(f=cmd_dur)
    return p


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    depo = GuvenlikDeposu(Path(a.db)) if a.db else GuvenlikDeposu()
    return a.f(depo, a)


if __name__ == "__main__":
    sys.exit(main())
