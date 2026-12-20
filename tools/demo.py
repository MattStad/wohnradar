"""Erzeugt web/demo.json mit frei erfundenen Wohnungen für Besucher ohne Passwort: python -m tools.demo"""
import json
import random
from datetime import date, datetime, timedelta, timezone

from radar.models import Listing
from radar.pipeline import build
from radar.places import WIEN

TODAY = date(2026, 12, 20)
WORDS = ["Helle", "Ruhige", "Gemütliche", "Moderne", "Sanierte", "Sonnige", "Charmante"]
KINDS = ["Altbauwohnung", "Neubauwohnung", "Dachgeschosswohnung", "Gartenwohnung", "Stadtwohnung"]


def flats():
    rng = random.Random(7)
    for deal, base in (("rent", 19.5), ("buy", 5600)):
        for zip_code in WIEN:
            level = base * (1.45 if zip_code == 1010 else rng.uniform(0.85, 1.25))
            for n in range(14):
                size, seen = rng.randint(28, 115), rng.choice([0, 0, 0, 0, 1, 2, 5])
                age = 12 if n == 0 else rng.choice([0, 1, 3, 6, 10, 20, 40])
                price = round(level * size * rng.gauss(1, 0.16) * (1.12 if size < 40 else 1), -1 if deal == "rent" else -3)
                features = [f for f, p in [("outdoor", .5), ("nofee", .3), ("quiet", .4), ("cellar", .4), ("new_build", .12),
                                           ("renovate", .08)] if rng.random() < p]
                special = rng.random() < 0.05 and ("Tauschwohnung" if deal == "rent" else "Vermietet oder Anlage") or ""
                yield Listing(
                    deal=deal, title=f"{rng.choice(WORDS)} {rng.choice(KINDS)} (Beispiel)", price=price, size=size,
                    rooms=max(1, round(size / 27)), zip=str(zip_code), place="Wien", source="Beispiel",
                    url=f"https://example.com/{deal}/{zip_code}/{n}", features=features, special=special,
                    first_seen=(TODAY - timedelta(days=age + seen)).isoformat(),
                    last_seen=(TODAY - timedelta(days=seen)).isoformat(),
                    initial_price=price * rng.choice([1, 1, 1, 1, 1.06]))


if __name__ == "__main__":
    data = build(list(flats()), TODAY, datetime(2026, 12, 20, 5, 30, tzinfo=timezone.utc))
    with open("web/demo.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    print(len(data["listings"]), "Beispiele,", sum(x["top"] for x in data["listings"]), "top")
