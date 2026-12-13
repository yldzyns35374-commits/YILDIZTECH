import re
import datetime
from server.ai.core.matcher import find_best
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.core.weather import get_weather
from server.ai.core.translator import translate

TEACH_PATTERN = re.compile(r"^öğret\s*:\s*(.+?)\s*=\s*(.+)$", re.IGNORECASE)
EXIT_WORDS = {"çık", "cik", "çik", "cık", "exit", "exıt", "quit", "q", "kapat", "bitir"}

chat_history = []

def run():
    print("=" * 50)
    print("🐺 BÖRÜ AI V4 Başlatıldı!")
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

        # Çıkış
        if lowered in EXIT_WORDS:
            print("BÖRÜ: Görüşürüz! 🐺")
            break

        # Selamlaşma
        if lowered in ["merhaba", "selam"]:
            print("BÖRÜ: Merhaba! Ben BÖRÜ. Sana nasıl yardımcı olabilirim? 🐺")
            continue

        # Kimlik
        if lowered in ["sen kimsin", "kimsin"]:
            print("BÖRÜ: Ben YILDIZTECH projesinin yapay zeka asistanı BÖRÜ V4'üm.")
            continue

        # Yardım
        if lowered == "yardım":
            print("BÖRÜ: Komutlar:\n - öğret: soru = cevap\n - hava durumu: [şehir] hava nasıl?\n - çeviri: 'hello' ne demek?\n - hafıza sayısı\n - saat kaç?\n - 5 + 3\n - ne konuştuk?\n - çık")
            continue

        # Hafıza Sayısı
        if lowered == "hafıza sayısı":
            print(f"BÖRÜ: Hafızamda {len(memory.all())} adet bilgi var.")
            continue

        # Sohbet Geçmişi
        if lowered in ["ne konuştuk", "geçmiş"]:
            if not chat_history:
                print("BÖRÜ: Henüz konuşmadık.")
            else:
                print("BÖRÜ: Son konuşmalar:")
                for k, v in chat_history[-5:]:
                    print(f"  {k}: {v}")
            continue

        # Saat
        if "saat kaç" in lowered:
            print(f"BÖRÜ: Şu an saat {datetime.datetime.now().strftime('%H:%M')}.")
            continue

        # Tarih
        if "bugün günlerden" in lowered or "tarih" in lowered:
            print(f"BÖRÜ: Bugün {datetime.datetime.now().strftime('%d %B %Y, %A')}.")
            continue

        # Matematik
        math_match = re.search(r"(\d+)\s*([\+\-\*/])\s*(\d+)", text)
        if math_match:
            a, op, b = int(math_match.group(1)), math_match.group(2), int(math_match.group(3))
            if op == "+": sonuc = a + b
            elif op == "-": sonuc = a - b
            elif op == "*": sonuc = a * b
            elif op == "/": sonuc = a / b if b != 0 else "Sıfıra bölünemez!"
            print(f"BÖRÜ: {a} {op} {b} = {sonuc}")
            continue

        # Çeviri
        if "çevir" in lowered or "ne demek" in lowered or "nasıl denir" in lowered:
            target_lang = "tr" if "türkçe" in lowered or "ne demek" in lowered else "en"
            
            # Tırnak içindeki metni bul
            match = re.search(r"['\"](.+?)['\"]", text)
            if match:
                metin = match.group(1)
            else:
                metin = text.split("çevir")[0].split("ne demek")[0].split("nasıl denir")[0].strip()
            
            if metin:
                print("BÖRÜ: Çeviriyorum... ⏳")
                cevap = translate(metin, target_lang)
                print(f"BÖRÜ: {cevap}")
                chat_history.append(("BÖRÜ", cevap))
            else:
                print("BÖRÜ: Neyi çevirmemi istediğini anlayamadım. Örnek: 'hello ne demek?'")
            continue

        # Hava Durumu
        if "hava" in lowered and ("nasıl" in lowered or "durumu" in lowered):
            clean_text = re.sub(r"[^\w\s]", "", text)
            words = clean_text.split()
            
            city = "İstanbul"
            if "hava" in words:
                hava_index = words.index("hava")
                for i in range(hava_index - 1, -1, -1):
                    kelime = words[i]
                    if kelime.lower() in ["da", "de", "ta", "te", "ne", "bugün", "yarın", "ki", "mi", "mı"]:
                        continue
                    city = kelime
                    break

            print("BÖRÜ: Hava durumunu kontrol ediyorum... ⏳")
            print(f"BÖRÜ: {get_weather(city)}")
            continue

        # Öğretme
        match = TEACH_PATTERN.match(text)
        if match:
            q, a = match.group(1).strip(), match.group(2).strip()
            memory.set(q, a)
            print("BÖRÜ: Yeni bilgiyi hafızama kaydettim! 🧠")
            continue

        # Akıllı Eşleştirme
        answer = find_best(text, memory.all())
        if answer:
            print(f"BÖRÜ: {answer}")
        else:
            print("BÖRÜ: Bunu henüz bilmiyorum. Bana 'öğret: soru = cevap' şeklinde öğretebilirsin.")

if __name__ == "__main__":
    run()
