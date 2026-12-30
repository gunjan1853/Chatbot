import pytest

from agent import policy
from agent.policy import check_url


@pytest.mark.parametrize(
    "url, expected",
    [
        ("https://en.wikipedia.org/wiki/LangGraph", "allow"),   # trusted subdomain
        ("http://github.com/langchain-ai", "ask"),              # trusted, par http
        ("https://bit.ly/abc123", "ask"),                       # shortener
        ("https://free-movies-torrent.example/x", "ask"),       # risky keyword
        ("https://8.8.8.8/", "ask"),                            # public raw IP
        ("https://example.tk/", "ask"),                         # suspicious TLD
        ("file:///etc/passwd", "block"),                        # file scheme
        ("http://localhost:8000", "block"),                     # local
        ("http://192.168.1.1/admin", "block"),                  # private IP
        ("https://localhost./", "block"),                       # trailing dot trick
        ("https://[abc", "block"),                              # malformed, crash nahi
        ("https://example.com", "allow"),                       # unknown, default allow
    ],
)
def test_check_url(url, expected):
    assert check_url(url)[0] == expected


def test_lookalike_domain_is_not_trusted(monkeypatch):
    # unknown domain pe "ask" mode mein, lookalike trusted nahi maana jana chahiye
    monkeypatch.setattr(policy, "UNKNOWN_DOMAIN_ACTION", "ask")
    assert check_url("https://wikipedia.org.evil.com/")[0] == "ask"


def test_userinfo_trick_is_not_trusted(monkeypatch):
    monkeypatch.setattr(policy, "UNKNOWN_DOMAIN_ACTION", "ask")
    assert check_url("https://wikipedia.org@evil.com/")[0] == "ask"