"""Deterministic training plan builder and demo profile provider."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timezone
from typing import Any

from src.catalog_store import generate_presigned_image_url, load_catalog
from src.models import CreatePlanRequest, ValidationError

NIVEL_ORDEN = {"principiante": 0, "intermedio": 1, "avanzado": 2}
OBJETIVO_PRIORIDAD = {
    "fuerza": ["fuerza", "funcional", "core", "movilidad", "cardio_resistencia"],
    "resistencia": ["cardio_resistencia", "funcional", "core", "fuerza", "movilidad"],
    "movilidad": ["movilidad", "core", "funcional", "fuerza", "cardio_resistencia"],
    "acondicionamiento_general": [
        "funcional",
        "fuerza",
        "cardio_resistencia",
        "core",
        "movilidad",
    ],
}


def get_demo_profile_payload() -> dict[str, Any]:
    """Return a complete Spanish demo profile ready for hackathon evaluation."""
    return {
        "duracion_semanas": 2,
        "perfil": {
            "edad": 32,
            "nivel_experiencia": "principiante",
            "objetivo": "acondicionamiento_general",
            "lugar_entrenamiento": "casa",
            "dias_disponibles_semana": 4,
            "tiempo_max_sesion_min": 30,
            "equipamiento_disponible": ["sin_equipo", "colchoneta"],
            "motivacion": 7,
            "barreras_principales": ["falta_tiempo", "olvido_organizacion"],
        },
        "restricciones_profesionales": {
            "frecuencia_semanal_objetivo": 3,
            "frecuencia_semanal_maxima": 4,
            "duracion_max_sesion_min": 30,
            "tipos_ejercicio_permitidos": [],
            "tipos_ejercicio_excluidos": [],
            "observaciones_adicionales": "Priorizar técnica controlada y progresión gradual.",
        },
    }


def _is_exercise_compatible(ex: dict[str, Any], req: CreatePlanRequest) -> bool:
    perfil = req.perfil
    rest = req.restricciones_profesionales

    if perfil.lugar_entrenamiento not in ex.get("lugares_permitidos", []):
        return False

    if NIVEL_ORDEN.get(ex.get("nivel_dificultad", "avanzado"), 2) > NIVEL_ORDEN[perfil.nivel_experiencia]:
        return False

    equipo_req = set(ex.get("equipamiento_requerido", []))
    equipo_user = set(perfil.equipamiento_disponible) | {"sin_equipo"}
    if not equipo_req.issubset(equipo_user):
        return False

    tipo = ex.get("tipo_ejercicio")
    if tipo in rest.tipos_ejercicio_excluidos:
        return False

    if rest.tipos_ejercicio_permitidos and tipo not in rest.tipos_ejercicio_permitidos:
        return False

    return True


def _suggest_training_days(frecuencia: int, dias_disponibles: int) -> list[int]:
    """Distribute sessions evenly across the 7-day week."""
    step = max(1, 7 // max(1, frecuencia))
    days = [min(7, 1 + i * step) for i in range(frecuencia)]
    # Ensure strictly increasing unique days
    unique_days: list[int] = []
    for d in days:
        candidate = d
        while candidate in unique_days and candidate < 7:
            candidate += 1
        while candidate in unique_days and candidate > 1:
            candidate -= 1
        unique_days.append(candidate)
    return sorted(unique_days)


def build_deterministic_plan(
    req: CreatePlanRequest,
    catalog: list[dict[str, Any]] | None = None,
    s3_client: Any = None,
) -> dict[str, Any]:
    """Build a 1-to-4-week plan strictly respecting professional constraints."""
    exercises = catalog if catalog is not None else load_catalog()
    eligible = [ex for ex in exercises if _is_exercise_compatible(ex, req)]

    duracion_efectiva = min(
        req.perfil.tiempo_max_sesion_min, req.restricciones_profesionales.duracion_max_sesion_min
    )
    # Filter exercises that fit inside the effective session duration
    eligible = [ex for ex in eligible if int(ex.get("duracion_estimada_min", 6)) <= duracion_efectiva]

    if len(eligible) < 2:
        raise ValidationError(
            "No existen suficientes ejercicios compatibles en el catálogo para las restricciones profesionales y el equipamiento seleccionado. Ajusta el equipamiento o revisa las indicaciones sin relajar las restricciones.",
            status_code=422,
            error_code="insufficient_compatible_exercises",
        )

    prioridad = OBJETIVO_PRIORIDAD.get(req.perfil.objetivo, [])
    eligible.sort(
        key=lambda e: (
            prioridad.index(e["tipo_ejercicio"]) if e["tipo_ejercicio"] in prioridad else 99,
            e["id"],
        )
    )

    ttl = int(os.environ.get("PRESIGNED_URL_TTL_SECONDS", "3600"))
    presigned_cache: dict[str, str] = {}
    for ex in eligible:
        key = ex["imagen_key"]
        if key not in presigned_cache:
            presigned_cache[key] = generate_presigned_image_url(
                key, s3_client=s3_client, expires_in=ttl
            )

    frec = req.restricciones_profesionales.frecuencia_semanal_objetivo
    training_days = _suggest_training_days(frec, req.perfil.dias_disponibles_semana)

    semanas: list[dict[str, Any]] = []
    idx_cursor = 0
    for week_num in range(1, req.duracion_semanas + 1):
        sesiones: list[dict[str, Any]] = []
        for day_idx, day_num in enumerate(training_days, start=1):
            session_exercises: list[dict[str, Any]] = []
            session_minutes = 0
            picked_ids: set[str] = set()
            attempts = 0
            while attempts < len(eligible) and len(session_exercises) < 4:
                candidate = eligible[(idx_cursor + attempts) % len(eligible)]
                attempts += 1
                if candidate["id"] in picked_ids:
                    continue
                est_min = int(candidate.get("duracion_estimada_min", 6))
                if session_minutes + est_min > duracion_efectiva and len(session_exercises) >= 2:
                    continue
                if session_minutes + est_min <= duracion_efectiva:
                    picked_ids.add(candidate["id"])
                    session_minutes += est_min
                    session_exercises.append(
                        {
                            "ejercicio_id": candidate["id"],
                            "nombre": candidate["nombre"],
                            "descripcion_breve": candidate["descripcion_breve"],
                            "categoria_muscular": candidate["categoria_muscular"],
                            "series": candidate["series"],
                            "repeticiones_o_duracion": candidate["repeticiones_o_duracion"],
                            "descanso_segundos": candidate["descanso_segundos"],
                            "instrucciones_basicas": candidate["instrucciones_basicas"],
                            "imagen_url": presigned_cache[candidate["imagen_key"]],
                            "video_url": candidate["video_url"],
                        }
                    )
            idx_cursor = (idx_cursor + 1) % len(eligible)
            if not session_exercises:
                raise ValidationError(
                    "No se pudo conformar una sesión válida dentro de la duración máxima permitida.",
                    status_code=422,
                    error_code="insufficient_compatible_exercises",
                )
            sesiones.append(
                {
                    "session_id": f"s{week_num}-d{day_idx}",
                    "dia_semana_sugerido": day_num,
                    "duracion_estimada_min": session_minutes,
                    "ejercicios": session_exercises,
                }
            )
        semanas.append({"numero_semana": week_num, "sesiones": sesiones})

    return {
        "plan_id": str(uuid.uuid4()),
        "creado_en": datetime.now(timezone.utc).isoformat(),
        "duracion_semanas": req.duracion_semanas,
        "perfil": {
            "edad": req.perfil.edad,
            "nivel_experiencia": req.perfil.nivel_experiencia,
            "objetivo": req.perfil.objetivo,
            "lugar_entrenamiento": req.perfil.lugar_entrenamiento,
            "dias_disponibles_semana": req.perfil.dias_disponibles_semana,
            "tiempo_max_sesion_min": req.perfil.tiempo_max_sesion_min,
            "equipamiento_disponible": req.perfil.equipamiento_disponible,
            "motivacion": req.perfil.motivacion,
            "barreras_principales": req.perfil.barreras_principales,
        },
        "restricciones_profesionales": {
            "frecuencia_semanal_objetivo": req.restricciones_profesionales.frecuencia_semanal_objetivo,
            "frecuencia_semanal_maxima": req.restricciones_profesionales.frecuencia_semanal_maxima,
            "duracion_max_sesion_min": req.restricciones_profesionales.duracion_max_sesion_min,
            "tipos_ejercicio_permitidos": req.restricciones_profesionales.tipos_ejercicio_permitidos,
            "tipos_ejercicio_excluidos": req.restricciones_profesionales.tipos_ejercicio_excluidos,
            "observaciones_adicionales": req.restricciones_profesionales.observaciones_adicionales,
        },
        "semanas": semanas,
    }
