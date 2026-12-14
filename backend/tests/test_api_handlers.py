"""API handler contract and parallel AI orchestrator tests for /health, /demo-profile, and POST /plans (T011/T023)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.handler import lambda_handler
from src.planner import get_demo_profile_payload
from src.sagemaker_client import map_prediction_to_indicator


def _sample_bedrock_ok() -> dict:
    return {
        "origen": "bedrock_nova_micro",
        "items": [
            {
                "titulo": "Agenda fija de inicio",
                "categoria": "organizacion_horarios",
                "detalle": "Bloquea tus sesiones en el calendario los lunes, miércoles y viernes.",
            },
            {
                "titulo": "Prepara el espacio antes",
                "categoria": "manejo_barreras",
                "detalle": "Deja la colchoneta lista diez minutos antes de comenzar.",
            },
            {
                "titulo": "Registro semanal sencillo",
                "categoria": "constancia",
                "detalle": "Marca cada sesión terminada para reforzar el hábito de entrenamiento.",
            },
        ],
    }


class TestApiHandlers(unittest.TestCase):
    def test_health_endpoint(self) -> None:
        resp = lambda_handler(
            {"requestContext": {"http": {"method": "GET", "path": "/health"}}}, None
        )
        self.assertEqual(resp["statusCode"], 200)
        body = json.loads(resp["body"])
        self.assertEqual(body["status"], "ok")
        self.assertTrue(body["catalog_loaded"])

    def test_demo_profile_endpoint(self) -> None:
        resp = lambda_handler(
            {"requestContext": {"http": {"method": "GET", "path": "/demo-profile"}}}, None
        )
        self.assertEqual(resp["statusCode"], 200)
        body = json.loads(resp["body"])
        self.assertIn("perfil", body)
        self.assertIn("restricciones_profesionales", body)

    def test_post_plans_success(self) -> None:
        payload = get_demo_profile_payload()
        resp = lambda_handler(
            {
                "requestContext": {"http": {"method": "POST", "path": "/plans"}},
                "body": json.dumps(payload),
            },
            None,
        )
        self.assertEqual(resp["statusCode"], 200)
        body = json.loads(resp["body"])
        self.assertEqual(body["duracion_semanas"], 2)
        self.assertIn("semanas", body)

    def test_post_plans_invalid_json_returns_400(self) -> None:
        resp = lambda_handler(
            {
                "requestContext": {"http": {"method": "POST", "path": "/plans"}},
                "body": "{invalid",
            },
            None,
        )
        self.assertEqual(resp["statusCode"], 400)

    def test_post_plans_constraint_conflict_returns_422(self) -> None:
        payload = get_demo_profile_payload()
        payload["perfil"]["dias_disponibles_semana"] = 1
        payload["restricciones_profesionales"]["frecuencia_semanal_objetivo"] = 3
        resp = lambda_handler(
            {
                "requestContext": {"http": {"method": "POST", "path": "/plans"}},
                "body": json.dumps(payload),
            },
            None,
        )
        self.assertEqual(resp["statusCode"], 422)

    def test_post_plans_with_sagemaker_and_bedrock_available(self) -> None:
        payload = get_demo_profile_payload()
        with (
            patch("src.handler.estimate_adherence", return_value=map_prediction_to_indicator(0.60)),
            patch("src.handler.generate_recommendations", return_value=_sample_bedrock_ok()),
        ):
            resp = lambda_handler(
                {
                    "requestContext": {"http": {"method": "POST", "path": "/plans"}},
                    "body": json.dumps(payload),
                },
                None,
            )
        self.assertEqual(resp["statusCode"], 200)
        body = json.loads(resp["body"])
        self.assertEqual(len(body["semanas"]), 2)
        self.assertEqual(body["estimacion_adherencia"]["estado"], "disponible")
        self.assertEqual(body["estimacion_adherencia"]["origen"], "sagemaker_xgboost")
        self.assertEqual(body["estimacion_adherencia"]["indicador_numerico"], 60)
        self.assertEqual(body["recomendaciones"]["origen"], "bedrock_nova_micro")
        self.assertTrue(3 <= len(body["recomendaciones"]["items"]) <= 5)

    def test_post_plans_sagemaker_failure_preserves_bedrock_and_plan(self) -> None:
        payload = get_demo_profile_payload()
        with (
            patch("src.handler.estimate_adherence", side_effect=RuntimeError("SageMaker boom")),
            patch("src.handler.generate_recommendations", return_value=_sample_bedrock_ok()),
        ):
            resp = lambda_handler(
                {
                    "requestContext": {"http": {"method": "POST", "path": "/plans"}},
                    "body": json.dumps(payload),
                },
                None,
            )
        self.assertEqual(resp["statusCode"], 200)
        body = json.loads(resp["body"])
        self.assertEqual(len(body["semanas"]), 2)
        self.assertEqual(body["estimacion_adherencia"]["estado"], "no_disponible")
        self.assertEqual(body["estimacion_adherencia"]["origen"], "no_disponible")
        self.assertIsNone(body["estimacion_adherencia"]["indicador_numerico"])
        self.assertEqual(body["recomendaciones"]["origen"], "bedrock_nova_micro")

    def test_post_plans_bedrock_failure_preserves_sagemaker_and_plan(self) -> None:
        payload = get_demo_profile_payload()
        with (
            patch("src.handler.estimate_adherence", return_value=map_prediction_to_indicator(0.76)),
            patch("src.handler.generate_recommendations", side_effect=TimeoutError("Bedrock timeout")),
        ):
            resp = lambda_handler(
                {
                    "requestContext": {"http": {"method": "POST", "path": "/plans"}},
                    "body": json.dumps(payload),
                },
                None,
            )
        self.assertEqual(resp["statusCode"], 200)
        body = json.loads(resp["body"])
        self.assertEqual(len(body["semanas"]), 2)
        self.assertEqual(body["estimacion_adherencia"]["estado"], "disponible")
        self.assertEqual(body["estimacion_adherencia"]["origen"], "sagemaker_xgboost")
        self.assertEqual(body["estimacion_adherencia"]["indicador_numerico"], 76)
        self.assertEqual(body["recomendaciones"]["origen"], "respaldo_determinista")
        self.assertTrue(3 <= len(body["recomendaciones"]["items"]) <= 5)


if __name__ == "__main__":
    unittest.main()
