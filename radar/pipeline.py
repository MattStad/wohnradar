"""Ein Lauf: sammeln, speichern, bewerten, data.json schreiben."""
from __future__ import annotations

import json
import os
from datetime import date, datetime, timezone

from . import immmo
from .models import Listing
from .places import WIEN, wien_name
from .scoring import Market, merge_duplicates, price_drop, score
from .storage import Store

COMPARE_DAYS = 120   # so weit zurück reicht der Preisvergleich
SHOW_DAYS = 10       # so lange bleibt ein Inserat nach dem letzten Fund sichtbar


def build(everything: list[Listing], today: date, now: datetime) -> dict:
    merged = merge_duplicates(everything)
    markets = {deal: Market([x for x in merged if x.deal == deal]) for deal in ("rent", "buy")}
    # Beginn der Sammlung mit allen Seiten. Was an dem Tag auftauchte, war nicht unbedingt neu am Markt.
    # Mieten gibt es erst seit diesem Tag, die Kaufdaten davor stammen aus einer kleineren Sammlung.
    started = min((x.first_seen[:10] for x in merged if x.deal == "rent"), default=today.isoformat())
    running = (today - date.fromisoformat(started)).days
    shown = [x for x in merged if (today - date.fromisoformat(x.last_seen[:10])).days <= SHOW_DAYS]
    listings = []
    for x in shown:
        score(x, markets[x.deal], today)
        age = (today - date.fromisoformat(x.first_seen[:10])).days
        listings.append({
            "id": x.group_id, "deal": x.deal, "title": x.title, "price": round(x.price), "size": round(x.size, 1),
            "rooms": x.rooms, "zip": x.zip, "place": x.place, "url": x.url, "sources": x.sources,
            "features": x.features, "special": x.special, "score": x.score, "diff": round(x.diff, 3),
            "reliable": x.reliable, "top": x.top, "reasons": x.reasons, "drop": round(price_drop(x), 3),
            "new": age == 0 < running,
            "first": x.first_seen[:10], "last": x.last_seen[:10],
        })
    listings.sort(key=lambda x: -x["score"])
    districts = [{"zip": str(z), "name": wien_name(str(z)),
                  **{deal: {"ppsqm": round(m.zip.get(str(z), 0), 2), "n": m.count.get(str(z), 0)}
                     for deal, m in markets.items()}} for z in WIEN]
    return {"generated": now.isoformat(timespec="seconds"), "districts": districts, "listings": listings}


def run(db_path: str, out_path: str, fetch: bool = True) -> dict:
    now = datetime.now(timezone.utc)
    today = now.date()
    with Store(db_path) as store:
        if fetch:
            store.upsert(immmo.fetch_all(), today.isoformat())
        everything = store.load(today.isoformat(), COMPARE_DAYS)
    data = build(everything, today, now)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    for deal in ("rent", "buy"):
        rows = [x for x in data["listings"] if x["deal"] == deal]
        print(f"{deal}: {len(rows)} Wohnungen, {sum(x['top'] for x in rows)} top, {sum(x['new'] for x in rows)} neu")
    print(f"{out_path}: {os.path.getsize(out_path) / 1e6:.2f} MB")
    return data
