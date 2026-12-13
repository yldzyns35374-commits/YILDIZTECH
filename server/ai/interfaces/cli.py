import re

from server.ai.core.matcher import find_best
from server.ai.core.memory_sqlite import SqliteMemory

TEACH_PATTERN = re.compile(r"^öğret\s*:\s*(.+?)\s*=\s*(.+)$", re.IGNORECASE)

EXIT_WORDS = {
    "çık", "cik", "çik", "cık",
    "exit", "exıt", "quit", "q",
    "kapat", "bitir", "dur", "çıkış", "cikis"
}


def run():
    print("YILDIZTECH AI başlatıldı!")
    print("Öğret: öğret: soru = cevap")
    print("Çıkış: çık\n")

    memory = SqliteMemory()

    while True:
        try:
            text = input("Sen: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAI: Görüşürüz!")
            break

        if not text:
            continue

        if text.lower() in EXIT_WORDS:
            print("AI: Görüşürüz!")
            break

        match = TEACH_PATTERN.match(text)
        if match:
            q, a = match.group(1).strip(), match.group(2).strip()
            memory.set(q, a)
            print("AI: Yeni bilgiyi öğrendim ve kaydettim.")
            continue

        answer = find_best(text, memory.all())
        if answer:
            print(f"AI: {answer}")
        else:
            print("AI: Bunu henüz bilmiyorum. Bana öğretebilirsin.")
