# Phase 0 Research: FitPilot AI MVP

**Feature**: `001-fitpilot-mvp` | **Date**: 2026-12-12

## 1. Estrategia de inferencia económica en Amazon SageMaker AI (XGBoost)

- **Decision**: Utilizar **Amazon SageMaker Serverless Inference** con el contenedor oficial `xgboost` de AWS (`MemorySizeInMB: 1024`, `MaxConcurrency: 3`).
- **Rationale**: Un endpoint *Real-Time* tradicional mantiene instancias EC2 encendidas 24/7 (costo fijo innecesario para una hackathon). Serverless Inference escala automáticamente a cero cuando no recibe solicitudes, cobra únicamente por uso y es compatible con modelos XGBoost entrenados en SageMaker.
- **Alternatives considered**:
  - *Endpoint Real-Time (`ml.m5.large` / `ml.t2.medium`)*: descartado por costo continuo si queda encendido fuera de la demostración.
  - *SageMaker Batch Transform*: descartado porque el usuario requiere estimación síncrona inmediata al generar su plan.
- **Trade-off / Mitigación**: El arranque en frío (*cold start*) puede tomar entre 2 y 6 segundos. Se configura un timeout de 15 s para la llamada a SageMaker desde Lambda; si se supera o hay error, se activa el respaldo determinista sin bloquear la creación del plan.

## 2. Distinción entre frecuencia semanal objetivo y frecuencia semanal máxima

- **Decision**: Modelar dos campos diferenciados en `RestriccionesProfesionales`: `frecuencia_semanal_objetivo` (obligatorio, `1..7`) y `frecuencia_semanal_maxima` (opcional, `1..7`, igual a `frecuencia_semanal_objetivo` por defecto).
- **Rationale**: Permite distinguir la meta semanal recomendada por el profesional del límite máximo seguro permitido.
- **Validation rule**:
  - `1 <= frecuencia_semanal_objetivo <= frecuencia_semanal_maxima <= 7`.
  - Si `frecuencia_semanal_objetivo > dias_disponibles_semana`, el backend rechaza la solicitud con error `422 Unprocessable Entity` explicando la incompatibilidad en español, sin modificar silenciosamente la frecuencia profesional.
  - El plan generado contiene exactamente `frecuencia_semanal_objetivo` sesiones por semana.

## 3. Estrategia de dataset sintético y modelo predictivo sin historial previo

- **Decision**: Entrenar un modelo de regresión **XGBoost (`reg:squarederror`)** con ~2,500 perfiles-planes sintéticos generados con semilla fija (`seed=42`), utilizando exclusivamente variables del perfil actual y métricas de compatibilidad del plan generado (sin historial previo de entrenamiento ni adherencia).
- **Rationale**: Al no existir historial de usuario en el MVP (`FR-002`), la estimación experimental debe depender únicamente de la coherencia entre capacidad/disponibilidad/barreras del usuario y la carga del plan propuesto.
- **Alternatives considered**:
  - *Clasificación binaria*: descartada porque un score continuo (`0.0–1.0` mapeado a `0–100` y banda `Baja/Media/Alta`) ofrece mejor granularidad para el usuario y para contextualizar a Bedrock.
- **Transparency**: El script generador, sus supuestos matemáticos y sus distribuciones se documentarán en `ml/README.md`, y la UI mostrará siempre que es una estimación experimental, orientativa y basada en datos sintéticos.

## 4. Catálogo controlado y entrega segura de recursos multimedia

- **Decision**: Mantener el catálogo autorizado en `backend/catalog/exercises.json` (sincronizado a `s3://<bucket>/catalog/exercises.json`). Las imágenes de referencia verificadas se almacenan en S3 privado bajo `catalog/images/` y se exponen mediante **URLs prefirmadas de S3** generadas dinámicamente por Lambda tanto al crear como al consultar el plan; los enlaces a videos demostrativos son URLs `https://` previamente curadas y verificadas.
- **Rationale**: Cumple el Principio VI de la Constitución (bucket S3 100 % privado con bloqueo de acceso público) y garantiza `FR-009` y `FR-015` (recursos multimedia disponibles y funcionales tanto en la creación como en consultas posteriores, ya que cada `GET` renueva las URLs prefirmadas).
- **Alternatives considered**:
  - *Bucket S3 público*: descartado por violar el Principio VI de la Constitución.
  - *Generación de imágenes/videos por IA*: explícitamente excluido en `spec.md`.

## 5. Persistencia y acceso seguro sin autenticación en Amazon S3

- **Decision**: Cada plan creado genera un `plan_id` (UUID v4) y un `access_token` opaco aleatorio (256 bits). El backend almacena en S3 (`plans/{plan_id}/plan.json`) el hash SHA-256 del token (`access_token_hash`), nunca el token en claro, y devuelve el `access_token` al frontend una única vez al crear el plan. Las consultas (`GET`) y actualizaciones de sesiones (`PATCH`) requieren el header `X-Plan-Token`. Para evitar conflictos de concurrencia sin base de datos, cada registro de sesión se almacena como objeto independiente en `plans/{plan_id}/sessions/{session_id}.json` usando control optimista (`ETag` / `If-Match`) al actualizar una misma sesión.
- **Rationale**: Impide enumeración o acceso cruzado entre usuarios en una web pública sin introducir Cognito ni DynamoDB (respetando el stack oficial).
- **Client persistence**: El frontend guarda el par `(plan_id, access_token)` en `localStorage` y ofrece un enlace de recuperación (`/plan/{plan_id}#token={access_token}` usando fragmento `#` para que el token no quede en logs de servidor).

## 6. Validación determinista de Bedrock (Amazon Nova Micro) y respaldos

- **Decision**: Invocar `amazon.nova-micro-v1:0` vía Bedrock Converse API solicitando JSON estructurado con 3 a 5 recomendaciones. El backend ejecuta un validador determinista en Python antes de devolver la respuesta:
  1. Verifica esquema JSON y conteo (`3 <= len <= 5`) y categorías permitidas (`organizacion_horarios`, `manejo_barreras`, `constancia`).
  2. Rechaza cualquier texto con palabras clave clínicas/diagnósticas/nutricionales prohibidas o intentos de alterar frecuencia, duración, series o ejercicios.
  3. Rechaza cualquier URL o referencia a ejercicios no presentes en el catálogo autorizado.
  4. Si falla la invocación, supera 12 s de timeout o falla la validación, se entrega un conjunto curado de 3 a 5 recomendaciones deterministas de respaldo adaptadas a las barreras declaradas.
- **Rationale**: Garantiza `FR-013`, `FR-014` y los Principios I y II de la Constitución de forma 100 % verificable.
