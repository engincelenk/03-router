"""Demo: alle Beispielfragen durch Cache + Router schicken und Metriken zeigen.

    python main.py                 # alle Beispielfragen
    python main.py "Deine Frage"   # eine eigene Frage

Ohne ANTHROPIC_API_KEY laeuft alles offline (kostenlos, Platzhalter-Antworten).
"""

from __future__ import annotations

import sys

from cache import SemanticCache
from fragen import FRAGEN
from metrics import Metrics
from models import SMALL_MODEL, offline
from router import explain, route


def main() -> None:
    cached_route = SemanticCache(route)  # Zeile 6 aus dem Video: route = SemanticCache(route)
    metrics = Metrics()

    fragen = [(q, None) for q in sys.argv[1:]] or FRAGEN
    if offline():
        print("OFFLINE-Modus: keine echten KI-Aufrufe, Tokens sind geschaetzt.\n")

    for q, expected in fragen:
        result = cached_route(q)
        a = result.answer
        if result.hit:
            tag = f"CACHE  ({result.similarity:.2f} wie '{result.matched_question}')"
            reason = "cache"
        else:
            tag = "klein " if a.model == SMALL_MODEL else "GROSS "
            reason = explain(q)
            tag += f"({reason})"
        print(f"-> {q[:60]:<60}  {tag}")
        if not offline() and not result.hit:
            print(f"   {a.text[:300]}\n")
        metrics.add(q, result, expected=expected, reason=reason,
                    baseline_tokens=_original_tokens(cached_route, result))

    metrics.print_summary()
    metrics.save_csv()
    print("\nDetails je Frage: metrics.csv")


def _original_tokens(cache: SemanticCache, result):
    """Bei Cache-Treffern die Tokens der Original-Antwort fuer den Opus-Vergleich nehmen."""
    if not result.hit:
        return None
    for question, _, answer in cache.entries:
        if question == result.matched_question:
            return answer.input_tokens, answer.output_tokens
    return None


if __name__ == "__main__":
    main()
