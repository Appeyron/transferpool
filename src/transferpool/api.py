"""REST-API (FastAPI). Start:  uvicorn transferpool.api:app --reload
Interaktive Doku danach unter http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from dataclasses import asdict

from fastapi import Body, FastAPI, HTTPException

from .boersen import boersen_fuer, niveau
from .cv_analyse import analysator
from .daten import lade_arbeitgeber, lade_kurse, lade_stellen, lade_teilnehmer
from .markt import anforderungsprofil, top_kompetenzen
from .matching import beste_kandidaten, beste_stellen
from .models import Orientierung, Status, Teilnehmer
from .netzwerk import Kontaktstufe, passende_arbeitgeber, stufe_setzen, vorschlagsliste
from .orientierung import LEITFADEN, auswerten
from .pipeline import UngueltigerUebergang, wechsle
from .profiling import profiling
from .qualifizierung import plane
from .reporting import kennzahlen

app = FastAPI(title="TransferPool", version="0.2.0",
              description="Bewerber-Management-Pool für Transfergesellschaften (Demo mit fiktiven Daten)")

POOL = {tn.id: tn for tn in lade_teilnehmer()}
STELLEN = {s.id: s for s in lade_stellen()}
KURSE = lade_kurse()
NETZWERK = {a.id: a for a in lade_arbeitgeber()}


def _tn(tn_id: str) -> Teilnehmer:
    if tn_id not in POOL:
        raise HTTPException(404, "Teilnehmer nicht gefunden")
    return POOL[tn_id]


@app.get("/teilnehmer")
def liste_teilnehmer() -> list[Teilnehmer]:
    return list(POOL.values())


@app.post("/teilnehmer", status_code=201)
def neuer_teilnehmer(tn: Teilnehmer) -> Teilnehmer:
    if tn.id in POOL:
        raise HTTPException(409, "ID existiert bereits")
    POOL[tn.id] = tn
    return tn


@app.get("/teilnehmer/{tn_id}/profiling")
def tn_profiling(tn_id: str) -> dict:
    tn = _tn(tn_id)
    matches = beste_stellen(tn, list(STELLEN.values()), n=1)
    return asdict(profiling(tn, matches[0].score if matches else 0.0))


@app.get("/teilnehmer/{tn_id}/stellen")
def tn_stellen(tn_id: str, n: int = 5) -> list[dict]:
    return [asdict(m) for m in beste_stellen(_tn(tn_id), list(STELLEN.values()), n=n)]


@app.get("/teilnehmer/{tn_id}/qualifizierung")
def tn_qualifizierung(tn_id: str, budget_eur: int | None = None) -> list[dict]:
    tn = _tn(tn_id)
    profile = anforderungsprofil(list(STELLEN.values()))
    return [asdict(plane(tn, z, profile[z], KURSE, budget_eur=budget_eur)) for z in tn.zielberufe if z in profile]


@app.post("/teilnehmer/{tn_id}/status")
def tn_status(tn_id: str, neu: Status, notiz: str = "") -> Teilnehmer:
    try:
        return wechsle(_tn(tn_id), neu, notiz)
    except UngueltigerUebergang as e:
        raise HTTPException(422, str(e)) from e


@app.get("/stellen/{stelle_id}/kandidaten")
def stelle_kandidaten(stelle_id: str, n: int = 5) -> list[dict]:
    if stelle_id not in STELLEN:
        raise HTTPException(404, "Stelle nicht gefunden")
    return [asdict(m) for m in beste_kandidaten(STELLEN[stelle_id], list(POOL.values()), n=n)]


@app.get("/markt")
def markt() -> dict:
    stellen = list(STELLEN.values())
    return {"top_kompetenzen": top_kompetenzen(stellen),
            "profile": {b: [a.model_dump() for a in p] for b, p in anforderungsprofil(stellen).items()}}


@app.get("/kennzahlen")
def kpi() -> dict:
    return kennzahlen(list(POOL.values()))


@app.get("/orientierung/leitfaden")
def leitfaden() -> list[dict]:
    return LEITFADEN


@app.put("/teilnehmer/{tn_id}/orientierung")
def orientierung_speichern(tn_id: str, o: Orientierung) -> dict:
    tn = _tn(tn_id)
    if not o.einwilligung:
        raise HTTPException(422, "Ohne Einwilligung werden keine Orientierungsdaten gespeichert")
    tn.orientierung = o
    return asdict(auswerten(o))


@app.post("/cv/analyse")
def cv_analyse(text: str = Body(..., media_type="text/plain")) -> dict:
    return asdict(analysator().analysiere(text))


@app.get("/teilnehmer/{tn_id}/boersen")
def tn_boersen(tn_id: str) -> dict:
    tn = _tn(tn_id)
    boersen = [asdict(b) | {"niveaus": sorted(b.niveaus)} for b in boersen_fuer(tn)]
    return {"niveau": niveau(tn).name, "boersen": boersen}


@app.get("/teilnehmer/{tn_id}/arbeitgeber")
def tn_arbeitgeber(tn_id: str) -> list[dict]:
    return [a.model_dump() for a in passende_arbeitgeber(_tn(tn_id), list(NETZWERK.values()))]


@app.get("/arbeitgeber/{ag_id}/vorschlaege")
def ag_vorschlaege(ag_id: str) -> list[dict]:
    if ag_id not in NETZWERK:
        raise HTTPException(404, "Arbeitgeber nicht gefunden")
    return vorschlagsliste(NETZWERK[ag_id], list(STELLEN.values()), list(POOL.values()))


@app.post("/arbeitgeber/{ag_id}/stufe")
def ag_stufe(ag_id: str, neu: Kontaktstufe, notiz: str = "") -> dict:
    if ag_id not in NETZWERK:
        raise HTTPException(404, "Arbeitgeber nicht gefunden")
    return stufe_setzen(NETZWERK[ag_id], neu, notiz).model_dump()
