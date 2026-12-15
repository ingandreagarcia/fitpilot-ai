---

description: "Actionable, dependency-ordered task list for FitPilot AI MVP"
---

# Tasks: FitPilot AI MVP — Copiloto de Adherencia al Entrenamiento

**Input**: Design documents from `/specs/001-fitpilot-mvp/`
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/api-contract.yaml`, `contracts/ai-contracts.md`, `quickstart.md`
**AWS Region**: `us-east-2` (US East - Ohio)

**Organization**: Tasks are grouped by user story (`US1` = P1, `US2` = P2) to enable independent implementation and testing. User Story 3 (`P3` — persistencia de planes, tokens de acceso y registro de sesiones) está aplazada a evolución futura (Post-MVP) y no tiene tareas activas en este MVP.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (`[US1]`, `[US2]`)
- Include exact file paths in descriptions

---

## Phase 1: Setup (Shared Infrastructure & Project Skeleton)

**Purpose**: Inicializar estructura del repositorio (`infra/`, `ml/`, `backend/`, `frontend/`) sin código de negocio aún.

- [X] T001 Create root project directories `infra/`, `ml/`, `backend/catalog/`, `backend/src/`, `backend/tests/`, and `frontend/` per `plan.md`
- [X] T002 Initialize Python backend project with `boto3` and `pytest` dependencies in `backend/requirements.txt` and `backend/requirements-dev.txt`
- [X] T003 [P] Initialize ML offline environment with `xgboost`, `scikit-learn`, and `pandas` dependencies in `ml/requirements.txt`
- [X] T004 [P] Initialize Angular 22 standalone application with Signals and Reactive Forms support in `frontend/package.json` and `frontend/angular.json`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Infraestructura base en AWS CloudFormation (`us-east-2`) sin SageMaker aún, integración explícita API Gateway ↔ Lambda, catálogo curado e imágenes en S3 privado, y estructura base de Lambda/Frontend.

**⚠️ CRITICAL**: Ninguna historia de usuario puede completarse ni probarse end-to-end sin esta fase.

- [X] T005 Define base AWS CloudFormation template for `us-east-2` creating private S3 bucket (`BlockPublicAcls: true`, `BlockPublicPolicy: true` for `catalog/images/` and `ml-artifacts/`), least-privilege IAM roles (S3 read/presign, Bedrock `InvokeModel`, CloudWatch Logs), Python 3.12 Lambda function (`Timeout: 25` s), and HTTP API Gateway (`Timeout: 29` s) — without SageMaker endpoint yet — in `infra/template.yaml`
- [X] T005a Define explicit HTTP API Gateway integrations, routes (`GET /health`, `GET /demo-profile`, `POST /plans`), CORS configuration, and `AWS::Lambda::Permission` invoke permissions between API Gateway and Lambda in `infra/template.yaml` (depends on T005)
- [X] T006 Curate initial ~20–30 exercises with verified metadata, `imagen_key` (`catalog/images/...`), and verified YouTube `video_url` (`https://www.youtube.com/` or `https://youtu.be/`) in `backend/catalog/exercises.json`
- [X] T007 [P] Prepare and upload curated exercise reference images to private S3 bucket under `catalog/images/` in `us-east-2` (documented sync steps in `infra/README.md`, depends on T005)
- [X] T008 Implement Lambda router skeleton (`/health`, `/demo-profile`, `/plans`), CORS headers, structured JSON logging without PII, and error response helpers (`400`, `422`, `500`) in `backend/src/handler.py`
- [X] T009 [P] Implement Angular HTTP API client and Signal-based session state service in `frontend/src/app/core/api.service.ts` and `frontend/src/app/core/plan-state.service.ts`

**Checkpoint**: Infraestructura base CloudFormation lista (S3, IAM, Lambda, API Gateway con rutas/permisos), catálogo curado e imágenes en S3 privado, y esqueleto API/Frontend en su lugar.

