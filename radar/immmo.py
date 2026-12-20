"""Liest Suchseiten von immmo.at.

Nur Seiten, die immmo.at in der eigenen Sitemap anbietet (Bezirk und Zimmerzahl, ohne Blättern):
robots.txt sperrt die nummerierten Folgeseiten. Die Nutzungsbedingungen verbieten es, die Inserate auf
anderen Webseiten zu veröffentlichen, deshalb wird das Ergebnis nur verschlüsselt ausgeliefert.
"""
from __future__ import annotations

import gzip
import re
import time
import urllib.request
from html import unescape

from .models import Listing, describe
from .places import UMGEBUNG, WIEN, in_area

BASE = "https://www.immmo.at/immo/"
USER_AGENT = "Mozilla/5.0 (compatible; Wohnradar/2.0; private Wohnungssuche)"
PAUSE_SECONDS = 1.5

_BLOCK = re.compile(r'<li [^>]*data-objecttype="STRUCT"(.*?)</li>', re.DOTALL)
_HOST = re.compile(r'data-hostname="([^"]+)"')
_H3 = re.compile(r"<h3>(.*?)</h3>", re.DOTALL)
_LINK = re.compile(r'result-link"><a[^>]*href="([^"?]+)[^>]*>(.*?)</a>', re.DOTALL)
_PRICE = re.compile(r'class="price[^"]*">([^<]+)<')
_DETAILS = re.compile(r'class="result-details">(.*?)</p>', re.DOTALL)
_TAGS = re.compile(r'class="[^"]*result-tags[^"]*">(.*?)</a>', re.DOTALL)


def feeds() -> list[tuple[str, str]]:
    """(deal, Seitenpfad) für alle Suchseiten eines Laufs."""
    out = []
    for deal, word in (("rent", "mieten"), ("buy", "kaufen")):
        for zip_code, name in WIEN.items():
            for rooms in ("1zimmer", "2zimmer", "3zimmer", "ab4zimmer"):
                out.append((deal, f"Wohnung-{word}-{rooms}/Wien/Wien-{(zip_code - 1000) // 10}-{name}"))
        for name in UMGEBUNG:
            for rooms in ("", "-2zimmer", "-3zimmer"):
                out.append((deal, f"Wohnung-{word}{rooms}/Niederoesterreich/{name}"))
    return out


def parse_number(raw) -> float | None:
    """'€ 249.000,-' -> 249000, '73,5' -> 73.5, '1.215,65' -> 1215.65"""
    s = re.sub(r"[^0-9,.]", "", str(raw or "")).rstrip(",.")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _host(raw: str) -> str:
    host = re.sub(r"^https?://", "", raw.strip().lower()).split("/")[0].removeprefix("www.")
    return re.sub(r"\.(co\.at|at|com|net|de|eu)$", "", host) or "immmo"


def parse_page(html: str, deal: str) -> list[Listing]:
    out = []
    for block in _BLOCK.findall(html):
        link, price, details = _LINK.search(block), _PRICE.search(block), _DETAILS.search(block)
        if not (link and price and details and link.group(1).startswith("https://")):
            continue
        info = _text(details.group(1))
        head = _H3.search(block)
        headline = _text(head.group(1)) if head else ""
        size = re.search(r"([0-9][0-9.,]*)\s*m", info)
        rooms = re.search(r"([0-9][0-9.,]*)\s*Zimmer", info)
        zip_code = re.search(r"\b(\d{4})\b", info) or re.search(r"\b(\d{4})\b", headline)
        title = _text(link.group(2)) or headline
        # "3-Zimmer-Wohnung", "2,5 Zimmer": Manche Portale nennen die Zimmer nur im Titel.
        rooms = rooms or re.search(r"(?<![\d.,])(\d(?:,5)?)[\s-]*(?:Zimmer|Zi\b)", title, re.IGNORECASE)
        tags = _TAGS.search(block)
        features, special = describe(title, _text(tags.group(1)) if tags else "", deal)
        host = _HOST.search(block)
        listing = Listing(
            deal=deal, title=title[:160], price=parse_number(price.group(1)) or 0,
            size=parse_number(size.group(1)) if size else 0, rooms=parse_number(rooms.group(1)) if rooms else None,
            zip=zip_code.group(1) if zip_code else "", place=re.sub(r"^\d{4}\s*", "", re.split(r"\s*[,/]", info)[0]).strip(),
            url=unescape(link.group(1)), source=_host(host.group(1)) if host else "immmo",
            features=features, special=special)
        if in_area(listing.zip) and listing.plausible():
            out.append(listing)
    return out


def _get(path: str) -> str:
    req = urllib.request.Request(BASE + path, headers={
        "User-Agent": USER_AGENT, "Accept-Language": "de-AT,de;q=0.9", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
    return raw.decode("utf-8", errors="replace")


def fetch_all() -> list[Listing]:
    found: dict[str, Listing] = {}
    failed = 0
    pages = feeds()
    for deal, path in pages:
        try:
            for listing in parse_page(_get(path), deal):
                found[listing.id] = listing
        except Exception as exc:  # eine kaputte Seite darf den Lauf nicht stoppen
            failed += 1
            print(f"[immmo] {path}: {exc!r}")
        time.sleep(PAUSE_SECONDS)
    print(f"[immmo] {len(pages)} Seiten, {failed} Fehler, {len(found)} Inserate")
    counts = [sum(x.deal == deal for x in found.values()) for deal in ("rent", "buy")]
    if failed > len(pages) / 4 or min(counts) < 200:
        raise SystemExit("Zu wenige Daten: Seite geändert oder gesperrt. Alter Stand bleibt online.")
    return list(found.values())
