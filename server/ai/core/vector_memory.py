"""BÖRÜ V6 - Vektör hafıza (TF-IDF benzerlik).

Hafızadaki soruları TF-IDF vektörlerine çevirir, benzer sorularda
en yakın cevapları döndürür. Kelime eşleşmesinden daha akıllı.
"""

import math
from collections import Counter

from server.ai.core.matcher import normalize, tokenize


def _tf(tokens: list[str]) -> dict[str, float]:
    """Terim frekansı (TF)."""
    if not tokens:
        return {}
    counts = Counter(tokens)
    total = len(tokens)
    return {t: c / total for t, c in counts.items()}


def _idf(docs: list[list[str]]) -> dict[str, float]:
    """Ters belge frekansı (IDF)."""
    n = len(docs)
    df: Counter = Counter()
    for tokens in docs:
        for t in set(tokens):
            df[t] += 1
    return {t: math.log((n + 1) / (c + 1)) + 1 for t, c in df.items()}


def _tfidf(tokens: list[str], idf: dict[str, float]) -> dict[str, float]:
    """TF-IDF vektörü."""
    tf = _tf(tokens)
    return {t: v * idf.get(t, 1.0) for t, v in tf.items()}


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    """Kosinüs benzerliği."""
    if not a or not b:
        return 0.0
    common = set(a) & set(b)
    if not common:
        return 0.0
    dot = sum(a[t] * b[t] for t in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _tokenize_tr(text: str) -> list[str]:
    """Türkçe tokenizasyon: normalize + kelimelere ayır."""
    norm = normalize(text)
    return [w for w in norm.split() if len(w) >= 2]


def build_index(memory: dict) -> tuple[list[tuple[str, str]], list[dict], dict]:
    """Hafızadaki her soruyu TF-IDF vektörüne çevirir.

    Dönüş: (docs, vectors, idf)
      docs: [(soru, cevap), ...]
      vectors: [tfidf_vektörü, ...]
      idf: terim -> idf değeri
    """
    docs = list(memory.items())
    tokenized = [_tokenize_tr(q) for q, _ in docs]
    idf = _idf(tokenized)
    vectors = [_tfidf(tokens, idf) for tokens in tokenized]
    return docs, vectors, idf


def search(
    text: str,
    memory: dict,
    top_k: int = 3,
    threshold: float = 0.3,
) -> list[tuple[float, str, str]]:
    """En yakın top_k cevabı döndürür.

    Dönüş: [(skor, soru, cevap), ...] — skor büyükten küçüğe sıralı.
    """
    if not memory:
        return []

    docs, vectors, idf = build_index(memory)
    query_tokens = _tokenize_tr(text)
    if not query_tokens:
        return []
    query_vec = _tfidf(query_tokens, idf)

    scores: list[tuple[float, str, str]] = []
    for (soru, cevap), vec in zip(docs, vectors, strict=True):
        score = _cosine(query_vec, vec)
        if score >= threshold:
            scores.append((score, soru, cevap))

    scores.sort(key=lambda x: -x[0])
    return scores[:top_k]
