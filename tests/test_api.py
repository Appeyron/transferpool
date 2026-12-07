from fastapi.testclient import TestClient

from transferpool.api import app

client = TestClient(app)


def test_teilnehmer_liste():
    assert len(client.get("/teilnehmer").json()) == 5


def test_kandidaten_fuer_stelle():
    r = client.get("/stellen/ST-08/kandidaten").json()
    assert r[0]["teilnehmer_id"] == "TN-004"


def test_ungueltiger_statuswechsel():
    r = client.post("/teilnehmer/TN-001/status", params={"neu": "vermittelt"})
    assert r.status_code == 422


def test_leitfaden_und_boersen():
    assert len(client.get("/orientierung/leitfaden").json()) == 6
    assert client.get("/teilnehmer/TN-004/boersen").json()["niveau"] == "FACHKRAFT"


def test_cv_endpoint():
    r = client.post("/cv/analyse", content="Fundierte Kenntnisse in DATEV", headers={"Content-Type": "text/plain"})
    assert r.json()["kompetenzen"][0]["name"] == "DATEV"
