import re
import datetime
from server.ai.core.matcher import find_best
from server.ai.core.memory_sqlite import SqliteMemory

TEACH_PATTERN = re.compile(r"^öğret\s*:\s*(.+?)\s*=\s*(.+)$", re.IGNORECASE)
EXIT_WORDS = {"çık", "cik", "çik", "cık", "exit", "exıt", "quit", "q", "kapat", "bitir"}

# Sohbet geçmişi (sadece bu oturum için)
chat_history = []


def run():
    print("=" * 50)
    print("🐺 BÖRÜ AI V2 Başlatıldı!")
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
        chat_history.append(("Sen", text))

        # 1. Çıkış Komutları
        if lowered in EXIT_WORDS:
            print("BÖRÜ: Görüşürüz! 🐺")
            break

        # 2. Selamlaşma
        if lowered in ["merhaba", "selam"]:
            cevap = "Merhaba! Ben BÖRÜ. Sana nasıl yardımcı olabilirim? 🐺"
            print(f"BÖRÜ: {cevap}")
            chat_history.append(("BÖRÜ", cevap))
            continue

        # 3. Kimlik
        if lowered in ["sen kimsin", "kimsin"]:
            cevap = "Ben YILDIZTECH projesinin yapay zeka asistanı BÖRÜ V2'yim. Öğrenmeye ve sohbet etmeye hazırım!"
            print(f"BÖRÜ: {cevap}")
            chat_history.append(("BÖRÜ", cevap))
            continue

        # 4. Yardım
        if lowered == "yardım":
            cevap = ("İşte yapabileceklerim:\n"
                     " - Sohbet etmek için bir şeyler yaz.\n"
                     " - Öğrenmek için: öğret: soru = cevap\n"
                     " - Hafıza sayısı: hafıza sayısı\n"
                     " - Saat/Tarih: saat kaç? / bugün günlerden ne?\n"
                     " - Matematik: 5 + 3 kaç eder?\n"
                     " - Geçmiş: ne konuştuk?\n"
                     " - Çıkış: çık")
            print(f"BÖRÜ: {cevap}")
            chat_history.append(("BÖRÜ", cevap))
            continue

        # 5. Hafıza Sayısı
        if lowered == "hafıza sayısı":
            count = len(memory.all())
            cevap = f"Şu an hafızamda {count} adet bilgi kayıtlı."
            print(f"BÖRÜ: {cevap}")
            chat_history.append(("BÖRÜ", cevap))
            continue

        # 6. Sohbet Geçmişi
        if lowered in ["ne konuştuk", "geçmiş", "sohbet geçmişi"]:
            if not chat_history:
                cevap = "Henüz bir şey konuşmadık."
            else:
                son = chat_history[-5:]  # Son 5 mesaj
                cevap = "Son konuşmalarımız:\n" + "\n".join([f"  {k}: {v}" for k, v in son])
            print(f"BÖRÜ: {cevap}")
            continue

        # 7. Saat
        if "saat kaç" in lowered or "saat" in lowered:
            simdi = datetime.datetime.now().strftime("%H:%M")
            cevap = f"Şu an saat {simdi}."
            print(f"BÖRÜ: {cevap}")
            chat_history.append(("BÖRÜ", cevap))
            continue

        # 8. Tarih
        if "bugün günlerden" in lowered or "tarih" in lowered:
            bugun = datetime.datetime.now().strftime("%d %B %Y, %A")
            cevap = f"Bugün {bugun}."
            print(f"BÖRÜ: {cevap}")
            chat_history.append(("BÖRÜ", cevap))
            continue

        # 9. Matematik (Basit)
        math_match = re.search(r"(\d+)\s*([\+\-\*/])\s*(\d+)", text)
        if math_match:
            a, op, b = int(math_match.group(1)), math_match.group(2), int(math_match.group(3))
            if op == "+": sonuc = a + b
            elif op == "-": sonuc = a - b
            elif op == "*": sonuc = a * b
            elif op == "/": sonuc = a / b if b != 0 else "Sıfıra bölünemez!"
            cevap = f"{a} {op} {b} = {sonuc}"
            print(f"BÖRÜ: {cevap}")
            chat_history.append(("BÖRÜ", cevap))
            continue

        # 10. Öğretme
        match = TEACH_PATTERN.match(text)
        if match:
            q, a = match.group(1).strip(), match.group(2).strip()
            memory.set(q, a)
            cevap = "Yeni bilgiyi hafızama kaydettim! 🧠"
            print(f"BÖRÜ: {cevap}")
            chat_history.append(("BÖRÜ", cevap))
            continue

        # 11. Akıllı Eşleştirme
        answer = find_best(text, memory.all())
        if answer:
            print(f"BÖRÜ: {answer}")
            chat_history.append(("BÖRÜ", answer))
        else:
            cevap = "Bunu henüz bilmiyorum. Bana 'öğret: soru = cevap' şeklinde öğretebilirsin."
            print(f"BÖRÜ: {cevap}")
            chat_history.append(("BÖRÜ", cevap))


if __name__ == "__main__":
    run()
