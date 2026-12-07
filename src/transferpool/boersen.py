"""Auswahl der Stellenbörsen nach Qualifikationsniveau.

Das Anforderungsniveau orientiert sich an der Klassifikation der Berufe (KldB 2010):
1 Helfer, 2 Fachkraft, 3 Spezialist, 4 Experte. Je Niveau unterscheiden sich die
Kanäle, über die Arbeitgeber tatsächlich suchen – Helfer finden Stellen eher über
Zeitarbeit, regionale Portale und direkte Kontakte, Experten eher über
Netzwerke und Personalberatungen.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum

from .models import Stelle, Teilnehmer


class Anforderungsniveau(IntEnum):
    HELFER = 1
    FACHKRAFT = 2
    SPEZIALIST = 3
    EXPERTE = 4


@dataclass(frozen=True)
class Boerse:
    name: str
    niveaus: frozenset[int]
    art: str
    hinweis: str = ""


BOERSEN: list[Boerse] = [
    Boerse("Jobbörse der Bundesagentur für Arbeit", frozenset({1, 2, 3, 4}), "Portal",
           "Größter Bestand, per API auswertbar"),
    Boerse("Indeed", frozenset({1, 2, 3}), "Portal"),
    Boerse("Regionale Jobportale & Tageszeitung", frozenset({1, 2}), "regional"),
    Boerse("Zeitarbeit mit Übernahmeoption", frozenset({1, 2}), "Personaldienstleister",
           "Nur mit klarer Übernahmeperspektive"),
    Boerse("Handwerkskammer-Börse", frozenset({2, 3}), "Kammer", "Für Handwerksberufe"),
    Boerse("StepStone", frozenset({2, 3, 4}), "Portal"),
    Boerse("LinkedIn", frozenset({3, 4}), "Netzwerk", "Profil + aktive Ansprache"),
    Boerse("XING", frozenset({3, 4}), "Netzwerk", "Stark im DACH-Raum"),
    Boerse("Fachbörsen der Branche (z. B. IT, Pflege, Technik)", frozenset({3, 4}), "Fachportal"),
    Boerse("Personalberatungen", frozenset({4}), "Direktansprache"),
    Boerse("Jobmessen & Arbeitgeber-Netzwerk", frozenset({1, 2, 3, 4}), "persönlich",
           "Oft wirksamster Kanal im Transfer"),
]


def niveau(tn: Teilnehmer) -> Anforderungsniveau:
    """Schätzt das Anforderungsniveau aus Abschluss und Erfahrung (Vorschlag für die Beratung)."""
    a = tn.abschluss.lower()
    if any(s in a for s in ("master", "diplom", "promotion")):
        return Anforderungsniveau.EXPERTE
    if any(s in a for s in ("bachelor", "meister", "techniker", "fachwirt")):
        return Anforderungsniveau.SPEZIALIST
    if a:  # Berufsausbildung
        return Anforderungsniveau.SPEZIALIST if tn.berufsjahre >= 10 and any(
            k.niveau >= 4 for k in tn.kompetenzen) else Anforderungsniveau.FACHKRAFT
    return Anforderungsniveau.FACHKRAFT if tn.berufsjahre >= 15 else Anforderungsniveau.HELFER


def boersen_fuer(tn: Teilnehmer) -> list[Boerse]:
    n = int(niveau(tn))
    return [b for b in BOERSEN if n in b.niveaus]


def suchbegriffe(tn: Teilnehmer) -> list[str]:
    berufe = tn.zielberufe or [tn.letzter_beruf]
    if niveau(tn) == Anforderungsniveau.HELFER:
        return [f"Helfer {b}" for b in berufe]
    return list(berufe)


class BAJobsucheClient:
    """Client für die öffentliche Jobsuche-API der BA.

    Die API ist nicht offiziell dokumentiert (Community-Doku: github.com/bundesAPI/jobsuche-api);
    Endpunkt und Header können sich ändern.
    """

    URL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/jobs"

    def __init__(self, api_key: str = "jobboerse-jobsuche", http=None):
        self.headers = {"X-API-Key": api_key}
        self._http = http

    def suche(self, was: str, wo: str, umkreis_km: int = 25, anzahl: int = 50) -> list[dict]:
        http = self._http
        if http is None:
            import httpx
            http = httpx
        params = {"was": was, "wo": wo, "umkreis": umkreis_km, "size": anzahl}
        r = http.get(self.URL, params=params, headers=self.headers, timeout=20)
        r.raise_for_status()
        return r.json().get("stellenangebote", [])

    @staticmethod
    def als_stelle(roh: dict) -> Stelle:
        ort = roh.get("arbeitsort", {}) or {}
        return Stelle(
            id=f"BA-{roh.get('refnr', '?')}",
            titel=roh.get("titel", ""),
            arbeitgeber=roh.get("arbeitgeber", ""),
            beruf=roh.get("beruf", ""),
            plz=ort.get("plz", ""),
            quelle="BA-Jobbörse",
        )

    def stellen_fuer(self, tn: Teilnehmer, wo: str, anzahl: int = 25) -> list[Stelle]:
        ergebnisse: dict[str, Stelle] = {}
        for begriff in suchbegriffe(tn):
            for roh in self.suche(begriff, wo, umkreis_km=tn.mobilitaet_km, anzahl=anzahl):
                s = self.als_stelle(roh)
                ergebnisse[s.id] = s
        return list(ergebnisse.values())
