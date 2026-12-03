"""Schritt 3: der SemanticCache.

    route = SemanticCache(route)   # vor den Router schalten

Idee: Viele Nutzer stellen dieselbe Frage mit anderen Worten.
"Was kostet das?" und "Wie viel kostet das?" brauchen keine zweite KI-Antwort.
Der Cache merkt sich Frage + Antwort. Kommt eine *aehnliche* Frage,
gibt er die gespeicherte Antwort zurueck: 0 Kosten, 0 Wartezeit.

"Semantisch" heisst: Wir vergleichen nicht Buchstabe fuer Buchstabe,
sondern wie aehnlich sich zwei Texte sind. Dafuer wird jeder Text in eine
Zahlenliste (einen "Vektor") verwandelt, und wir messen den Winkel zwischen
zwei Vektoren (Kosinus-Aehnlichkeit: 1.0 = gleich, 0.0 = nichts gemeinsam).

Zum Lernen benutzen wir einen sehr einfachen Vektor: Wie oft kommt jede
3-Buchstaben-Folge vor? Das erkennt Umformulierungen mit aehnlichen Woertern.
Echte Synonyme ("Preis" vs. "kostet") erkennt erst ein Embedding-Modell
(siehe README, "Naechste Schritte"). Die Schnittstelle bleibt dabei gleich.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, replace
from typing import Callable

from models import Answer


def embed(text: str) -> Counter:
    """Text -> Vektor (hier: Zaehlung von 3-Buchstaben-Folgen)."""
    text = re.sub(r"[^\wäöüß ]", "", text.lower())
    text = f" {' '.join(text.split())} "
    return Counter(text[i : i + 3] for i in range(len(text) - 2))


def cosine(a: Counter, b: Counter) -> float:
    dot = sum(a[k] * b[k] for k in a if k in b)
    norm = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return dot / norm if norm else 0.0


@dataclass
class CacheResult:
    answer: Answer
    hit: bool
    similarity: float = 0.0
    matched_question: str = ""


class SemanticCache:
    def __init__(self, fn: Callable[[str], Answer], threshold: float = 0.8):
        self.fn = fn                # die Funktion dahinter (unser route)
        self.threshold = threshold  # ab welcher Aehnlichkeit gilt eine Frage als "gleich"
        self.entries: list[tuple[str, Counter, Answer]] = []

    def __call__(self, q: str) -> CacheResult:
        vec = embed(q)
        best_sim, best = 0.0, None
        for question, v, answer in self.entries:
            sim = cosine(vec, v)
            if sim > best_sim:
                best_sim, best = sim, (question, answer)

        if best and best_sim >= self.threshold:
            question, answer = best
            # Cache-Treffer: keine KI, also auch keine Tokens und keine Kosten.
            free = replace(answer, input_tokens=0, output_tokens=0, seconds=0.0)
            return CacheResult(free, hit=True, similarity=best_sim, matched_question=question)

        answer = self.fn(q)
        self.entries.append((q, vec, answer))
        return CacheResult(answer, hit=False, similarity=best_sim)
