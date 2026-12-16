"""Yedek, uygulama ve geri alma. Her adım SHA-256 ile doğrulanır, yazma atomiktir."""

import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from server.ai.core import config
from server.ai.ols.gelisim.onarici import ozet
from server.ai.ols.gelisim.politika import proje_yolu


class CakismaHatasi(RuntimeError):
    """Dosya, yamanın hazırlandığı (veya uygulandığı) halden farklı."""


class YedekHatasi(RuntimeError):
    pass


def varsayilan_dizin() -> Path:
    return config.data_path("ols", "gelisim", "yedekler")


def _atomik_yaz(yol: Path, icerik: str) -> None:
    fd, gecici = tempfile.mkstemp(dir=yol.parent, prefix=f".{yol.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(icerik)
        shutil.copymode(yol, gecici)
        os.replace(gecici, yol)
    except BaseException:
        Path(gecici).unlink(missing_ok=True)
        raise


class Yedekci:
    def __init__(self, kok: Path, dizin: Path | None = None):
        self.kok = Path(kok).resolve()
        self.dizin = Path(dizin) if dizin is not None else varsayilan_dizin()

    def _klasor(self, oneri_id: int) -> Path:
        return self.dizin / str(int(oneri_id))

    def uygula(self, oneri_id: int, dosya: str, eski_ozet: str, yeni: str) -> Path:
        """Dosyayı yedekler ve yeni içeriği yazar. Yedek klasörünü döndürür."""
        goreli = proje_yolu(self.kok, dosya)
        yol = self.kok / goreli
        mevcut = yol.read_text(encoding="utf-8")
        if ozet(mevcut) != eski_ozet:
            raise CakismaHatasi(f"{goreli} öneri hazırlandıktan sonra değişmiş.")
        klasor = self._klasor(oneri_id)
        klasor.mkdir(parents=True, exist_ok=True)
        yedek = klasor / "dosya.py.yedek"
        yedek.write_text(mevcut, encoding="utf-8", newline="")
        if ozet(yedek.read_text(encoding="utf-8")) != eski_ozet:
            raise YedekHatasi("Yedek doğrulanamadı; değişiklik yapılmadı.")
        (klasor / "manifest.json").write_text(
            json.dumps(
                {
                    "dosya": goreli,
                    "yedek_ozet": eski_ozet,
                    "yeni_ozet": ozet(yeni),
                    "ts": datetime.now().isoformat(timespec="seconds"),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        _atomik_yaz(yol, yeni)
        if ozet(yol.read_text(encoding="utf-8")) != ozet(yeni):  # pragma: no cover - disk hatası
            _atomik_yaz(yol, mevcut)
            raise YedekHatasi("Yazılan içerik doğrulanamadı; eski hali geri yüklendi.")
        return klasor

    def geri_al(self, oneri_id: int, zorla: bool = False) -> str:
        """Yedeği geri yükler. Dosya uygulamadan sonra elle değiştirildiyse zorla=True ister."""
        klasor = self._klasor(oneri_id)
        manifest_yolu = klasor / "manifest.json"
        if not manifest_yolu.exists():
            raise YedekHatasi(f"{oneri_id} numaralı öneri için yedek yok.")
        manifest = json.loads(manifest_yolu.read_text(encoding="utf-8"))
        goreli = proje_yolu(self.kok, manifest["dosya"])
        yedek = (klasor / "dosya.py.yedek").read_text(encoding="utf-8")
        if ozet(yedek) != manifest["yedek_ozet"]:
            raise YedekHatasi("Yedek dosyası bozulmuş (özet uyuşmuyor); geri alma yapılmadı.")
        yol = self.kok / goreli
        if not zorla and ozet(yol.read_text(encoding="utf-8")) != manifest["yeni_ozet"]:
            raise CakismaHatasi(
                f"{goreli} uygulamadan sonra değişmiş; geri almak sonraki değişiklikleri siler."
            )
        _atomik_yaz(yol, yedek)
        return goreli
