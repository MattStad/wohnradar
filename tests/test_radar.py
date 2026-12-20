import os
import tempfile
import unittest
from datetime import date, datetime, timezone

from radar import immmo
from radar.models import Listing, describe
from radar.pipeline import build
from radar.places import in_area, wien_name
from radar.scoring import Market, merge_duplicates, score
from radar.storage import Store

TODAY = date(2026, 12, 20)
NOW = datetime(2026, 12, 20, 6, tzinfo=timezone.utc)
PAGE = '''<li class="x" data-objecttype="STRUCT" data-hostname="www.immobilienscout24.at">
<h3>Mietwohnung in <mark>1120</mark> Wien</h3><p class="result-link"><a href="https://a.at/expose/1?x=2">Helle Wohnung &amp; Balkon</a></p>
<p class="price big">€ 1.215,65</p><p class="result-details">1120 Wien / 45,9m² / <span class="num-rooms">2 Zimmer</span></p>
<a class="result-tags"># Balkon # provisionsfrei</a></li>'''


def flat(n=0, **kw):
    base = dict(deal="rent", title="Wohnung", price=1000 + n, size=60, zip="1120", place="Wien", url=f"https://a.at/{n}",
                source="dibeo", rooms=2, first_seen="2026-12-10", last_seen="2026-12-20")
    return Listing(**{**base, **kw})


class Parsing(unittest.TestCase):
    def test_numbers(self):
        for raw, want in {"€ 249.000,-": 249000, "73,5": 73.5, "€ 1.215,65": 1215.65, "€ 650,-": 650,
                          "31": 31, "1.5": 1.5, "auf Anfrage": None, None: None}.items():
            self.assertEqual(immmo.parse_number(raw), want, raw)

    def test_page(self):
        [x] = immmo.parse_page(PAGE, "rent")
        self.assertEqual((x.price, x.size, x.rooms, x.zip, x.place), (1215.65, 45.9, 2, "1120", "Wien"))
        self.assertEqual((x.url, x.source, x.title), ("https://a.at/expose/1", "immobilienscout24", "Helle Wohnung & Balkon"))
        self.assertEqual(x.features, ["outdoor", "nofee"])

    def test_page_ignores_other_areas_and_unsafe_links(self):
        self.assertEqual(immmo.parse_page(PAGE.replace("1120", "8010"), "rent"), [])
        self.assertEqual(immmo.parse_page(PAGE.replace("https://a.at", "javascript:a"), "rent"), [])

    def test_special_cases(self):
        for title, deal, want in [
            ("Unbefristet vermietete Wohnung", "buy", "Vermietet oder Anlage"),
            ("Nicht vermietete Wohnung, sofort frei", "buy", ""),
            ("BAURECHT: Wohnung mit Garten", "buy", "Baurecht oder Pacht"),
            ("TAUSCHWOHNUNG 1 Zimmer gegen 2", "rent", "Tauschwohnung"),
            ("Apartment | Short-Term R", "rent", "Kurzzeitmiete"),
            ("2 Zimmer Wohnung Direktvergabe", "rent", "Gemeindewohnung"),
            ("Helle 2-Zimmer-Wohnung mit Loggia", "rent", ""),
            ("Wohnung mit lebenslangem Wohnrecht der Vorbesitzer", "buy", "Wohnrecht belastet"),
            ("Schöne Wohnung zu vermieten", "rent", "")]:
            self.assertEqual(describe(title, "", deal)[1], want, title)
        self.assertEqual(describe("Unmöblierte Wohnung", "", "rent")[0], [])

    def test_area(self):
        self.assertEqual([in_area(z) for z in ("1010", "1230", "1300", "2340", "2700", "3430", "8010", "")],
                         [True, True, False, True, False, True, False, False])
        self.assertEqual(wien_name("1150"), "15. Rudolfsheim-Fünfhaus")
        self.assertEqual(wien_name("1180"), "18. Währing")
        self.assertEqual(wien_name("1070"), "7. Neubau")


class Scoring(unittest.TestCase):
    def setUp(self):
        self.market = Market([flat(n) for n in range(30)])

    def scored(self, **kw):
        x = flat(99, **kw)
        score(x, self.market, TODAY)
        return x

    def test_cheaper_is_better(self):
        cheap, usual, dear = (self.scored(price=p, features=["outdoor"]) for p in (750, 1015, 1300))
        self.assertGreater(cheap.score, usual.score)
        self.assertGreater(usual.score, dear.score)
        self.assertAlmostEqual(cheap.diff, -0.26, places=2)
        self.assertTrue(cheap.top)
        self.assertFalse(usual.top)

    def test_traps_are_never_top(self):
        self.assertFalse(self.scored(features=["outdoor"], price=300).top)
        self.assertFalse(self.scored(features=["outdoor"], price=750, special="Tauschwohnung").top)
        self.assertFalse(self.scored(features=["outdoor"], price=750, last_seen="2026-12-12").top)
        self.assertFalse(self.scored(features=["outdoor"], price=750, zip="2000").top)

    def test_specials_do_not_move_the_benchmark(self):
        market = Market([flat(n) for n in range(30)] + [flat(100 + n, price=200, special="Tauschwohnung") for n in range(50)])
        self.assertEqual(market.zip, self.market.zip)

    def test_duplicates_keep_history(self):
        [x] = merge_duplicates([flat(1, price=900, first_seen="2026-11-01", initial_price=1000),
                                flat(2, price=900, source="wohnnet", initial_price=900)])
        self.assertEqual(x.group_id, flat(1).id)
        self.assertEqual((x.first_seen, x.initial_price, x.sources), ("2026-11-01", 1000, ["dibeo", "wohnnet"]))


class Pipeline(unittest.TestCase):
    def test_new_flag(self):
        rows = [flat(n, price=1000 + 10 * n) for n in range(20)] + [flat(50, price=700, first_seen="2026-12-20")]
        data = build(rows, TODAY, NOW)
        self.assertEqual([x["id"] for x in data["listings"] if x["new"]], [rows[-1].id])
        first_day = build([flat(n, first_seen="2026-12-20") for n in range(5)], TODAY, NOW)
        self.assertFalse(any(x["new"] for x in first_day["listings"]))

    def test_old_listings_disappear(self):
        self.assertEqual(build([flat(1, last_seen="2026-12-01")], TODAY, NOW)["listings"], [])

    def test_empty(self):
        self.assertEqual(build([], TODAY, NOW)["listings"], [])

    def test_store_keeps_first_price(self):
        with tempfile.TemporaryDirectory() as folder, Store(os.path.join(folder, "s.sqlite")) as store:
            store.upsert([flat(1, price=1000, first_seen="", last_seen="")], "2026-12-18")
            store.upsert([flat(1, price=900, first_seen="", last_seen="")], "2026-12-20")
            [x] = store.load("2026-12-20", 10)
        self.assertEqual((x.price, x.initial_price, x.first_seen, x.last_seen), (900, 1000, "2026-12-18", "2026-12-20"))


if __name__ == "__main__":
    unittest.main()
