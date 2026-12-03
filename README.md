# 03-router: Ein KI-Router zum Lernen

Ein kleines Python-Projekt, das zeigt, wie man KI-Kosten senkt, ohne an Qualität zu verlieren.
Die Beispiele kommen aus der Welt von **ImmoFuchs** (Immobilien-Investoren).

```
Frage ──► SemanticCache ──► schon mal ähnlich gefragt?  ── ja ──► gespeicherte Antwort (0 €)
                                │ nein
                                ▼
                            Router: easy(q)?
                          ┌──────┴──────┐
                         ja            nein
                          ▼              ▼
                  Claude Haiku 5.5   Claude Opus 5.5
                  (klein, billig)    (groß, gründlich)
                          └──────┬──────┘
                                 ▼
                     Metriken: Kosten + Qualität
```

## Worum geht es?

Nicht jede Frage braucht das teuerste Modell.

| Frage | Was ist nötig? | Modell | Preis pro 1 Mio. Tokens (rein / raus) |
|---|---|---|---|
| „Was kostet das?“ | ein Fakt | Haiku 5.5 | 0,10 $ / 0,50 $ |
| „Analysiere den Mietvertrag“ | echtes Nachdenken | Opus 5.5 | 4,00 $ / 20,00 $ |

Opus ist **40-mal so teuer** wie Haiku. Wenn 70 % deiner Fragen einfach sind und der Router sie
an Haiku schickt, sinkt die Rechnung um grob zwei Drittel. Wiederholte Fragen kosten dank Cache
gar nichts.

## Schnellstart (ohne API-Key, kostenlos)

```bash
python main.py              # alle Beispielfragen
python -m unittest          # Tests
```

Ohne API-Key läuft alles im **Offline-Modus**: Es wird keine KI aufgerufen, die Tokens werden
geschätzt. So siehst du sofort, wie Router, Cache und Metriken arbeiten.

## Mit echter KI

1. Python 3.10 oder neuer installieren.
2. Paket installieren:
   ```bash
   pip install -r requirements.txt
   ```
