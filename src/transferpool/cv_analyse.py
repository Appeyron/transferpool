"""KI-gestützte Lebenslaufanalyse: Freitext → strukturierte Kompetenzen.

Zwei Wege mit gleichem Ergebnisformat:
- ``RegelAnalyse``: offline, Synonymliste – läuft ohne API-Schlüssel (Tests, Demo).
- ``LLMAnalyse``: Sprachmodell (Anthropic Claude) extrahiert Kompetenzen, Niveaus,
  Abschluss und Berufserfahrung als JSON; Kompetenznamen werden auf die interne
  Taxonomie abgebildet. Aktivierung: ``pip install anthropic`` und ``ANTHROPIC_API_KEY``.

Datenschutz: Lebensläufe enthalten personenbezogene Daten. Vor dem Senden an einen
externen Dienst Einwilligung einholen und einen Auftragsverarbeitungsvertrag prüfen;
optional Namen/Adressen vorher entfernen (``pseudonymisieren``).
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field

from .models import Kompetenz, Niveau

TAXONOMIE: dict[str, list[str]] = {
    "Buchhaltung": ["buchhaltung", "finanzbuchhaltung", "kreditoren", "debitoren", "buchführung"],
    "DATEV": ["datev"],
    "SAP": ["sap", "s/4hana", "sap r/3"],
    "MS Office": ["ms office", "excel", "word", "powerpoint", "microsoft office"],
    "Einkauf": ["einkauf", "beschaffung", "lieferantenmanagement"],
    "Gabelstapler": ["gabelstapler", "stapler", "flurförderzeug"],
    "Kommissionierung": ["kommissionierung", "kommissionieren", "pick-by"],
    "Lagerverwaltungssystem": ["lagerverwaltung", "lvs", "wms"],
    "Maschinenbedienung": ["maschinenbedien", "anlagenbedien", "cnc"],
    "Qualitätsprüfung": ["qualitätsprüfung", "qualitätskontrolle", "qs-prüfung"],
    "Montage": ["montage", "montiert"],
    "Elektroinstallation": ["elektroinstallation", "elektroinstallationen"],
    "SPS-Programmierung": ["sps", "tia portal", "step 7", "s7"],
    "Fehlerdiagnose": ["fehlerdiagnose", "störungsbehebung", "fehlersuche"],
    "Hydraulik/Pneumatik": ["hydraulik", "pneumatik"],
    "KNX": ["knx"],
    "Windows Server": ["windows server", "active directory"],
    "Netzwerk": ["netzwerk", "tcp/ip", "switching", "routing", "vlan"],
    "Linux": ["linux", "debian", "ubuntu", "red hat"],
    "IT-Sicherheit": ["it-sicherheit", "informationssicherheit", "iso 27001", "bsi grundschutz", "firewall"],
    "Microsoft 365": ["microsoft 365", "office 365", "m365", "exchange online"],
    "Ticketsysteme": ["ticketsystem", "jira", "otrs", "servicenow"],
}

NIVEAU_HINWEISE = [
    (Niveau.EXPERTE, ["experte", "expert", "leitung", "ausbilder"]),
    (Niveau.FORTGESCHRITTEN, ["fundiert", "sehr gut", "langjährig", "verantwortlich", "selbstständig", "umfassend"]),
    (Niveau.GRUNDLAGEN, ["grundkenntnisse", "grundlagen", "erste erfahrung"]),
]


@dataclass
class CVErgebnis:
    kompetenzen: list[Kompetenz] = field(default_factory=list)
    abschluss: str = ""
    berufsjahre: int | None = None
    letzter_beruf: str = ""
    unbekannte_begriffe: list[str] = field(default_factory=list)
    methode: str = "regel"


def pseudonymisieren(text: str) -> str:
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[E-MAIL]", text)
    text = re.sub(r"(\+49|0)[\d /-]{6,}", "[TELEFON]", text)
    return re.sub(r"\b\d{5}\b", "[PLZ]", text)


def normalisiere(name: str) -> str | None:
    n = name.lower().strip()
    for kanon, synonyme in TAXONOMIE.items():
        if n == kanon.lower() or any(s in n for s in synonyme):
            return kanon
    return None


class RegelAnalyse:
    def analysiere(self, text: str) -> CVErgebnis:
        t = text.lower()
        ergebnis = CVErgebnis()
        for kanon, synonyme in TAXONOMIE.items():
            treffer = [m.start() for s in synonyme for m in re.finditer(re.escape(s), t)]
            if not treffer:
                continue
            gefunden: list[Niveau] = []
            for pos in treffer:
                start, ende = t.rfind("\n", 0, pos) + 1, t.find("\n", pos)
                umfeld = t[start: ende if ende != -1 else len(t)]  # nur dieselbe Zeile
                for kandidat, worte in NIVEAU_HINWEISE:
                    if any(w in umfeld for w in worte):
                        gefunden.append(kandidat)
                        break
            niveau = max(gefunden) if gefunden else Niveau.ANWENDUNG
            ergebnis.kompetenzen.append(Kompetenz(name=kanon, niveau=niveau))
        jahre = [int(j) for j in re.findall(r"(\d{1,2})\s*jahre", t)]
        ergebnis.berufsjahre = max(jahre) if jahre else None
        m = re.search(r"(ausbildung zum|ausbildung zur|abschluss:?)\s*([^\n,.]+)", t)
        if m:
            ergebnis.abschluss = m.group(2).strip().title()
        return ergebnis


PROMPT = """Du analysierst einen Lebenslauf für die Beratung in einer Transfergesellschaft.
Gib ausschließlich JSON zurück:
{"kompetenzen":[{"name":str,"niveau":1-4,"beleg":str}],"abschluss":str,"berufsjahre":int,"letzter_beruf":str}
Niveau: 1 Grundlagen, 2 Anwendung, 3 Fortgeschritten, 4 Experte – nur aus Belegen im Text ableiten.
Bevorzuge diese Kompetenznamen, wenn passend: {taxonomie}
Keine Annahmen zu Alter, Gesundheit, Herkunft oder Persönlichkeit.

