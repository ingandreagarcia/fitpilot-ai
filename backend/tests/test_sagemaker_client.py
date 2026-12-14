"""Unit tests for SageMaker client, clipping, and unavailable differentiation (T020)."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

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

    def invoke_endpoint(self, **kwargs):
        return {"Body": _FakeBody(self._value)}


class _FailingSageMaker:
    def invoke_endpoint(self, **kwargs):
        raise TimeoutError("SageMaker timeout")


class TestSageMakerClient(unittest.TestCase):
    def test_feature_csv_has_12_numeric_fields(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        csv_row = build_feature_csv(req, plan)
        parts = csv_row.split(",")
        self.assertEqual(len(parts), 12)
        for p in parts:
            float(p)

    def test_clipping_and_categories(self) -> None:
        low = map_prediction_to_indicator(-0.2)
        self.assertEqual(low["estado"], "disponible")
        self.assertEqual(low["indicador_numerico"], 5)
        self.assertEqual(low["categoria_orientativa"], "Baja")

        mid = map_prediction_to_indicator(0.62)
        self.assertEqual(mid["indicador_numerico"], 62)
        self.assertEqual(mid["categoria_orientativa"], "Media")

        high = map_prediction_to_indicator(1.15)
        self.assertEqual(high["indicador_numerico"], 95)
        self.assertEqual(high["categoria_orientativa"], "Alta")

    def test_available_estimation_from_sagemaker(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        prev = os.environ.get("SAGEMAKER_ENDPOINT_NAME")
        os.environ["SAGEMAKER_ENDPOINT_NAME"] = "fitpilot-adherence-mvp"
        try:
            res = estimate_adherence(req, plan, runtime_client=_FakeSageMaker("0.78"))
            self.assertEqual(res["estado"], "disponible")
            self.assertEqual(res["origen"], "sagemaker_xgboost")
            self.assertEqual(res["indicador_numerico"], 78)
            self.assertEqual(res["categoria_orientativa"], "Alta")
        finally:
            if prev is None:
                os.environ.pop("SAGEMAKER_ENDPOINT_NAME", None)
            else:
                os.environ["SAGEMAKER_ENDPOINT_NAME"] = prev

    def test_unavailable_estimation_never_invents_score(self) -> None:
        req = parse_create_plan_request(get_demo_profile_payload())
        plan = build_deterministic_plan(req)
        prev = os.environ.get("SAGEMAKER_ENDPOINT_NAME")
        os.environ["SAGEMAKER_ENDPOINT_NAME"] = "fitpilot-adherence-mvp"
        try:
            res = estimate_adherence(req, plan, runtime_client=_FailingSageMaker())
            self.assertEqual(res["estado"], "no_disponible")
            self.assertEqual(res["origen"], "no_disponible")
            self.assertIsNone(res["indicador_numerico"])
            self.assertEqual(res["categoria_orientativa"], "No disponible")
        finally:
            if prev is None:
                os.environ.pop("SAGEMAKER_ENDPOINT_NAME", None)
            else:
                os.environ["SAGEMAKER_ENDPOINT_NAME"] = prev


if __name__ == "__main__":
    unittest.main()
