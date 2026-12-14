"""Unit tests for Bedrock deterministic validator, diagnostic codes, and fallback (T019)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.bedrock_client import (
    generate_recommendations,
    validate_recommendations_payload,
    validate_recommendations_with_reason,
)
from src.models import parse_create_plan_request
from src.planner import build_deterministic_plan, get_demo_profile_payload


class _FailingBedrock:
    def converse(self, **kwargs):
        raise TimeoutError("Bedrock timeout")


class _FakeValidBedrock:
    def __init__(self, text: str, stop_reason: str = "end_turn") -> None:
        self._text = text
        self._stop_reason = stop_reason
        self.last_kwargs: dict | None = None

    def converse(self, **kwargs):
        self.last_kwargs = kwargs
        return {
            "stopReason": self._stop_reason,
            "output": {"message": {"content": [{"text": self._text}]}},
        }


class TestBedrockValidator(unittest.TestCase):
    def _valid_payload_dict(self) -> dict:
        return {
            "recomendaciones": [
                {
                    "titulo": "Agenda fija semanal",
                    "categoria": "organizacion_horarios",
                    "detalle": "Procurar reservar bloques de 30 minutos por la mañana.",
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

    def test_valid_json_recommendations_pass_including_benign_procurar(self) -> None:
        raw = json.dumps(self._valid_payload_dict(), ensure_ascii=False)
        res, reason = validate_recommendations_with_reason(raw)
        self.assertIsNone(reason)
        self.assertIsNotNone(res)
        self.assertEqual(len(res), 3)

    def test_valid_json_wrapped_in_prose_and_markdown_fences_passes(self) -> None:
        raw = (
            "Aquí tienes las recomendaciones en JSON:\n```json\n"
            + json.dumps(self._valid_payload_dict(), ensure_ascii=False)
            + "\n```\nEspero que te sirvan."
        )
        res = validate_recommendations_payload(raw)
        self.assertIsNotNone(res)
        self.assertEqual(len(res), 3)

    def test_generate_recommendations_accepts_nova_micro_and_uses_900_tokens(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        fake = _FakeValidBedrock(json.dumps(self._valid_payload_dict(), ensure_ascii=False))

        result = generate_recommendations(req, plan, bedrock_client=fake)

        self.assertEqual(result["origen"], "bedrock_nova_micro")
        self.assertEqual(len(result["items"]), 3)
        self.assertEqual(fake.last_kwargs["inferenceConfig"]["maxTokens"], 900)

    def test_rejects_invalid_json_with_reason_code(self) -> None:
        res, reason = validate_recommendations_with_reason('{"recomendaciones": [')
        self.assertIsNone(res)
        self.assertEqual(reason, "invalid_json")

    def test_rejects_invalid_count_with_reason_code(self) -> None:
        too_few = {"recomendaciones": self._valid_payload_dict()["recomendaciones"][:2]}
        res_few, reason_few = validate_recommendations_with_reason(json.dumps(too_few))
        self.assertIsNone(res_few)
        self.assertEqual(reason_few, "invalid_count")

        too_many = {"recomendaciones": self._valid_payload_dict()["recomendaciones"] * 2}
        res_many, reason_many = validate_recommendations_with_reason(json.dumps(too_many))
        self.assertIsNone(res_many)
        self.assertEqual(reason_many, "invalid_count")

    def test_rejects_invalid_length_with_reason_code(self) -> None:
        long_title = self._valid_payload_dict()
        long_title["recomendaciones"][0]["titulo"] = "T" * 81
        res_t, reason_t = validate_recommendations_with_reason(json.dumps(long_title))
        self.assertIsNone(res_t)
        self.assertEqual(reason_t, "invalid_length")

        long_detail = self._valid_payload_dict()
        long_detail["recomendaciones"][0]["detalle"] = "D" * 281
        res_d, reason_d = validate_recommendations_with_reason(json.dumps(long_detail))
        self.assertIsNone(res_d)
        self.assertEqual(reason_d, "invalid_length")

    def test_rejects_invalid_category_with_reason_code(self) -> None:
        bad_cat = self._valid_payload_dict()
        bad_cat["recomendaciones"][0]["categoria"] = "nutricion"
        res, reason = validate_recommendations_with_reason(json.dumps(bad_cat))
        self.assertIsNone(res)
        self.assertEqual(reason, "invalid_category")

    def test_rejects_clinical_or_nutritional_terms_with_reason_code(self) -> None:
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
        res, reason = validate_recommendations_with_reason(raw)
        self.assertIsNone(res)
        self.assertEqual(reason, "forbidden_term")

        curar_raw = json.dumps(
            {
                "recomendaciones": [
                    {
                        "titulo": "Recuperación",
                        "categoria": "constancia",
                        "detalle": "Sirve para curar lesiones de espalda.",
                    },
                    {"titulo": "A", "categoria": "constancia", "detalle": "Detalle válido 1"},
                    {"titulo": "B", "categoria": "constancia", "detalle": "Detalle válido 2"},
                ]
            }
        )
        res_c, reason_c = validate_recommendations_with_reason(curar_raw)
        self.assertIsNone(res_c)
        self.assertEqual(reason_c, "forbidden_term")

    def test_rejects_urls_and_plan_mutations_with_reason_code(self) -> None:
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
        res, reason = validate_recommendations_with_reason(raw)
        self.assertIsNone(res)
        self.assertEqual(reason, "plan_mutation")

    def test_rejected_output_logs_reason_without_pii_and_returns_fallback(self) -> None:
        payload = get_demo_profile_payload()
        payload["perfil"]["edad"] = 47
        payload["restricciones_profesionales"]["observaciones_adicionales"] = "DATO_SENSIBLE_TEST"
        req = parse_create_plan_request(payload)
        plan = build_deterministic_plan(req)
        fake = _FakeValidBedrock('{"recomendaciones": [{"titulo": "Solo uno"}]}', stop_reason="max_tokens")

        with self.assertLogs("fitpilot", level="WARNING") as cm:
            recs = generate_recommendations(req, plan, bedrock_client=fake)

        self.assertEqual(recs["origen"], "respaldo_determinista")
        self.assertTrue(3 <= len(recs["items"]) <= 5)
        joined_logs = "\n".join(cm.output)
        self.assertIn("invalid_count", joined_logs)
        self.assertIn("max_tokens", joined_logs)
        self.assertNotIn("DATO_SENSIBLE_TEST", joined_logs)
        self.assertNotIn("47", joined_logs)

    def test_bedrock_timeout_returns_deterministic_fallback(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        recs = generate_recommendations(req, plan, bedrock_client=_FailingBedrock())
        self.assertEqual(recs["origen"], "respaldo_determinista")
        self.assertTrue(3 <= len(recs["items"]) <= 5)


if __name__ == "__main__":
    unittest.main()
