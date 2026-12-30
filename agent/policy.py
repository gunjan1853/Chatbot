import ipaddress
from urllib.parse import urlparse

from agent.config import (
    ALWAYS_ASK_TOOLS,
    RISKY_KEYWORDS,
    SUSPICIOUS_TLDS,
    TRUSTED_DOMAINS,
    UNKNOWN_DOMAIN_ACTION,
    URL_SHORTENERS,
)


def _matches(host: str, domains: set[str]) -> bool:
    # "en.wikipedia.org" match karega "wikipedia.org" se.
    # Par "wikipedia.org.evil.com" match NAHI karega (endswith "."+domain check).
    return any(host == d or host.endswith("." + d) for d in domains)


def check_url(url: str) -> tuple[str, str]:
    """URL ko check karke ("allow" | "ask" | "block", reason) return karta hai."""
    try:
        parsed = urlparse(url.strip())
        hostname = parsed.hostname
    except ValueError:  # jaise "https://[abc": crash hone ke bajaye block karo
        return "block", "malformed URL"

    # hostname use karo, netloc nahi: "https://wikipedia.org@evil.com" ka
    # asli host evil.com hai, aur hostname wahi dega (userinfo wala trick fail).
    host = (hostname or "").lower().rstrip(".")  # "localhost." bhi localhost hi hai
    path = parsed.path.lower()

    # ---------- 1) BLOCK: kabhi nahi chalega ----------
    if parsed.scheme not in {"http", "https"}:
        return "block", "only http/https URLs are allowed"
    if not host:
        return "block", "URL has no valid host"
    if host == "localhost" or host.endswith(".local"):
        return "block", "local addresses are not allowed"

    is_ip = False
    try:
        ip = ipaddress.ip_address(host)
        is_ip = True
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return "block", "private/internal IP addresses are not allowed"
    except ValueError:
        pass  # IP nahi hai, normal domain hai

    # ---------- 2) ALLOW: trusted + https ----------
    if parsed.scheme == "https" and _matches(host, TRUSTED_DOMAINS):
        return "allow", "trusted domain"

    # ---------- 3) ASK: shak wali cheezein ----------
    if parsed.scheme == "http":
        return "ask", "unencrypted http connection"
    if is_ip:
        return "ask", "raw IP address instead of a domain name"
    if _matches(host, URL_SHORTENERS):
        return "ask", "URL shortener hides the real destination"
    if any(host.endswith(tld) for tld in SUSPICIOUS_TLDS):
        return "ask", "suspicious top-level domain"
    hit = next((k for k in RISKY_KEYWORDS if k in host + path), None)
    if hit:
        return "ask", f"URL contains risky keyword '{hit}'"

    # ---------- 4) Baaki sab: config ke hisaab se ----------
    if UNKNOWN_DOMAIN_ACTION == "ask":
        return "ask", "unknown domain"
    return "allow", "no risk signals found"


def check_tool_call(tool_name: str, args: dict) -> tuple[str, str]:
    """Graph ka tool_node isi ko call karta hai. Har tool ka apna rule yahan jud sakta hai."""
    if tool_name in ALWAYS_ASK_TOOLS:
        return "ask", f"'{tool_name}' always requires approval"
    if tool_name == "web_open":
        return check_url(args.get("url", ""))
    return "allow", "safe tool"