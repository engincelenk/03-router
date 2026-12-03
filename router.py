"""Schritt 2: der Router.

    def route(q):
        if easy(q): return small_model(q)
        return large_model(q)

Die ganze Kunst steckt in easy(q): Woran erkennt man eine einfache Frage?
Hier nehmen wir bewusst einfache Regeln, damit du jede Entscheidung
nachvollziehen kannst. Spaeter kannst du easy() durch etwas Klueferes
ersetzen (siehe README, "Naechste Schritte").
"""

from __future__ import annotations

import re

from models import Answer, large_model, small_model

# Woerter, die auf echte Denkarbeit hindeuten -> grosses Modell.
HARD_WORDS = [
    "analysier", "pruef", "prüf", "vergleich", "bewert", "begruend", "begründ",
    "warum", "strategie", "optimier", "risiko", "risiken", "vertrag",
    "mietvertrag", "kaufvertrag", "klausel", "rechtlich", "zulässig",
    "zulaessig", "steuerlich", "szenario", "empfiehl", "empfehl", "lohnt sich",
    "fass zusammen", "zusammenfass", "entwurf", "formulier",
]

MAX_EASY_WORDS = 20  # laengere Fragen sind meist komplexer


def easy(q: str) -> bool:
    """True = einfache Frage (kleines Modell), False = schwer (grosses Modell)."""
    text = q.lower()
    words = re.findall(r"\w+", text)
    if len(words) > MAX_EASY_WORDS:
        return False
    if any(w in text for w in HARD_WORDS):
        return False
    if text.count("?") > 1:  # mehrere Fragen auf einmal
        return False
    return True


def explain(q: str) -> str:
    """Sagt in einem Satz, warum easy() so entschieden hat (zum Lernen)."""
    text = q.lower()
    words = re.findall(r"\w+", text)
    if len(words) > MAX_EASY_WORDS:
        return f"lang ({len(words)} Woerter)"
    hits = [w for w in HARD_WORDS if w in text]
    if hits:
        return f"Schluesselwort '{hits[0]}'"
    if text.count("?") > 1:
        return "mehrere Fragen"
    return "kurz und ohne Schluesselwort"


def route(q: str) -> Answer:
    if easy(q):
        return small_model(q)  # Claude Haiku 5.5
    return large_model(q)      # Claude Opus 5.5
