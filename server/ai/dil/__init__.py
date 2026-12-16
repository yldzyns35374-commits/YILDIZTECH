"""Dil modelleri ve seçim politikası.

Politika: gizli bağlam varsa yalnızca yerel modeller kullanılır. Hazır model yoksa
`YokModel` döner (çağıran bunu "bulut yok" olarak ele alır).
"""

from server.ai.dil.groq import GroqModeli
from server.ai.dil.temel import DilModeli, ModelCevabi, YokModel


def modeller() -> list[DilModeli]:
    """Tercih sırasıyla kayıtlı modeller. Yerel model (Faz 9) buraya, Groq'un önüne eklenecek."""
    return [GroqModeli()]


def sec(gizli: bool = False, adaylar: list[DilModeli] | None = None) -> DilModeli:
    for m in adaylar if adaylar is not None else modeller():
        if gizli and not m.yerel:
            continue
        if m.hazir_mi():
            return m
    return YokModel()


__all__ = ["DilModeli", "GroqModeli", "ModelCevabi", "YokModel", "modeller", "sec"]
