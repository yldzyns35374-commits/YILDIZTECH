"""BÖRÜ Video — YILDIZTECH AI için video düzenleme motoru.

Kullanım (BÖRÜ içinden):
    from server.ai.video import handle, is_video_command
    if is_video_command(metin):
        cevap = handle(metin)
"""

__version__ = "0.2.0"

from .assistant import handle, is_video_command

__all__ = ["__version__", "handle", "is_video_command"]
