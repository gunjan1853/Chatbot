import importlib
import socket

import pytest

# "from agent.tools import web_open" tool object deta hai; yahan module chahiye
web = importlib.import_module("agent.tools.web_open")


class FakeResponse:
    def __init__(self, text="", location=None):
        self.text = text
        self.headers = {"Location": location} if location else {}
        self.is_redirect = location is not None

    def raise_for_status(self):
        pass


@pytest.fixture
def fake_web(monkeypatch):
    """Asli network nahi. pages: url -> FakeResponse. Return: kaunse URLs khule."""
    pages, opened = {}, []

    def fake_get(url, **kwargs):
        opened.append(url)
        return pages[url]

    def fake_dns(host, port):
        ip = "10.0.0.5" if host == "internal.example.com" else "93.184.216.34"
        return [(socket.AF_INET, None, None, "", (ip, 0))]

    monkeypatch.setattr(web.requests, "get", fake_get)
    monkeypatch.setattr(web.socket, "getaddrinfo", fake_dns)
    return pages, opened


def open_url(url):
    return web.web_open.invoke({"url": url})


def test_returns_readable_text(fake_web):
    pages, _ = fake_web
    pages["https://example.com/"] = FakeResponse("<script>x()</script><h1>Hello</h1> <p>world</p>")
    assert open_url("https://example.com/") == "Hello world"


def test_follows_safe_redirect(fake_web):
    pages, _ = fake_web
    pages["https://example.com/a"] = FakeResponse(location="/b")
    pages["https://example.com/b"] = FakeResponse("done")
    assert open_url("https://example.com/a") == "done"


@pytest.mark.parametrize("target", ["http://127.0.0.1/admin", "https://bit.ly/x", "file:///etc/passwd"])
def test_unsafe_redirect_is_not_opened(fake_web, target):
    pages, opened = fake_web
    pages["https://example.com/a"] = FakeResponse(location=target)
    assert open_url("https://example.com/a").startswith("Could not open page")
    assert opened == ["https://example.com/a"]


def test_domain_with_private_ip_is_not_opened(fake_web):
    _, opened = fake_web
    assert open_url("https://internal.example.com/").startswith("Could not open page")
    assert opened == []


def test_redirect_loop_stops(fake_web):
    pages, _ = fake_web
    pages["https://example.com/a"] = FakeResponse(location="/a")
    assert "too many redirects" in open_url("https://example.com/a")
