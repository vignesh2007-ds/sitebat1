import ipaddress, re, socket
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup

UA = "SiteBatBot/1.0"
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


class ScrapeError(Exception):
    pass


def validate_url(url: str) -> str:
    url = url.strip()
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    host = urlparse(url).hostname
    if not host or "." not in host:
        raise ScrapeError("Invalid URL. Please enter something like https://example.com")
    try:
        for info in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                raise ScrapeError("Private or local addresses are not allowed.")
    except socket.gaierror:
        raise ScrapeError("Could not resolve this domain.")
    return url


def allowed_by_robots(url: str) -> bool:
    p = urlparse(url)
    try:
        r = requests.get(f"{p.scheme}://{p.netloc}/robots.txt", headers={"User-Agent": UA}, timeout=5)
        if r.status_code >= 400:
            return True
        rp = RobotFileParser()
        rp.parse(r.text.splitlines())
        return rp.can_fetch(UA, url)
    except requests.RequestException:
        return True


def scrape(url: str):
    """Returns (normalized_url, title, text)."""
    url = validate_url(url)
    if not allowed_by_robots(url):
        raise ScrapeError("This website's robots.txt does not allow automated access.")
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=15)
        r.raise_for_status()
    except requests.RequestException as e:
        raise ScrapeError(f"Could not access the website: {e}")
    if "html" not in r.headers.get("content-type", "").lower():
        raise ScrapeError("The URL does not point to an HTML page.")
    soup = BeautifulSoup(r.text, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    for t in soup(["script", "style", "nav", "footer", "header", "aside", "form", "iframe", "noscript", "svg", "button"]):
        t.decompose()
    for t in soup.find_all(attrs={"class": re.compile(r"advert|\bads?\b|cookie|popup|banner", re.I)}):
        t.decompose()
    parts, last = [], None
    for el in soup.find_all(list(HEADINGS) + ["p", "li", "td", "blockquote"]):
        txt = el.get_text(" ", strip=True)
        if len(txt) < 3 or txt == last:
            continue
        last = txt
        parts.append(f"## {txt}" if el.name in HEADINGS else txt)
    if not title:
        title = next((p[3:] for p in parts if p.startswith("## ")), urlparse(url).netloc)
    if sum(len(p) for p in parts) < 100:
        raise ScrapeError("No readable content found (the page may require JavaScript or login).")
    return url, title, "\n".join(parts)
