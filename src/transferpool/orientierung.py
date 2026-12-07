"""Orientierungsgespräche: Den Menschen verstehen, bevor vermittelt wird.

Die berufliche Neuausrichtung beginnt mit vertrauensvollen Gesprächen, in denen
Wünsche, Werte, Ziele und Sorgen der Person zur Sprache kommen. Das Modul liefert

1. einen Gesprächsleitfaden in Phasen (für den Jobcoach / Projektcoach),
2. eine Auswertung, die aus den Aussagen Präferenzen für das Matching ableitet.

Grenzen: Coaching ist keine Therapie. Werden Belastungen sichtbar (z. B. starke
Krise, Sucht, Schulden), vermittelt der Coach an Fachstellen weiter. Gespeichert
werden nur Aussagen der Person selbst – mit Einwilligung – keine Deutungen.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import Orientierung, Stelle

LEITFADEN: list[dict] = [
    {
        "phase": "1. Ankommen & Vertrauen",
        "ziel": "Sicherheit geben, Rahmen und Vertraulichkeit klären, Verlust anerkennen",
        "fragen": [
            "Wie geht es Ihnen mit der Schließung / dem Wechsel in die Transfergesellschaft?",
            "Was brauchen Sie von mir, damit diese Gespräche für Sie hilfreich sind?",
        ],
    },
    {
        "phase": "2. Rückblick",
        "ziel": "Berufsbiografie würdigen, Stärken und Energiequellen finden",
        "fragen": [
            "Welche Momente in Ihrem bisherigen Arbeitsleben haben Sie stolz gemacht?",
            "Welche Aufgaben gingen Ihnen leicht von der Hand – auch außerhalb des Jobs?",
            "Was hat Sie Kraft gekostet und soll künftig weniger vorkommen?",
        ],
    },
    {
        "phase": "3. Werte & Motive",
        "ziel": "Verstehen, was Arbeit für die Person bedeuten soll",
        "fragen": [
            "Was ist Ihnen an Arbeit wirklich wichtig: Sicherheit, Team, Sinn, Gestaltung, Geld, Zeit?",
            "Unter welchen Bedingungen gehen Sie gern zur Arbeit?",
            "Was wäre für Sie ein klares Nein (z. B. Schicht, Pendeln, Wochenenden)?",
        ],
    },
    {
        "phase": "4. Lebenssituation & Ressourcen",
        "ziel": "Rahmenbedingungen kennen, Unterstützung organisieren",
        "fragen": [
            "Was muss ein neuer Job mit Ihrem Alltag vereinbar machen (Familie, Pflege, Gesundheit)?",
            "Wer unterstützt Sie gerade? Wo wünschen Sie sich zusätzliche Hilfe?",
        ],
    },
    {
        "phase": "5. Zukunftsbild",
        "ziel": "Wünsche in Ziele übersetzen",
        "fragen": [
            "Stellen Sie sich vor, es ist drei Jahre später und es läuft gut – was tun Sie?",
            "Was würden Sie gern noch lernen, wenn Zeit und Geld keine Rolle spielten?",
            "Was beschäftigt Sie beim Gedanken an den Neuanfang?",
        ],
    },
    {
        "phase": "6. Vereinbarung",
        "ziel": "Gemeinsamen Plan festhalten (Zielberufe, Qualifizierung, nächste Schritte)",
        "fragen": [
            "Welche zwei, drei Richtungen wollen wir konkret prüfen?",
            "Was ist Ihr nächster Schritt bis zu unserem nächsten Treffen – und was meiner?",
        ],
    },
]

# Hinweise, bei denen der Coach an Fachstellen verweist statt selbst zu beraten
FACHSTELLEN = {
    "schulden": "Schuldnerberatung",
    "sucht": "Suchtberatung",
    "pflege": "Pflegestützpunkt",
    "kinderbetreuung": "Jugendamt / Kita-Platzvermittlung",
    "gesundheit": "Hausarzt / Rehaberatung der Rentenversicherung",
    "krise": "Psychosoziale Beratungsstelle",
}


@dataclass
class OrientierungsAuswertung:
    bevorzugte_merkmale: list[str] = field(default_factory=list)
    ausschluss_merkmale: list[str] = field(default_factory=list)
    wunschbranchen: list[str] = field(default_factory=list)
    verweise: list[str] = field(default_factory=list)
    hinweis: str = ""


def auswerten(o: Orientierung | None) -> OrientierungsAuswertung:
    if o is None or not o.einwilligung:
        return OrientierungsAuswertung(hinweis="Keine Orientierungsdaten oder keine Einwilligung")
    verweise = sorted({stelle for sorge in o.sorgen for stichwort, stelle in FACHSTELLEN.items()
                       if stichwort in sorge.lower()})
    return OrientierungsAuswertung(
        bevorzugte_merkmale=[w for w in o.werte + o.energiequellen],
        ausschluss_merkmale=list(o.no_gos),
        wunschbranchen=list(o.wunschbranchen),
        verweise=verweise,
        hinweis="" if o.gespraeche >= 2 else "Weiteres Gespräch empfohlen, bevor Ziele festgelegt werden",
    )


def werte_passung(o: Orientierung | None, stelle: Stelle) -> tuple[float | None, list[str], bool]:
    """Liefert (Score 0–1 oder None, Begründungen, Ausschluss?)."""
    if o is None or not o.einwilligung:
        return None, [], False
    merkmale = {m.lower() for m in stelle.merkmale}
    konflikte = [n for n in o.no_gos if n.lower() in merkmale]
    if konflikte:
        return 0.0, [f"No-Go: {', '.join(konflikte)}"], True
    wuensche = {w.lower() for w in o.werte + o.energiequellen}
    treffer = sorted(wuensche & merkmale)
    score = 0.5 + 0.5 * min(1.0, len(treffer) / 2)
    if stelle.branche and stelle.branche in o.wunschbranchen:
        score = min(1.0, score + 0.2)
        treffer.append(f"Wunschbranche {stelle.branche}")
    return score, ([f"Passt zu Werten: {', '.join(treffer)}"] if treffer else []), False
