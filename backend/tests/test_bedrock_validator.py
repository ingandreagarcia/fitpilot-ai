"""Unit tests for Bedrock deterministic validator and fallback (T019)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.bedrock_client import (
    deterministic_fallback_recommendations,
    generate_recommendations,
    validate_recommendations_payload,
)
from src.models import parse_create_plan_request
from src.planner import build_deterministic_plan, get_demo_profile_payload


class _FailingBedrock:
    def converse(self, **kwargs):
        raise TimeoutError("Bedrock timeout")


class TestBedrockValidator(unittest.TestCase):
    def test_valid_json_recommendations_pass(self) -> None:
        raw = json.dumps(
            {
                "recomendaciones": [
                    {
                        "titulo": "Agenda fija",
                        "categoria": "organizacion_horarios",
                        "detalle": "Bloquea 30 minutos por la mañana.",
                    },
                    {
                        "titulo": "Prepara tu espacio",
                        "categoria": "manejo_barreras",
                        "detalle": "Deja la colchoneta lista la noche anterior.",
                    },
                    {
                        "titulo": "Constancia semanal",
                        "categoria": "constancia",
                        "detalle": "Prioriza completar las sesiones programadas.",
                    },
                ]
            }
        )
        res = validate_recommendations_payload(raw)
        self.assertIsNotNone(res)
        self.assertEqual(len(res), 3)

    def test_rejects_clinical_or_nutritional_terms(self) -> None:
        raw = json.dumps(
            {
                "recomendaciones": [
                    {
                        "titulo": "Ajuste de dieta",
                        "categoria": "constancia",
                        "detalle": "Consume más proteína y reduce calorías.",
                    },
                    {"titulo": "A", "categoria": "constancia", "detalle": "Detalle válido 1"},
                    {"titulo": "B", "categoria": "constancia", "detalle": "Detalle válido 2"},
                ]
            }
        )
        self.assertIsNone(validate_recommendations_payload(raw))

    def test_rejects_urls_and_plan_mutations(self) -> None:
        raw = json.dumps(
            {
                "recomendaciones": [
                    {
                        "titulo": "Mira este enlace",
                        "categoria": "constancia",
                        "detalle": "Visita https://example.com y cambia la frecuencia a 6 días.",
                    },
                    {"titulo": "A", "categoria": "constancia", "detalle": "Detalle válido 1"},
                    {"titulo": "B", "categoria": "constancia", "detalle": "Detalle válido 2"},
                ]
            }
        )
        self.assertIsNone(validate_recommendations_payload(raw))

    def test_bedrock_timeout_returns_deterministic_fallback(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        recs = generate_recommendations(req, plan, bedrock_client=_FailingBedrock())
        self.assertEqual(recs["origen"], "respaldo_determinista")
        self.assertTrue(3 <= len(recs["items"]) <= 5)


if __name__ == "__main__":
    unittest.main()
