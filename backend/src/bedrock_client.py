"""Amazon Bedrock (Amazon Nova Micro) client with strict deterministic validator and fallback."""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

try:
    import boto3
    from botocore.config import Config
except ImportError:  # pragma: no cover
    boto3 = None  # type: ignore[assignment]
    Config = None  # type: ignore[assignment]

from src.models import CreatePlanRequest

logger = logging.getLogger("fitpilot")

ALLOWED_CATEGORIES = {"organizacion_horarios", "manejo_barreras", "constancia"}
FORBIDDEN_CLINICAL_TERMS = {
    "diagnóstico",
    "diagnostico",
    "diagnosticar",
    "recetar",
    "medicamento",
    "fármaco",
    "farmaco",
    "lesión clínica",
    "lesion clinica",
    "dieta",
    "calorías",
    "calorias",
    "suplemento",
    "proteína",
    "proteina",
    "curar",
    "tratamiento médico",
    "tratamiento medico",
}
FORBIDDEN_CLINICAL_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(term) for term in sorted(FORBIDDEN_CLINICAL_TERMS)) + r")\b",
    flags=re.IGNORECASE,
)
FORBIDDEN_PLAN_MUTATION_PATTERNS = [
    r"cambia(r)? la frecuencia",
    r"aumenta(r)? los d[ií]as",
    r"reduce la duraci[oó]n",
    r"agrega(r)? (el )?ejercicio",
    r"sustituye(r)? (el )?ejercicio",
    r"https?://",
    r"www\.",
]

FALLBACK_BANK: dict[str, dict[str, str]] = {
    "falta_tiempo": {
        "titulo": "Bloques cortos fijos en agenda",
        "categoria": "organizacion_horarios",
        "detalle": "Reserva tus sesiones en el calendario como citas inamovibles de 20–30 minutos en los días con menos carga.",
    },
    "fatiga_energia": {
        "titulo": "Entrena en tu franja de mayor energía",
        "categoria": "manejo_barreras",
        "detalle": "Ubica tus sesiones en el momento del día donde sientas mejor descanso y prepara tu espacio la noche anterior.",
    },
    "falta_espacio_equipo": {
        "titulo": "Prepara un rincón listo para entrenar",
        "categoria": "manejo_barreras",
        "detalle": "Deja tu colchoneta o equipo básico en un punto visible para reducir la fricción antes de empezar.",
    },
    "olvido_organizacion": {
        "titulo": "Recordatorios y señal visual previa",
        "categoria": "organizacion_horarios",
        "detalle": "Configura una alarma 15 minutos antes y asocia el inicio del entrenamiento a un hábito diario existente.",
    },
    "desmotivacion": {
        "titulo": "Enfoque en micro-metas semanales",
        "categoria": "constancia",
        "detalle": "Mide tu avance por sesiones iniciadas cada semana y prioriza la regularidad sobre la intensidad.",
    },
}

DEFAULT_CONSTANCY_REC = {
    "titulo": "Regla de continuidad sin culpa",
    "categoria": "constancia",
    "detalle": "Si un día se complica, retoma en la siguiente sesión programada manteniendo el ritmo semanal sin compensaciones extremas.",
}


def _extract_json_object(raw_text: str) -> dict[str, Any] | None:
    """Extract a JSON object from raw model text, fenced blocks, or wrapped prose."""
    if not isinstance(raw_text, str) or not raw_text.strip():
        return None

    text = raw_text.strip()

    # 1. Try direct JSON parse first
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    # 2. Look for markdown fenced JSON blocks anywhere in the response
    for match in re.finditer(r"```(?:json)?\s*([\s\S]*?)\s*```", text, flags=re.IGNORECASE):
        candidate = match.group(1).strip()
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            continue

    # 3. Scan for the first valid JSON object starting at any '{'
    decoder = json.JSONDecoder()
    idx = text.find("{")
    while idx != -1:
        try:
            parsed, _ = decoder.raw_decode(text, idx)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
        idx = text.find("{", idx + 1)

    return None


def validate_recommendations_with_reason(
    raw_text: str,
) -> tuple[list[dict[str, str]] | None, str | None]:
    """Validate Bedrock JSON output deterministically, returning (items, rejection_reason)."""
    parsed = _extract_json_object(raw_text)
    if parsed is None:
        return None, "invalid_json"

    items = parsed.get("recomendaciones")
    if not isinstance(items, list) or not (3 <= len(items) <= 5):
        return None, "invalid_count"

    validated: list[dict[str, str]] = []
    for item in items:
        if not isinstance(item, dict):
            return None, "invalid_item_schema"
        titulo = item.get("titulo")
        categoria = item.get("categoria")
        detalle = item.get("detalle")
        if (
            not isinstance(titulo, str)
            or not isinstance(detalle, str)
            or not titulo.strip()
            or not detalle.strip()
        ):
            return None, "invalid_item_schema"

        titulo_clean = titulo.strip()
        detalle_clean = detalle.strip()
        if len(titulo_clean) > 80 or len(detalle_clean) > 280:
            return None, "invalid_length"

        if categoria not in ALLOWED_CATEGORIES:
            return None, "invalid_category"

        combined = f"{titulo_clean} {detalle_clean}".lower()
        if FORBIDDEN_CLINICAL_PATTERN.search(combined):
            return None, "forbidden_term"
        if any(re.search(pat, combined) for pat in FORBIDDEN_PLAN_MUTATION_PATTERNS):
            return None, "plan_mutation"

        validated.append(
            {
                "titulo": titulo_clean,
                "categoria": categoria,
                "detalle": detalle_clean,
            }
        )
    return validated, None


