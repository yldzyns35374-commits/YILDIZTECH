"""boru-gelisim: BÖRÜ'nün kendi kodunu taraması, onarması, önerileri onaylama ve geri alma."""

import argparse
import getpass
import sys
from pathlib import Path

from server.ai.ols.gelisim import politika as pl
from server.ai.ols.gelisim.analiz import iz_bulgusu, traceback_coz
from server.ai.ols.gelisim.motor import DURUM_ADI, TUR_ADI, GelisimMotoru, varsayilan_motor


def cmd_tara(m: GelisimMotoru, a) -> int:
    bulgular = m.tara()
    if not bulgular:
        print("✅ Sorun bulunmadı.")
        return 0
    for b in bulgular:
        print(f"• {TUR_ADI.get(b.tur, b.tur):<22} {b.dosya}:{b.satir}  {b.mesaj}")
    print(f"\n{len(bulgular)} bulgu. Onarmak için: boru-gelisim onar")
    return 1


def cmd_onar(m: GelisimMotoru, a) -> int:
    print("Tarıyorum, yamaları yalıtılmış kopyada test ediyorum (birkaç dakika sürebilir)...")
    print(m.onar().mesaj)
    return 0


def cmd_oneriler(m: GelisimMotoru, a) -> int:
    oneriler = m.depo.oneriler(a.son)
    if not oneriler:
        print("Henüz öneri yok.")
    for o in oneriler:
        durum = DURUM_ADI.get(o["durum"], o["durum"])
        print(f"#{o['id']:<4} [{durum}] {o['dosya']} · {o['aciklama']}")
    return 0


def cmd_goster(m: GelisimMotoru, a) -> int:
    print(m.rapor(a.id))
    return 0


def cmd_onayla(m: GelisimMotoru, a) -> int:
    kod = a.totp
    if kod is None and m._totp_kurulu():
        kod = getpass.getpass("TOTP kodu (kod değişikliği): ").strip()
    print(m.onayla(a.id, kod, onaylayan="sahip (terminal)"))
    return 0


def cmd_reddet(m: GelisimMotoru, a) -> int:
    print(m.reddet(a.id))
    return 0


def cmd_geri_al(m: GelisimMotoru, a) -> int:
    print(m.geri_al(a.id, zorla=a.zorla))
    return 0


def cmd_hatalar(m: GelisimMotoru, a) -> int:
    print(m.teshis())
    return 0


def cmd_gunluk(m: GelisimMotoru, a) -> int:
    izler = traceback_coz(Path(a.dosya).read_text(encoding="utf-8", errors="replace"))
    if not izler:
        print("Günlükte Python hatası (traceback) bulunmadı.")
        return 0
    for iz in izler:
        b = iz_bulgusu(m.kok, iz)
        yer = f"{b.dosya}:{b.satir}" if b else "proje dışı"
        print(f"• {iz.tur}: {iz.mesaj[:120]}  ({yer})")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="boru-gelisim", description=__doc__)
    p.add_argument("--kok", help="proje kökü (varsayılan: kurulu BÖRÜ)")
    alt = p.add_subparsers(dest="komut", required=True)
    for ad, f, yardim in (
        ("tara", cmd_tara, "kodu tara (değişiklik yapmaz)"),
        ("onar", cmd_onar, f"güvenli onarımları uygula, gerisini öner (mod: {pl.mod()})"),
        ("hatalar", cmd_hatalar, "son çalışma zamanı hataları ve teşhis"),
    ):
        alt.add_parser(ad, help=yardim).set_defaults(f=f)
    o = alt.add_parser("oneriler", help="önerileri listele")
    o.add_argument("--son", type=int, default=20)
    o.set_defaults(f=cmd_oneriler)
    for ad, f, yardim in (
        ("goster", cmd_goster, "öneri raporu ve farkı"),
        ("reddet", cmd_reddet, "öneriyi reddet"),
    ):
        s = alt.add_parser(ad, help=yardim)
        s.add_argument("id", type=int)
        s.set_defaults(f=f)
    s = alt.add_parser("onayla", help="öneriyi onayla ve uygula")
    s.add_argument("id", type=int)
    s.add_argument("--totp", help=argparse.SUPPRESS)
    s.set_defaults(f=cmd_onayla)
    s = alt.add_parser("geri-al", help="uygulanmış değişikliği geri al")
    s.add_argument("id", type=int)
    s.add_argument("--zorla", action="store_true", help="sonradan değişmiş olsa da geri al")
    s.set_defaults(f=cmd_geri_al)
    s = alt.add_parser("gunluk", help="bir günlük dosyasındaki traceback'leri çözümle")
    s.add_argument("dosya")
    s.set_defaults(f=cmd_gunluk)
    return p


def main(argv: list[str] | None = None, motor: GelisimMotoru | None = None) -> int:
    a = parser().parse_args(argv)
    m = motor or varsayilan_motor(Path(a.kok) if a.kok else None)
    return a.f(m, a)


if __name__ == "__main__":
    sys.exit(main())
