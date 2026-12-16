import pytest

from server.ai.boru.personality import Personality
from server.ai.core import boru_brain
from server.ai.core.boru_brain import UNKNOWN_REPLY, BoruBrain
from server.ai.core.intent import IntentClassifier
from server.ai.core.memory_sqlite import SqliteMemory


@pytest.fixture
def brain(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(boru_brain, "get_weather", lambda city: f"hava:{city}")
    monkeypatch.setattr(boru_brain, "translate", lambda t, lang: f"çeviri:{t}:{lang}")
    return BoruBrain(
        SqliteMemory(tmp_path / "m.db"),
        classifier=IntentClassifier.load(),
        personality=Personality(tmp_path / "p.json"),
    )


def test_empty_message(brain):
    assert brain.handle("   ").text == "Boş mesaj gönderdin."


def test_rules_and_math(brain):
    assert "BÖRÜ" in brain.handle("merhaba").text
    assert brain.handle("5 + 3").text == "5 + 3 = 8"
    assert brain.handle("4 / 0").text == "4 / 0 = Sıfıra bölünemez!"
    assert brain.handle("saat kaç").text.startswith("Şu an saat")


def test_exit_variants(brain):
    assert brain.handle("çık").exit
    assert brain.handle("hadi çıkıyorum").exit  # sinir ağı


def test_teach_then_answer(brain):
    assert "kaydettim" in brain.handle("öğret: kurucun kim = Yunus").text
    assert brain.handle("kurucun kim").text == "Yunus"


def test_neural_paraphrase_and_city(brain):
    assert brain.handle("bugün ayın kaçında").text.startswith("Bugün")
    assert brain.handle("ankara hava nasıl").text == "hava:ankara"


def test_translate_rule_and_empty(brain):
    assert brain.handle("'hello' ne demek?").text == "çeviri:hello:tr"
    assert "anlayamadım" in brain.handle("çevir").text


def test_unknown_without_cloud(brain):
    assert brain.handle("zzz qqq bilinmeyen").text == UNKNOWN_REPLY


def test_mode_commands(brain):
    assert brain.handle("mod: yerel").text == "Mod: yerel. 🐺"
    assert brain.mode == "yerel"
    assert "Geçerli modlar" in brain.handle("mod: foo").text


def test_cloud_answer_and_kaydet(brain, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda h, f, **kw: ("Paris.", None))

    r = brain.handle("fransa'nın başkenti neresi")
    assert r.text == "Paris." and "kaydet" in r.hint
    assert "kaydet" not in brain.history[-1][1]  # ipucu geçmişe girmez

    assert "kaydettim" in brain.handle("kaydet").text
    assert brain.memory.get("fransa'nın başkenti neresi") == "Paris."
    assert "yok" in brain.handle("kaydet").text


def test_cloud_failure_falls_back(brain, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)
    monkeypatch.setattr(boru_brain, "ask_cloud", lambda h, f, **kw: (None, "API hatası 500"))
    assert "Buluta ulaşamadım (API hatası 500)" in brain.handle("bilinmeyen şey xyz").text


def test_fix_invalid_intent_and_niyetler(brain):
    assert "Bilmediğim niyet" in brain.handle("düzelt: foo = uzay").text
    assert "saat" in brain.handle("niyetler").text


def test_web_ask_uses_brain(tmp_path, monkeypatch):
    import base64

    from server.ai.interfaces import web

    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(
        web,
        "brain",
        BoruBrain(
            SqliteMemory(tmp_path / "w.db"),
            classifier=IntentClassifier.load(),
            personality=Personality(tmp_path / "p.json"),
        ),
    )
    monkeypatch.setattr(web, "users", {"t": web.generate_password_hash("s")})
    web._hits.clear()
    client = web.app.test_client()
    client.environ_base["HTTP_AUTHORIZATION"] = "Basic " + base64.b64encode(b"t:s").decode()
    assert client.post("/ask", json={"text": "5 * 5"}).get_json()["reply"] == "5 * 5 = 25"
    assert client.post("/ask", json={"q": "5 * 5"}).get_json()["answer"] == "5 * 5 = 25"
    assert (
        client.post("/ask", json={"text": "şimdi saati söylesene"})
        .get_json()["reply"]
        .startswith("Şu an saat")
    )
    assert client.get("/health").get_json()["status"] == "ok"


def test_unknown_question_without_cloud_key_does_not_crash(brain):
    # Regresyon: API anahtarı yokken 'err' tanımsız kalıp UnboundLocalError veriyordu
    r = brain.handle("xqzw bilinmeyen sohbet cümlesi")
    assert r.text and "Buluta ulaşamadım" not in r.text


def test_date_like_text_is_not_math_and_tarih_word_not_hijacked(brain):
    brain.handle("öğret: tarih dersi ne zaman = Salı")
    assert brain.handle("tarih dersi ne zaman").text == "Salı"
    assert brain.handle("bugün günlerden ne").text.startswith("Bugün")


def test_math_only_full_expressions(brain):
    assert brain.handle("10 / 4").text == "10 / 4 = 2.5"
    assert brain.handle("4 / 0").text == "4 / 0 = Sıfıra bölünemez!"
