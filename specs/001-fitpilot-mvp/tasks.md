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

- [ ] T001 Create root project directories `infra/`, `ml/`, `backend/catalog/`, `backend/src/`, `backend/tests/`, and `frontend/` per `plan.md`
- [ ] T002 Initialize Python backend project with `boto3` and `pytest` dependencies in `backend/requirements.txt` and `backend/requirements-dev.txt`
- [ ] T003 [P] Initialize ML offline environment with `xgboost`, `scikit-learn`, and `pandas` dependencies in `ml/requirements.txt`
- [ ] T004 [P] Initialize Angular 22 standalone application with Signals and Reactive Forms support in `frontend/package.json` and `frontend/angular.json`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Infraestructura base en AWS CloudFormation (`us-east-2`), catálogo curado e imágenes en S3 privado, y estructura base de Lambda/API Gateway.

**⚠️ CRITICAL**: Ninguna historia de usuario puede completarse ni probarse end-to-end sin esta fase.

- [ ] T005 Define AWS CloudFormation template for `us-east-2` with private S3 bucket (`BlockPublicAcls: true`, `BlockPublicPolicy: true` for `catalog/images/` and `ml-artifacts/`), least-privilege IAM roles, Python 3.12 Lambda function, HTTP API Gateway, and SageMaker Serverless Inference endpoint (`MemorySizeInMB: 1024`, `MaxConcurrency: 3`) in `infra/template.yaml`
- [ ] T006 Curate initial ~20–30 exercises with verified metadata, `imagen_key` (`catalog/images/...`), and verified YouTube `video_url` (`https://www.youtube.com/` or `https://youtu.be/`) in `backend/catalog/exercises.json`
- [ ] T007 [P] Prepare and upload curated exercise reference images to private S3 bucket under `catalog/images/` in `us-east-2` (documented sync steps in `infra/README.md`)
- [ ] T008 Implement Lambda router skeleton (`/health`, `/demo-profile`, `/plans`), CORS headers, structured JSON logging without PII, and error response helpers (`400`, `422`, `500`) in `backend/src/handler.py`
- [ ] T009 [P] Implement Angular HTTP API client and Signal-based session state service in `frontend/src/app/core/api.service.ts` and `frontend/src/app/core/plan-state.service.ts`

**Checkpoint**: Infraestructura CloudFormation lista, catálogo curado e imágenes en S3 privado, y esqueleto API/Frontend en su lugar.

---

## Phase 3: User Story 1 - Registro de perfil, restricciones profesionales y generación del plan (Priority: P1) 🎯 MVP

**Goal**: Permitir que el usuario (o evaluador con `/demo-profile`) ingrese perfil y restricciones profesionales, genere deterministamente un plan de 1 a 4 semanas desde el catálogo controlado y visualice cada ejercicio con imagen S3 prefirmada (3600 s) y video de YouTube durante la sesión actual.

**Independent Test**: Cargar `/demo-profile` o completar el formulario en Angular, enviar `POST /plans`, comprobar rechazo `422` si `frecuencia_semanal_objetivo > dias_disponibles_semana`, y verificar que el plan devuelto respeta restricciones, duración `1..4` semanas y muestra imagen prefirmada y enlace YouTube en cada ejercicio.

### Tests for User Story 1

- [ ] T010 [P] [US1] Write unit tests for `PerfilUsuario`, `RestriccionesProfesionales` (`frecuencia_semanal_objetivo <= frecuencia_semanal_maxima`, `frecuencia_semanal_objetivo <= dias_disponibles_semana` -> `422`), and deterministic plan builder + multimedia filter in `backend/tests/test_planner.py`
- [ ] T011 [P] [US1] Write API contract tests for `GET /health`, `GET /demo-profile`, and `POST /plans` (`200`, `400`, `422`) in `backend/tests/test_api_handlers.py`

### Implementation for User Story 1

