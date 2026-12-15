import io
import json
import urllib.error

import pytest

from server.ai.core import cloud
from server.ai.core.hybrid import pick_engine


@pytest.mark.parametrize(
    "answer,mode,online,key,expected",
    [
        ("x", "otomatik", True, True, "yerel"),
        (None, "otomatik", True, True, "bulut"),
        (None, "otomatik", False, True, "yok"),
        (None, "otomatik", True, False, "yok"),
        ("x", "yerel", True, True, "yerel"),
        (None, "yerel", True, True, "yok"),
        ("x", "bulut", True, True, "bulut"),
        ("x", "bulut", False, True, "yerel"),
        (None, "bulut", False, False, "yok"),
    ],
)
def test_pick_engine(answer, mode, online, key, expected):
    assert pick_engine(answer, mode, online, key) == expected


def test_build_messages_alternates_and_starts_with_user():
    hist = [("BÖRÜ", "eski"), ("Sen", "a"), ("Sen", "b"), ("BÖRÜ", "c"), ("Sen", "d")]
    msgs = cloud.build_messages(hist)
    assert [m["role"] for m in msgs] == ["user", "assistant", "user"]
    assert msgs[0]["content"] == "a\nb"


def test_ask_cloud_requires_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    ans, err = cloud.ask_cloud([("Sen", "merhaba")])
    assert ans is None and "ANTHROPIC_API_KEY" in err


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_ask_cloud_success_sends_facts(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    captured = {}

    def fake_urlopen(req, timeout=0):
        captured["body"] = json.loads(req.data)
        captured["key"] = req.get_header("X-api-key")
        return FakeResp(json.dumps({"content": [{"type": "text", "text": " Merhaba! "}]}).encode())

    monkeypatch.setattr(cloud.urllib.request, "urlopen", fake_urlopen)
    ans, err = cloud.ask_cloud([("Sen", "selam")], facts={"kurucu": "Yunus"})
    assert (ans, err) == ("Merhaba!", None)
    assert captured["key"] == "test-key"
    assert "kurucu: Yunus" in captured["body"]["system"]
    assert captured["body"]["messages"] == [{"role": "user", "content": "selam"}]


def test_ask_cloud_http_and_network_errors(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")

    def http_err(req, timeout=0):
        raise urllib.error.HTTPError("u", 401, "x", {}, None)

    monkeypatch.setattr(cloud.urllib.request, "urlopen", http_err)
    assert cloud.ask_cloud([("Sen", "a")]) == (None, "API hatası 401")

    def net_err(req, timeout=0):
        raise urllib.error.URLError("yok")

    monkeypatch.setattr(cloud.urllib.request, "urlopen", net_err)
    ans, err = cloud.ask_cloud([("Sen", "a")])
    assert ans is None and err.startswith("Bağlantı hatası")


def test_is_online_false_when_unreachable(monkeypatch):
    def boom(*a, **k):
        raise OSError

    monkeypatch.setattr(cloud.socket, "create_connection", boom)
    assert cloud.is_online() is False
