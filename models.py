"""Schritt 1: die zwei Modelle.

small_model(q)  -> Claude Haiku 5.5  (billig, schnell, fuer einfache Fragen)
large_model(q)  -> Claude Opus 5.5   (teuer, gruendlich, fuer schwere Fragen)

Beide Funktionen geben ein Antwort-Objekt zurueck, das neben dem Text auch
die verbrauchten Tokens enthaelt. Daraus rechnen wir spaeter die Kosten.

Ohne API-Key (oder mit OFFLINE=1) laufen beide Funktionen im "Offline-Modus":
Sie rufen keine KI auf, sondern liefern eine Platzhalter-Antwort mit
geschaetzten Tokens. So kannst du das Projekt sofort und kostenlos ausprobieren.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass

SMALL_MODEL = "claude-haiku-5-5"
LARGE_MODEL = "claude-opus-5-5"

# Preise in US-Dollar pro 1 Million Tokens (Stand Dezember 2026, Anthropic-API).
# Pruefe aktuelle Preise unter https://www.anthropic.com/pricing
PRICES = {
    SMALL_MODEL: {"input": 0.10, "output": 0.50},
    LARGE_MODEL: {"input": 4.00, "output": 20.00},
}

SYSTEM_PROMPT = (
    "Du bist der Assistent von ImmoFuchs, einer App fuer private "
    "Immobilieninvestoren in Deutschland. Antworte auf Deutsch, sachlich "
    "und so kurz wie moeglich. Wenn dir Angaben fehlen, sag welche."
)


@dataclass
class Answer:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    seconds: float

    @property
    def cost_usd(self) -> float:
        return cost_usd(self.model, self.input_tokens, self.output_tokens)


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    p = PRICES[model]
    return (input_tokens * p["input"] + output_tokens * p["output"]) / 1_000_000


def offline() -> bool:
    """Offline, wenn OFFLINE=1 gesetzt ist oder kein API-Key existiert."""
    return os.environ.get("OFFLINE") == "1" or not os.environ.get("ANTHROPIC_API_KEY")


_client = None


def _get_client():
    global _client
    if _client is None:
        import anthropic  # erst hier importieren, damit Offline ohne Paket laeuft

        _client = anthropic.Anthropic()  # liest ANTHROPIC_API_KEY aus der Umgebung
    return _client


def _text_of(response) -> str:
    if response.stop_reason == "refusal":
        return "[Das Modell hat die Anfrage abgelehnt.]"
    return "".join(b.text for b in response.content if b.type == "text").strip()


def _fake(model: str, q: str, started: float) -> Answer:
    # Grobe Faustregel: 1 Token ~ 4 Zeichen. Grosse Modelle schreiben laenger.
    in_tokens = (len(SYSTEM_PROMPT) + len(q)) // 4
    out_tokens = 60 if model == SMALL_MODEL else 600
    return Answer(
        text=f"[Offline-Antwort von {model}]",
        model=model,
        input_tokens=in_tokens,
        output_tokens=out_tokens,
        seconds=time.perf_counter() - started,
    )


def small_model(q: str) -> Answer:
    started = time.perf_counter()
    if offline():
        return _fake(SMALL_MODEL, q, started)
    response = _get_client().messages.create(
        model=SMALL_MODEL,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        output_config={"effort": "low"},  # einfache Frage -> wenig Nachdenken
        messages=[{"role": "user", "content": q}],
    )
    return Answer(
        text=_text_of(response),
        model=SMALL_MODEL,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
        seconds=time.perf_counter() - started,
    )


def large_model(q: str) -> Answer:
    started = time.perf_counter()
    if offline():
        return _fake(LARGE_MODEL, q, started)
    # "fallbacks": lehnt Opus eine Anfrage aus Sicherheitsgruenden ab,
    # beantwortet sie die API automatisch mit einem Ersatzmodell.
    response = _get_client().beta.messages.create(
        model=LARGE_MODEL,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        output_config={"effort": "high"},  # schwere Frage -> gruendlich nachdenken
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": q}],
    )
    return Answer(
        text=_text_of(response),
        model=LARGE_MODEL,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
        seconds=time.perf_counter() - started,
    )
