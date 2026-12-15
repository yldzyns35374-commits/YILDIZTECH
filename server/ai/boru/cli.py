"""BÖRÜ terminal arayüzü (Termux dahil). Mantık core/boru_brain.py içindedir."""

from server.ai.core import config
from server.ai.core.boru_brain import BoruBrain


def run():
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass
    config.setup_logging()

    print("=" * 50)
    print("🐺 BÖRÜ AI V4 Başlatıldı!")
    print("=" * 50)
    print("Yardım için 'yardım' yazabilirsin.\n")

    brain = BoruBrain()
    if brain.classifier is None:
        print(
            "(Sinir ağı modeli bulunamadı; kural tabanlı modda. "
            "Eğitmek için: python -m server.ai.training.train)\n"
        )

    while True:
        try:
            text = input("Börü > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBÖRÜ: Görüşürüz! 🐺")
            break
        if not text:
            continue

        reply = brain.handle(text, on_status=lambda m: print(f"BÖRÜ: {m}"))
        print(f"BÖRÜ: {reply.full}")
        if reply.exit:
            break


if __name__ == "__main__":
    run()
