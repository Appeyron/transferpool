# TransferPool

**Bewerber-Management-Pool für Transfergesellschaften** – vom Übertritt in die
betriebsorganisatorisch eigenständige Einheit (beE) über vertrauensvolle
Orientierungsgespräche, Profiling und Weiterqualifizierung bis zur
**Job-to-Job-Vermittlung** über ein Arbeitgeber-Netzwerk und die Begleitung in
Probearbeit und Probezeit.

> Portfolio- und Bewerbungsprojekt von Jens George. Unabhängiges Konzept, nicht mit
> einer bestehenden Transfergesellschaft verbunden. Alle Daten in `data/` sind **fiktiv**.

## Hintergrund

Bei Betriebsschließung oder Personalabbau können Beschäftigte freiwillig in eine
Transfergesellschaft wechseln. Dort erhalten sie für **maximal 12 Monate
Transferkurzarbeitergeld** (§ 111 SGB III), werden profiliert, gezielt
weitergebildet (§ 111a SGB III) und in neue Beschäftigung vermittelt – möglichst
direkt *von Job zu Job*, ohne Arbeitslosigkeit.

## Leitidee

1. **Erst den Menschen verstehen, dann vermitteln.** Vertrauensvolle Gespräche klären Werte,
   Wünsche, Ziele, Sorgen und No-Gos. Diese fließen ins Matching ein – eine Stelle, die gegen
   ein No-Go verstößt, wird gar nicht erst vorgeschlagen.
2. **Kein Handeln gegen den Willen der Person.** Vorschläge sind begründet und nachvollziehbar;
   entschieden wird gemeinsam (Art. 22 DSGVO).
3. **Netzwerk schlägt Massenbewerbung.** Direkte Kontakte zu Arbeitgebern, anonyme Kurzprofile,
   Probearbeit mit Einarbeitungsplan und Coach-Check-ins.
4. **Den richtigen Kanal fürs Niveau.** Helfer, Fachkräfte, Spezialisten und Experten finden
   Stellen über unterschiedliche Börsen.

## Prozess

```mermaid
flowchart LR
    A[Eingang beE] --> O[Orientierungsgespräche]
    O --> B[Profiling + KI-Lebenslaufanalyse]
    B --> C[Zielberufe & Plan]
    C --> D[Qualifizierung §111a]
    C --> E[Vermittlung: Netzwerk + Börsen]
    D --> E
    E --> P[Probearbeit mit Projektcoach]
    P --> F[Vermittelt]
    C --> G[Selbstständigkeit]
    F --> H[Nachbetreuung Probezeit]
    G --> H
    H -. Probezeit gescheitert .-> E
```

## Module

| Modul | Aufgabe |
|---|---|
| `orientierung.py` | **Gesprächsleitfaden** in 6 Phasen, Auswertung von Werten/No-Gos, Verweis an Fachstellen (Schulden, Pflege, Krise …) |
| `cv_analyse.py` | **KI-Lebenslaufanalyse**: Claude extrahiert Kompetenzen + Niveau als JSON, Abbildung auf Taxonomie, Pseudonymisierung; Offline-Fallback per Regeln |
| `profiling.py` | Stärken, Handlungsbedarf, Hemmnisse → **Profillage** (marktnah, Aktivierung, Qualifizierung, Intensivbetreuung) |
| `markt.py` | Verdichtet Stellenanzeigen zu **Anforderungsprofilen je Beruf** |
| `boersen.py` | **Börsenauswahl nach Anforderungsniveau** (KldB: Helfer → Experte) und Live-Stellen über die **Jobsuche-API der BA** |
| `qualifizierung.py` | Kompetenzlücken, Kursauswahl (AZAV), Kosten, **Fristprüfung** nach § 111a |
| `matching.py` | Begründeter Score aus Kompetenz, Zielberuf, Rahmen und **Werten**; Ausschlusskriterien |
| `netzwerk.py` | **Arbeitgeber-Netzwerk**: Kontaktstufen, anonyme Kurzprofile, Probearbeit mit Check-ins |
| `pipeline.py` | Statusmaschine mit erlaubten Übergängen |
| `reporting.py` | Integrationsquote, Statusverteilung, Fälle mit wenig Restzeit |
| `api.py` | REST-API (FastAPI) für alle Funktionen |

## Schnellstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

transferpool-demo --datum 2026-12-07                              # Durchlauf über den Pool
transferpool-demo --cv data/lebenslaeufe/beispiel_lebenslauf.txt  # Lebenslaufanalyse
uvicorn transferpool.api:app --reload                             # API: http://127.0.0.1:8000/docs
pytest                                                            # 21 Tests
```

**KI-Analyse aktivieren:** `pip install -e ".[ki]"` und `ANTHROPIC_API_KEY` setzen
(Modell über `TRANSFERPOOL_MODEL` wählbar). Ohne Schlüssel läuft die Regelanalyse.

**Live-Stellendaten:**

```python
from transferpool.boersen import BAJobsucheClient
stellen = BAJobsucheClient().stellen_fuer(teilnehmer, wo="Leipzig")
```

## Beispielausgabe

```
=== TN-001 Andrea Muster – Industriekauffrau ===
  Profillage: marktnah  (Punkte 8, Restzeit 9 Mon.)
  Orientierung: Werte Teamarbeit, Sicherheit | No-Gos Schichtarbeit
  → ST-02 Score 1.00
  → ST-01 Score 0.80 | fehlt: DATEV
  Qualifizierung für Finanzbuchhalter/in: DATEV Finanzbuchhaltung Praxis (8 Wo., 3200 €, fristgerecht)
  Netzwerk-Direktansprache: Muster Logistik GmbH, Stadtwerke Beispiel
```

## Datenschutz & Ethik

- Orientierungsdaten nur mit Einwilligung und nur als **Aussagen der Person** – keine psychologischen Deutungen.
- Coaching ist keine Therapie: Belastungen werden an Fachstellen weitervermittelt.
- Arbeitgeber erhalten **anonyme Kurzprofile** ohne Hemmnisse; Name erst nach Zustimmung.
- Lebensläufe werden vor dem Senden an ein Sprachmodell pseudonymisiert; AV-Vertrag prüfen.
- Echte Daten nie ins Repository (`data/echt/` steht in `.gitignore`).

## Roadmap

- [ ] Persistenz (PostgreSQL) mit Rollen und Audit-Log
- [ ] Kompetenzen auf ESCO / KldB 2010 abbilden
- [ ] Anforderungen aus Live-Stellentexten per LLM extrahieren
- [ ] Web-Oberfläche für Coaches, Arbeitgeber-Portal
- [ ] Nachbetreuung: Check-ins in der Probezeit, Verbleibsmessung nach 6 Monaten

Fachkonzept und offene Fragen: [`docs/prozess.md`](docs/prozess.md)

## Rechtlicher Hinweis

Fristenlogik vereinfacht. Maßgeblich sind SGB III, die Fachlichen Weisungen der BA
und die Abstimmung mit der zuständigen Agentur für Arbeit.

## Lizenz

MIT
