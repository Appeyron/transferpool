"""Kompetenzlücken erkennen und passende Weiterbildungen vorschlagen.

Fristenregel (vereinfacht nach § 111a SGB III): Eine geförderte Weiterbildung
muss spätestens 3 Monate (bei Maßnahmen über einem Jahr: 6 Monate) vor
Ausschöpfung des Transfer-KuG beginnen. Verbindlich ist immer die Abstimmung
mit der Agentur für Arbeit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from .models import Anforderung, Kurs, Teilnehmer


@dataclass
class Luecke:
    kompetenz: str
    ist: int
    soll: int
    pflicht: bool

    @property
    def groesse(self) -> int:
        return max(0, self.soll - self.ist)


@dataclass
class Qualifizierungsplan:
    teilnehmer_id: str
    zielberuf: str
    luecken: list[Luecke]
    kurse: list[Kurs] = field(default_factory=list)
    gesamtkosten: int = 0
    gesamtwochen: int = 0
    spaetester_start: date | None = None
    fristgerecht: bool = True
    offene_luecken: list[str] = field(default_factory=list)


def luecken(tn: Teilnehmer, profil: list[Anforderung]) -> list[Luecke]:
    result = []
    for a in profil:
        ist = tn.kompetenz_niveau(a.kompetenz)
        if ist < int(a.niveau):
            result.append(Luecke(a.kompetenz, ist, int(a.niveau), a.pflicht))
    return sorted(result, key=lambda lu: (not lu.pflicht, -lu.groesse))


def spaetester_kursstart(tn: Teilnehmer, dauer_wochen: int) -> date:
    monate = 6 if dauer_wochen > 52 else 3
    return tn.transfer_ende - timedelta(days=30 * monate)


def plane(tn: Teilnehmer, zielberuf: str, profil: list[Anforderung], katalog: list[Kurs],
          start: date | None = None, budget_eur: int | None = None) -> Qualifizierungsplan:
    """Greedy-Auswahl: Kurse, die die meisten (Pflicht-)Lücken pro Woche schließen."""
    start = start or date.today()
    offen = {lu.kompetenz.lower(): lu for lu in luecken(tn, profil)}
    plan = Qualifizierungsplan(tn.id, zielberuf, list(offen.values()))

    def nutzen(k: Kurs) -> float:
        wert = 0.0
        for kompetenz in k.vermittelt:
            lu = offen.get(kompetenz.name.lower())
            if lu and int(kompetenz.niveau) >= lu.soll:
                wert += lu.groesse * (2 if lu.pflicht else 1)
        return wert / max(1, k.dauer_wochen)

    kandidaten = [k for k in katalog if k.azav_zertifiziert]
    while offen:
        kandidaten.sort(key=nutzen, reverse=True)
        if not kandidaten or nutzen(kandidaten[0]) == 0:
            break
        k = kandidaten.pop(0)
        if budget_eur is not None and plan.gesamtkosten + k.kosten_eur > budget_eur:
            continue
        plan.kurse.append(k)
        plan.gesamtkosten += k.kosten_eur
        plan.gesamtwochen += k.dauer_wochen
        for kompetenz in k.vermittelt:
            lu = offen.get(kompetenz.name.lower())
            if lu and int(kompetenz.niveau) >= lu.soll:
                del offen[kompetenz.name.lower()]

    plan.offene_luecken = [lu.kompetenz for lu in offen.values()]
    if plan.kurse:
        plan.spaetester_start = spaetester_kursstart(tn, plan.gesamtwochen)
        ende = start + timedelta(weeks=plan.gesamtwochen)
        plan.fristgerecht = start <= plan.spaetester_start and ende <= tn.transfer_ende + timedelta(days=365)
    return plan