- [ ] T012 [P] [US1] Implement input validation models (`PerfilUsuario`: `edad` optional `14..100`, `nivel_experiencia`, `objetivo`, `lugar_entrenamiento`, `dias_disponibles_semana` `1..7`, `tiempo_max_sesion_min` `15..180`, `equipamiento_disponible`, `motivacion` `1..10`, `barreras_principales` `1..4`; `RestriccionesProfesionales`: `frecuencia_semanal_objetivo` `1..7`, `frecuencia_semanal_maxima`, `duracion_max_sesion_min` `15..180`, `tipos_ejercicio_permitidos`, `tipos_ejercicio_excluidos`, `observaciones_adicionales` max 500 chars; `duracion_semanas` `1..4`) in `backend/src/models.py`
- [ ] T013 [P] [US1] Implement packaged catalog loader (`backend/catalog/exercises.json`), multimedia completeness validator (`activo == true`, non-empty `imagen_key`, valid YouTube `video_url`), and S3 presigned URL generator (`ExpiresIn=3600`) in `backend/src/catalog_store.py`
- [ ] T014 [US1] Implement deterministic plan builder respecting `frecuencia_semanal_objetivo`, `duracion_max_sesion_min`, `tiempo_max_sesion_min`, `tipos_ejercicio_permitidos` (or compatible catalog subset when omitted), `tipos_ejercicio_excluidos`, `equipamiento_disponible`, and `lugar_entrenamiento`, plus `/demo-profile` payload in `backend/src/planner.py`
- [ ] T015 [US1] Wire `GET /health`, `GET /demo-profile`, and `POST /plans` (plan generation portion) in `backend/src/handler.py`
- [ ] T016 [P] [US1] Build standalone Angular Reactive Form component for `PerfilUsuario`, `RestriccionesProfesionales`, `duracion_semanas` (`1..4`), and "Cargar perfil de demostración" button in `frontend/src/app/features/profile-form/profile-form.component.ts`
- [ ] T017 [US1] Build standalone Angular plan view component displaying weekly sessions, exercise details, S3 presigned reference image (`imagen_url`), and clickable YouTube demo link (`video_url`) during current session in `frontend/src/app/features/plan-view/plan-view.component.ts`
- [ ] T018 [US1] Configure Angular routes and connect `profile-form` → `POST /plans` → `plan-view` with Spanish validation/error messages (`422` incompatibility alerts) in `frontend/src/app/app.routes.ts`

**Checkpoint**: User Story 1 es funcional e independiente: el plan determinista con imágenes S3 y videos YouTube funciona end-to-end.

---

## Phase 4: User Story 2 - Estimación experimental de adherencia y recomendaciones prácticas (Priority: P2)

**Goal**: Integrar el modelo XGBoost entrenado con datos sintéticos binarios `{0, 1}` en SageMaker Serverless (`us-east-2`), generar 3–5 recomendaciones en español con Amazon Bedrock Nova Micro (`us-east-2`), validar deterministamente la salida generativa y proveer respaldos diferenciados.

**Independent Test**: Enviar `POST /plans` y comprobar que `estimacion_adherencia` devuelve indicador `5..95`, `categoria_orientativa` (`Baja`/`Media`/`Alta`) y `aviso_transparencia`; comprobar que `recomendaciones.items` tiene 3–5 ítems en español sin alterar el plan; y probar ambos fallbacks deterministas ante fallo/timeout simulado.

### Tests for User Story 2

- [ ] T019 [P] [US2] Write unit tests for Bedrock deterministic validator (JSON schema, `3..5` items, clinical/nutritional keyword rejection, URL rejection, plan-mutation rejection) and Bedrock fallback in `backend/tests/test_bedrock_validator.py`
- [ ] T020 [P] [US2] Write unit tests for SageMaker 12-feature CSV payload builder, `[0.05, 0.95]` clipping to `5..95` (`Baja`/`Media`/`Alta`), and SageMaker deterministic fallback in `backend/tests/test_sagemaker_client.py`

### Implementation for User Story 2

