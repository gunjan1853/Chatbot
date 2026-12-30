import ipaddress
import re
import socket
from urllib.parse import urljoin, urlparse

import requests
from langchain_core.tools import tool

from agent.config import MAX_PAGE_CHARS, MAX_REDIRECTS
from agent.policy import check_url


def _resolves_to_private(url: str) -> bool:
    """policy sirf URL ka text dekhti hai. Yahan DNS se asli IP dekhte hain, taaki
    "https://127.1" ya private IP wala domain andar ke network tak na pahunche."""
    host = urlparse(url).hostname
    infos = socket.getaddrinfo(host, None)
    return any(not ipaddress.ip_address(info[4][0].split("%")[0]).is_global for info in infos)


def _fetch(url: str) -> str:
    """Redirects khud follow karte hain: har naye URL par policy dobara lagti hai.
    Pehla URL graph ki policy (aur zaroorat ho to user) pass kar chuki hoti hai."""
    for _ in range(MAX_REDIRECTS + 1):
        if _resolves_to_private(url):
            raise ValueError("private/internal addresses are not allowed")

        resp = requests.get(
            url,
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0"},
            allow_redirects=False,
        )
        if not resp.is_redirect:
            resp.raise_for_status()  # 4xx/5xx pe exception
            return resp.text

        url = urljoin(url, resp.headers["Location"])
        verdict, reason = check_url(url)
        if verdict != "allow":
            raise ValueError(f"redirects to {url}, which was not opened: {reason}")

    raise ValueError("too many redirects")


@tool
def web_open(url: str) -> str:
    """Open a web page URL and return its readable text (truncated)."""
    try:
        html = _fetch(url)
    except Exception as e:
        return f"Could not open page: {e}"

    html = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)  # script/style hatao
    text = re.sub(r"(?s)<[^>]+>", " ", html)                       # baaki tags hatao
    text = re.sub(r"\s+", " ", text).strip()                       # extra whitespace
    return text[:MAX_PAGE_CHARS]  # LLM ke context window ko bachane ke liye truncate