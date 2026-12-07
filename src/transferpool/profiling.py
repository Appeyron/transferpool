"""Profiling: strukturierte Analyse jedes Teilnehmenden beim Eintritt.

Ergebnis ist eine *Profillage*, die steuert, wie intensiv betreut wird.
Die Logik ist bewusst transparent (regelbasiert) und kein automatisiertes
Entscheiden über Menschen: Sie liefert einen Vorschlag für die Beraterin/den
Berater (vgl. Art. 22 DSGVO).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

from .models import Teilnehmer


class Profillage(StrEnum):
    MARKTNAH = "marktnah"                          # direkt vermittelbar
    AKTIVIERUNG = "aktivierung"                    # Bewerbungscoaching, Orientierung
    QUALIFIZIERUNG = "qualifizierung"              # gezielte Weiterbildung nötig
    INTENSIV = "intensivbetreuung"                 # mehrere Hemmnisse, enge Begleitung


@dataclass
class ProfilingErgebnis:
    teilnehmer_id: str
    profillage: Profillage
    punkte: int
    staerken: list[str] = field(default_factory=list)
    handlungsbedarf: list[str] = field(default_factory=list)
    restmonate: int = 0


def restmonate(tn: Teilnehmer, heute: date | None = None) -> int:
    heute = heute or date.today()
    tage = (tn.transfer_ende - heute).days
    return max(0, tage // 30)


def profiling(tn: Teilnehmer, beste_passung: float = 0.0, heute: date | None = None) -> ProfilingErgebnis:
    """Bewertet Vermittlungsnähe. ``beste_passung`` (0–1) kommt aus dem Matching."""
    punkte = 0
    staerken: list[str] = []
    bedarf: list[str] = []

    if tn.berufsjahre >= 5:
        punkte += 2
        staerken.append(f"{tn.berufsjahre} Jahre Berufserfahrung als {tn.letzter_beruf}")
    if tn.abschluss:
        punkte += 1
        staerken.append(f"Abschluss: {tn.abschluss}")
    experten = [k.name for k in tn.kompetenzen if k.niveau >= 3]
    if experten:
        punkte += 1
        staerken.append("Fortgeschrittene Kompetenzen: " + ", ".join(experten))
    if tn.fuehrerschein or tn.mobilitaet_km >= 40:
        punkte += 1
        staerken.append("Mobil")
    else:
        bedarf.append("Eingeschränkte Mobilität – ÖPNV-Erreichbarkeit prüfen")

    if not tn.zielberufe:
        punkte -= 1
        bedarf.append("Zielberuf noch offen – Orientierungsgespräch / Potenzialanalyse")
    if tn.lernbereitschaft <= 2:
        bedarf.append("Geringe Lernbereitschaft – Motivation und Ängste klären")
    if tn.lernbereitschaft >= 4:
        punkte += 1
        staerken.append("Hohe Lernbereitschaft")
    if "Deutsch" in tn.sprachen and tn.sprachen["Deutsch"] in {"A1", "A2", "B1"}:
        punkte -= 1
        bedarf.append("Deutschkenntnisse ausbauen (berufsbezogener Sprachkurs)")
    if tn.hemmnisse:
        punkte -= len(tn.hemmnisse)
        bedarf.extend(f"Hemmnis: {h}" for h in tn.hemmnisse)

    if beste_passung >= 0.8:
        punkte += 2
    elif beste_passung < 0.5:
        bedarf.append("Kompetenzlücke zu Zielstellen – Qualifizierung prüfen")

    if len(tn.hemmnisse) >= 2 or punkte <= 0:
        lage = Profillage.INTENSIV
    elif beste_passung >= 0.8 and punkte >= 4:
        lage = Profillage.MARKTNAH
    elif beste_passung < 0.6:
        lage = Profillage.QUALIFIZIERUNG
    else:
        lage = Profillage.AKTIVIERUNG

    return ProfilingErgebnis(tn.id, lage, punkte, staerken, bedarf, restmonate(tn, heute))
