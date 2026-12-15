"""Validation models for FitPilot AI MVP (PerfilUsuario, RestriccionesProfesionales, CreatePlanRequest)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

NIVELES = {"principiante", "intermedio", "avanzado"}
OBJETIVOS = {"fuerza", "resistencia", "movilidad", "acondicionamiento_general"}
LUGARES = {"casa", "gimnasio"}
TIPOS_EJERCICIO = {"fuerza", "cardio_resistencia", "movilidad", "core", "funcional"}
BARRERAS = {
    "falta_tiempo",
    "fatiga_energia",
    "falta_espacio_equipo",
    "olvido_organizacion",
    "desmotivacion",
}


class ValidationError(ValueError):
    """Raised when input payload violates schema or professional constraints."""

    def __init__(self, message: str, status_code: int = 400, error_code: str = "validation_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code


@dataclass(frozen=True)
class PerfilUsuario:
    nivel_experiencia: str
    objetivo: str
    lugar_entrenamiento: str
    dias_disponibles_semana: int
    tiempo_max_sesion_min: int
    equipamiento_disponible: list[str]
    motivacion: int
    barreras_principales: list[str]
    edad: int | None = None


@dataclass(frozen=True)
class RestriccionesProfesionales:
    frecuencia_semanal_objetivo: int
    duracion_max_sesion_min: int
    frecuencia_semanal_maxima: int
    tipos_ejercicio_permitidos: list[str] = field(default_factory=list)
    tipos_ejercicio_excluidos: list[str] = field(default_factory=list)
    observaciones_adicionales: str | None = None


@dataclass(frozen=True)
class CreatePlanRequest:
    duracion_semanas: int
    perfil: PerfilUsuario
    restricciones_profesionales: RestriccionesProfesionales


def _require_int(value: Any, name: str, min_val: int, max_val: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"El campo '{name}' debe ser un número entero.")
    if value < min_val or value > max_val:
        raise ValidationError(f"El campo '{name}' debe estar entre {min_val} y {max_val}.")
    return value


def parse_create_plan_request(payload: Any) -> CreatePlanRequest:
    """Validate and parse CreatePlanRequest enforcing schema and professional constraints."""
    if not isinstance(payload, dict):
        raise ValidationError("El cuerpo de la solicitud debe ser un objeto JSON válido.")

    duracion_semanas = _require_int(payload.get("duracion_semanas"), "duracion_semanas", 1, 4)

    raw_perfil = payload.get("perfil")
    if not isinstance(raw_perfil, dict):
        raise ValidationError("El campo 'perfil' es obligatorio.")

    edad = raw_perfil.get("edad")
    if edad is not None:
        edad = _require_int(edad, "perfil.edad", 14, 100)

    nivel = raw_perfil.get("nivel_experiencia")
    if nivel not in NIVELES:
        raise ValidationError("Nivel de experiencia inválido.")

    objetivo = raw_perfil.get("objetivo")
    if objetivo not in OBJETIVOS:
        raise ValidationError("Objetivo de entrenamiento inválido.")

    lugar = raw_perfil.get("lugar_entrenamiento")
    if lugar not in LUGARES:
        raise ValidationError("Lugar de entrenamiento inválido.")

    dias_disp = _require_int(
        raw_perfil.get("dias_disponibles_semana"), "perfil.dias_disponibles_semana", 1, 7
    )
    tiempo_max = _require_int(
        raw_perfil.get("tiempo_max_sesion_min"), "perfil.tiempo_max_sesion_min", 15, 180
    )

    equipo = raw_perfil.get("equipamiento_disponible")
    if not isinstance(equipo, list) or len(equipo) < 1 or not all(isinstance(x, str) and x.strip() for x in equipo):
        raise ValidationError("Debe indicar al menos un elemento en 'equipamiento_disponible'.")

    motivacion = _require_int(raw_perfil.get("motivacion"), "perfil.motivacion", 1, 10)

    barreras = raw_perfil.get("barreras_principales")
    if (
        not isinstance(barreras, list)
        or not (1 <= len(barreras) <= 4)
        or not all(b in BARRERAS for b in barreras)
    ):
        raise ValidationError("Debe seleccionar entre 1 y 4 barreras principales válidas.")

    perfil = PerfilUsuario(
        edad=edad,
        nivel_experiencia=nivel,
        objetivo=objetivo,
        lugar_entrenamiento=lugar,
        dias_disponibles_semana=dias_disp,
        tiempo_max_sesion_min=tiempo_max,
        equipamiento_disponible=list(dict.fromkeys(equipo)),
        motivacion=motivacion,
        barreras_principales=list(dict.fromkeys(barreras)),
    )

    raw_rest = payload.get("restricciones_profesionales")
    if not isinstance(raw_rest, dict):
        raise ValidationError("El campo 'restricciones_profesionales' es obligatorio.")

    frec_obj = _require_int(
        raw_rest.get("frecuencia_semanal_objetivo"),
        "restricciones_profesionales.frecuencia_semanal_objetivo",
        1,
        7,
    )
    raw_frec_max = raw_rest.get("frecuencia_semanal_maxima")
    frec_max = (
        frec_obj
        if raw_frec_max is None
        else _require_int(
            raw_frec_max, "restricciones_profesionales.frecuencia_semanal_maxima", 1, 7
        )
    )
    if frec_obj > frec_max:
        raise ValidationError(
            "La frecuencia semanal objetivo no puede superar la frecuencia semanal máxima indicada por el profesional.",
            status_code=422,
            error_code="professional_constraint_conflict",
        )

    if frec_obj > perfil.dias_disponibles_semana:
        raise ValidationError(
            f"La frecuencia semanal recomendada por el profesional ({frec_obj} días) supera los días disponibles declarados ({perfil.dias_disponibles_semana} días). Ajusta tu disponibilidad sin modificar la indicación profesional.",
            status_code=422,
            error_code="frequency_exceeds_availability",
        )

    duracion_max = _require_int(
        raw_rest.get("duracion_max_sesion_min"),
        "restricciones_profesionales.duracion_max_sesion_min",
        15,
        180,
    )

    permitidos = raw_rest.get("tipos_ejercicio_permitidos") or []
    if not isinstance(permitidos, list) or not all(t in TIPOS_EJERCICIO for t in permitidos):
        raise ValidationError("Los tipos de ejercicio permitidos contienen valores inválidos.")

    excluidos = raw_rest.get("tipos_ejercicio_excluidos") or []
    if not isinstance(excluidos, list) or not all(t in TIPOS_EJERCICIO for t in excluidos):
        raise ValidationError("Los tipos de ejercicio excluidos contienen valores inválidos.")

    obs = raw_rest.get("observaciones_adicionales")
    if obs is not None:
        if not isinstance(obs, str) or len(obs) > 500:
            raise ValidationError("Las observaciones adicionales deben ser texto de máximo 500 caracteres.")

    restricciones = RestriccionesProfesionales(
        frecuencia_semanal_objetivo=frec_obj,
        frecuencia_semanal_maxima=frec_max,
        duracion_max_sesion_min=duracion_max,
        tipos_ejercicio_permitidos=list(dict.fromkeys(permitidos)),
        tipos_ejercicio_excluidos=list(dict.fromkeys(excluidos)),
        observaciones_adicionales=obs,
    )

    return CreatePlanRequest(
        duracion_semanas=duracion_semanas,
        perfil=perfil,
        restricciones_profesionales=restricciones,
    )
