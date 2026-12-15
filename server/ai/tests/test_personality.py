import datetime
import random

import pytest

from server.ai.boru.personality import Personality, tr_capitalize
from server.ai.core import boru_brain
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.intent import IntentClassifier
from server.ai.core.memory_sqlite import SqliteMemory


def at(hour):
    return datetime.datetime(2026, 12, 13, hour, 0)


@pytest.fixture
def p(tmp_path):
    return Personality(tmp_path / "p.json", rng=random.Random(1))


def test_tr_capitalize_dotted_i():
    assert tr_capitalize("ibrahim") == "İbrahim"
    assert tr_capitalize("yunus") == "Yunus"
    assert tr_capitalize("IŞIL") == "Işıl"
    assert tr_capitalize("") == ""


@pytest.mark.parametrize(
    "h,word", [(8, "Günaydın"), (14, "İyi günler"), (20, "İyi akşamlar"), (2, "İyi geceler")]
)
def test_time_greeting(h, word):
    assert Personality.time_greeting(at(h)) == word


def test_greet_uses_name_and_tone(p):
    p.set_name("yunus")
    assert p.greet(at(8)).startswith("Günaydın, Yunus!")
    p.set_tone("resmi")
    assert p.greet(at(8)) == "Günaydın Yunus. Ben BÖRÜ. Size nasıl yardımcı olabilirim?"
    assert "🐺" not in p.unknown()


def test_persistence(tmp_path):
    a = Personality(tmp_path / "p.json")
    a.set_name("ayşe")
    a.set_tone("resmi")
    b = Personality(tmp_path / "p.json")
    assert (b.name, b.tone) == ("Ayşe", "resmi")
    b.forget_name()
    assert Personality(tmp_path / "p.json").name is None


def test_invalid_tone_rejected(p):
    assert p.set_tone("küfürlü") is False and p.tone == "samimi"


def test_system_prompt_reflects_character(p):
    assert "samimi" in p.system_prompt()
    p.set_name("Yunus")
    p.set_tone("resmi")
    sp = p.system_prompt()
    assert "resmi" in sp and "Yunus" in sp


@pytest.fixture
def brain(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return BoruBrain(
        SqliteMemory(tmp_path / "m.db"),
        classifier=IntentClassifier.load(),
        personality=Personality(tmp_path / "p.json", rng=random.Random(1)),
    )


def test_brain_learns_name_and_greets(brain):
    assert "Yunus" in brain.handle("benim adım yunus").text
    assert "Yunus" in brain.handle("merhaba").text
    assert "Yunus" in brain.handle("adım ne").text
    brain.handle("adımı unut")
    assert "bilmiyorum" in brain.handle("beni tanıyor musun").text


def test_adim_ne_is_not_a_name(brain):
    brain.handle("benim adım ne")
    assert brain.persona.name is None


def test_tone_command_changes_replies(brain):
    assert brain.handle("ton: resmi").text == "Ton: resmi."
    assert "Size nasıl" in brain.handle("selam").text
    assert "Görüşmek üzere" in brain.handle("çık").text
    assert brain.handle("ton: foo").text.startswith("Geçerli tonlar")


def test_cloud_gets_persona_prompt(brain, monkeypatch):
    seen = {}
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setattr(boru_brain, "is_online", lambda: True)

    def fake(h, f, system=None):
        seen["system"] = system
        return "tamam", None

    monkeypatch.setattr(boru_brain, "ask_cloud", fake)
    brain.handle("benim adım yunus")
    brain.handle("bilinmeyen bir şey xyz")
    assert "Yunus" in seen["system"]
