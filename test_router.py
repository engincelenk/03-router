"""Tests ohne API-Key:  python -m unittest"""

import os
import unittest

os.environ["OFFLINE"] = "1"

from cache import SemanticCache, cosine, embed  # noqa: E402
from fragen import FRAGEN  # noqa: E402
from metrics import Metrics  # noqa: E402
from models import LARGE_MODEL, SMALL_MODEL  # noqa: E402
from router import easy, route  # noqa: E402


class RouterTest(unittest.TestCase):
    def test_einfach_geht_an_haiku(self):
        self.assertTrue(easy("Was kostet das?"))
        self.assertEqual(route("Was kostet das?").model, SMALL_MODEL)

    def test_schwer_geht_an_opus(self):
        self.assertFalse(easy("Analysiere den Mietvertrag"))
        self.assertEqual(route("Analysiere den Mietvertrag").model, LARGE_MODEL)

    def test_alle_beispielfragen_richtig(self):
        for q, expected in FRAGEN:
            self.assertEqual("klein" if easy(q) else "gross", expected, q)


class CacheTest(unittest.TestCase):
    def test_aehnliche_frage_trifft_cache(self):
        calls = []
        cached = SemanticCache(lambda q: calls.append(q) or route(q))
        self.assertFalse(cached("Was kostet das?").hit)
        hit = cached("Was kostet das denn?")
        self.assertTrue(hit.hit)
        self.assertEqual(hit.answer.cost_usd, 0)
        self.assertEqual(len(calls), 1)

    def test_andere_frage_trifft_nicht(self):
        cached = SemanticCache(route)
        cached("Was kostet das?")
        self.assertFalse(cached("Analysiere den Mietvertrag").hit)

    def test_aehnlich_aber_anders_wird_nicht_verwechselt(self):
        cached = SemanticCache(route)
        cached("Was kostet das?")
        self.assertFalse(cached("Was kostet die Sanierung?").hit)

    def test_bekannte_schwaeche_bundesland(self):
        # Lehrbeispiel: Buchstaben-Vektoren sehen "Bayern" und "Berlin" als fast gleich.
        # Das ist eine FALSCHE Cache-Antwort. Siehe README, "Fallen".
        cached = SemanticCache(route)
        cached("Was ist die Grunderwerbsteuer in Bayern?")
        self.assertTrue(cached("Was ist die Grunderwerbsteuer in Berlin?").hit)

    def test_cosine(self):
        self.assertAlmostEqual(cosine(embed("abc"), embed("abc")), 1.0)


class MetricsTest(unittest.TestCase):
    def test_router_ist_billiger_als_alles_opus(self):
        cached, m = SemanticCache(route), Metrics()
        for q, expected in FRAGEN:
            m.add(q, cached(q), expected=expected)
        s = m.summary()
        self.assertLess(s["kosten_usd"], s["kosten_alles_opus_usd"])
        self.assertEqual(s["routing_genauigkeit_prozent"], 100)
        self.assertGreater(s["cache_treffer"], 0)


if __name__ == "__main__":
    unittest.main()
