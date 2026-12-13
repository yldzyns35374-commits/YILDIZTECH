import re
from server.ai.core.matcher import find_best
from server.ai.core.memory_sqlite import SqliteMemory

TEACH_PATTERN = re.compile(r"^öğret\s*:\s*(.+?)\s*=\s*(.+)$", re.IGNORECASE)

EXIT_WORDS = {"çık", "cik", "çik", "cık", "exit", "exıt", "quit", "q", "kapat", "bitir"}

def run():
    print("=" * 50)
    print("🐺 BÖRÜ AI V1 Başlatıldı!")
    print("=" * 50)
    print("Yardım için 'yardım' yazabilirsin.\n")

    memory = SqliteMemory()

    while True:
        try:
            text = input("Börü > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBÖRÜ: Görüşürüz! 🐺")
            break

        if not text:
            continue

        lowered = text.lower()

        # 1. Çıkış Komutları
        if lowered in EXIT_WORDS:
            print("BÖRÜ: Görüşürüz! 🐺")
            break

        # 2. Özel BÖRÜ Komutları
        if lowered in ["merhaba", "selam"]:
            print("BÖRÜ: Merhaba! Ben BÖRÜ. Sana nasıl yardımcı olabilirim? 🐺")
            continue
            
        if lowered in ["sen kimsin", "kimsin"]:
            print("BÖRÜ: Ben YILDIZTECH projesinin yapay zeka asistanı BÖRÜ'yüm. Öğrenmeye hazırım!")
            continue

        if lowered == "yardım":
            print("BÖRÜ: İşte yapabileceklerim:\n"
                  " - Sohbet etmek için bir şeyler yaz.\n"
                  " - Bana yeni bir şey öğretmek için: öğret: soru = cevap\n"
                  " - Hafızamda kaç kayıt olduğunu görmek için: hafıza sayısı\n"
                  " - Çıkmak için: çık")
            continue

        if lowered == "hafıza sayısı":
            count = len(memory.all())
            print(f"BÖRÜ: Şu an hafızamda {count} adet bilgi kayıtlı.")
            continue

        # 3. Öğretme Komutu
        match = TEACH_PATTERN.match(text)
        if match:
            q, a = match.group(1).strip(), match.group(2).strip()
            memory.set(q, a)
            print("BÖRÜ: Yeni bilgiyi hafızama kaydettim! 🧠")
            continue

        # 4. Akıllı Eşleştirme (Mevcut motorumuz)
        answer = find_best(text, memory.all())
        if answer:
            print(f"BÖRÜ: {answer}")
        else:
            print("BÖRÜ: Bunu henüz bilmiyorum. Bana 'öğret: soru = cevap' şeklinde öğretebilirsin.")

if __name__ == "__main__":
    run()
