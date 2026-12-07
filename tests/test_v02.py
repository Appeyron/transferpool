from datetime import date

from transferpool.boersen import Anforderungsniveau, BAJobsucheClient, boersen_fuer, niveau
from transferpool.cv_analyse import RegelAnalyse, pseudonymisieren
from transferpool.daten import lade_arbeitgeber, lade_stellen, lade_teilnehmer
from transferpool.matching import match
from transferpool.netzwerk import kurzprofil, passende_arbeitgeber, plane_einsatz, vorschlagsliste
from transferpool.orientierung import auswerten

POOL = {t.id: t for t in lade_teilnehmer()}
STELLEN = {s.id: s for s in lade_stellen()}
NETZ = lade_arbeitgeber()


def test_no_go_schliesst_stelle_aus():
    # TN-001 lehnt Schichtarbeit ab, ST-04 ist Schichtarbeit
    m = match(POOL["TN-001"], STELLEN["ST-04"])
    assert m.score == 0 and "No-Go" in m.begruendung[0]


def test_werte_erhoehen_passung():
    assert match(POOL["TN-004"], STELLEN["ST-08"]).score > match(POOL["TN-004"], STELLEN["ST-09"]).score


def test_fachstellen_verweis():
    assert "Schuldnerberatung" in auswerten(POOL["TN-002"].orientierung).verweise


def test_niveau_und_boersen():
    assert niveau(POOL["TN-005"]) == Anforderungsniveau.HELFER
    namen = [b.name for b in boersen_fuer(POOL["TN-005"])]
    assert "LinkedIn" not in namen and any("Zeitarbeit" in n for n in namen)


def test_cv_regelanalyse():
    text = open("data/lebenslaeufe/beispiel_lebenslauf.txt", encoding="utf-8").read()
    e = RegelAnalyse().analysiere(text)
    k = {x.name: int(x.niveau) for x in e.kompetenzen}
    assert k["Kommissionierung"] >= 3 and k["MS Office"] == 1 and e.berufsjahre == 14


def test_pseudonymisierung():
    assert "max@example.org" not in pseudonymisieren("Kontakt: max@example.org")


def test_netzwerk_und_vorschlaege_anonym():
    ags = passende_arbeitgeber(POOL["TN-003"], NETZ)
    assert {a.id for a in ags} >= {"AG-03", "AG-04"}
    v = vorschlagsliste(next(a for a in NETZ if a.id == "AG-05"), list(STELLEN.values()), list(POOL.values()))
    assert v and v[0]["profil"]["name"] == "anonymisiert"
    assert "hemmnisse" not in kurzprofil(POOL["TN-002"])


def test_probearbeit_checkins():
    e = plane_einsatz(POOL["TN-003"], NETZ[3], date(2027, 1, 11), wochen=2)
    assert e.checkins == [date(2027, 1, 18), date(2027, 1, 25)]


class _FakeHttp:
    def get(self, url, params, headers, timeout):
        class R:
            def raise_for_status(self):
                pass

            def json(self):
                return {"stellenangebote": [{"refnr": "123", "titel": "Helfer Lager", "arbeitgeber": "X",
                                             "beruf": "Helfer/in - Lagerwirtschaft", "arbeitsort": {"plz": "04159"}}]}
        assert params["was"].startswith("Helfer")
        return R()


def test_ba_client_offline():
    stellen = BAJobsucheClient(http=_FakeHttp()).stellen_fuer(POOL["TN-005"], wo="Leipzig")
    assert stellen[0].id == "BA-123" and stellen[0].quelle == "BA-Jobbörse"


class _FakeLLM:
    class messages:  # noqa: N801
        @staticmethod
        def create(model, max_tokens, messages):
            assert "max@example.org" not in messages[0]["content"]  # pseudonymisiert
            class C:
                text = ('{"kompetenzen":[{"name":"Excel","niveau":3,"beleg":"x"},'
                        '{"name":"Teamführung","niveau":2,"beleg":"y"}],'
                        '"abschluss":"Fachlagerist","berufsjahre":14,"letzter_beruf":"Lagerist"}')
            class A:
                content = [C()]
            return A()


def test_llm_analyse_mit_fake_client():
    from transferpool.cv_analyse import LLMAnalyse
    e = LLMAnalyse(client=_FakeLLM()).analysiere("Max, max@example.org, Excel-Profi")
    assert e.kompetenzen[0].name == "MS Office" and e.unbekannte_begriffe == ["Teamführung"]
