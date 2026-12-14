"""Unit tests for SageMaker client, feature parity, clipping, retries, and unavailable differentiation (T020/T023)."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.models import parse_create_plan_request
from src.planner import build_deterministic_plan, get_demo_profile_payload
from src.sagemaker_client import (
    build_feature_csv,
    estimate_adherence,
    map_prediction_to_indicator,
)


class _FakeBody:
    def __init__(self, text: str) -> None:
        self._text = text

    def read(self) -> bytes:
        return self._text.encode("utf-8")


class _FakeSageMaker:
    def __init__(self, value: str) -> None:
        self._value = value
        self.calls: list[dict[str, Any]] = []

    def invoke_endpoint(self, **kwargs):
        self.calls.append(kwargs)
        return {"Body": _FakeBody(self._value)}


class _FailingSageMaker:
    def __init__(self, exc_factory) -> None:
        self._exc_factory = exc_factory
        self.calls = 0

    def invoke_endpoint(self, **kwargs):
        self.calls += 1
        raise self._exc_factory()


class _FlakyModelErrorThenSuccessSageMaker:
    def __init__(self, value: str) -> None:
        self._value = value
        self.calls = 0

    def invoke_endpoint(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            raise _make_model_error()
        return {"Body": _FakeBody(self._value)}


class ModelError(Exception):
    """Test double mimicking botocore SageMaker ModelError."""

    def __init__(self, message: str, response: dict[str, Any]) -> None:
        super().__init__(message)
        self.response = response


def _make_model_error() -> ModelError:
    return ModelError(
        "An error occurred (ModelError) when calling the InvokeEndpoint operation",
        {
            "Error": {"Code": "ModelError"},
            "ResponseMetadata": {"HTTPStatusCode": 424},
            "OriginalStatusCode": 502,
        },
    )


class TestSageMakerClient(unittest.TestCase):
    def test_feature_csv_matches_training_order_and_imputation(self) -> None:
        payload = get_demo_profile_payload()
        req = parse_create_plan_request(payload)
        plan = build_deterministic_plan(req)
        csv_row = build_feature_csv(req, plan)
        parts = csv_row.split(",")
        self.assertEqual(len(parts), 12)

        duraciones = [
            s["duracion_estimada_min"] for w in plan["semanas"] for s in w["sesiones"]
        ]
        expected_holgura = max(0, round(30 - (sum(duraciones) / len(duraciones))))
        expected_demo = [
            "0.32",
            "1",
            "0",
            "1",
            "4",
            "3",
            "1",
            "2",
            str(expected_holgura),
            "7",
            "2",
            "1",
        ]
        self.assertEqual(parts, expected_demo)

        no_age_payload = {
            "duracion_semanas": 4,
            "perfil": {
                "edad": None,
                "nivel_experiencia": "avanzado",
                "objetivo": "fuerza",
                "lugar_entrenamiento": "gimnasio",
                "dias_disponibles_semana": 5,
                "tiempo_max_sesion_min": 45,
                "equipamiento_disponible": ["mancuernas", "barra", "maquina"],
                "motivacion": 9,
                "barreras_principales": ["desmotivacion"],
            },
            "restricciones_profesionales": {
                "frecuencia_semanal_objetivo": 3,
                "frecuencia_semanal_maxima": 4,
                "duracion_max_sesion_min": 45,
                "tipos_ejercicio_permitidos": [],
                "tipos_ejercicio_excluidos": [],
                "observaciones_adicionales": "Sin datos sensibles",
            },
        }
        req2 = parse_create_plan_request(no_age_payload)
        plan2 = build_deterministic_plan(req2)
        parts2 = build_feature_csv(req2, plan2).split(",")
        self.assertEqual(len(parts2), 12)
        self.assertEqual(parts2[:8], ["0.32", "0", "2", "0", "5", "3", "2", "4"])
        self.assertEqual(parts2[9:], ["9", "1", "0"])

    def test_clipping_boundaries_and_non_finite_rejection(self) -> None:
        cases = [
            (-0.2, 5, "Baja"),
            (0.05, 5, "Baja"),
            (0.44, 44, "Baja"),
            (0.45, 45, "Media"),
            (0.74, 74, "Media"),
            (0.75, 75, "Alta"),
            (0.95, 95, "Alta"),
            (1.15, 95, "Alta"),
        ]
        for y_hat, expected_score, expected_cat in cases:
            res = map_prediction_to_indicator(y_hat)
            self.assertEqual(res["estado"], "disponible")
            self.assertEqual(res["indicador_numerico"], expected_score)
            self.assertEqual(res["categoria_orientativa"], expected_cat)
            self.assertEqual(res["origen"], "sagemaker_xgboost")

        for non_finite in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(ValueError):
                map_prediction_to_indicator(non_finite)

    def test_available_estimation_verifies_endpoint_call_and_multiline_csv(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        expected_body = build_feature_csv(req, plan).encode("utf-8")
        prev = os.environ.get("SAGEMAKER_ENDPOINT_NAME")
        os.environ["SAGEMAKER_ENDPOINT_NAME"] = "fitpilot-adherence-mvp"
        try:
            client1 = _FakeSageMaker("0.78")
            res1 = estimate_adherence(req, plan, runtime_client=client1)
            self.assertEqual(res1["estado"], "disponible")
            self.assertEqual(res1["origen"], "sagemaker_xgboost")
            self.assertEqual(res1["indicador_numerico"], 78)
            self.assertEqual(res1["categoria_orientativa"], "Alta")
            self.assertEqual(len(client1.calls), 1)
            self.assertEqual(client1.calls[0]["EndpointName"], "fitpilot-adherence-mvp")
            self.assertEqual(client1.calls[0]["ContentType"], "text/csv")
            self.assertEqual(client1.calls[0]["Body"], expected_body)

            client2 = _FakeSageMaker("0.601234,0.398766\n")
            res2 = estimate_adherence(req, plan, runtime_client=client2)
            self.assertEqual(res2["indicador_numerico"], 60)
            self.assertEqual(res2["categoria_orientativa"], "Media")
        finally:
            if prev is None:
                os.environ.pop("SAGEMAKER_ENDPOINT_NAME", None)
            else:
                os.environ["SAGEMAKER_ENDPOINT_NAME"] = prev

    def test_missing_endpoint_env_returns_unavailable(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        prev = os.environ.get("SAGEMAKER_ENDPOINT_NAME")
        os.environ["SAGEMAKER_ENDPOINT_NAME"] = ""
        try:
            res = estimate_adherence(req, plan, runtime_client=_FakeSageMaker("0.8"))
            self.assertEqual(res["estado"], "no_disponible")
            self.assertEqual(res["origen"], "no_disponible")
            self.assertIsNone(res["indicador_numerico"])
        finally:
            if prev is None:
                os.environ.pop("SAGEMAKER_ENDPOINT_NAME", None)
            else:
                os.environ["SAGEMAKER_ENDPOINT_NAME"] = prev

    def test_unexpected_responses_return_unavailable_never_invent_score(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        prev = os.environ.get("SAGEMAKER_ENDPOINT_NAME")
        os.environ["SAGEMAKER_ENDPOINT_NAME"] = "fitpilot-adherence-mvp"
        try:
            for bad_payload in ("", "   ", "not-a-number", "NaN", "inf", "-inf"):
                res = estimate_adherence(req, plan, runtime_client=_FakeSageMaker(bad_payload))
                self.assertEqual(res["estado"], "no_disponible")
                self.assertEqual(res["origen"], "no_disponible")
                self.assertIsNone(res["indicador_numerico"])
                self.assertEqual(res["categoria_orientativa"], "No disponible")
        finally:
            if prev is None:
                os.environ.pop("SAGEMAKER_ENDPOINT_NAME", None)
            else:
                os.environ["SAGEMAKER_ENDPOINT_NAME"] = prev

    def test_timeout_is_not_retried_and_returns_unavailable(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        prev = os.environ.get("SAGEMAKER_ENDPOINT_NAME")
        os.environ["SAGEMAKER_ENDPOINT_NAME"] = "fitpilot-adherence-mvp"
        failing = _FailingSageMaker(lambda: TimeoutError("SageMaker timeout"))
        try:
            res = estimate_adherence(req, plan, runtime_client=failing)
            self.assertEqual(failing.calls, 1)
            self.assertEqual(res["estado"], "no_disponible")
            self.assertEqual(res["origen"], "no_disponible")
            self.assertIsNone(res["indicador_numerico"])
            self.assertEqual(res["categoria_orientativa"], "No disponible")
        finally:
            if prev is None:
                os.environ.pop("SAGEMAKER_ENDPOINT_NAME", None)
            else:
                os.environ["SAGEMAKER_ENDPOINT_NAME"] = prev

    def test_transient_model_error_retries_once_and_recovers(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        prev = os.environ.get("SAGEMAKER_ENDPOINT_NAME")
        os.environ["SAGEMAKER_ENDPOINT_NAME"] = "fitpilot-adherence-mvp"
        flaky = _FlakyModelErrorThenSuccessSageMaker("0.60")
        try:
            with self.assertLogs("fitpilot", level="WARNING") as cm:
                res = estimate_adherence(req, plan, runtime_client=flaky)
            self.assertEqual(flaky.calls, 2)
            self.assertEqual(res["estado"], "disponible")
            self.assertEqual(res["origen"], "sagemaker_xgboost")
            self.assertEqual(res["indicador_numerico"], 60)
            self.assertEqual(res["categoria_orientativa"], "Media")
            self.assertTrue(any("sagemaker_retry" in msg for msg in cm.output))
        finally:
            if prev is None:
                os.environ.pop("SAGEMAKER_ENDPOINT_NAME", None)
            else:
                os.environ["SAGEMAKER_ENDPOINT_NAME"] = prev

    def test_persistent_model_error_returns_unavailable_and_logs_without_pii(self) -> None:
        payload = get_demo_profile_payload()
        payload["restricciones_profesionales"]["observaciones_adicionales"] = "Paciente Juan Perez secreto"
        req = parse_create_plan_request(payload)
        plan = build_deterministic_plan(req)
        prev = os.environ.get("SAGEMAKER_ENDPOINT_NAME")
        os.environ["SAGEMAKER_ENDPOINT_NAME"] = "fitpilot-adherence-mvp"
        failing = _FailingSageMaker(_make_model_error)
        try:
            with self.assertLogs("fitpilot", level="WARNING") as cm:
                res = estimate_adherence(req, plan, runtime_client=failing)
            self.assertEqual(failing.calls, 2)
            self.assertEqual(res["estado"], "no_disponible")
            self.assertEqual(res["origen"], "no_disponible")
            self.assertIsNone(res["indicador_numerico"])
            joined = "\n".join(cm.output)
            self.assertIn("ModelError", joined)
            self.assertIn("424", joined)
            self.assertIn("502", joined)
            self.assertNotIn("Juan Perez", joined)
            self.assertNotIn("secreto", joined)
        finally:
            if prev is None:
                os.environ.pop("SAGEMAKER_ENDPOINT_NAME", None)
            else:
                os.environ["SAGEMAKER_ENDPOINT_NAME"] = prev


if __name__ == "__main__":
    unittest.main()