---

## Phase 3: User Story 1 - Registro de perfil, restricciones profesionales y generación del plan (Priority: P1) 🎯 MVP

**Goal**: Permitir que el usuario (o evaluador con `/demo-profile`) ingrese perfil y restricciones profesionales, genere deterministamente un plan de 1 a 4 semanas desde el catálogo controlado y visualice cada ejercicio con imagen S3 prefirmada (3600 s) y video de YouTube durante la sesión actual.

**Independent Test**: Cargar `/demo-profile` o completar el formulario en Angular, enviar `POST /plans`, comprobar rechazo `422` si `frecuencia_semanal_objetivo > dias_disponibles_semana` o si no existen suficientes ejercicios compatibles, y verificar que el plan devuelto respeta restricciones, duración `1..4` semanas y muestra imagen prefirmada y enlace YouTube en cada ejercicio.

### Tests for User Story 1

- [X] T010 [P] [US1] Write unit tests for `PerfilUsuario`, `RestriccionesProfesionales` (`frecuencia_semanal_objetivo <= frecuencia_semanal_maxima`, `frecuencia_semanal_objetivo <= dias_disponibles_semana` -> `422`), controlled `422` error when compatible exercises are insufficient without relaxing restrictions, and deterministic plan builder + multimedia filter in `backend/tests/test_planner.py`
- [X] T011 [P] [US1] Write API contract tests for `GET /health`, `GET /demo-profile`, and `POST /plans` (`200`, `400`, `422`) in `backend/tests/test_api_handlers.py`

### Implementation for User Story 1

- [X] T012 [P] [US1] Implement input validation models (`PerfilUsuario`: `edad` optional `14..100`, `nivel_experiencia`, `objetivo`, `lugar_entrenamiento`, `dias_disponibles_semana` `1..7`, `tiempo_max_sesion_min` `15..180`, `equipamiento_disponible`, `motivacion` `1..10`, `barreras_principales` `1..4`; `RestriccionesProfesionales`: `frecuencia_semanal_objetivo` `1..7`, `frecuencia_semanal_maxima`, `duracion_max_sesion_min` `15..180`, `tipos_ejercicio_permitidos`, `tipos_ejercicio_excluidos`, `observaciones_adicionales` max 500 chars; `duracion_semanas` `1..4`) in `backend/src/models.py`
- [X] T013 [P] [US1] Implement packaged catalog loader (`backend/catalog/exercises.json`), multimedia completeness validator (`activo == true`, non-empty `imagen_key`, valid YouTube `video_url`), and S3 presigned URL generator (`ExpiresIn=3600`) in `backend/src/catalog_store.py`
- [X] T014 [US1] Implement deterministic plan builder respecting `frecuencia_semanal_objetivo`, `duracion_max_sesion_min`, `tiempo_max_sesion_min`, `tipos_ejercicio_permitidos` (or compatible catalog subset when omitted), `tipos_ejercicio_excluidos`, `equipamiento_disponible`, and `lugar_entrenamiento` — returning a controlled `HTTP 422` error in Spanish when compatible exercises are insufficient without relaxing restrictions or inventing exercises — plus `/demo-profile` payload in `backend/src/planner.py` (depends on T012, T013)
- [X] T015 [US1] Wire `GET /health`, `GET /demo-profile`, and `POST /plans` (plan generation portion) in `backend/src/handler.py` (depends on T008, T014)
- [X] T016 [P] [US1] Build standalone Angular Reactive Form component for `PerfilUsuario`, `RestriccionesProfesionales`, `duracion_semanas` (`1..4`), and "Cargar perfil de demostración" button in `frontend/src/app/features/profile-form/profile-form.component.ts`
- [X] T017 [US1] Build standalone Angular plan view component displaying weekly sessions, exercise details, S3 presigned reference image (`imagen_url`), and clickable YouTube demo link (`video_url`) during current session in `frontend/src/app/features/plan-view/plan-view.component.ts` (depends on T009)
- [X] T018 [US1] Configure Angular routes and connect `profile-form` → `POST /plans` → `plan-view` with Spanish validation/error messages (`422` incompatibility alerts) in `frontend/src/app/app.routes.ts` (depends on T016, T017)

