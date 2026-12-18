"""Testler gerçek veriye (database/) asla dokunmaz.

Her test çalıştırması geçici bir veri klasörü kullanır (BORU_DATA_DIR). Bir test yine de
projedeki database/ klasöründe dosya değiştirir veya eklerse çalıştırma hatayla biter.
"""

import hashlib
import os
import shutil
import tempfile
from pathlib import Path

import pytest

_REAL_DATA = Path(__file__).resolve().parents[3] / "database"
_TMP_DATA = Path(tempfile.mkdtemp(prefix="boru-test-data-"))

# Modüller veri yolunu çalışma anında okur; içe aktarmadan önce ayarlamak yeterli
os.environ["BORU_DATA_DIR"] = str(_TMP_DATA)
# Testler internete çıkmaz: öğrenme motoru testleri bunu kendi içinde açar (ağ taklit edilir)
os.environ["BORU_OGRENME"] = "kapali"
# Kişisel hafızanın otomatik çıkarması da (dil modeline istek) testlerde kapalı
os.environ["BORU_KISISEL_CIKARMA"] = "kapali"
os.environ["BORU_ARKA_PLAN"] = "kapali"  # otomatik başlık ve sohbet özeti


def _snapshot() -> dict[str, str]:
    if not _REAL_DATA.exists():
        return {}
    return {
        str(p.relative_to(_REAL_DATA)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(_REAL_DATA.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


_BEFORE = _snapshot()


def pytest_sessionfinish(session, exitstatus):
    after = _snapshot()
    shutil.rmtree(_TMP_DATA, ignore_errors=True)
    if after != _BEFORE:
        changed = sorted(k for k in after.keys() | _BEFORE.keys() if after.get(k) != _BEFORE.get(k))
        print(f"\n✗ Testler gerçek veri klasörünü değiştirdi: {', '.join(changed)}")
        session.exitstatus = pytest.ExitCode.TESTS_FAILED
