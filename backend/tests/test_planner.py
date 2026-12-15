"""Unit tests for deterministic planner, constraints, and multimedia validation (T010)."""

from __future__ import annotations

import copy
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import catalog_store
from src.catalog_store import generate_presigned_image_url, has_valid_multimedia, load_catalog
from src.models import ValidationError, parse_create_plan_request
from src.planner import build_deterministic_plan, get_demo_profile_payload


class TestPlanner(unittest.TestCase):
    def test_demo_profile_generates_valid_plan_with_multimedia(self) -> None:
        payload = get_demo_profile_payload()
        req = parse_create_plan_request(payload)
        plan = build_deterministic_plan(req)

        self.assertEqual(plan["duracion_semanas"], 2)
        self.assertEqual(len(plan["semanas"]), 2)
        for semana in plan["semanas"]:
            self.assertEqual(len(semana["sesiones"]), 3)
            for sesion in semana["sesiones"]:
                self.assertLessEqual(sesion["duracion_estimada_min"], 30)
                self.assertGreaterEqual(len(sesion["ejercicios"]), 2)
                for ex in sesion["ejercicios"]:
                    self.assertTrue(ex["imagen_url"].startswith("https://"))
                    self.assertIn("youtube", ex["video_url"])

    def test_frequency_exceeding_available_days_raises_422(self) -> None:
        payload = get_demo_profile_payload()
        payload["perfil"]["dias_disponibles_semana"] = 2
        payload["restricciones_profesionales"]["frecuencia_semanal_objetivo"] = 4

        with self.assertRaises(ValidationError) as ctx:
            parse_create_plan_request(payload)
        self.assertEqual(ctx.exception.status_code, 422)
        self.assertEqual(ctx.exception.error_code, "frequency_exceeds_availability")

    def test_objective_frequency_exceeding_max_raises_422(self) -> None:
        payload = get_demo_profile_payload()
        payload["restricciones_profesionales"]["frecuencia_semanal_objetivo"] = 4
        payload["restricciones_profesionales"]["frecuencia_semanal_maxima"] = 3

        with self.assertRaises(ValidationError) as ctx:
            parse_create_plan_request(payload)
        self.assertEqual(ctx.exception.status_code, 422)

    def test_insufficient_compatible_exercises_raises_422_without_relaxing(self) -> None:
        payload = get_demo_profile_payload()
        payload["restricciones_profesionales"]["tipos_ejercicio_excluidos"] = [
            "fuerza",
            "cardio_resistencia",
            "movilidad",
            "core",
            "funcional",
        ]
        req = parse_create_plan_request(payload)

        with self.assertRaises(ValidationError) as ctx:
            build_deterministic_plan(req)
        self.assertEqual(ctx.exception.status_code, 422)
        self.assertEqual(ctx.exception.error_code, "insufficient_compatible_exercises")

    def test_catalog_rejects_exercise_without_valid_multimedia(self) -> None:
        catalog = load_catalog()
        bad_ex = copy.deepcopy(catalog[0])
        bad_ex["video_url"] = "https://not-youtube.example.com/video"
        self.assertFalse(has_valid_multimedia(bad_ex))

        bad_ex2 = copy.deepcopy(catalog[0])
        bad_ex2["imagen_key"] = ""
        self.assertFalse(has_valid_multimedia(bad_ex2))

    def test_generate_presigned_image_url_uses_regional_s3_endpoint(self) -> None:
        captured: dict[str, object] = {}

        class _FakeS3:
            def generate_presigned_url(self, op, Params, ExpiresIn):
                captured["op"] = op
                captured["Params"] = Params
                captured["ExpiresIn"] = ExpiresIn
                return "https://my-bucket.s3.us-east-2.amazonaws.com/catalog/images/ex.svg?sig=1"

        def _fake_client(service, **kwargs):
            captured["service"] = service
            captured["kwargs"] = kwargs
            return _FakeS3()

        fake_boto3 = SimpleNamespace(client=_fake_client)
        with patch.object(catalog_store, "boto3", fake_boto3), patch.dict(
            os.environ, {"AWS_REGION_NAME": "us-east-2"}
        ):
            url = generate_presigned_image_url(
                "catalog/images/ex-sentadilla-corporal.svg",
                bucket_name="my-bucket",
                expires_in=3600,
            )

        self.assertIn("s3.us-east-2.amazonaws.com", url)
        self.assertEqual(captured["service"], "s3")
        kwargs = captured["kwargs"]
        self.assertEqual(kwargs["region_name"], "us-east-2")
        self.assertEqual(kwargs["endpoint_url"], "https://s3.us-east-2.amazonaws.com")
        self.assertEqual(captured["ExpiresIn"], 3600)


if __name__ == "__main__":
    unittest.main()