3. API-Key holen: [console.anthropic.com](https://console.anthropic.com) → API Keys.
   Den Key **nie** in eine Datei im Repo schreiben, sondern nur in die Shell:
   ```powershell
   # PowerShell (Windows)
   $env:ANTHROPIC_API_KEY = "sk-ant-..."
   ```
   ```bash
   # Bash (Mac/Linux)
   export ANTHROPIC_API_KEY="sk-ant-..."
   ```
4. Starten:
   ```bash
   python main.py
   python main.py "Was ist die Mietpreisbremse?"
   ```

Ein Durchlauf aller 14 Beispielfragen kostet nur wenige Cent.

## Die Dateien, Schritt für Schritt

Lies sie am besten in dieser Reihenfolge. Jede Datei ist kurz und erklärt sich oben selbst.

### Schritt 1: `models.py`, die zwei Modelle

`small_model(q)` fragt **Claude Haiku 5.5**, `large_model(q)` fragt **Claude Opus 5.5**.
Beide geben eine `Answer` zurück: den Text plus die verbrauchten Tokens. Aus den Tokens
und der Preistabelle `PRICES` berechnen wir die Kosten.

Zwei Details:
- `effort` steuert, wie gründlich das Modell nachdenkt: `low` für Haiku, `high` für Opus.
- `fallbacks="default"` bei Opus: Lehnt das Modell eine Anfrage aus Sicherheitsgründen ab,
  springt automatisch ein Ersatzmodell ein.

### Schritt 2: `router.py`, die Weiche

```python
def route(q):
    if easy(q): return small_model(q)   # Claude Haiku 5.5
    return large_model(q)               # Claude Opus 5.5
```

`easy(q)` entscheidet mit drei einfachen Regeln:
1. Mehr als 20 Wörter → schwer.
2. Enthält ein „Denk-Wort“ wie *analysiere, vergleiche, prüfe, Vertrag, Risiko, lohnt sich* → schwer.
3. Mehrere Fragezeichen → schwer.

Alles andere ist leicht. `explain(q)` sagt dir, welche Regel gegriffen hat.

### Schritt 3: `cache.py`, der SemanticCache

```python
route = SemanticCache(route)   # vor den Router schalten
```

Der Cache merkt sich jede Frage samt Antwort. Kommt eine **ähnliche** Frage, liefert er die
gespeicherte Antwort: keine KI, keine Kosten, keine Wartezeit.

Wie misst man „ähnlich“? Jeder Text wird in eine Zahlenliste verwandelt (ein **Vektor**, auch
**Embedding** genannt). Zwei ähnliche Texte haben ähnliche Vektoren. Die **Kosinus-Ähnlichkeit**
ergibt 1,0 für gleich und 0,0 für völlig verschieden. Ab `threshold = 0.8` gilt eine Frage als
Treffer.

Zum Lernen ist unser Vektor ganz simpel: Wir zählen 3-Buchstaben-Folgen. Das erkennt
„Was kostet das?“ ≈ „Was kostet das denn?“ (0,87), aber nicht „Wie teuer ist das?“ (0,30).

### Schritt 4: `metrics.py`, Kosten und Qualität messen

Nach jedem Lauf siehst du:

```
Fragen gesamt:          14
  Cache-Treffer:        4  (keine KI noetig)
  an Haiku (klein):     5
  an Opus (gross):      5
Kosten mit Router:      $0.06159
Kosten alles an Opus:   $0.07417
Ersparnis:              17 %
Routing richtig:        100 %
  zu klein geroutet:    0  <- Qualitaetsrisiko!
  zu gross geroutet:    0  <- nur teurer
```

- **Kosten:** Was wir bezahlt haben, verglichen mit „alles an Opus“.
  (Im Offline-Modus sind die Zahlen geschätzt. Mit echter KI schreibt Haiku viel kürzer als
  Opus und die Ersparnis fällt deutlich höher aus.)
- **Qualität:** Jede Beispielfrage in `fragen.py` hat ein erwartetes Label (`klein`/`gross`).
  Der gefährliche Fehler ist **„zu klein geroutet“**: Eine schwere Frage landet beim kleinen
  Modell und bekommt eine schwache Antwort. „Zu groß geroutet“ kostet nur Geld.
- Alle Details je Frage stehen in `metrics.csv` (mit Semikolon, öffnet direkt in Excel).

## Fallen, aus denen du lernen kannst

1. **Der Cache verwechselt ähnliche Fragen mit anderer Bedeutung.**
   „Grunderwerbsteuer in **Bayern**?“ und „Grunderwerbsteuer in **Berlin**?“ sehen für unseren
   Buchstaben-Vektor fast gleich aus (0,85). Der Cache liefert die Bayern-Antwort für Berlin:
   **falsch** (3,5 % gegen 6 %). Der Test `test_bekannte_schwaeche_bundesland` zeigt genau das.
   Lösung: besseres Embedding-Modell, höhere Schwelle, oder Zahlen/Orte vor dem Vergleich
   herausziehen und exakt vergleichen.
2. **„Was kostet das?“ ohne Zusammenhang.** Ohne Kontext (welches Objekt?) ist jede Antwort
   geraten. In ImmoFuchs müsste man die Daten des Rechners mitschicken. Und dann darf der Cache
   die Antwort nur für **dasselbe** Objekt wiederverwenden.
3. **Schlüsselwörter sind grob.** „Warum ist der Himmel blau?“ geht wegen „warum“ an Opus.
   Probier selbst Fragen aus, die falsch geroutet werden, und trag sie in `fragen.py` ein.
   So baust du dir ein **Eval-Set**: eine Liste von Fragen mit der richtigen Antwort, an der
   du jede Änderung messen kannst.

## Was bringt dir das?

- Du verstehst die drei Hebel, mit denen echte KI-Produkte ihre Kosten steuern:
  **Routing, Caching, Messen**.
- Du lernst, dass „billiger“ nichts wert ist, wenn du die Qualität nicht misst.
- Für **ImmoFuchs** heißt das: Ein künftiger KI-Assistent in der App kann Begriffsfragen
  („Was ist die Kappungsgrenze?“) für Bruchteile eines Cents beantworten und nur echte
  Analysen („Prüfe meinen Mietvertrag“, „Lohnt sich dieses Objekt?“) an das große Modell
  geben. Häufige Fragen landen im Cache.

## Nächste Schritte (zum Selberbauen)

1. **Besseres Embedding:** `embed()` in `cache.py` durch ein echtes Embedding-Modell ersetzen,
   z. B. `sentence-transformers` lokal (`paraphrase-multilingual-MiniLM-L12-v2` kann Deutsch)
   oder einen Embedding-Dienst wie Voyage AI. Dann erkennt der Cache auch
   „Wie teuer ist das?“ ≈ „Was kostet das?“.
2. **Klügerer Router:** `easy()` von Haiku selbst entscheiden lassen
   („Antworte nur mit LEICHT oder SCHWER“). Kostet einen Mini-Aufruf, ist aber flexibler.
   Miss mit `fragen.py`, ob es wirklich besser wird.
3. **Qualität per KI bewerten:** Dieselbe Frage an beide Modelle schicken und Opus als
   „Richter“ beurteilen lassen, ob die Haiku-Antwort gut genug war.
4. **Cache dauerhaft speichern:** Einträge in eine Datei oder Datenbank schreiben, damit
   der Cache einen Neustart überlebt. Dabei ein Ablaufdatum setzen (Steuersätze ändern sich).

## Projektstruktur

```
models.py       Schritt 1: Haiku und Opus aufrufen, Kosten berechnen
router.py       Schritt 2: easy(q) und route(q)
cache.py        Schritt 3: SemanticCache
metrics.py      Schritt 4: Kosten- und Qualitätsmetriken
fragen.py       Beispielfragen im ImmoFuchs-Stil mit erwartetem Label
main.py         Demo, die alles zusammensteckt
test_router.py  Tests (laufen ohne API-Key)
```

Sicherheit: Der API-Key wird nur aus der Umgebungsvariable `ANTHROPIC_API_KEY` gelesen.
`.env` und `metrics.csv` stehen in `.gitignore`.
