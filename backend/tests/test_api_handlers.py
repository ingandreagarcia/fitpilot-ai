"""API handler contract tests for /health, /demo-profile, and POST /plans (T011)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.handler import lambda_handler
from src.planner import get_demo_profile_payload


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


if __name__ == "__main__":
    unittest.main()
