"""Statusmaschine für den Weg durch die Transfergesellschaft."""

from __future__ import annotations

from .models import Status, Teilnehmer

ERLAUBT: dict[Status, set[Status]] = {
    Status.EINGANG: {Status.PROFILING, Status.AUSGESCHIEDEN},
    Status.PROFILING: {Status.ORIENTIERUNG, Status.BEWERBUNG, Status.AUSGESCHIEDEN},
    Status.ORIENTIERUNG: {Status.QUALIFIZIERUNG, Status.BEWERBUNG, Status.SELBSTSTAENDIG, Status.AUSGESCHIEDEN},
    Status.QUALIFIZIERUNG: {Status.BEWERBUNG, Status.VERMITTELT, Status.AUSGESCHIEDEN},
    Status.BEWERBUNG: {Status.VERMITTELT, Status.QUALIFIZIERUNG, Status.SELBSTSTAENDIG, Status.AUSGESCHIEDEN},
    Status.VERMITTELT: {Status.NACHBETREUUNG},
    Status.SELBSTSTAENDIG: {Status.NACHBETREUUNG},
    Status.NACHBETREUUNG: {Status.BEWERBUNG},  # Rückkehr, falls Probezeit scheitert und Transfer-Zeit übrig ist
    Status.AUSGESCHIEDEN: set(),
}


class UngueltigerUebergang(ValueError):
    pass


def wechsle(tn: Teilnehmer, neu: Status, notiz: str = "") -> Teilnehmer:
    if neu not in ERLAUBT[tn.status]:
        raise UngueltigerUebergang(f"{tn.status.value} → {neu.value} ist nicht vorgesehen")
    tn.notizen.append(f"{tn.status.value} → {neu.value}" + (f": {notiz}" if notiz else ""))
    tn.status = neu
    return tn
