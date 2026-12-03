"""Beispielfragen im ImmoFuchs-Stil.

Jede Frage hat ein erwartetes Label:
  "klein" = Haiku reicht (Fakt, Definition, kurze Rechnung)
  "gross" = Opus noetig (Analyse, Abwaegung, Vertrag, Strategie)

Einige Fragen sind absichtlich Umformulierungen frueherer Fragen,
damit du den SemanticCache in Aktion siehst.
"""

FRAGEN = [
    ("Was kostet das?", "klein"),
    ("Was ist die Grunderwerbsteuer in Bayern?", "klein"),
    ("Was bedeutet Bruttomietrendite?", "klein"),
    ("Wie hoch ist die Kappungsgrenze?", "klein"),
    ("Was ist ein Notaranderkonto?", "klein"),
    ("Analysiere den Mietvertrag auf unwirksame Klauseln: Schoenheitsreparaturen "
     "alle 3 Jahre, Kleinreparaturen bis 300 Euro pro Fall.", "gross"),
    ("Lohnt sich eine Wohnung fuer 240.000 Euro bei 850 Euro Kaltmiete, "
     "3,8 % Zins und 2 % Tilgung?", "gross"),
    ("Vergleiche Annuitaetendarlehen und endfaelliges Darlehen fuer einen Investor "
     "mit 42 % Grenzsteuersatz.", "gross"),
    ("Welche Risiken hat eine Eigentumswohnung mit hohem Instandhaltungsstau?", "gross"),
    ("Formuliere ein Mieterhoehungsverlangen nach Mietspiegel fuer meine Mieterin.", "gross"),
    # Wiederholungen mit anderen Worten -> Cache
    ("Was kostet das denn?", "klein"),
    ("Was bedeutet die Bruttomietrendite?", "klein"),
    ("Wie hoch ist eigentlich die Kappungsgrenze?", "klein"),
    ("Grunderwerbsteuer in Bayern?", "klein"),
]
