"""Schritt 4: Metriken fuer Kosten und Qualitaet.

Ein Router ist nur dann gut, wenn du es messen kannst:
  - Kosten:   Was haben wir bezahlt, und was haette "alles an Opus" gekostet?
  - Qualitaet: Hat der Router richtig entschieden? Dafuer haben die
              Beispielfragen ein erwartetes Label ("klein" oder "gross").
              Eine schwere Frage, die beim kleinen Modell landet, ist der
              teure Fehler (schlechte Antwort). Eine leichte Frage beim
              grossen Modell kostet nur unnoetig Geld.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field

from models import LARGE_MODEL, SMALL_MODEL, cost_usd


@dataclass
class Record:
    question: str
    model: str
    cache_hit: bool
    input_tokens: int
    output_tokens: int
    cost_usd: float
    baseline_usd: float   # was dieselbe Frage bei Opus gekostet haette
    seconds: float
    expected: str | None  # "klein" / "gross" / None
    reason: str


@dataclass
class Metrics:
    records: list[Record] = field(default_factory=list)

    def add(self, question, result, expected=None, reason="", baseline_tokens=None):
        a = result.answer
        # Fuer den Vergleich "alles an Opus" nehmen wir dieselben Tokens zum Opus-Preis.
        # Bei Cache-Treffern haette Opus trotzdem bezahlt werden muessen.
        tin, tout = baseline_tokens or (a.input_tokens, a.output_tokens)
        self.records.append(
            Record(
                question=question,
                model=a.model,
                cache_hit=result.hit,
                input_tokens=a.input_tokens,
                output_tokens=a.output_tokens,
                cost_usd=a.cost_usd,
                baseline_usd=cost_usd(LARGE_MODEL, tin, tout),
                seconds=a.seconds,
                expected=expected,
                reason=reason,
            )
        )

    # ---- Auswertung -------------------------------------------------------

    def summary(self) -> dict:
        n = len(self.records)
        hits = sum(r.cache_hit for r in self.records)
        small = sum(r.model == SMALL_MODEL and not r.cache_hit for r in self.records)
        large = sum(r.model == LARGE_MODEL and not r.cache_hit for r in self.records)
        cost = sum(r.cost_usd for r in self.records)
        baseline = sum(r.baseline_usd for r in self.records)

        labelled = [r for r in self.records if r.expected and not r.cache_hit]
        correct = sum(_label(r.model) == r.expected for r in labelled)
        too_small = sum(r.expected == "gross" and _label(r.model) == "klein" for r in labelled)
        too_large = sum(r.expected == "klein" and _label(r.model) == "gross" for r in labelled)

        return {
            "fragen": n,
            "cache_treffer": hits,
            "an_klein": small,
            "an_gross": large,
            "kosten_usd": cost,
            "kosten_alles_opus_usd": baseline,
            "ersparnis_prozent": (1 - cost / baseline) * 100 if baseline else 0.0,
            "routing_genauigkeit_prozent": correct / len(labelled) * 100 if labelled else None,
            "zu_klein_geroutet": too_small,
            "zu_gross_geroutet": too_large,
        }

    def print_summary(self) -> None:
        s = self.summary()
        print("\n=== Metriken ===")
        print(f"Fragen gesamt:          {s['fragen']}")
        print(f"  Cache-Treffer:        {s['cache_treffer']}  (keine KI noetig)")
        print(f"  an Haiku (klein):     {s['an_klein']}")
        print(f"  an Opus (gross):      {s['an_gross']}")
        print(f"Kosten mit Router:      ${s['kosten_usd']:.5f}")
        print(f"Kosten alles an Opus:   ${s['kosten_alles_opus_usd']:.5f}")
        print(f"Ersparnis:              {s['ersparnis_prozent']:.0f} %")
        if s["routing_genauigkeit_prozent"] is not None:
            print(f"Routing richtig:        {s['routing_genauigkeit_prozent']:.0f} %")
            print(f"  zu klein geroutet:    {s['zu_klein_geroutet']}  <- Qualitaetsrisiko!")
            print(f"  zu gross geroutet:    {s['zu_gross_geroutet']}  <- nur teurer")

    def save_csv(self, path: str = "metrics.csv") -> None:
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(Record.__dataclass_fields__.keys())
            for r in self.records:
                w.writerow(r.__dict__.values())


def _label(model: str) -> str:
    return "klein" if model == SMALL_MODEL else "gross"