def validate_recommendations_payload(raw_text: str) -> list[dict[str, str]] | None:
    """Validate Bedrock JSON output deterministically; return None if any rule fails."""
    items, _ = validate_recommendations_with_reason(raw_text)
    return items


def deterministic_fallback_recommendations(req: CreatePlanRequest) -> dict[str, Any]:
    """Return 3–4 safe, curated Spanish recommendations aligned with user barriers."""
    items: list[dict[str, str]] = []
    for barrier in req.perfil.barreras_principales:
        rec = FALLBACK_BANK.get(barrier)
        if rec and rec not in items:
            items.append(dict(rec))
    if DEFAULT_CONSTANCY_REC not in items and len(items) < 4:
        items.append(dict(DEFAULT_CONSTANCY_REC))
    for extra in FALLBACK_BANK.values():
        if len(items) >= 3:
            break
        if extra not in items:
            items.append(dict(extra))
    return {"origen": "respaldo_determinista", "items": items[:5]}


def _build_prompt(req: CreatePlanRequest, plan: dict[str, Any]) -> str:
    categorias = sorted(
        {
            ex["categoria_muscular"]
            for w in plan.get("semanas", [])
            for s in w.get("sesiones", [])
            for ex in s.get("ejercicios", [])
        }
    )
    context = {
        "objetivo": req.perfil.objetivo,
        "nivel_experiencia": req.perfil.nivel_experiencia,
        "lugar_entrenamiento": req.perfil.lugar_entrenamiento,
        "duracion_semanas": req.duracion_semanas,
        "frecuencia_semanal_objetivo": req.restricciones_profesionales.frecuencia_semanal_objetivo,
        "barreras_principales": req.perfil.barreras_principales,
        "motivacion": req.perfil.motivacion,
        "categorias_musculares": categorias,
    }
    return (
        "Eres un asistente de organización y constancia para entrenamiento físico en español. "
        "Reglas estrictas: "
        "1) NO des diagnósticos médicos, tratamientos ni consejos de nutrición o dietas. "
        "2) NO sugieras cambiar la frecuencia semanal, duración máxima ni ejercicios del plan, y NO incluyas URLs. "
        "3) Devuelve ÚNICAMENTE un objeto JSON válido sin texto adicional ni bloques markdown (```). "
        '4) Usa exactamente la estructura {"recomendaciones":[{"titulo":"...","categoria":"...","detalle":"..."}]} '
        "con entre 3 y 5 recomendaciones prácticas. "
        "5) Cada 'categoria' debe ser exactamente 'organizacion_horarios', 'manejo_barreras' o 'constancia'. "
        "6) Cada 'titulo' debe tener máximo 60 caracteres y cada 'detalle' máximo 220 caracteres (1 o 2 frases concretas). "
        f"Contexto del plan: {json.dumps(context, ensure_ascii=False)}"
    )


def generate_recommendations(
    req: CreatePlanRequest,
    plan: dict[str, Any],
    bedrock_client: Any = None,
) -> dict[str, Any]:
    """Invoke Amazon Nova Micro within 10s budget with strict deterministic validation."""
    model_id = os.environ.get("BEDROCK_MODEL_ID", "us.amazon.nova-micro-v1:0").strip()
    region = os.environ.get("AWS_REGION_NAME", os.environ.get("AWS_REGION", "us-east-2"))
    timeout_s = int(os.environ.get("BEDROCK_TIMEOUT_SECONDS", "10"))

    if bedrock_client is None:
        if boto3 is None:
            return deterministic_fallback_recommendations(req)
        cfg = Config(read_timeout=timeout_s, connect_timeout=3, retries={"max_attempts": 1})
        bedrock_client = boto3.client("bedrock-runtime", region_name=region, config=cfg)

    try:
        prompt = _build_prompt(req, plan)
        response = bedrock_client.converse(
            modelId=model_id,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": 900, "temperature": 0.2},
        )
        text = response["output"]["message"]["content"][0]["text"]
        stop_reason = response.get("stopReason")
        validated, reason = validate_recommendations_with_reason(text)
        if validated is None:
            logger.warning(
                json.dumps(
                    {
                        "event": "bedrock_output_rejected",
                        "reason": reason,
                        "stop_reason": stop_reason,
                        "output_chars": len(text) if isinstance(text, str) else 0,
                    },
                    ensure_ascii=False,
                )
            )
            return deterministic_fallback_recommendations(req)
        return {"origen": "bedrock_nova_micro", "items": validated}
    except Exception as exc:
        logger.warning("Bedrock unavailable: %s", type(exc).__name__)
        return deterministic_fallback_recommendations(req)
