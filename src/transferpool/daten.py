"""Laden der (fiktiven) Beispieldaten aus JSON. In Produktion: Datenbank mit Zugriffskontrolle."""

from __future__ import annotations

import json
from pathlib import Path

from .models import Kurs, Stelle, Teilnehmer
from .netzwerk import Arbeitgeber

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _lade(name: str, data_dir: Path | None = None) -> list[dict]:
    pfad = (data_dir or DATA_DIR) / name
    return json.loads(pfad.read_text(encoding="utf-8"))


def lade_teilnehmer(data_dir: Path | None = None) -> list[Teilnehmer]:
    return [Teilnehmer(**d) for d in _lade("teilnehmer.json", data_dir)]


def lade_stellen(data_dir: Path | None = None) -> list[Stelle]:
    return [Stelle(**d) for d in _lade("stellen.json", data_dir)]


def lade_kurse(data_dir: Path | None = None) -> list[Kurs]:
    return [Kurs(**d) for d in _lade("kurse.json", data_dir)]


def lade_arbeitgeber(data_dir: Path | None = None) -> list[Arbeitgeber]:
    return [Arbeitgeber(**d) for d in _lade("arbeitgeber.json", data_dir)]
