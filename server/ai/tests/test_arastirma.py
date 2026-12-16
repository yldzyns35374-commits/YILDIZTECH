import pytest

from server.ai.boru.personality import Personality
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.intent import IntentClassifier
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.ols.arastirma import Finding, save_finding, wikipedia

SEARCH = {"query": {"search": [{"title": "Eskişehir"}]}}
PAGE = {
    "type": "standard",
    "title": "Eskişehir",
    "extract": "Eskişehir, Türkiye'nin bir ilidir. Nüfusu yaklaşık 900 bin kişidir.",
    "content_urls": {"desktop": {"page": "https://tr.wikipedia.org/wiki/Eski%C5%9Fehir"}},
}


@pytest.fixture
def fake_net(monkeypatch):
    calls = []

    def fake(url, timeout=5.0, user_agent=""):
        calls.append((url, user_agent))
        return SEARCH if "list=search" in url else PAGE

    monkeypatch.setattr(wikipedia, "get_json", fake)
    return calls


def test_research_ok(fake_net):
    f, err = wikipedia.research("Eskişehir nüfusu")
    assert err == "" and f.title == "Eskişehir" and "nüfusu" in f.summary.lower()
    assert f.url.startswith("https://tr.wikipedia.org/")
    assert "BORU-AI" in fake_net[0][1]


def test_research_no_hits(monkeypatch):
    monkeypatch.setattr(wikipedia, "get_json", lambda *a, **k: {"query": {"search": []}})
    f, err = wikipedia.research("xyzqq")
    assert f is None and "bulamadım" in err


def test_research_network_error(monkeypatch):
    def boom(*a, **k):
        raise OSError("down")

    monkeypatch.setattr(wikipedia, "get_json", boom)
    f, err = wikipedia.research("ankara")
    assert f is None and "yapılamadı" in err


def test_research_empty_topic():
    assert wikipedia.research("  ")[0] is None


def test_disambiguation_rejected(monkeypatch):
    page = dict(PAGE, type="disambiguation")
    monkeypatch.setattr(
        wikipedia, "get_json", lambda url, **k: SEARCH if "list=search" in url else page
    )
    f, err = wikipedia.research("mercan")
    assert f is None and "birden fazla" in err


def test_page_without_valid_source_rejected(monkeypatch):
    page = dict(PAGE, content_urls={"desktop": {"page": "https://evil.example.com/x"}})
    monkeypatch.setattr(
        wikipedia, "get_json", lambda url, **k: SEARCH if "list=search" in url else page
    )
    f, err = wikipedia.research("eskişehir")
    assert f is None and "kaynak" in err


@pytest.mark.parametrize(
    "url,ok",
    [
        ("https://tr.wikipedia.org/wiki/A", True),
        ("https://wikipedia.org/wiki/A", True),
        ("http://tr.wikipedia.org/wiki/A", False),
        ("https://wikipedia.org.evil.com/", False),
        ("https://evilwikipedia.org/", False),
        ("", False),
    ],
)
def test_is_valid_source(url, ok):
    assert wikipedia.is_valid_source(url) is ok


def test_clean_text_strips_control_and_truncates():
    assert wikipedia.clean_text("a\x00b\n\n c") == "a b c"
    long = ("Bu bir cümle. " * 100).strip()
    out = wikipedia.clean_text(long)
    assert len(out) <= 600 and out.endswith(".")


def test_save_requires_valid_source(tmp_path):
    mem = SqliteMemory(tmp_path / "m.db")
    with pytest.raises(ValueError):
        save_finding(mem, Finding("x", "X", "özet", "https://evil.example.com"))
    assert mem.all() == {}


@pytest.fixture
def brain(tmp_path, monkeypatch, fake_net):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    return BoruBrain(
        SqliteMemory(tmp_path / "b.db"),
        classifier=IntentClassifier.load(),
        personality=Personality(tmp_path / "p.json"),
    )


def test_brain_research_confirm_flow(brain):
    r = brain.handle("araştır: Eskişehir nüfusu")
    assert "Kaynak: https://tr.wikipedia.org" in r.text and "onayla" in r.hint
    assert brain.memory.all() == {}  # onaydan önce kaydedilmez
    assert "kaydettim" in brain.handle("onayla").text
    e = brain.memory.entries()[0]
    assert e["source"] == "arastirma" and e["confidence"] == 0.6
    assert "(Kaynak: https://tr.wikipedia.org" in e["answer"]
    assert "yok" in brain.handle("onayla").text  # tekrar onay yok


def test_brain_research_reject_and_update(brain):
    brain.handle("araştır: Eskişehir nüfusu")
    assert "kaydetmedim" in brain.handle("reddet").text
    assert brain.memory.all() == {}
    brain.handle("araştır: Eskişehir nüfusu")
    brain.handle("onayla")
    brain.handle("araştır: Eskişehir nüfusu")
    assert "güncelledim" in brain.handle("onayla").text


def test_brain_research_failure_leaves_nothing_pending(brain, monkeypatch):
    monkeypatch.setattr(wikipedia, "get_json", lambda *a, **k: {"query": {"search": []}})
    assert "bulamadım" in brain.handle("araştır: xyzqq").text
    assert brain.pending_research is None
    assert "yok" in brain.handle("onayla").text
