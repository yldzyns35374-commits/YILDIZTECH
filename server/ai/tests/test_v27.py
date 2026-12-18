"""📊 Excel/CSV okuma + tablo özeti; ▶️ kod önizleme (sayfa)."""

import base64
import io
import zipfile

import pytest

from server.ai.core import belge
from server.ai.interfaces.sohbet_sayfasi import SOHBET_HTML

NS = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
RNS = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'


def _xlsx(sayfalar: dict[str, str], ortak: list[str], stiller: str | None = None) -> bytes:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as z:
        z.writestr(
            "xl/workbook.xml",
            f"<workbook {NS} {RNS}><sheets>"
            + "".join(
                f'<sheet name="{ad}" sheetId="{i + 1}" r:id="rId{i + 1}"/>'
                for i, ad in enumerate(sayfalar)
            )
            + "</sheets></workbook>",
        )
        z.writestr(
            "xl/_rels/workbook.xml.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(
                f'<Relationship Id="rId{i + 1}" Target="worksheets/sheet{i + 1}.xml"/>'
                for i in range(len(sayfalar))
            )
            + "</Relationships>",
        )
        z.writestr(
            "xl/sharedStrings.xml",
            f"<sst {NS}>" + "".join(f"<si><t>{s}</t></si>" for s in ortak) + "</sst>",
        )
        if stiller:
            z.writestr("xl/styles.xml", stiller)
        for i, govde in enumerate(sayfalar.values()):
            z.writestr(
                f"xl/worksheets/sheet{i + 1}.xml",
                f"<worksheet {NS}><sheetData>{govde}</sheetData></worksheet>",
            )
    return tampon.getvalue()


def _b64(bayt: bytes) -> str:
    return base64.b64encode(bayt).decode()


STILLER = (
    f'<styleSheet {NS}><numFmts count="1"><numFmt numFmtId="164" formatCode="dd/mm/yyyy"/>'
    '</numFmts><cellXfs count="3"><xf numFmtId="0"/><xf numFmtId="164"/><xf numFmtId="4"/>'
    "</cellXfs></styleSheet>"
)


def test_xlsx_okuma():
    satislar = (
        '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c>'
        '<c r="C1" t="s"><v>2</v></c><c r="D1" t="inlineStr"><is><t>Onay</t></is></c></row>'
        '<row r="2"><c r="A2" t="s"><v>3</v></c><c r="B2"><v>1500.5</v></c>'
        '<c r="C2" s="1"><v>45292</v></c><c r="D2" t="b"><v>1</v></c></row>'
        '<row r="3"><c r="A3" t="s"><v>4</v></c><c r="B3" s="2"><v>250</v></c>'
        '<c r="C3" s="1"><v>45323</v></c><c r="D3" t="b"><v>0</v></c></row>'
        '<row r="4"><c r="A4" t="s"><v>5</v></c><c r="C4" s="1"><v>45352.5</v></c></row>'
    )
    notlar = '<row r="1"><c r="B1" t="str"><v>sadece not</v></c></row>'
    bayt = _xlsx(
        {"Satışlar": satislar, "Notlar": notlar},
        ["Ürün", "Tutar", "Tarih", "Çay", "Kahve", "Su"],
        STILLER,
    )
    b = belge.coz("rapor.xlsx", _b64(bayt))
    assert "[Çalışma sayfası: Satışlar]" in b.metin and "[Çalışma sayfası: Notlar]" in b.metin
    assert "Ürün | Tutar | Tarih | Onay" in b.metin
    assert "Çay | 1500.5 | 01.01.2024 | DOĞRU" in b.metin
    assert "Kahve | 250 | 01.02.2024 | YANLIŞ" in b.metin
    assert "Su |  | 01.03.2024 12:00 |" in b.metin
    assert "3 veri satırı" in b.metin
    assert "Tutar: toplam 1.750,5, ortalama 875,25, en az 250 (Kahve), en çok 1.500,5 (Çay)" in (
        b.metin
    )
    assert " | sadece not" in b.metin  # boş A sütunu korunur


def test_xlsx_hatalari():
    with pytest.raises(belge.BelgeHatasi, match="Excel"):
        belge.coz("a.xlsx", _b64(b"PK bozuk"))
    with pytest.raises(belge.BelgeHatasi, match=r"\.xls\)"):
        belge.coz("eski.xls", _b64(b"x" * 50))
    with pytest.raises(belge.BelgeHatasi, match="okunabilir"):
        belge.coz("bos.xlsx", _b64(_xlsx({"S": ""}, [])))


def test_csv_ayrac_ve_blok():
    satirlar = ["Şehir;Nüfus;Bölge"] + [
        f"Şehir{i};{i * 1000:,}".replace(",", ".") + f";{'Ege' if i % 2 else 'Marmara'}"
        for i in range(1, 61)
    ]
    b = belge.coz("sehirler.csv", _b64("\n".join(satirlar).encode("utf-8-sig")))
    assert b.metin.startswith("TABLO ÖZETİ")
    assert "60 veri satırı" in b.metin
    assert "Nüfus: toplam 1.830.000, ortalama 30.500" in b.metin
    assert "Bölge: 2 farklı değer (Ege: 30, Marmara: 30)" in b.metin
    assert b.metin.count("Şehir | Nüfus | Bölge") == 3  # her 25 satırda başlık
    t = belge.coz("a.tsv", _b64("ad\tyaş\nAli\t30\nAyşe\t25\n".encode()))
    assert "Ali | 30" in t.metin and "yaş: toplam 55" in t.metin
    tek = belge.coz("liste.csv", _b64("sadece bir sütunluk uzun bir liste\nikinci\n".encode()))
    assert "TABLO" not in tek.metin
    tirnak = belge.coz("t.csv", _b64('ad,not\n"Yılmaz, Ali","a|b"\nVeli,c\n'.encode()))
    assert "Yılmaz, Ali | a/b" in tirnak.metin


def test_sayi_coz():
    assert belge.sayi_coz("1.234,5") == 1234.5
    assert belge.sayi_coz("%45") == 45
    assert belge.sayi_coz("3,5 kg") == 3.5
    assert belge.sayi_coz("₺1,200.50") == 1200.5
    assert belge.sayi_coz("−12") == -12
    for yok in ("abc", "12 Mart 2020", "Ankara 5", "2.5.2024", ""):
        assert belge.sayi_coz(yok) is None


def test_baglamda_tablo_ozeti_hep_var():
    satirlar = ["Ad,Puan"] + [f"Öğrenci{i},{i}" for i in range(1, 2000)]
    metin = belge.coz("puan.csv", _b64("\n".join(satirlar).encode())).metin
    assert len(metin) > belge.BUTCE
    for soru in ("Öğrenci1500 kaç aldı", "toplam puan ne", "özetle"):
        baglam = belge.baglam_kur([("puan.csv", metin)], soru)
        assert "TABLO ÖZETİ" in baglam and "Puan: toplam 1.999.000" in baglam
    assert "Öğrenci1500 | 1500" in belge.baglam_kur([("puan.csv", metin)], "Öğrenci1500 puanı")


def test_sayfa_kod_onizleme_ve_excel():
    for parca in ("kodOnizle", "sandbox", "allow-scripts", "default-src 'none'", ".xlsx"):
        assert parca in SOHBET_HTML, parca
    assert "allow-same-origin" not in SOHBET_HTML
