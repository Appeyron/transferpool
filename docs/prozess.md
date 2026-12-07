# Fachkonzept: Übergang über die Transfergesellschaft

## Phasen und was das System leistet

| Phase | Ziel | Umsetzung in TransferPool |
|---|---|---|
| 0. Vorphase (Transfermaßnahme § 110, Kündigungsfrist) | Erste Orientierung, Profiling durch die Agentur | Datenimport, Status `eingang` |
| 1. Eingang beE | Arbeitsvertrag mit Transfergesellschaft, Transfer-KuG beginnt | `transfer_ende` je Person |
| 2. Orientierung | Vertrauen aufbauen, Werte, Wünsche, Ziele, Sorgen, No-Gos verstehen | `orientierung.py` (Leitfaden, Auswertung, Fachstellen) |
| 3. Profiling | Kompetenzen, Potenziale, Hemmnisse | `cv_analyse.py`, `profiling.py` |
| 4. Planung | Zielberufe mit Arbeitsmarktbedarf abgleichen | `markt.py`, `matching.py` |
| 5. Qualifizierung | Lücken schließen, fristgerecht und förderfähig | `qualifizierung.py` |
| 6. Vermittlung | Netzwerk-Direktansprache + passende Börsen je Niveau | `netzwerk.py`, `boersen.py` |
| 7. Probearbeit / Praktikum | Einarbeitungsplan, Check-ins des Projektcoachs | `netzwerk.plane_einsatz` |
| 8. Nachbetreuung | Probezeit absichern, Rückkehroption | Status `nachbetreuung` |
| 9. Abschluss | Kennzahlen, Verbleib | `reporting.py` |

## Orientierungsgespräch – sechs Phasen

1. Ankommen & Vertrauen – Verlust anerkennen, Vertraulichkeit klären
2. Rückblick – Stolz, Stärken, Energiequellen
3. Werte & Motive – was Arbeit bedeuten soll, klare No-Gos
4. Lebenssituation & Ressourcen – Familie, Pflege, Gesundheit, Unterstützung
5. Zukunftsbild – „in drei Jahren, wenn es gut läuft …“
6. Vereinbarung – zwei, drei Richtungen, nächste Schritte beider Seiten

## Börsen nach Anforderungsniveau (KldB 2010)

| Niveau | Typische Kanäle |
|---|---|
| 1 Helfer | BA-Jobbörse, Indeed, regionale Portale, Zeitarbeit mit Übernahme, Jobmessen |
| 2 Fachkraft | BA-Jobbörse, Indeed, StepStone, regionale Portale, Handwerkskammer |
| 3 Spezialist | StepStone, LinkedIn, XING, Fachbörsen, Handwerkskammer |
| 4 Experte | LinkedIn, XING, Fachbörsen, Personalberatungen |

Für alle Niveaus: Arbeitgeber-Netzwerk und Jobmessen.

## Kennzahlen

- Integrationsquote (vermittelt + selbstständig / alle)
- Zeit bis zur Vermittlung, Anteil unbefristeter Verträge, Gehalt im Vergleich zum alten Job
- Abschlussquote der Qualifizierungen, Übernahmequote nach Probearbeit
- Verbleib nach 6 Monaten

## Offene fachliche Fragen

- Wie wird die Profillage mit dem Profiling der Agentur für Arbeit abgeglichen?
- Wie wird die Zufriedenheit der Teilnehmenden mit dem neuen Job gemessen?
- Welche Rollen sehen welche Daten (Coach, Leitung, Betriebsrat nur aggregiert)?
- Wie wird die Begleitung bei Existenzgründung abgebildet?
