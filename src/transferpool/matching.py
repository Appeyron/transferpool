"""Matching von Teilnehmenden auf offene Stellen.

Score 0–1 aus gewichteten Teilscores. Ausschlusskriterien (Entfernung,
Führerschein, No-Gos aus dem Orientierungsgespräch) führen zu Score 0, damit
keine unrealistischen oder ungewollten Vorschläge entstehen. Liegt kein
Orientierungsprofil vor, wird der Werte-Anteil herausgerechnet.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .models import Stelle, Teilnehmer
from .orientierung import werte_passung

GEWICHTE = {"kompetenz": 0.5, "beruf": 0.15, "rahmen": 0.15, "werte": 0.2}


@dataclass
class Match:
    teilnehmer_id: str
    stelle_id: str
    score: float
    begruendung: list[str] = field(default_factory=list)
    fehlende_kompetenzen: list[str] = field(default_factory=list)


def kompetenz_score(tn: Teilnehmer, stelle: Stelle) -> tuple[float, list[str]]:
    if not stelle.anforderungen:
        return 0.5, []  # unbekannt (z. B. Live-Stelle ohne strukturierte Anforderungen)
    summe, maximum, fehlend = 0.0, 0.0, []
    for a in stelle.anforderungen:
        gewicht = 2.0 if a.pflicht else 1.0
        ist = tn.kompetenz_niveau(a.kompetenz)
        summe += gewicht * min(1.0, ist / max(1, int(a.niveau)))
        maximum += gewicht
        if ist < int(a.niveau):
            fehlend.append(a.kompetenz)
    return summe / maximum, fehlend


def match(tn: Teilnehmer, stelle: Stelle) -> Match:
    m = Match(tn.id, stelle.id, 0.0)
    distanz = stelle.entfernung_km.get(tn.wohnort_plz)
    if distanz is not None and distanz > tn.mobilitaet_km:
        m.begruendung.append(f"Ausschluss: {distanz} km > Mobilität {tn.mobilitaet_km} km")
        return m
    if stelle.fuehrerschein_noetig and not tn.fuehrerschein:
        m.begruendung.append("Ausschluss: Führerschein erforderlich")
        return m
    werte, werte_gruende, ausschluss = werte_passung(tn.orientierung, stelle)
    if ausschluss:
        m.begruendung.append("Ausschluss: " + "; ".join(werte_gruende))
        return m

    k, fehlend = kompetenz_score(tn, stelle)
    m.fehlende_kompetenzen = fehlend
    beruf = 1.0 if stelle.beruf in tn.zielberufe else (0.5 if stelle.beruf == tn.letzter_beruf else 0.0)

    rahmen = 1.0
    if abs(stelle.wochenstunden - tn.wochenstunden_wunsch) > 8:
        rahmen -= 0.5
        m.begruendung.append("Arbeitszeit weicht deutlich ab")
    if tn.gehaltswunsch_brutto and stelle.gehalt_brutto and stelle.gehalt_brutto < 0.9 * tn.gehaltswunsch_brutto:
        rahmen -= 0.5
        m.begruendung.append("Gehalt unter Wunsch")

    teile = {"kompetenz": k, "beruf": beruf, "rahmen": max(0.0, rahmen)}
    if werte is not None:
        teile["werte"] = werte
    gewicht_summe = sum(GEWICHTE[t] for t in teile)
    m.score = round(sum(GEWICHTE[t] * v for t, v in teile.items()) / gewicht_summe, 3)
    m.begruendung.insert(0, f"Kompetenzabdeckung {k:.0%}")
    if beruf == 1.0:
        m.begruendung.append("Entspricht Zielberuf")
    m.begruendung.extend(werte_gruende)
    return m


def beste_stellen(tn: Teilnehmer, stellen: list[Stelle], n: int = 5, min_score: float = 0.3) -> list[Match]:
    ergebnisse = [match(tn, s) for s in stellen]
    return sorted((m for m in ergebnisse if m.score >= min_score), key=lambda m: m.score, reverse=True)[:n]


def beste_kandidaten(stelle: Stelle, pool: list[Teilnehmer], n: int = 5, min_score: float = 0.3) -> list[Match]:
    """Sicht des Arbeitgebers: Wen schlagen wir für diese Stelle vor?"""
    ergebnisse = [match(tn, stelle) for tn in pool]
    return sorted((m for m in ergebnisse if m.score >= min_score), key=lambda m: m.score, reverse=True)[:n]
