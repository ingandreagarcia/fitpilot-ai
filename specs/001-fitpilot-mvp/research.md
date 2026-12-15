# Phase 0 Research: FitPilot AI MVP

**Feature**: `001-fitpilot-mvp` | **Date**: 2026-12-12

## 1. Estrategia de inferencia económica y disponibilidad regional (`us-east-2`)

- **Decision**: Desplegar la infraestructura en **US East (Ohio) (`us-east-2`)** y utilizar **Amazon SageMaker Serverless Inference** con el contenedor oficial `xgboost` de AWS (`MemorySizeInMB: 1024`, `MaxConcurrency: 3`) junto con **Amazon Bedrock (`amazon.nova-micro-v1:0`)**.
- **Regional Verification (`us-east-2`)**:
  - **Amazon Bedrock Nova Micro (`amazon.nova-micro-v1:0`)**: disponible de forma nativa en `us-east-2` (además de perfil cross-region US `us.amazon.nova-micro-v1:0`). Requiere verificar que el acceso al modelo Amazon Nova esté habilitado en la consola de Bedrock de la cuenta AWS en `us-east-2`.
  - **Amazon SageMaker Serverless Inference**: soportado en `us-east-2` para endpoints serverless con XGBoost.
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

- **Decision**: Entrenar un modelo de regresión **XGBoost (`reg:squarederror`)** sobre ~2,500 perfiles-planes sintéticos generados con semilla fija (`seed=42`) y **variable objetivo binaria (`{0, 1}`)**, utilizando exclusivamente variables del perfil actual y métricas de compatibilidad del plan generado (sin historial previo de entrenamiento ni adherencia).
- **Interpretación de la salida**: Al entrenar `reg:squarederror` sobre un objetivo binario `{0, 1}`, la salida continua `y_hat` puede ubicarse fuera de `[0, 1]`. El recorte de `y_hat` a `[0.05, 0.95]` es únicamente una transformación para presentar un **indicador experimental** (`indicador_numerico` `5..95` y `categoria_orientativa`: `"Baja"` `< 45`, `"Media"` `45..74`, `"Alta"` `>= 75`), **no** una calibración estadística ni una probabilidad validada.
- **Rationale**: Al no existir historial de usuario en el MVP (`FR-002`), la estimación experimental debe depender únicamente de la coherencia entre capacidad/disponibilidad/barreras del usuario y la carga del plan propuesto.
- **Transparency**: El script generador, sus supuestos matemáticos y sus distribuciones se documentarán en `ml/README.md`, y la UI mostrará siempre que es una estimación experimental, orientativa y basada en datos sintéticos.

## 4. Catálogo controlado, imágenes en S3 privado y videos de YouTube

- **Decision**: Empaquetar el catálogo autorizado `backend/catalog/exercises.json` directamente junto con el código de AWS Lambda. Utilizar **Amazon S3 privado exclusivamente** para almacenar las imágenes de referencia (`catalog/images/`) y los artefactos del modelo ML (`ml-artifacts/`). Las imágenes se exponen mediante **URLs prefirmadas de S3** generadas por Lambda en `POST /plans` con una vigencia de **3600 segundos** desde su generación (transcurrido ese plazo, las imágenes pueden dejar de estar disponibles aunque el plan siga visible en la sesión del navegador); los enlaces a videos demostrativos son **URLs verificadas de YouTube** (`https://www.youtube.com/...` o `https://youtu.be/...`).
- **Rationale**: Cumple el Principio VI de la Constitución (bucket S3 100 % privado con bloqueo de acceso público) y garantiza `FR-009` sin almacenar videos pesados en S3 ni generar multimedia con IA.
- **Alternatives considered**:
  - *Bucket S3 público*: descartado por violar el Principio VI de la Constitución.
  - *Generación de imágenes/videos por IA*: explícitamente excluido en `spec.md`.

## 5. Visualización en sesión actual y alcance aplazado (sin persistencia de planes)

- **Decision**: Para priorizar la entrega funcional del MVP de la hackathon, `POST /plans` devuelve directamente el objeto completo `PlanResponse` para su visualización en memoria (Angular Signals) durante la sesión actual del navegador. **No se persisten planes ni registros de sesiones en S3**, ni se generan o validan tokens de acceso (`access_token` / `X-Plan-Token`).
- **Rationale**: Elimina complejidad operativa de persistencia, concurrencia en S3 y gestión de tokens en el MVP, manteniendo S3 enfocado exclusivamente en el catálogo, las imágenes de ejercicios y los artefactos/datasets de ML.
- **Future Evolution (Post-MVP)**: Se conserva el diseño conceptual de persistencia en S3 con `plan_id` + `access_token` y `sessions/{session_id}.json` como evolución futura, fuera de los criterios obligatorios del MVP.

## 6. Validación determinista de Bedrock (Amazon Nova Micro) y respaldos

- **Decision**: Invocar `amazon.nova-micro-v1:0` vía Bedrock Converse API solicitando JSON estructurado con 3 a 5 recomendaciones. El backend ejecuta un validador determinista en Python antes de devolver la respuesta:
  1. Verifica esquema JSON y conteo (`3 <= len <= 5`) y categorías permitidas (`organizacion_horarios`, `manejo_barreras`, `constancia`).
  2. Rechaza cualquier texto con palabras clave clínicas/diagnósticas/nutricionales prohibidas o intentos de alterar frecuencia, duración, series o ejercicios.
  3. Rechaza cualquier URL o referencia a ejercicios no presentes en el catálogo autorizado.
  4. Si falla la invocación, supera 12 s de timeout o falla la validación, se entrega un conjunto curado de 3 a 5 recomendaciones deterministas de respaldo adaptadas a las barreras declaradas.
- **Rationale**: Garantiza `FR-013`, `FR-014` y los Principios I y II de la Constitución de forma 100 % verificable.
