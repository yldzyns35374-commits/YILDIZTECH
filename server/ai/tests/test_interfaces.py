import base64
import json

import pytest

from server.ai.boru import cli
from server.ai.boru.personality import Personality
from server.ai.core import boru_brain, config, http
from server.ai.core.boru_brain import BoruBrain
from server.ai.core.intent import IntentClassifier
from server.ai.core.memory_sqlite import SqliteMemory
from server.ai.interfaces import web


@pytest.fixture
def make_brain(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    def _make(classifier="auto"):
        return BoruBrain(
            SqliteMemory(tmp_path / "m.db"),
            classifier=IntentClassifier.load() if classifier == "auto" else classifier,
            personality=Personality(tmp_path / "p.json"),
        )

    return _make


# --- terminal ---
def feed(monkeypatch, lines):
    it = iter(lines)

    def fake_input(prompt=""):
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr("builtins.input", fake_input)


def test_cli_session(monkeypatch, capsys, make_brain):
    monkeypatch.setattr(cli, "BoruBrain", make_brain)
    feed(monkeypatch, ["", "5 + 3", "çık", "bunu görmemeli"])
    cli.run()
    out = capsys.readouterr().out
    assert "5 + 3 = 8" in out and "görmemeli" not in out
    assert any(w in out for w in ("Görüşürüz", "Kendine iyi bak", "eyvallah"))


def test_cli_ctrl_d_exits_cleanly(monkeypatch, capsys, make_brain):
    monkeypatch.setattr(cli, "BoruBrain", make_brain)
    feed(monkeypatch, [])
    cli.run()
    assert "Görüşürüz" in capsys.readouterr().out


def test_cli_warns_when_model_missing(monkeypatch, capsys, make_brain):
    monkeypatch.setattr(cli, "BoruBrain", lambda: make_brain(classifier=None))
    feed(monkeypatch, [])
    cli.run()
    assert "Sinir ağı modeli bulunamadı" in capsys.readouterr().out


def test_old_entrypoints_still_work():
    from server.ai import main
    from server.ai.interfaces import cli as old_cli

    assert main.run is cli.run and old_cli.run is cli.run


# --- web ---
@pytest.fixture
def client(make_brain, monkeypatch):
    monkeypatch.setattr(web, "brain", make_brain())
    monkeypatch.setattr(web, "users", {"test": web.generate_password_hash("sifre")})
    web._hits.clear()
    c = web.app.test_client()
    token = base64.b64encode(b"test:sifre").decode()
    c.environ_base["HTTP_AUTHORIZATION"] = f"Basic {token}"
    return c


def test_web_requires_login(make_brain, monkeypatch):
    monkeypatch.setattr(web, "brain", make_brain())
    anon = web.app.test_client()
    assert anon.get("/").status_code == 401
    assert anon.post("/ask", json={"text": "merhaba"}).status_code == 401
    # Sağlık kontrolü (Docker) parolasız çalışır ama ayrıntı vermez
    health = anon.get("/health")
    assert health.status_code == 200
    assert health.get_json() == {"status": "ok"}


def test_web_health_details_only_when_logged_in(client):
    assert "memory" in client.get("/health").get_json()


def test_web_no_default_password():
    """Parola tanımlı değilse hiçbir kullanıcı yoktur; eski varsayılan parola çalışmaz."""
    assert web.build_users("yunus", "") == {}
    assert web.password_problem("") is not None
    assert web.password_problem("yeterince-uzun") is None
    users = web.build_users("yunus", "gizli-parola")
    assert web.check_password_hash(users["yunus"], "gizli-parola")


def test_web_rejects_everyone_without_password(make_brain, monkeypatch):
    monkeypatch.setattr(web, "brain", make_brain())
    monkeypatch.setattr(web, "users", web.build_users("yunus", ""))
    c = web.app.test_client()
    for pw in (b"yunus:boru2026", b"yunus:", b"yunus:x"):
        c.environ_base["HTTP_AUTHORIZATION"] = "Basic " + base64.b64encode(pw).decode()
        assert c.post("/ask", json={"text": "merhaba"}).status_code == 401


def test_web_main_refuses_to_start_without_password(monkeypatch, capsys):
    monkeypatch.delenv("BORU_PASS", raising=False)
    monkeypatch.setattr(web.app, "run", lambda **kw: pytest.fail("parolasız başlamamalı"))
    with pytest.raises(SystemExit) as e:
        web.main()
    assert e.value.code == 2
    out = capsys.readouterr().out
    assert "BORU_PASS=" in out  # nasıl ayarlanacağını ve örnek parolayı gösterir


def test_web_index_and_manifest(client):
    assert "BÖRÜ AI" in client.get("/").get_data(as_text=True)
    with client.get("/static/manifest.json") as resp:
        assert json.loads(resp.data)


def test_web_empty_and_too_long(client, monkeypatch):
    assert client.post("/ask", json={"text": "  "}).status_code == 400
    monkeypatch.setenv("BORU_MAX_MESSAGE", "10")
    r = client.post("/ask", json={"text": "x" * 11})
    assert r.status_code == 413 and "çok uzun" in r.get_json()["answer"]


def test_web_non_json_body_is_safe(client):
    assert client.post("/ask", data="düz metin").status_code == 400


def test_web_rate_limit(client, monkeypatch):
    monkeypatch.setenv("BORU_RATE_LIMIT", "2")
    uzak = {"REMOTE_ADDR": "10.0.0.5"}
    codes = [
        client.post("/ask", json={"text": "5+5"}, environ_base=uzak).status_code for _ in range(3)
    ]
    assert codes == [200, 200, 429]
    # Bu cihazın kendisi (127.0.0.1) sınırlanmaz
    assert client.post("/ask", json={"text": "5+5"}).status_code == 200


def test_rate_limit_window_and_disable(monkeypatch):
    web._hits.clear()
    monkeypatch.setenv("BORU_RATE_LIMIT", "1")
    assert web.rate_limited("ip", now=0) is False
    assert web.rate_limited("ip", now=30) is True
    assert web.rate_limited("ip", now=61) is False  # pencere kaydı
    monkeypatch.setenv("BORU_RATE_LIMIT", "0")
    assert web.rate_limited("ip", now=62) is False


def test_web_main_defaults_to_localhost(monkeypatch, capsys):
    started = {}
    monkeypatch.setattr(web.app, "run", lambda **kw: started.update(kw))
    monkeypatch.delenv("BORU_HOST", raising=False)
    monkeypatch.setenv("BORU_PASS", "test-parolasi-uzun")
    web.main()
    assert started["host"] == "127.0.0.1" and started["debug"] is False
    monkeypatch.setenv("BORU_HOST", "0.0.0.0")
    web.main()
    assert "Ağdan erişime açık" in capsys.readouterr().out


# --- ayarlar ---
def test_config_defaults_and_bad_values(monkeypatch):
    for k in ("BORU_PORT", "BORU_MAX_MESSAGE", "BORU_RATE_LIMIT"):
        monkeypatch.delenv(k, raising=False)
    assert (config.web_port(), config.max_message_length(), config.rate_limit_per_minute()) == (
        8000,
        1000,
        30,
    )
    monkeypatch.setenv("BORU_PORT", "abc")
    assert config.web_port() == 8000


def test_setup_logging_accepts_unknown_level(monkeypatch):
    monkeypatch.setenv("BORU_LOG_LEVEL", "saçma")
    config.setup_logging()


def test_get_json(monkeypatch):
    import io

    class R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(http.urllib.request, "urlopen", lambda req, timeout: R(b'{"a": 1}'))
    assert http.get_json("https://x") == {"a": 1}


# --- hafıza ---
def test_memory_delete_and_connections_closed(tmp_path):
    m = SqliteMemory(tmp_path / "x.db")
    m.set("a", "b")
    assert m.delete("a") is True and m.delete("a") is False
    assert m.get("a") is None


def test_brain_module_exports():
    assert boru_brain.UNKNOWN_REPLY.startswith("Bunu henüz")
