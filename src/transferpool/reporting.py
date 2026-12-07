"""Kennzahlen für Auftraggeber, Betriebsrat und Agentur für Arbeit."""

from __future__ import annotations

from collections import Counter
from datetime import date

from .models import Status, Teilnehmer
from .profiling import restmonate

ERFOLG = {Status.VERMITTELT, Status.SELBSTSTAENDIG, Status.NACHBETREUUNG}


def kennzahlen(pool: list[Teilnehmer], heute: date | None = None) -> dict:
    gesamt = len(pool)
    status = Counter(tn.status.value for tn in pool)
    erfolgreich = sum(1 for tn in pool if tn.status in ERFOLG)
    kritisch = [tn.id for tn in pool if tn.status not in ERFOLG | {Status.AUSGESCHIEDEN}
                and restmonate(tn, heute) <= 3]
    return {
        "teilnehmende": gesamt,
        "status": dict(status),
        "integrationsquote": round(erfolgreich / gesamt, 3) if gesamt else 0.0,
        "kritisch_wenig_restzeit": kritisch,
    }
