"""Datenmodelle für den Bewerber-Management-Pool einer Transfergesellschaft.

Alle Beispieldaten im Repository sind fiktiv. Echte Teilnehmerdaten sind
personenbezogene Daten im Sinne der DSGVO und gehören nicht in ein Git-Repository.
"""

from __future__ import annotations

from datetime import date
from enum import Enum, StrEnum

from pydantic import BaseModel, Field


class Niveau(int, Enum):
    """Kompetenzniveau (angelehnt an DQR-/Selbsteinschätzungsstufen)."""

    KEINE = 0
    GRUNDLAGEN = 1
    ANWENDUNG = 2
    FORTGESCHRITTEN = 3
    EXPERTE = 4


class Status(StrEnum):
    """Phasen eines Teilnehmenden im Transferprozess."""

    EINGANG = "eingang"                    # Übertritt in die beE / Transfergesellschaft
    PROFILING = "profiling"                # Kompetenz- und Potenzialanalyse
    ORIENTIERUNG = "orientierung"          # Zielberufe festlegen, Plan vereinbaren
    QUALIFIZIERUNG = "qualifizierung"      # Weiterbildung (z. B. nach § 111a SGB III)
    BEWERBUNG = "bewerbung"                # aktive Bewerbungsphase
    VERMITTELT = "vermittelt"              # Arbeitsvertrag unterschrieben
    SELBSTSTAENDIG = "selbststaendig"      # Existenzgründung
    NACHBETREUUNG = "nachbetreuung"        # Begleitung in der Probezeit
    AUSGESCHIEDEN = "ausgeschieden"        # Ende ohne Vermittlung (z. B. Rente, Fristende)


class Kompetenz(BaseModel):
    name: str
    niveau: Niveau = Niveau.ANWENDUNG


class Orientierung(BaseModel):
    """Ergebnis der vertrauensvollen Orientierungsgespräche – nur Aussagen der Person selbst.

    Keine psychologischen Diagnosen oder Deutungen durch die Beratung speichern.
    """

    einwilligung: bool = False
    werte: list[str] = Field(default_factory=list, description="z. B. Sicherheit, Teamarbeit, Sinn, Autonomie")
    wunschtaetigkeiten: list[str] = []
    wunschbranchen: list[str] = []
    no_gos: list[str] = Field(default_factory=list, description="z. B. Schichtarbeit, Wochenendarbeit")
    energiequellen: list[str] = Field(default_factory=list, description="Was im alten Job Freude gemacht hat")
    sorgen: list[str] = Field(default_factory=list, description="Was die Person beim Neuanfang beschäftigt")
    ziel_in_3_jahren: str = ""
    gespraeche: int = 0


class Teilnehmer(BaseModel):
    id: str
    vorname: str
    nachname: str
    eintritt: date
    transfer_ende: date = Field(description="Letzter Tag des Transfer-KuG-Bezugs (max. 12 Monate)")
    letzter_beruf: str
    berufsjahre: int = 0
    abschluss: str = ""
    kompetenzen: list[Kompetenz] = []
    sprachen: dict[str, str] = {}
    zielberufe: list[str] = []
    wohnort_plz: str = ""
    mobilitaet_km: int = 30
    fuehrerschein: bool = False
    wochenstunden_wunsch: int = 40
    gehaltswunsch_brutto: int | None = None
    lernbereitschaft: int = Field(3, ge=1, le=5)
    hemmnisse: list[str] = Field(
        default_factory=list, description="Vermittlungsrelevante Hemmnisse, nur mit Einwilligung"
    )
    orientierung: Orientierung | None = None
    status: Status = Status.EINGANG
    notizen: list[str] = []

    def kompetenz_niveau(self, name: str) -> int:
        for k in self.kompetenzen:
            if k.name.lower() == name.lower():
                return int(k.niveau)
        return 0


class Anforderung(BaseModel):
    kompetenz: str
    niveau: Niveau = Niveau.ANWENDUNG
    pflicht: bool = True


class Stelle(BaseModel):
    id: str
    titel: str
    arbeitgeber: str
    beruf: str
    plz: str = ""
    entfernung_km: dict[str, int] = Field(default_factory=dict, description="Vorberechnete Distanz je Teilnehmer-PLZ")
    wochenstunden: int = 40
    gehalt_brutto: int | None = None
    fuehrerschein_noetig: bool = False
    anforderungen: list[Anforderung] = []
    merkmale: list[str] = Field(default_factory=list, description="z. B. Teamarbeit, Schichtarbeit, Kundenkontakt")
    branche: str = ""
    arbeitgeber_id: str | None = None
    quelle: str = "intern"


class Kurs(BaseModel):
    id: str
    titel: str
    traeger: str
    vermittelt: list[Kompetenz]
    dauer_wochen: int
    kosten_eur: int
    azav_zertifiziert: bool = True
    abschluss: str = ""


class Vermittlung(BaseModel):
    teilnehmer_id: str
    stelle_id: str
    datum: date
    befristet: bool = False
    probezeit_bestanden: bool | None = None