**Checkpoint**: User Story 1 es funcional e independiente: el plan determinista con imágenes S3 y videos YouTube funciona end-to-end.

---

## Phase 4: User Story 2 - Estimación experimental de adherencia y recomendaciones prácticas (Priority: P2)

**Goal**: Entrenar y evaluar el modelo XGBoost sobre datos sintéticos binarios `{0, 1}`, desplegar el modelo y endpoint SageMaker Serverless (`us-east-2`), integrar inferencia experimental y recomendaciones en español con Bedrock Nova Micro dentro de presupuestos de tiempo acotados (ejecución paralela cuando sea viable) y respaldos diferenciados que nunca inventen estimaciones ni bloqueen el plan determinista.

**Independent Test**: Enviar `POST /plans` y comprobar que cuando SageMaker responde se muestra indicador `5..95`, `categoria_orientativa` (`Baja`/`Media`/`Alta`) y `aviso_transparencia`; cuando SageMaker falla/expira el timeout, se diferencia claramente como estimación no disponible (`indicador_numerico: null`, sin inventar valores) y el plan determinista sigue devolviéndose; y Bedrock devuelve 3–5 recomendaciones validadas o respaldo determinista.

### Tests for User Story 2

- [X] T019 [P] [US2] Write unit tests for Bedrock deterministic validator (JSON schema, `3..5` items, clinical/nutritional keyword rejection, URL rejection, plan-mutation rejection) and Bedrock fallback in `backend/tests/test_bedrock_validator.py`
- [X] T020 [P] [US2] Write unit tests for SageMaker 12-feature CSV payload builder, `[0.05, 0.95]` clipping to `5..95` (`Baja`/`Media`/`Alta`) when estimation is available, and clear differentiation of unavailable estimation (`estado: "no_disponible"`, `indicador_numerico: null`, without inventing scores) on SageMaker failure/timeout in `backend/tests/test_sagemaker_client.py`

### Implementation for User Story 2

