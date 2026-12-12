from server.ai.core.matcher import (
    find_best,
    normalize,
    similarity,
    tokenize,
    truncate,
)


# --- Normalize testleri ---
def test_normalize_basic():
    assert normalize("Merhaba Dünya!") == "merhaba dunya"


def test_normalize_turkish():
    assert normalize("Çığlık Çığlığa") == "ciglik cigliga"


def test_normalize_extra_spaces():
    assert normalize("  ali    veli  ") == "ali veli"


# --- Truncate testleri ---
def test_truncate_long_word():
    assert truncate("kurucusu") == "kuru"


def test_truncate_short_word():
    assert truncate("ad") == "ad"


def test_truncate_exact():
    assert truncate("kuru") == "kuru"


# --- Tokenize testleri ---
def test_tokenize_stop_words():
    # "ne" ve "var" stop word, "adın" → "adin" (4 harf)
    assert tokenize("ne adın var") == {"adin"}


def test_tokenize_prefix():
    # kurucu ve kurucusu → ikisi de "kuru"
    assert tokenize("kurucu") == {"kuru"}
    assert tokenize("kurucusu") == {"kuru"}


def test_tokenize_empty():
    assert tokenize("") == set()


# --- Benzerlik testleri ---
def test_similarity_identical():
    assert similarity("adın ne", "adın ne") == 1.0


def test_similarity_suffix():
    # kurucu vs kurucusu → yüksek benzerlik (önemli test)
    assert similarity("kurucu", "kurucusu") > 0.7


def test_similarity_unrelated():
    # hava vs adın → düşük benzerlik
    assert similarity("hava nasıl", "adın ne") < 0.3


# --- find_best testleri ---
def test_find_exact():
    mem = {"adın ne": "YILDIZTECH"}
    assert find_best("adın ne", mem) == "YILDIZTECH"


def test_find_suffix_variation():
    # kurucu → kurucusu eşleşmeli
    mem = {"kurucusu": "Yunus"}
    assert find_best("kurucu", mem) == "Yunus"


def test_find_word_order():
    mem = {"adın ne": "YILDIZTECH"}
    assert find_best("ne adın", mem) == "YILDIZTECH"


def test_find_no_match():
    mem = {"adın ne": "YILDIZTECH"}
    assert find_best("hava nasıl", mem) is None


def test_find_turkish_char():
    mem = {"çıkış nerede": "Sağ üstte"}
    assert find_best("cikis nerede", mem) == "Sağ üstte"


def test_find_empty_memory():
    assert find_best("herhangi", {}) is None