Lebenslauf:
{text}"""


class LLMAnalyse:
    def __init__(self, model: str | None = None, client=None):
        self.model = model or os.getenv("TRANSFERPOOL_MODEL", "claude-sonnet-5-5")
        self._client = client

    def _client_holen(self):
        if self._client is None:
            import anthropic  # optional
            self._client = anthropic.Anthropic()
        return self._client

    def analysiere(self, text: str) -> CVErgebnis:
        prompt = PROMPT.replace("{taxonomie}", ", ".join(TAXONOMIE)).replace("{text}", pseudonymisieren(text))
        antwort = self._client_holen().messages.create(
            model=self.model, max_tokens=1500, messages=[{"role": "user", "content": prompt}]
        )
        roh = antwort.content[0].text
        daten = json.loads(roh[roh.find("{"): roh.rfind("}") + 1])
        ergebnis = CVErgebnis(abschluss=daten.get("abschluss", ""), berufsjahre=daten.get("berufsjahre"),
                              letzter_beruf=daten.get("letzter_beruf", ""), methode=f"llm:{self.model}")
        for k in daten.get("kompetenzen", []):
            kanon = normalisiere(k["name"])
            if kanon:
                ergebnis.kompetenzen.append(Kompetenz(name=kanon, niveau=Niveau(int(k.get("niveau", 2)))))
            else:
                ergebnis.unbekannte_begriffe.append(k["name"])
        return ergebnis


def analysator():
    """LLM, wenn konfiguriert – sonst Regelanalyse."""
    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            import anthropic  # noqa: F401
            return LLMAnalyse()
        except ImportError:
            pass
    return RegelAnalyse()
