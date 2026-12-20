"""Ein Inserat und was sich aus seinem Text ablesen lässt."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

# Merkmal -> Muster im Titel oder in den Schlagworten
FEATURES = {
    "outdoor": r"balkon|terrasse|loggia|garten(?!zimmer)|freifläche",
    "nofee": r"provisionsfrei|ohne provision",
    "renovate": r"sanierungsbed|renovierungsbed|unsaniert|bastler|zum sanieren|sanierungspotenzial|rohdachboden",
    "new_build": r"erstbezug|neubauprojekt",
    "quiet": r"\bruhig|ruhelage",
    "parking": r"garage|parkmöglichkeit|stellplatz",
    "cellar": r"kellerabteil",
    "furnished": r"(?<!un)(?:möbliert|furnished)",
    "access": r"barrierefrei",
}
# Sonderfälle sehen billig aus, sind es aber nicht. Sie zählen nicht zum Vergleich und nie als Top.
SPECIAL_BUY = [
    ("Vermietet oder Anlage", r"(?<!un)(?<!nicht )vermietet(?!bar)|anlagewohnung|anlageobjekt|vorsorgewohnung|anlegerwohnung"
                              r"|als anlage|investment|fix verpachtet|mietertrag|freie mietzinsbildung|rendite"),
    ("Baurecht oder Pacht", r"baurecht|pachtgrund|erbpacht|superädifikat"),
    ("Versteigerung", r"versteigerung"),
    ("Wohnrecht belastet", r"nießbrauch|fruchtgenuss|wohnungsgebrauchsrecht|wohnrecht|leibrente"),
]
SPECIAL_RENT = [
    ("Tauschwohnung", r"tauschwohnung|\btausche\b|wohnungstausch|tausch gegen|zum tausch"),
    ("Kurzzeitmiete", r"short[- ]?term|kurzzeit|auf zeit|tageweise|wochenweise|monteur|ferienwohnung"),
    ("WG oder Heimplatz", r"wg[- ]?zimmer|zimmer in (?:einer )?wg|studentenheim|studentenhaupt|arbeiterquartier|heimplatz|co-?living|untermiete"),
    ("Gemeindewohnung", r"gemeindewohnung|wiener wohn-?\s?ticket|wohnticket|direktvergabe"),
    ("Genossenschaft", r"genossenschaft|baukostenbeitrag|finanzierungsbeitrag|eigenmittel"),
]
SPECIAL_ANY = [("Reserviert", r"reserviert|bereits verkauft|bereits vermietet|\bverkauft\b"),
               ("Keine Wohnung", r"\bbüro(?:fläche|räume)|geschäftslokal|ordination|lagerraum|garagenplatz zu|mobilheim")]


def describe(title: str, tags: str, deal: str) -> tuple[list[str], str]:
    """Merkmale und Sonderfall ('' wenn normal)."""
    text = f"{title} {tags}".lower()
    features = [key for key, pattern in FEATURES.items() if re.search(pattern, text)]
    # Schlagworte wie "#Büro" vergibt das Portal auch bei normalen Wohnungen, Sonderfälle daher nur aus dem Titel.
    for label, pattern in SPECIAL_ANY + (SPECIAL_BUY if deal == "buy" else SPECIAL_RENT):
        if re.search(pattern, title.lower()):
            return features, label
    return features, ""


@dataclass
class Listing:
    deal: str                      # "rent" | "buy"
    title: str
    price: float
    size: float
    zip: str
    place: str
    url: str
    source: str
    rooms: float | None = None
    features: list[str] = field(default_factory=list)
    special: str = ""
    first_seen: str = ""
    last_seen: str = ""
    initial_price: float = 0
    sources: list[str] = field(default_factory=list)
    # von scoring.py gesetzt
    group_id: str = ""             # bleibt gleich, auch wenn ein anderes Portal die Gruppe anführt
    score: int = 0
    diff: float = 0                # -0.18 = 18 % unter dem Üblichen
    reliable: bool = False
    top: bool = False
    reasons: list[tuple[str, str]] = field(default_factory=list)

    @property
    def id(self) -> str:
        # Dasselbe Verfahren wie in Version 1, damit die alte Datenbank weiter passt.
        return hashlib.sha1(self.url.encode()).hexdigest()[:16]

    @property
    def ppsqm(self) -> float:
        return self.price / self.size

    def plausible(self) -> bool:
        if not (self.price and self.size and 12 <= self.size <= 400):
            return False
        if self.deal == "rent":
            return 150 <= self.price <= 10_000 and 4 <= self.ppsqm <= 80
        return 25_000 <= self.price <= 5_000_000 and 700 <= self.ppsqm <= 30_000
