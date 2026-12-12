import json
import re
from difflib import SequenceMatcher
from pathlib import Path

# Proje ve hafıza yolu
ROOT = Path(__file__).resolve().parents[2]
MEMORY_FILE = ROOT / "database" / "memory" / "memory.json"

MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)


def load_memory():
    if MEMORY_FILE.exists():
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
                if isinstance(data, dict):
                    return data
        except (json.JSONDecodeError, OSError):
            print("AI: Hafıza okunamadı.")
    return {}


def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as file:
        json.dump(memory, file, ensure_ascii=False, indent=4)


def normalize(text):
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)
    return " ".join(text.split())


def similarity(a, b):
    words_a = set(a.split())
    words_b = set(b.split())

    union = words_a | words_b
    overlap = len(words_a & words_b) / len(union) if union else 0

    sequence = SequenceMatcher(None, a, b).ratio()

    return (overlap * 0.5) + (sequence * 0.5)


def find_answer(question, memory):
    question = normalize(question)

    if question in memory:
        return memory[question]

    best_score = 0
    best_answer = None

    for known_question, answer in memory.items():
        score = similarity(question, known_question)

        if score > best_score:
            best_score = score
            best_answer = answer

    if best_score >= 0.55:
        return best_answer

    return None


memory = load_memory()

print("YILDIZTECH AI V2 başlatıldı!")
print("Öğret: öğret: soru = cevap")
print("Çıkış: çık")

while True:
    try:
        user = input("\nSen: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nAI: Görüşürüz!")
        break

    command = normalize(user)

    if command in ("çık", "cik", "exit"):
        print("AI: Görüşürüz!")
        break

    if user.lower().startswith(("öğret:", "ogret:")):
        data = user.split(":", 1)[1].split("=", 1)

        if len(data) == 2:
            question = normalize(data[0])
            answer = data[1].strip()

            if question and answer:
                memory[question] = answer
                save_memory(memory)
                print("AI: Yeni bilgiyi öğrendim ve kaydettim.")
            else:
                print("AI: Soru ve cevap boş olamaz.")
        else:
            print("AI: Soru = cevap şeklinde yaz.")

        continue

    if not user:
        continue

    answer = find_answer(user, memory)

    if answer:
        print("AI:", answer)
    else:
        print("AI: Bunu henüz bilmiyorum. Bana öğretebilirsin.")


from server.ai.interfaces.cli import run

if __name__ == "__main__":
    run()
