"""Reproducible synthetic dataset generator (2,500 rows, seed=42, binary target {0, 1})."""

from __future__ import annotations

import argparse
import csv
import math
import random
from pathlib import Path


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def generate_dataset(output_path: Path, n_rows: int = 2500, seed: int = 42) -> None:
    rng = random.Random(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        for _ in range(n_rows):
            tiene_edad = 1 if rng.random() > 0.2 else 0
            edad_norm = round(rng.randint(18, 65) / 100.0, 2) if tiene_edad else 0.32
            nivel_num = rng.choices([0, 1, 2], weights=[0.5, 0.35, 0.15])[0]
            lugar_casa = 1 if rng.random() < 0.65 else 0
            dias_disponibles = rng.randint(2, 7)
            frecuencia_objetivo = rng.randint(1, dias_disponibles)
            margen_dias = dias_disponibles - frecuencia_objetivo
            duracion_semanas = rng.randint(1, 4)
            holgura_tiempo_min = rng.randint(0, 25)
            motivacion = rng.randint(2, 10)
            num_barreras = rng.randint(1, 4)
            tiene_barrera_tiempo = 1 if rng.random() < 0.55 else 0

            # Transparent domain heuristic + stochastic noise -> binary {0, 1}
            logit = (
                -1.1
                + 0.32 * motivacion
                + 0.25 * margen_dias
                + 0.05 * holgura_tiempo_min
                - 0.45 * num_barreras
                - 0.35 * tiene_barrera_tiempo
                - 0.12 * duracion_semanas
                + rng.gauss(0.0, 0.6)
            )
            target = 1 if rng.random() < _sigmoid(logit) else 0

            # XGBoost built-in format: target first, then 12 numeric features (no header)
            writer.writerow(
                [
                    target,
                    edad_norm,
                    tiene_edad,
                    nivel_num,
                    lugar_casa,
                    dias_disponibles,
                    frecuencia_objetivo,
                    margen_dias,
                    duracion_semanas,
                    holgura_tiempo_min,
                    motivacion,
                    num_barreras,
                    tiene_barrera_tiempo,
                ]
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("ml/synthetic_data.csv"))
    parser.add_argument("--rows", type=int, default=2500)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate_dataset(args.output, n_rows=args.rows, seed=args.seed)
    print(f"Generated {args.rows} synthetic rows at {args.output}")
