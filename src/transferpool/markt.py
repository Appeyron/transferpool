"""Arbeitsmarktanalyse: Welche Kompetenzen verlangen Stellen je Beruf aktuell?

Standardmäßig wird mit lokalen Stellendaten gearbeitet (data/stellen.json).
Optional kann die öffentliche Jobsuche-API der Bundesagentur für Arbeit
abgefragt werden (siehe ``BAJobsucheClient``). Die API ist nicht offiziell
dokumentiert; Endpunkt und Header können sich ändern.
"""

from __future__ import annotations

from collections import Counter, defaultdict

from .models import Anforderung, Niveau, Stelle


def anforderungsprofil(stellen: list[Stelle], min_anteil: float = 0.3) -> dict[str, list[Anforderung]]:
    """Verdichtet Stellenanzeigen zu einem Anforderungsprofil je Beruf.

    Eine Kompetenz zählt zum Profil, wenn sie in mindestens ``min_anteil`` der
    Stellen dieses Berufs vorkommt. Das Niveau ist das am häufigsten verlangte.
    """
    nach_beruf: dict[str, list[Stelle]] = defaultdict(list)
    for s in stellen:
        nach_beruf[s.beruf].append(s)

    profile: dict[str, list[Anforderung]] = {}
    for beruf, liste in nach_beruf.items():
        haeufigkeit: Counter[str] = Counter()
        niveaus: dict[str, Counter[int]] = defaultdict(Counter)
        for s in liste:
            for a in s.anforderungen:
                haeufigkeit[a.kompetenz] += 1
                niveaus[a.kompetenz][int(a.niveau)] += 1
        profil = []
        for kompetenz, n in haeufigkeit.most_common():
            anteil = n / len(liste)
            if anteil >= min_anteil:
                niveau = Niveau(niveaus[kompetenz].most_common(1)[0][0])
                profil.append(Anforderung(kompetenz=kompetenz, niveau=niveau, pflicht=anteil >= 0.6))
        profile[beruf] = profil
    return profile


def top_kompetenzen(stellen: list[Stelle], n: int = 10) -> list[tuple[str, int]]:
    """Meistgefragte Kompetenzen über alle Stellen – Grundlage für Kursplanung."""
    c: Counter[str] = Counter(a.kompetenz for s in stellen for a in s.anforderungen)
    return c.most_common(n)


class BAJobsucheClient:
    """Minimaler Client für die öffentliche Jobsuche-API der BA (optional, benötigt httpx)."""

    URL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/jobs"
    HEADERS = {"X-API-Key": "jobboerse-jobsuche"}

    def suche(self, was: str, wo: str, umkreis_km: int = 25, anzahl: int = 50) -> list[dict]:
        import httpx

        params = {"was": was, "wo": wo, "umkreis": umkreis_km, "size": anzahl}
        r = httpx.get(self.URL, params=params, headers=self.HEADERS, timeout=20)
        r.raise_for_status()
        return r.json().get("stellenangebote", [])