- [X] T021 [P] [US2] Implement reproducible synthetic dataset generator (~2,500 rows, `seed=42`, 12 features, binary `{0, 1}` target) in `ml/generate_synthetic_data.py` and document assumptions/distributions in `ml/README.md`
- [X] T022 [US2] Implement XGBoost (`reg:squarederror`) training, validation split evaluation with metrics (RMSE, ROC-AUC/accuracy), documentation of synthetic dataset limitations in `ml/README.md` before packaging, and `model.tar.gz` packaging + upload to `s3://<bucket>/ml-artifacts/` in `ml/train_and_package.py` (depends on T005, T021) — *Completed: `xgboost==1.7.6`, RMSE `0.4545`, ROC-AUC `0.7386`, Accuracy `0.692`, local inference verified, `ml/model.tar.gz` (`51,369` B, SHA-256 `60088f226c8a79757ee6cb15f2b29b085d1268319f8a2100e3503a2be0620e8c`) uploaded & verified (`AES256`) at `s3://fitpilot-ai-mvp-824015589213-us-east-2/ml-artifacts/model.tar.gz`*
- [X] T022a [US2] Add SageMaker Model, Serverless EndpointConfig (`MemorySizeInMB: 1024`, `MaxConcurrency: 3`), Endpoint (`us-east-2`), and Lambda `sagemaker:InvokeEndpoint` IAM permission to `infra/template.yaml` pointing to `s3://<bucket>/ml-artifacts/model.tar.gz` (depends on T005, T022) — *Verified in AWS `us-east-2`: endpoint `fitpilot-adherence-mvp` `InService` (`MemorySizeInMB: 1024`, `MaxConcurrency: 3`)*
- [X] T023 [US2] Implement SageMaker Serverless Runtime client (`us-east-2`, `10 s` timeout budget, 12-feature `text/csv`, `clip(y_hat, 0.05, 0.95)` -> `indicador_numerico` `5..95` + `categoria_orientativa`, fixed `aviso_transparencia`) clearly differentiating available estimation vs. unavailable estimation on failure/timeout (`indicador_numerico: null`, `categoria_orientativa: "No disponible"`, without inventing scores) in `backend/src/sagemaker_client.py` (depends on T020, T022a) — *Hardened locally (`NaN`/`Inf` & invalid CSV rejection, no-PII diagnostic logging, single fast `ModelError` retry, `INFO` logger level in `handler.py`) + unit/integration test suite passing locally; pending authorized Lambda ZIP repack/deploy*
- [X] T024 [P] [US2] Implement Amazon Bedrock Converse client (`amazon.nova-micro-v1:0`, `us-east-2`, `10 s` timeout budget, sanitized Spanish context), strict deterministic output validator, and independent deterministic fallback (`origen: "respaldo_determinista"`) in `backend/src/bedrock_client.py` (depends on T019)
- [X] T025 [US2] Integrate `sagemaker_client` and `bedrock_client` into `POST /plans` orchestrator in `backend/src/handler.py` enforcing overall Lambda (`25 s`) and `POST /plans` (`< 25 s`) time budgets, executing SageMaker (`<= 10 s`) and Bedrock (`<= 10 s`) in parallel via `ThreadPoolExecutor` when viable so external timeouts never block returning the deterministic plan (depends on T015, T023, T024)
- [X] T026 [US2] Update `plan-view` Angular component to render `estimacion_adherencia` (both when available with numeric indicator, orientative category, and synthetic-data notice, and when unavailable due to SageMaker fallback without showing invented numbers) and 3–5 `recomendaciones` cards in `frontend/src/app/features/plan-view/plan-view.component.ts` (depends on T017, T025)

**Checkpoint**: User Stories 1 y 2 completas; flujo completo del MVP operativo con SageMaker, Bedrock, ejecución paralela/presupuestos de tiempo, validaciones y respaldos diferenciados.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Despliegue separado de infraestructura, verificación de servicios en `us-east-2`, pruebas end-to-end de `quickstart.md`, documentación pública y entregables de la hackathon.

- [X] T027 [P] Configure AWS Amplify hosting build settings (`amplify.yml`) and environment API URL for Angular 22 frontend in `frontend/amplify.yml`
- [ ] T028a Deploy CloudFormation stack (`infra/template.yaml`) and AWS Amplify frontend in `us-east-2` (depends on T005a, T022a, T025, T027) — *CloudFormation stack deployed in us-east-2; local Amplify Gen 3 config (`amplify.jsonc`, `frontend/scripts/inject-api-url.mjs`, `npm --prefix frontend ci` clean with `istanbul-lib-instrument@^6.0.0`, production build & injection verified); pending authorized AWS Amplify deployment and verification*
- [ ] T028b Verify deployed AWS services in `us-east-2`: private S3 bucket & `catalog/images/`, API Gateway -> Lambda `/health` and `/demo-profile`, Bedrock `amazon.nova-micro-v1:0` model access, and SageMaker Serverless endpoint `InService` status (depends on T028a)
- [ ] T028c Run end-to-end validation scenarios from `specs/001-fitpilot-mvp/quickstart.md` against the deployed public web URL (depends on T028b)
- [X] T029 [P] Write public GitHub `README.md` documenting FitPilot AI architecture (`us-east-2`), AWS services, clinical limits, synthetic binary `{0, 1}` dataset transparency/limitations, and setup/demo instructions in `README.md`
- [X] T030 Execute full `pytest` and Angular unit test suites and verify zero secrets or out-of-scope features before final demo recording

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: Sin dependencias; inicia inmediatamente.
- **Phase 2 (Foundational)**: Depende de Phase 1; bloquea `US1` y `US2`. `T005` crea infraestructura base (S3, IAM, Lambda, API Gateway) y `T005a` añade rutas/integraciones/permisos explícitos antes de desplegar handlers.
- **Phase 3 (User Story 1 — P1)**: Depende de Phase 2. Entrega un MVP determinista funcional por sí solo.
- **Phase 4 (User Story 2 — P2)**: Depende de Phase 2 y sigue la cadena estricta `T021` (dataset sintético) → `T022` (entrenamiento, evaluación, documentación de limitaciones y subida `model.tar.gz` a S3) → `T022a` (creación de modelo y endpoint SageMaker Serverless en CloudFormation) → `T023` (cliente SageMaker) → `T025` (orquestación paralela con Bedrock `T024` y presupuestos de tiempo).
- **Phase 5 (Polish & Deploy)**: Depende de `US1` y `US2` completados; ejecuta `T028a` (despliegue) → `T028b` (verificación de servicios) → `T028c` (pruebas end-to-end).

