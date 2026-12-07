from datetime import date

import pytest

from transferpool.daten import lade_kurse, lade_stellen, lade_teilnehmer
from transferpool.markt import anforderungsprofil
from transferpool.matching import beste_stellen, match
from transferpool.models import Status
from transferpool.pipeline import UngueltigerUebergang, wechsle
from transferpool.profiling import Profillage, profiling
from transferpool.qualifizierung import plane
from transferpool.reporting import kennzahlen

HEUTE = date(2026, 12, 7)


@pytest.fixture
def daten():
    return {tn.id: tn for tn in lade_teilnehmer()}, {s.id: s for s in lade_stellen()}, lade_kurse()


def test_fuehrerschein_ist_ausschluss(daten):
    pool, stellen, _ = daten
    assert match(pool["TN-002"], stellen["ST-05"]).score == 0


def test_kauffrau_passt_zu_bueromanagement(daten):
    pool, stellen, _ = daten
    top = beste_stellen(pool["TN-001"], list(stellen.values()), n=1)[0]
    assert top.stelle_id == "ST-02" and top.score >= 0.8


def test_qualifizierungsplan_schliesst_luecke(daten):
    pool, stellen, kurse = daten
    profile = anforderungsprofil(list(stellen.values()))
    plan = plane(pool["TN-001"], "Finanzbuchhalter/in", profile["Finanzbuchhalter/in"], kurse, start=HEUTE)
    assert [k.id for k in plan.kurse] == ["K-01"]
    assert plan.fristgerecht


def test_profiling_intensiv_bei_mehreren_hemmnissen(daten):
    pool, _, _ = daten
    assert profiling(pool["TN-005"], 0.2, HEUTE).profillage == Profillage.INTENSIV


def test_statusmaschine(daten):
    pool, _, _ = daten
    tn = pool["TN-003"]
    wechsle(tn, Status.PROFILING)
    with pytest.raises(UngueltigerUebergang):
        wechsle(tn, Status.VERMITTELT)


def test_kennzahlen(daten):
    pool, _, _ = daten
    k = kennzahlen(list(pool.values()), heute=HEUTE)
    assert k["teilnehmende"] == 5 and k["integrationsquote"] == 0.0
