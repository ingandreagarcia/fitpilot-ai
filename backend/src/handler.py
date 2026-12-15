"""AWS Lambda HTTP API handler for FitPilot AI MVP."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import logging
import os
import time
from typing import Any

from src.bedrock_client import deterministic_fallback_recommendations, generate_recommendations
from src.catalog_store import load_catalog
from src.models import ValidationError, parse_create_plan_request
from src.planner import build_deterministic_plan, get_demo_profile_payload
from src.sagemaker_client import estimate_adherence, unavailable_estimation

logger = logging.getLogger("fitpilot")
log_level = os.environ.get("LOG_LEVEL", "INFO").upper()
if not logger.handlers:
    logging.basicConfig(level=log_level)
logger.setLevel(log_level)


def _log_event(event_name: str, **fields: Any) -> None:
    """Emit structured JSON log without PII."""
    payload = {"event": event_name, **fields}
    logger.info(json.dumps(payload, ensure_ascii=False))


def _json_response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json; charset=utf-8",
            "Access-Control-Allow-Origin": os.environ.get("ALLOWED_ORIGIN", "*"),
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
        "body": json.dumps(body, ensure_ascii=False),
    }


def error_response(status_code: int, error_code: str, message: str) -> dict[str, Any]:
    return _json_response(status_code, {"error": error_code, "message": message})


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """Route API Gateway HTTP API v2 requests."""
    start = time.monotonic()
    http_ctx = (event.get("requestContext") or {}).get("http") or {}
    method = (http_ctx.get("method") or event.get("httpMethod") or "").upper()
    path = http_ctx.get("path") or event.get("rawPath") or event.get("path") or "/"

    if method == "OPTIONS":
        return _json_response(200, {"status": "ok"})

    _log_event("request_received", method=method, path=path)

    if method == "GET" and path.endswith("/health"):
        catalog_ok = len(load_catalog()) > 0
        return _json_response(200, {"status": "ok", "catalog_loaded": catalog_ok})

    if method == "GET" and path.endswith("/demo-profile"):
        return _json_response(200, get_demo_profile_payload())

    if method == "POST" and path.endswith("/plans"):
        try:
            raw_body = event.get("body") or "{}"
            payload = json.loads(raw_body) if isinstance(raw_body, str) else raw_body
            req = parse_create_plan_request(payload)
            plan = build_deterministic_plan(req)

            # Execute SageMaker (<=10s) and Bedrock (<=10s) in parallel within Lambda 25s budget
            budget_s = float(os.environ.get("EXTERNAL_AI_BUDGET_SECONDS", "12"))
            with ThreadPoolExecutor(max_workers=2) as pool:
                sm_future = pool.submit(estimate_adherence, req, plan)
                br_future = pool.submit(generate_recommendations, req, plan)

                try:
                    plan["estimacion_adherencia"] = sm_future.result(timeout=budget_s)
                except Exception:
                    plan["estimacion_adherencia"] = unavailable_estimation()

                try:
                    plan["recomendaciones"] = br_future.result(timeout=budget_s)
                except Exception:
                    plan["recomendaciones"] = deterministic_fallback_recommendations(req)

            elapsed_ms = round((time.monotonic() - start) * 1000, 1)
            _log_event(
                "plan_generated",
                plan_id=plan["plan_id"],
                adherence_origin=plan["estimacion_adherencia"]["origen"],
                recs_origin=plan["recomendaciones"]["origen"],
                elapsed_ms=elapsed_ms,
            )
            return _json_response(200, plan)
        except json.JSONDecodeError:
            return error_response(400, "invalid_json", "El cuerpo de la solicitud no es JSON válido.")
        except ValidationError as exc:
            _log_event("validation_failed", error_code=exc.error_code, status_code=exc.status_code)
            return error_response(exc.status_code, exc.error_code, exc.message)
        except Exception:
            logger.exception("Unhandled error in POST /plans")
            return error_response(500, "internal_error", "Error interno al generar el plan.")

    elapsed_ms = round((time.monotonic() - start) * 1000, 1)
    _log_event("route_not_found", method=method, path=path, elapsed_ms=elapsed_ms)
    return error_response(404, "not_found", "Ruta no encontrada.")
