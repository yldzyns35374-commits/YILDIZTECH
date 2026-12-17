import base64

import pytest
from werkzeug.security import generate_password_hash

TEST_USER, TEST_PASS = "test", "test-sifre"


@pytest.fixture(autouse=True)
def web_auth(monkeypatch):
    """Web testleri için bilinen bir kullanıcı tanımlar ve test istemcisine kimlik ekler."""
    from server.ai.interfaces import web

    monkeypatch.setattr(web, "users", {TEST_USER: generate_password_hash(TEST_PASS)})
    token = base64.b64encode(f"{TEST_USER}:{TEST_PASS}".encode()).decode()
    original = web.app.test_client

    def authed_client(*a, **kw):
        client = original(*a, **kw)
        client.environ_base["HTTP_AUTHORIZATION"] = f"Basic {token}"
        return client

    monkeypatch.setattr(web.app, "test_client", authed_client)
    return original
