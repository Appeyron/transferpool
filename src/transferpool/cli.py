"""Demo: kompletter Durchlauf über den fiktiven Pool.

Aufruf:
  transferpool-demo [--datum 2026-12-07]
  transferpool-demo --cv data/lebenslaeufe/beispiel_lebenslauf.txt
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from .boersen import boersen_fuer, niveau
from .cv_analyse import analysator
from .daten import lade_arbeitgeber, lade_kurse, lade_stellen, lade_teilnehmer
from .markt import anforderungsprofil, top_kompetenzen
from .matching import beste_stellen
from .netzwerk import passende_arbeitgeber
from .orientierung import auswerten
from .profiling import profiling
from .qualifizierung import plane
from .reporting import kennzahlen


def cv_demo(pfad: Path) -> None:
    a = analysator()
    e = a.analysiere(pfad.read_text(encoding="utf-8"))
    print(f"=== Lebenslaufanalyse ({e.methode}) ===")
    print(f"  Abschluss: {e.abschluss or '-'} | Berufsjahre: {e.berufsjahre or '-'}")
    for k in e.kompetenzen:
        print(f"  {k.name:<26} Niveau {int(k.niveau)}/4")


def main() -> None:
    parser = argparse.ArgumentParser(description="TransferPool Demo-Durchlauf")
    parser.add_argument("--datum", type=date.fromisoformat, default=date.today())
    parser.add_argument("--cv", type=Path, help="Lebenslauf (Textdatei) analysieren")
    args = parser.parse_args()
    if args.cv:
        cv_demo(args.cv)
        return

    pool, stellen, kurse, netzwerk = lade_teilnehmer(), lade_stellen(), lade_kurse(), lade_arbeitgeber()
    profile = anforderungsprofil(stellen)

    print("=== Arbeitsmarkt: meistgefragte Kompetenzen ===")
    for k, n in top_kompetenzen(stellen, 8):
        print(f"  {k:<26} {n} Stellen")

    for tn in pool:
        matches = beste_stellen(tn, stellen, n=3)
        beste = matches[0].score if matches else 0.0
        ergebnis = profiling(tn, beste_passung=beste, heute=args.datum)
        print(f"\n=== {tn.id} {tn.vorname} {tn.nachname} – {tn.letzter_beruf} ===")
        print(f"  Profillage: {ergebnis.profillage.value}  "
              f"(Punkte {ergebnis.punkte}, Restzeit {ergebnis.restmonate} Mon.)")
        for s in ergebnis.staerken:
            print(f"  + {s}")
        for b in ergebnis.handlungsbedarf:
            print(f"  ! {b}")

        o = auswerten(tn.orientierung)
        if tn.orientierung and tn.orientierung.einwilligung:
            print(f"  Orientierung: Werte {', '.join(tn.orientierung.werte)} | "
                  f"No-Gos {', '.join(tn.orientierung.no_gos) or '-'} | Ziel: {tn.orientierung.ziel_in_3_jahren}")
        if o.verweise:
            print(f"  Verweis an Fachstellen: {', '.join(o.verweise)}")
        if o.hinweis:
            print(f"  i {o.hinweis}")

        for m in matches:
            fehlt = f" | fehlt: {', '.join(m.fehlende_kompetenzen)}" if m.fehlende_kompetenzen else ""
            print(f"  → {m.stelle_id} Score {m.score:.2f}{fehlt}")
        for ziel in tn.zielberufe:
            if ziel in profile:
                plan = plane(tn, ziel, profile[ziel], kurse, start=args.datum)
                if plan.kurse:
                    titel = ", ".join(k.titel for k in plan.kurse)
                    frist = "fristgerecht" if plan.fristgerecht else "FRIST PRÜFEN"
                    print(f"  Qualifizierung für {ziel}: {titel} "
                          f"({plan.gesamtwochen} Wo., {plan.gesamtkosten} €, "
                          f"Start bis {plan.spaetester_start}, {frist})")
        print(f"  Niveau {niveau(tn).name.title()} → Börsen: {', '.join(b.name for b in boersen_fuer(tn))}")
        ags = passende_arbeitgeber(tn, netzwerk)
        if ags:
            print(f"  Netzwerk-Direktansprache: {', '.join(a.name for a in ags)}")

    print("\n=== Kennzahlen ===")
    print(kennzahlen(pool, heute=args.datum))


if __name__ == "__main__":
    main()
