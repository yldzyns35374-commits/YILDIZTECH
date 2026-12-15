from server.ai.core.entities import extract_all

tests = [
    "ankara hava nasıl",
    "sesi 10 yap",
    "sağa dön",
    "yarın hava nasıl",
    "feneri aç",
    "5 + 3",
    "istanbul hava durumu",
    "sesi 8 yap lütfen",
    "sola dön",
    "bugün hava nasıl",
]
for t in tests:
    print(f"{t!r:30} -> {extract_all(t)}")
