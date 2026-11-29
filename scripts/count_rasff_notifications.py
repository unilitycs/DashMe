#!/usr/bin/env python3
"""Conta le notifiche distinte presenti nel dataset RASFF (RASFF_window.csv)."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV_PATH = REPO_ROOT / "data" / "raw" / "RASFF_window.csv"
DEFAULT_REF_COLUMN = "reference"


def find_float_collisions(references: Iterable[str]) -> dict[str, list[str]]:
    """Individua riferimenti testuali distinti che collidono se convertiti in float."""
    by_float: dict[float, list[str]] = defaultdict(list)
    for ref in references:
        try:
            numeric_val = float(ref)
        except ValueError:
            continue
        by_float[numeric_val].append(ref)

    return {
        str(num): sorted(refs)
        for num, refs in by_float.items()
        if len(refs) > 1
    }


def analyze_rasff_csv(
    csv_path: Path,
    ref_column: str = DEFAULT_REF_COLUMN,
) -> dict[str, Any]:
    """Analizza il file CSV RASFF e restituisce i conteggi delle notifiche."""
    if not csv_path.is_file():
        raise FileNotFoundError(f"File CSV non trovato: {csv_path}")

    ref_counts: Counter[str] = Counter()
    total_rows = 0
    empty_ref_rows = 0
    malformed_rows: list[int] = []

    # Il file sorgente usa '\"' per l'escape delle virgolette interne in `subject`.
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, escapechar="\\")
        if not reader.fieldnames or ref_column not in reader.fieldnames:
            raise ValueError(
                f"Colonna '{ref_column}' non trovata. Colonne presenti: {reader.fieldnames}"
            )

        for line_num, row in enumerate(reader, start=2):
            total_rows += 1
            if None in row or any(value is None for value in row.values()):
                malformed_rows.append(line_num)

            raw_ref = row.get(ref_column)
            ref = raw_ref.strip() if isinstance(raw_ref, str) else ""
            if not ref:
                empty_ref_rows += 1
                continue

            ref_counts[ref] += 1

    duplicates = {ref: count for ref, count in ref_counts.items() if count > 1}
    float_collisions = find_float_collisions(ref_counts.keys())

    return {
        "file": str(csv_path),
        "reference_column": ref_column,
        "total_rows": total_rows,
        "distinct_notifications": len(ref_counts),
        "empty_reference_rows": empty_ref_rows,
        "duplicate_references": duplicates,
        "malformed_rows": malformed_rows,
        "float_collisions": float_collisions,
    }


def format_report(stats: dict[str, Any]) -> str:
    """Formatta il riepilogo testuale dei risultati."""
    lines = [
        f"File analizzato: {stats['file']}",
        f"Colonna identificativa: {stats['reference_column']}",
        f"Righe dati totali: {stats['total_rows']}",
        f"Notifiche distinte (stringa): {stats['distinct_notifications']}",
        f"Righe con '{stats['reference_column']}' vuoto/mancante: {stats['empty_reference_rows']}",
        f"Riferimenti duplicati: {len(stats['duplicate_references'])}",
        f"Righe con colonne anomale: {len(stats['malformed_rows'])}",
    ]

    collisions = stats["float_collisions"]
    if collisions:
        lines.append(
            "Attenzione — collisioni se interpretato come float (es. 2025.10210 == 2025.1021):"
        )
        for num, refs in collisions.items():
            lines.append(f"  - {num}: {', '.join(refs)}")
        distinct_as_float = stats["distinct_notifications"] - sum(
            len(refs) - 1 for refs in collisions.values()
        )
        lines.append(f"Notifiche distinte se convertite in float: {distinct_as_float}")

    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Analizza gli argomenti da riga di comando."""
    parser = argparse.ArgumentParser(
        description="Conta le notifiche distinte in RASFF_window.csv."
    )
    parser.add_argument(
        "-i",
        "--input",
        type=Path,
        default=DEFAULT_CSV_PATH,
        help=f"Percorso del file CSV (default: {DEFAULT_CSV_PATH})",
    )
    parser.add_argument(
        "-c",
        "--column",
        default=DEFAULT_REF_COLUMN,
        help=f"Nome della colonna identificativa (default: {DEFAULT_REF_COLUMN})",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Stampa il risultato in formato JSON.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point CLI."""
    args = parse_args(argv)
    try:
        stats = analyze_rasff_csv(args.input.resolve(), ref_column=args.column)
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"Errore: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    else:
        print(format_report(stats))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
