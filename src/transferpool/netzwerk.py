"""Arbeitgeber-Netzwerk: Job-to-Job statt Bewerbung ins Leere.

Abgebildet werden
- Arbeitgeber mit Branche, Region, Personalbedarf und Kooperationsformen,
- der Kontaktverlauf (Akquise → Bedarf geklärt → Kandidat vorgeschlagen → Probearbeit → Einstellung),
- anonymisierte Kurzprofile für Kandidatenvorschläge (Name erst nach Einwilligung),
- Praktika/Probearbeit mit Einarbeitungsplan und regelmäßigen Check-ins des Projektcoachs.
"""

from __future__ import annotations

from datetime import date, timedelta
from enum import StrEnum

from pydantic import BaseModel, Field

from .matching import match
from .models import Stelle, Teilnehmer


class Kontaktstufe(StrEnum):
    AKQUISE = "akquise"
    BEDARF_GEKLAERT = "bedarf_geklaert"
    KANDIDAT_VORGESCHLAGEN = "kandidat_vorgeschlagen"
    PROBEARBEIT = "probearbeit"
    EINGESTELLT = "eingestellt"
    KEIN_BEDARF = "kein_bedarf"


class Arbeitgeber(BaseModel):
    id: str
    name: str
    branche: str
    plz: str = ""
    bedarf_berufe: list[str] = []
    kooperation: list[str] = Field(
        default_factory=list, description="Praktikum, Probearbeit, Einstellung, Teilqualifizierung"
    )
    ansprechpartner_rolle: str = "Personalleitung"
    quelle: str = Field("", description="z. B. IHK, HWK, Wirtschaftsförderung, Jobmesse, Empfehlung")
    stufe: Kontaktstufe = Kontaktstufe.AKQUISE
    verlauf: list[str] = []


class Einsatz(BaseModel):
    """Praktikum oder Probearbeit mit Einarbeitungsplan."""

    teilnehmer_id: str
    arbeitgeber_id: str
    art: str = "Probearbeit"
    start: date
    wochen: int = 2
    einarbeitungsziele: list[str] = []
    checkins: list[date] = []


def kurzprofil(tn: Teilnehmer, einwilligung_name: bool = False) -> dict:
    """Profil für Arbeitgeber – ohne Name, Hemmnisse oder Orientierungsnotizen."""
    return {
        "kennung": tn.id,
        "name": f"{tn.vorname} {tn.nachname}" if einwilligung_name else "anonymisiert",
        "letzter_beruf": tn.letzter_beruf,
        "berufsjahre": tn.berufsjahre,
        "abschluss": tn.abschluss,
        "kompetenzen": [f"{k.name} ({int(k.niveau)}/4)" for k in tn.kompetenzen],
        "sprachen": tn.sprachen,
        "zielberufe": tn.zielberufe,
        "verfuegbar_ab": "sofort (Transfergesellschaft)",
    }


def passende_arbeitgeber(tn: Teilnehmer, netzwerk: list[Arbeitgeber]) -> list[Arbeitgeber]:
    """Arbeitgeber mit Bedarf in Zielberufen oder Wunschbranchen – Kandidaten für Direktansprache."""
    wunsch = set(tn.orientierung.wunschbranchen) if tn.orientierung and tn.orientierung.einwilligung else set()
    ziele = set(tn.zielberufe) | {tn.letzter_beruf}
    treffer = [ag for ag in netzwerk if ag.stufe != Kontaktstufe.KEIN_BEDARF
               and (ziele & set(ag.bedarf_berufe) or ag.branche in wunsch)]
    return sorted(treffer, key=lambda ag: (not (ziele & set(ag.bedarf_berufe)), ag.name))


def vorschlagsliste(ag: Arbeitgeber, stellen: list[Stelle], pool: list[Teilnehmer], n: int = 3) -> list[dict]:
    """Beste Kandidaten für die Stellen eines Arbeitgebers als anonyme Kurzprofile."""
    eigene = [s for s in stellen if s.arbeitgeber_id == ag.id]
    ergebnisse = []
    for s in eigene:
        matches = sorted((match(tn, s) for tn in pool), key=lambda m: m.score, reverse=True)
        for m in matches[:n]:
            if m.score >= 0.5:
                tn = next(t for t in pool if t.id == m.teilnehmer_id)
                ergebnisse.append({"stelle": s.id, "score": m.score, "profil": kurzprofil(tn)})
    return ergebnisse


def stufe_setzen(ag: Arbeitgeber, neu: Kontaktstufe, notiz: str = "", heute: date | None = None) -> Arbeitgeber:
    heute = heute or date.today()
    ag.verlauf.append(f"{heute.isoformat()}: {ag.stufe.value} → {neu.value}" + (f" ({notiz})" if notiz else ""))
    ag.stufe = neu
    return ag


def plane_einsatz(tn: Teilnehmer, ag: Arbeitgeber, start: date, wochen: int = 2,
                  ziele: list[str] | None = None) -> Einsatz:
    """Probearbeit mit wöchentlichen Check-ins des Projektcoachs (Stand des Einarbeitungsplans)."""
    checkins = [start + timedelta(weeks=w) for w in range(1, wochen + 1)]
    return Einsatz(teilnehmer_id=tn.id, arbeitgeber_id=ag.id, start=start, wochen=wochen,
                   einarbeitungsziele=ziele or ["Arbeitsplatz und Team kennenlernen", "Kernaufgaben selbstständig"],
                   checkins=checkins)
