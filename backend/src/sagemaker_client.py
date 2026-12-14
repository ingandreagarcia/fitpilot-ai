"""Amazon SageMaker Serverless client with strict unavailable differentiation (no invented scores)."""

from __future__ import annotations

import logging
import os
from typing import Any

try:
    import boto3
    from botocore.config import Config
except ImportError:  # pragma: no cover
    boto3 = None  # type: ignore[assignment]
    Config = None  # type: ignore[assignment]

from src.models import CreatePlanRequest

logger = logging.getLogger("fitpilot")

TRANSPARENCY_NOTICE = (
    "Estimación experimental y orientativa generada por un modelo entrenado con datos sintéticos. "
    "No representa una probabilidad clínica, calibrada ni científicamente validada."
)
NIVEL_MAP = {"principiante": 0, "intermedio": 1, "avanzado": 2}


def build_feature_csv(req: CreatePlanRequest, plan: dict[str, Any]) -> str:
    """Build the 12-feature headerless CSV row expected by XGBoost."""
    p = req.perfil
    r = req.restricciones_profesionales

    tiene_edad = 1 if p.edad is not None else 0
    edad_norm = round(p.edad / 100.0, 2) if p.edad is not None else 0.32
    nivel_num = NIVEL_MAP[p.nivel_experiencia]
    lugar_casa = 1 if p.lugar_entrenamiento == "casa" else 0
    margen_dias = max(0, p.dias_disponibles_semana - r.frecuencia_semanal_objetivo)

    duraciones = [
        s["duracion_estimada_min"]
        for w in plan.get("semanas", [])
        for s in w.get("sesiones", [])
    ]
    avg_dur = sum(duraciones) / len(duraciones) if duraciones else 20.0
    duracion_efectiva = min(p.tiempo_max_sesion_min, r.duracion_max_sesion_min)
    holgura_tiempo = max(0, round(duracion_efectiva - avg_dur))
    tiene_barrera_tiempo = 1 if "falta_tiempo" in p.barreras_principales else 0

    features = [
        edad_norm,
        tiene_edad,
        nivel_num,
        lugar_casa,
        p.dias_disponibles_semana,
        r.frecuencia_semanal_objetivo,
        margen_dias,
        req.duracion_semanas,
        holgura_tiempo,
        p.motivacion,
        len(p.barreras_principales),
        tiene_barrera_tiempo,
    ]
    return ",".join(str(x) for x in features)


def map_prediction_to_indicator(y_hat: float) -> dict[str, Any]:
    """Clip continuous reg:squarederror output to [0.05, 0.95] as an experimental indicator."""
    clipped = max(0.05, min(0.95, float(y_hat)))
    score = round(clipped * 100)
    if score < 45:
        category = "Baja"
    elif score < 75:
        category = "Media"
    else:
        category = "Alta"

    return {
        "estado": "disponible",
        "indicador_numerico": score,
        "categoria_orientativa": category,
        "origen": "sagemaker_xgboost",
        "aviso_transparencia": TRANSPARENCY_NOTICE,
        "mensaje_estado": None,
    }


def unavailable_estimation(reason: str | None = None) -> dict[str, Any]:
    """Return explicit unavailable estimation without inventing scores."""
    return {
        "estado": "no_disponible",
        "indicador_numerico": None,
        "categoria_orientativa": "No disponible",
        "origen": "no_disponible",
        "aviso_transparencia": TRANSPARENCY_NOTICE,
        "mensaje_estado": reason
        or "La estimación experimental no está disponible temporalmente. Puedes continuar usando tu plan.",
    }


def estimate_adherence(
    req: CreatePlanRequest,
    plan: dict[str, Any],
    runtime_client: Any = None,
) -> dict[str, Any]:
    """Invoke SageMaker Serverless endpoint within 10s budget; never invent scores on failure."""
    endpoint_name = os.environ.get("SAGEMAKER_ENDPOINT_NAME", "").strip()
    if not endpoint_name:
        return unavailable_estimation(
            "El endpoint experimental de SageMaker aún no está configurado."
        )

    region = os.environ.get("AWS_REGION_NAME", os.environ.get("AWS_REGION", "us-east-2"))
    timeout_s = int(os.environ.get("SAGEMAKER_TIMEOUT_SECONDS", "10"))

    if runtime_client is None:
        if boto3 is None:
            return unavailable_estimation()
        cfg = Config(read_timeout=timeout_s, connect_timeout=3, retries={"max_attempts": 1})
        runtime_client = boto3.client("sagemaker-runtime", region_name=region, config=cfg)

    try:
        csv_payload = build_feature_csv(req, plan)
        response = runtime_client.invoke_endpoint(
            EndpointName=endpoint_name,
            ContentType="text/csv",
            Body=csv_payload.encode("utf-8"),
        )
        raw_body = response["Body"].read().decode("utf-8").strip()
        y_hat = float(raw_body.split(",")[0])
        return map_prediction_to_indicator(y_hat)
    except Exception as exc:
        logger.warning("SageMaker unavailable: %s", type(exc).__name__)
        return unavailable_estimation()
