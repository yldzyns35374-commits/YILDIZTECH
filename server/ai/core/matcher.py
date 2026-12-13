import re
from difflib import SequenceMatcher

# Türkçe karakter normalizasyonu
TR_CHAR_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

# Önemsiz kelimeler (stop words) — genişletildi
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
    """Küçük harfe çevir, noktalama sil, Türkçe karakterleri sadeleştir."""
    text = text.lower().strip()
    text = text.translate(TR_CHAR_MAP)
    text = re.sub(r"[^\w\s]", "", text)
    return " ".join(text.split())


def truncate(word: str, length: int = 4) -> str:
    """Kelimenin ilk N harfini döndür (kök önek)."""
    return word[:length]


def tokenize(text: str) -> set:
    """Kelime kümesi çıkar. Stop word'leri at, ilk 4 harfe indir."""
    normalized = normalize(text)
    words = normalized.split()
    words = [w for w in words if w not in TR_STOP_WORDS]
    words = [truncate(w) for w in words if len(w) >= 2]
    return set(words)


def jaccard(a: set, b: set) -> float:
    """İki kümenin kesişim/birleşim oranı."""
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def sequence(a: str, b: str) -> float:
    """Karakter dizisi benzerliği."""
    return SequenceMatcher(None, a, b).ratio()


def similarity(a: str, b: str) -> float:
    """Karma benzerlik skoru (0.0 - 1.0)."""
    na, nb = normalize(a), normalize(b)
    if na == nb:
        return 1.0

    jac = jaccard(tokenize(a), tokenize(b))
    seq = sequence(na, nb)

    # Kelime eşleşmesi + karakter benzerliği + önek benzerliği
    prefix = 0.0
    if na and nb:
        common = 0
        for ca, cb in zip(na, nb):
            if ca == cb:
                common += 1
            else:
                break
        prefix = common / max(len(na), len(nb))

    return (jac * 0.45) + (seq * 0.35) + (prefix * 0.20)


def find_best(question: str, memory: dict, threshold: float = 0.45) -> str | None:
    """Hafızada en iyi cevabı bul."""
    if not memory:
        return None

    nq = normalize(question)
    if not nq:
        return None

    # Katman 1: Tam eşleşme (normalize edilmiş)
    for key, value in memory.items():
        if normalize(key) == nq:
            return value

    # Katman 2: Kelime kümesi tam eşleşme
    q_tokens = tokenize(question)
    for key, value in memory.items():
        if tokenize(key) == q_tokens and q_tokens:
            return value

    # Katman 3: En yüksek benzerlik skoru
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