### Time Budgets (`POST /plans` Resilience)

- **API Gateway HTTP API**: `29 s` máximo.
- **Lambda `POST /plans`**: `25 s` timeout total; presupuesto objetivo `< 22 s`.
- **SageMaker Serverless (`sagemaker_client.py`)**: `10 s` timeout (si expira o falla, devuelve estimación no disponible sin inventar valores).
- **Bedrock Nova Micro (`bedrock_client.py`)**: `10 s` timeout (si expira, falla o no pasa validación, devuelve respaldo determinista de 3–5 recomendaciones).
- **Paralelismo**: `T025` ejecuta `sagemaker_client` y `bedrock_client` en paralelo (`ThreadPoolExecutor`) cuando el contexto no exige esperar la salida numérica previa, manteniendo la latencia total acotada al máximo de ambos (~10 s) y garantizando siempre la entrega del plan determinista.

### Parallel Opportunities

- **Setup**: `T002`, `T003`, `T004` en paralelo.
- **Foundational**: `T006`, `T008`, `T009` en paralelo; `T005a` y `T007` tras `T005`.
- **US1**: `T010` + `T011` (tests) en paralelo; `T012` + `T013` + `T016` en paralelo.
- **US2**: `T019` + `T020` (tests) en paralelo; `T021` y `T024` pueden avanzar en paralelo con `US1`, mientras `T022` → `T022a` → `T023` siguen secuencia estricta hasta existir el modelo y endpoint.
- **Polish**: `T027` y `T029` en paralelo antes de `T028a` → `T028b` → `T028c`.

---

## Implementation Strategy

### MVP First (Hackathon Delivery)

1. Completar **Phase 1 (Setup)** + **Phase 2 (Foundational)** (`infra/template.yaml` base en `us-east-2`, rutas/permisos API Gateway ↔ Lambda, catálogo e imágenes en S3).
2. Completar **Phase 3 (`US1`)**: validar generación determinista, error controlado `422` ante restricciones incompatibles o catálogo insuficiente, imágenes prefirmadas (`3600 s`) y videos YouTube.
3. Completar **Phase 4 (`US2`)**: generar dataset sintético (`T021`), entrenar/evaluar/documentar modelo (`T022`), desplegar SageMaker Serverless (`T022a`), integrar clientes SageMaker + Bedrock con ejecución paralela y presupuestos de tiempo (`T023`–`T025`), y actualizar UI (`T026`).
4. Completar **Phase 5 (Polish)**: `T028a` (despliegue), `T028b` (verificación de servicios en `us-east-2`), `T028c` (validación `quickstart.md`), `T029` (`README.md`) y `T030` (suite completa).
