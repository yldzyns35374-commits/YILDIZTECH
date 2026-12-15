import re
from difflib import SequenceMatcher

TR_CHAR_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

TR_STOP_WORDS = {
    "bir",
    "ve",
    "ile",
    "bu",
    "şu",
    "o",
    "ne",
    "mi",
    "mı",
    "mu",
    "mü",
    "var",
    "yok",
    "nasıl",
    "neden",
    "niçin",
    "nedir",
    "kim",
    "kime",
    "the",
    "a",
    "an",
    "is",
    "are",
    "was",
    "were",
    "what",
    "who",
    "how",
    "why",
    "when",
    "where",
}


def normalize(text: str) -> str:
    text = text.strip().translate(TR_CHAR_MAP).lower()
    text = re.sub(r"[^\w\s]", "", text)
    return " ".join(text.split())


def truncate(word: str, length: int = 4) -> str:
    return word[:length]


def tokenize(text: str) -> set:
    normalized = normalize(text)
    words = normalized.split()
    words = [w for w in words if w not in TR_STOP_WORDS]
    words = [truncate(w) for w in words if len(w) >= 2]
    return set(words)


def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def sequence(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def similarity(a: str, b: str) -> float:
    na, nb = normalize(a), normalize(b)
    if na == nb:
        return 1.0

    # Kısaltma/ek varyasyonu yakalama (ismin -> ism, adın -> adin)
    words_a = na.split()
    words_b = nb.split()
    if words_a and words_b and words_a[0][:3] == words_b[0][:3] and len(words_a[0]) >= 3:
        return 0.85

    jac = jaccard(tokenize(a), tokenize(b))
    seq = sequence(na, nb)

    prefix = 0.0
    if na and nb:
        common = 0
        for ca, cb in zip(na, nb, strict=False):
            if ca == cb:
                common += 1
            else:
                break
        prefix = common / max(len(na), len(nb))

    return (jac * 0.45) + (seq * 0.35) + (prefix * 0.20)


def find_best(question: str, memory: dict, threshold: float = 0.40) -> str | None:
    if not memory:
        return None

    nq = normalize(question)
    if not nq:
        return None

    # Katman 1: Tam eşleşme
    for key, value in memory.items():
        if normalize(key) == nq:
            return value

    # Katman 2: Kelime kümesi tam eşleşme
    q_tokens = tokenize(question)
    for key, value in memory.items():
        if tokenize(key) == q_tokens and q_tokens:
            return value

    # Katman 3: Benzerlik
    best_score = 0.0
    best_answer = None
    for key, value in memory.items():
        score = similarity(question, key)
        if score > best_score:
            best_score = score
            best_answer = value

    if best_score >= threshold:
        return best_answer

    return None