- [ ] T021 [P] [US2] Implement reproducible synthetic dataset generator (~2,500 rows, `seed=42`, 12 features, binary `{0, 1}` target) in `ml/generate_synthetic_data.py` and document assumptions/distributions in `ml/README.md`
- [ ] T022 [US2] Implement XGBoost (`reg:squarederror`) training and `model.tar.gz` packaging script + upload to `s3://<bucket>/ml-artifacts/` in `ml/train_and_package.py`
- [ ] T023 [P] [US2] Implement SageMaker Serverless Runtime client (`us-east-2`, 15 s timeout, 12-feature `text/csv`, `clip(y_hat, 0.05, 0.95)` -> `indicador_numerico` `5..95` + `categoria_orientativa`, fixed `aviso_transparencia`) and independent deterministic fallback (`origen: "respaldo_determinista"`) in `backend/src/sagemaker_client.py`
- [ ] T024 [P] [US2] Implement Amazon Bedrock Converse client (`amazon.nova-micro-v1:0`, `us-east-2`, 12 s timeout, sanitized Spanish context), strict deterministic output validator, and independent deterministic fallback (`origen: "respaldo_determinista"`) in `backend/src/bedrock_client.py`
- [ ] T025 [US2] Integrate `sagemaker_client` and `bedrock_client` into `POST /plans` response assembly (`estimacion_adherencia` + `recomendaciones`) in `backend/src/handler.py`
- [ ] T026 [US2] Update `plan-view` Angular component to render `estimacion_adherencia` (numeric indicator, orientative category, mandatory synthetic-data transparency notice) and 3–5 `recomendaciones` cards in `frontend/src/app/features/plan-view/plan-view.component.ts`

**Checkpoint**: User Stories 1 y 2 completas; flujo completo del MVP operativo con SageMaker, Bedrock, validaciones y respaldos.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Despliegue en `us-east-2`, pruebas integrales de `quickstart.md`, documentación pública y entregables de la hackathon.

- [ ] T027 [P] Configure AWS Amplify hosting build settings (`amplify.yml`) and environment API URL for Angular 22 frontend in `frontend/amplify.yml`
- [ ] T028 Deploy CloudFormation stack in `us-east-2`, verify Bedrock Nova Micro model access and SageMaker Serverless endpoint, and run end-to-end scenarios from `specs/001-fitpilot-mvp/quickstart.md`
- [ ] T029 [P] Write public GitHub `README.md` documenting FitPilot AI architecture (`us-east-2`), AWS services, clinical limits, synthetic binary `{0, 1}` dataset transparency, and setup/demo instructions in `README.md`
- [ ] T030 Execute full `pytest` and Angular unit test suites and verify zero secrets or out-of-scope features before final demo recording

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: Sin dependencias; inicia inmediatamente.
- **Phase 2 (Foundational)**: Depende de Phase 1; bloquea `US1` y `US2` (especialmente CloudFormation, catálogo e imágenes S3).
- **Phase 3 (User Story 1 — P1)**: Depende de Phase 2. Entrega un MVP determinista funcional por sí solo.
- **Phase 4 (User Story 2 — P2)**: Depende de Phase 2 y se integra en `POST /plans` y `plan-view` de `US1` (los módulos `ml/`, `sagemaker_client.py` y `bedrock_client.py` pueden desarrollarse en paralelo con `US1`).
- **Phase 5 (Polish & Deploy)**: Depende de `US1` y `US2` completados.

### Parallel Opportunities

- **Setup**: `T002`, `T003`, `T004` en paralelo.
- **Foundational**: `T006`, `T007`, `T008`, `T009` en paralelo tras `T005` (o `T006`+`T009` en paralelo con `T005`).
- **US1**: `T010` + `T011` (tests) en paralelo; `T012` + `T013` + `T016` en paralelo.
- **US2**: `T019` + `T020` (tests) en paralelo; `T021` + `T023` + `T024` en paralelo.

---

## Implementation Strategy

### MVP First (Hackathon Delivery)

1. Completar **Phase 1 (Setup)** + **Phase 2 (Foundational)** (`infra/template.yaml` en `us-east-2`, catálogo e imágenes en S3).
2. Completar **Phase 3 (`US1`)**: validar generación determinista, reglas profesionales (`422`), imágenes prefirmadas (3600 s) y videos YouTube.
3. Completar **Phase 4 (`US2`)**: entrenar/subir modelo XGBoost a S3, activar SageMaker Serverless + Bedrock Nova Micro con validadores y respaldos.
4. Completar **Phase 5 (Polish)**: desplegar en AWS Amplify, ejecutar `quickstart.md` en `us-east-2` y completar `README.md` para la entrega.
