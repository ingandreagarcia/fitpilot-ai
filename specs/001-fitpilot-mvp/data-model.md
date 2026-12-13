# Data Model: FitPilot AI MVP

**Feature**: `001-fitpilot-mvp` | **Date**: 2026-12-12

## 1. Entidades Conceptuales y Esquema Lógico

### 1.1 PerfilUsuario
- `edad` (`integer | null`, opcional, rango `14..100` si se informa)
- `nivel_experiencia` (`enum`: `"principiante" | "intermedio" | "avanzado"`, obligatorio)
- `objetivo` (`enum`: `"fuerza" | "resistencia" | "movilidad" | "acondicionamiento_general"`, obligatorio)
- `lugar_entrenamiento` (`enum`: `"casa" | "gimnasio"`, obligatorio)
- `dias_disponibles_semana` (`integer`, obligatorio, rango `1..7`)
- `tiempo_max_sesion_min` (`integer`, obligatorio, rango `15..180`)
- `equipamiento_disponible` (`list[enum]`, obligatorio, mínimo 1 elemento o `["sin_equipo"]`: `"sin_equipo"`, `"mancuernas"`, `"bandas_elasticas"`, `"barra"`, `"maquinas_gimnasio"`, `"colchoneta"`, `"kettlebell"`)
- `motivacion` (`integer`, obligatorio, rango `1..10`)
- `barreras_principales` (`list[enum]`, obligatorio, `1..4` elementos: `"falta_tiempo"`, `"fatiga_energia"`, `"falta_espacio_equipo"`, `"olvido_organizacion"`, `"desmotivacion"`)

*Nota*: No incluye historial previo de entrenamiento ni de adherencia (`FR-002`).

### 1.2 RestriccionesProfesionales
- `frecuencia_semanal_objetivo` (`integer`, obligatorio, rango `1..7`): cantidad de sesiones semanales recomendada por el profesional.
- `frecuencia_semanal_maxima` (`integer`, opcional, rango `1..7`; por defecto igual a `frecuencia_semanal_objetivo`): límite máximo semanal permitido.
- `duracion_max_sesion_min` (`integer`, obligatorio, rango `15..180`): duración máxima por sesión indicada por el profesional.
- `tipos_ejercicio_permitidos` (`list[enum]`, opcional; vacío = todos los compatibles con restricciones y exclusiones): `"fuerza"`, `"cardio_resistencia"`, `"movilidad"`, `"core"`, `"funcional"`.
- `tipos_ejercicio_excluidos` (`list[enum]`, opcional, puede estar vacío): mismos valores que `tipos_ejercicio_permitidos`.
- `observaciones_adicionales` (`string`, opcional, máx. 500 caracteres): texto informativo de contexto no clínico.

**Reglas de validación cruzada**:
1. `frecuencia_semanal_objetivo <= frecuencia_semanal_maxima`.
2. `frecuencia_semanal_objetivo <= PerfilUsuario.dias_disponibles_semana` (si no se cumple, error `422` explícito sin modificar silenciosamente).
3. `tipos_ejercicio_permitidos` y `tipos_ejercicio_excluidos` no deben tener intersección vacía inválida si ambos se declaran (las exclusiones siempre prevalecen).
4. Duración efectiva por sesión del plan: `min(PerfilUsuario.tiempo_max_sesion_min, duracion_max_sesion_min)`.

### 1.3 EjercicioCatalogo
Empaquetado con el código de Lambda en `backend/catalog/exercises.json` (imágenes alojadas en S3 privado bajo `catalog/images/`):
- `id` (`string`, único, ej. `"ex-sentadilla-corporal"`)
- `nombre` (`string`)
- `descripcion_breve` (`string`)
- `categoria_muscular` (`string`, ej. `"tren_inferior"`, `"tren_superior"`, `"core"`, `"cuerpo_completo"`, `"movilidad"`)
- `tipo_ejercicio` (`enum`: `"fuerza" | "cardio_resistencia" | "movilidad" | "core" | "funcional"`)
- `nivel_dificultad` (`enum`: `"principiante" | "intermedio" | "avanzado"`)
- `equipamiento_requerido` (`list[string]`, ej. `["sin_equipo"]` o `["mancuernas"]`)
- `lugares_permitidos` (`list[enum]`: `["casa"]`, `["gimnasio"]`, o ambos)
- `series` (`integer`, `>= 1`)
- `repeticiones_o_duracion` (`string`, ej. `"10-12 repeticiones"` o `"40 segundos"`)
- `descanso_segundos` (`integer`, `>= 15`)
- `duracion_estimada_min` (`integer`, usado por el generador para respetar el tiempo máximo de sesión)
- `instrucciones_basicas` (`string`)
- `imagen_key` (`string`, ruta en S3 privado `catalog/images/...` para generar URL prefirmada)
- `video_url` (`string`, URL verificada de YouTube: `https://www.youtube.com/...` o `https://youtu.be/...`)
- `restricciones_uso` (`list[string]`, condiciones de exclusión o precaución)
- `activo` (`boolean`)

**Regla multimedia**: Un ejercicio solo es elegible si `activo == true`, `imagen_key` no está vacío y `video_url` es una URL válida de YouTube (`https://www.youtube.com/` o `https://youtu.be/`).

### 1.4 PlanEntrenamiento *(respuesta en memoria para sesión actual, sin persistencia en S3 en el MVP)*
Devuelto por `POST /plans` para su visualización durante la sesión actual:
- `plan_id` (`string`, UUID v4 de correlación de la respuesta)
- `creado_en` (`string`, ISO-8601 UTC)
- `duracion_semanas` (`integer`, `1..4`)
- `perfil` (`PerfilUsuario`)
- `restricciones_profesionales` (`RestriccionesProfesionales`)
- `semanas` (`list[SemanaPlan]`): cada semana contiene `numero_semana` (`1..4`) y `sesiones` (`list[SesionPlan]`, longitud = `frecuencia_semanal_objetivo`).
  - `SesionPlan`: `session_id` (ej. `"s1-d1"`), `dia_semana_sugerido` (`integer`), `duracion_estimada_min` (`integer`), `ejercicios` (`list[EjercicioPlan]`).
  - `EjercicioPlan`: referencia `ejercicio_id` + atributos de ejecución del catálogo + `imagen_url` (URL prefirmada S3 con vigencia de 3600 s desde su generación; tras expirar, la imagen puede dejar de estar disponible aunque el plan siga visible en la sesión actual) + `video_url` (enlace YouTube).
- `estimacion_adherencia`:
  - `indicador_numerico` (`integer`, `0..100`)
  - `categoria_orientativa` (`enum`: `"Baja" | "Media" | "Alta"`)
  - `origen` (`enum`: `"sagemaker_xgboost" | "respaldo_determinista"`)
  - `aviso_transparencia` (`string`, fijo indicando modelo experimental entrenado con datos sintéticos, no calibrado ni validado científicamente)
- `recomendaciones`:
  - `origen` (`enum`: `"bedrock_nova_micro" | "respaldo_determinista"`)
  - `items` (`list[RecomendacionItem]`, `3..5` elementos con `titulo`, `categoria`, `detalle`)

### 1.5 RegistroSesion *(Aplazado Post-MVP)*
> **Estado**: Aplazado fuera del MVP de la hackathon. No se persisten sesiones ni se requieren endpoints de seguimiento en esta etapa.
