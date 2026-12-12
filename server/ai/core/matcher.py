import re
from difflib import SequenceMatcher


def normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)
    return " ".join(text.split())


def similarity(a: str, b: str) -> float:
    wa, wb = set(a.split()), set(b.split())
    union = wa | wb
    overlap = len(wa & wb) / len(union) if union else 0
    seq = SequenceMatcher(None, a, b).ratio()
    return 0.5 * overlap + 0.5 * seq


def find_best(question: str, memory: dict, threshold: float = 0.6):
    q = normalize(question)

    for key, value in memory.items():
        if normalize(key) == q:
            return value

    best_score, best_answer = 0.0, None
    for key, value in memory.items():
        score = similarity(q, normalize(key))
        if score > best_score:
            best_score, best_answer = score, value

    return best_answer if best_score >= threshold else None
