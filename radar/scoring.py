"""Wie gut ist der Preis im Vergleich zu ähnlichen Wohnungen?

Üblicher Preis = mittlerer m²-Preis der Postleitzahl
               x Faktor für die Größe (kleine Wohnungen kosten pro m² mehr)
               x Faktor für den Zustand (sanierungsbedürftig, normal, Erstbezug).
Alle Faktoren kommen aus den gesammelten Daten. Sonderfälle zählen nicht mit.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from statistics import median

from .models import Listing
from .places import region

MIN_SAMPLES = 12
SUSPICIOUS = -0.45
TOP_SCORE = 82
TOP_DIFF = -0.12
BANDS = (35, 50, 70, 100)


def _band(size: float) -> int:
    return sum(size >= limit for limit in BANDS)


def _condition(x: Listing) -> str:
    return "renovate" if "renovate" in x.features else "new" if "new_build" in x.features else "normal"


class Market:
    """Vergleichswerte für eine Vertragsart (Miete oder Kauf)."""

    def __init__(self, listings: list[Listing]) -> None:
        normal = [x for x in listings if not x.special]
        by_zip, by_region = defaultdict(list), defaultdict(list)
        for x in normal:
            by_zip[x.zip].append(x.ppsqm)
            by_region[region(x.zip)].append(x.ppsqm)
        self.count = {z: len(v) for z, v in by_zip.items()}
        self.zip = {z: median(v) for z, v in by_zip.items() if len(v) >= MIN_SAMPLES}
        self.region = {r: median(v) for r, v in by_region.items()}
        self.band = self._factors(normal, lambda x: _band(x.size), lambda x: 1)
        self.condition = self._factors(normal, _condition, lambda x: self.band.get(_band(x.size), 1))

    def _base(self, x: Listing) -> float:
        return self.zip.get(x.zip) or self.region.get(region(x.zip)) or x.ppsqm

    def _factors(self, listings, key, known) -> dict:
        ratios = defaultdict(list)
        for x in listings:
            ratios[key(x)].append(x.ppsqm / self._base(x) / known(x))
        return {k: median(v) for k, v in ratios.items() if len(v) >= MIN_SAMPLES}

    def usual_ppsqm(self, x: Listing) -> float:
        return self._base(x) * self.band.get(_band(x.size), 1) * self.condition.get(_condition(x), 1)


def _price_points(diff: float) -> float:
    """30 % unter dem Üblichen = 100, üblich = 45, 25 % darüber = 0."""
    points = 45 - diff * (55 / 0.30 if diff < 0 else 45 / 0.25)
    return max(0.0, min(100.0, points))


def _layout_points(x: Listing) -> tuple[float, tuple[str, str] | None]:
    if not x.rooms:
        return 50, None
    per_room = x.size / x.rooms
    if per_room < 15:
        return 40, ("minus", f"Sehr kleine Zimmer ({per_room:.0f} m² pro Zimmer)")
    if per_room <= 30:
        return 90, ("plus", f"Gute Aufteilung ({per_room:.0f} m² pro Zimmer)")
    if per_room <= 40:
        return 60, None
    return 25, ("minus", f"Wenige Zimmer für die Größe ({per_room:.0f} m² pro Zimmer)")


_FEATURE_POINTS = {
    "outdoor": (25, "plus", "Balkon, Terrasse oder Garten"),
    "nofee": (15, "plus", "Provisionsfrei"),
    "quiet": (8, "plus", "Ruhige Lage"),
    "parking": (6, "plus", "Parkmöglichkeit"),
    "cellar": (4, "plus", "Kellerabteil"),
    "new_build": (12, "plus", "Erstbezug"),
    "access": (3, "plus", "Barrierefrei"),
    "renovate": (-30, "minus", "Muss renoviert werden, rechne Kosten dazu"),
}


def percent(diff: float) -> str:
    return f"{abs(diff) * 100:.0f} %"


def score(x: Listing, market: Market, today: date) -> None:
    usual = market.usual_ppsqm(x)
    x.diff = x.ppsqm / usual - 1
    x.reliable = x.zip in market.zip
    price = _price_points(x.diff)
    if not x.reliable:
        price = 45 + (price - 45) * 0.5

    reasons = []
    unit = "€/m² im Monat" if x.deal == "rent" else "€/m²"
    fmt = (lambda v: f"{v:.1f}".replace(".", ",")) if x.deal == "rent" else (lambda v: f"{v:,.0f}".replace(",", "."))
    direction = "günstiger" if x.diff < 0 else "teurer"
    if abs(x.diff) >= 0.03:
        reasons.append(("plus" if x.diff < 0 else "minus",
                        f"{percent(x.diff)} {direction} als ähnliche Wohnungen ({fmt(x.ppsqm)} statt {fmt(usual)} {unit})"))
    else:
        reasons.append(("plus", f"Üblicher Preis ({fmt(x.ppsqm)} {unit})"))
    if not x.reliable:
        reasons.append(("minus", "Wenige Vergleiche in diesem Ort, Wert ist unsicher"))

    layout, reason = _layout_points(x)
    if reason:
        reasons.append(reason)
    extras = 35.0
    for key, (points, kind, label) in _FEATURE_POINTS.items():
        if key in x.features:
            extras += points
            reasons.append((kind, label))
    extras = max(0.0, min(100.0, extras))

    days = (today - date.fromisoformat(x.first_seen[:10])).days
    fresh = 100 if days <= 2 else 80 if days <= 7 else 55 if days <= 21 else 30
    if days > 45:
        reasons.append(("minus", f"Schon {days} Tage inseriert"))
    drop = price_drop(x)
    if drop:
        fresh = min(100, fresh + 30)
        reasons.append(("plus", f"Preis um {percent(drop)} gesenkt"))

    total = 0.60 * price + 0.15 * layout + 0.15 * extras + 0.10 * fresh
    if x.diff < SUSPICIOUS:
        total = min(total, 50)
        reasons.insert(0, ("minus", "Auffällig billig: Angaben prüfen, nie vor der Besichtigung zahlen"))
    if x.special:
        total = min(total, 50)
        reasons.insert(0, ("minus", f"Sonderfall: {x.special}"))
    x.score = round(total)
    x.reasons = reasons
    seen = (today - date.fromisoformat(x.last_seen[:10])).days
    x.top = (x.score >= TOP_SCORE and SUSPICIOUS <= x.diff <= TOP_DIFF and x.reliable and not x.special and seen <= 3)


def price_drop(x: Listing) -> float:
    """Preissenkung seit dem ersten Fund als negativer Anteil, 0 wenn unter 1 %."""
    change = x.price / x.initial_price - 1 if x.initial_price else 0
    return change if change <= -0.01 else 0


def merge_duplicates(listings: list[Listing]) -> list[Listing]:
    """Dieselbe Wohnung steht oft auf mehreren Portalen oder wird neu eingestellt."""
    groups: dict[tuple, list[Listing]] = defaultdict(list)
    for x in listings:
        groups[(x.deal, x.zip, round(x.price), round(x.size), x.rooms or 0)].append(x)
    out = []
    for group in groups.values():
        best = max(group, key=lambda x: (x.last_seen, x.source == "immobilienscout24"))
        best.group_id = min(group, key=lambda x: (x.first_seen, x.id)).id
        best.first_seen = min(x.first_seen for x in group)
        best.initial_price = max(x.initial_price for x in group)
        best.sources = sorted({x.source for x in group})
        best.features = sorted({f for x in group for f in x.features})
        best.special = next((x.special for x in group if x.special), "")
        out.append(best)
    return out
