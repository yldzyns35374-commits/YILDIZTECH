from server.ai.core.vector_memory import search

memory = {
    "ankara hava nasıl": "Ankara'da hava güneşli, 20 derece.",
    "istanbul hava nasıl": "İstanbul'da hava yağmurlu, 15 derece.",
    "izmir hava nasıl": "İzmir'de hava sıcak, 25 derece.",
    "python kodu yaz": "Tabii, hangi kod?",
    "şiir yaz": "Tabii, hangi konuda?",
    "saat kaç": "Şu an saat 14:30.",
}

for query in ["ankara hava", "hava nasıl ankara", "python", "şiir yaz", "saat"]:
    print(f"\nSorgu: {query!r}")
    results = search(query, memory, top_k=3, threshold=0.1)
    for score, soru, cevap in results:
        print(f"  {score:.3f} | {soru!r} -> {cevap!r}")
