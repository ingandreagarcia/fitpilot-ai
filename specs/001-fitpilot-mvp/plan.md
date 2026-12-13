# Implementation Plan: FitPilot AI MVP

**Branch**: `001-fitpilot-mvp` | **Date**: 2026-12-12 | **Spec**: [spec.md](file:///home/andreag/proyects/fitpilot-ai/specs/001-fitpilot-mvp/spec.md)

**Input**: Feature specification from `/specs/001-fitpilot-mvp/spec.md`

## Summary

FitPilot AI MVP se implementa como una aplicación web pública en español sobre el stack oficial de AWS: frontend en Angular 22 (standalone, Signals y formularios reactivos) alojado en AWS Amplify, API HTTP en Amazon API Gateway conectada a AWS Lambda (Python 3.12), almacenamiento privado en Amazon S3 (catálogo controlado, imágenes de referencia servidas vía URLs prefirmadas, planes y registros individuales de sesiones protegidos por `plan_id` + `access_token`), inferencia económica en Amazon SageMaker Serverless Inference (XGBoost entrenado con datos sintéticos) y generación de recomendaciones en Amazon Bedrock (Amazon Nova Micro) protegida por validación determinista y respaldos seguros en Lambda. Toda la infraestructura se define en AWS CloudFormation.

## Technical Context

**Language/Version**: Frontend TypeScript / Angular 22; Backend Python 3.12 (AWS Lambda); IaC YAML (AWS CloudFormation).

**Primary Dependencies**: Angular 22 (`@angular/core` Signals, standalone components, `@angular/forms` ReactiveFormsModule), `boto3` (AWS SDK para S3, SageMaker Runtime y Bedrock Runtime), `xgboost` / `scikit-learn` / `pandas` (solo para generación y entrenamiento offline del modelo sintético en `ml/`).

**Storage**: Amazon S3 (bucket privado único con bloqueo de acceso público: `catalog/`, `plans/`, `ml-artifacts/`).

**Testing**: `pytest` (reglas deterministas de plan, validación de frecuencia objetivo vs. máxima, validador de Bedrock, respaldos y contratos API en backend); pruebas unitarias Angular (`Jasmine`/`Karma` o `Vitest` según CLI de Angular 22) para formularios y Signals.

**Target Platform**: Navegador web moderno (desktop y móvil responsivo) vía AWS Amplify + serverless AWS (`us-east-1` recomendado por disponibilidad de Bedrock Nova Micro y SageMaker).

**Project Type**: Web application (frontend SPA + backend serverless API + pipeline ML offline).

**Performance Goals**: Generación de plan + inferencia + recomendaciones < 15 s (incluyendo posible *cold start* de SageMaker Serverless); consulta de plan y registro de sesión < 1.5 s.

**Constraints**: Presupuesto acotado de hackathon (SageMaker Serverless Inference para evitar instancias 24/7); sin base de datos adicional; sin autenticación ni PII innecesaria; timeout API Gateway HTTP API (máx. 30 s).

**Scale/Scope**: MVP demostrable de hackathon (decenas/cientos de evaluadores concurrentes bajos, planes de 1 a 4 semanas, catálogo curado inicial de ~20–30 ejercicios verificados).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Principio I (Autoridad Profesional y Límites Clínicos)**: **PASA**. El backend valida `frecuencia_semanal_objetivo <= frecuencia_semanal_maxima` y `frecuencia_semanal_objetivo <= dias_disponibles_semana`, devolviendo `HTTP 422` ante incompatibilidades sin modificar restricciones. Sin diagnósticos, tratamientos ni nutrición.
- **Principio II (Separación de Responsabilidades e IA Responsable)**: **PASA**. Backend Python construye el plan deterministamente; SageMaker XGBoost solo estima adherencia experimental; Bedrock Nova Micro solo redacta 3–5 recomendaciones de organización/constancia y pasa por un validador determinista obligatorio con respaldo seguro.
- **Principio III (Transparencia del Modelo Predictivo y Datos Sintéticos)**: **PASA**. Dataset sintético documentado (`ml/README.md` + `research.md`), sin historial previo de usuario, sin reentrenamiento automático, y aviso fijo obligatorio en API y UI indicando carácter experimental y orientativo.
- **Principio IV (Fidelidad al Stack Tecnológico Oficial)**: **PASA**. Angular 22, Amplify, API Gateway, Lambda Python, SageMaker XGBoost, Bedrock Nova Micro, S3, CloudFormation y GitHub. Cero servicios o bases de datos adicionales.
- **Principio V (Contención del Alcance del MVP)**: **PASA**. Incluye exactamente los flujos P1–P3 y excluye portal profesional, wearables, nutrición, app móvil, chatbot y reentrenamiento.
- **Principio VI (Seguridad, Privacidad y Mínimo Privilegio)**: **PASA**. S3 privado (`BlockPublicAcls` y `BlockPublicPolicy`), acceso a imágenes vía URLs prefirmadas renovadas en Lambda, acceso a planes protegido por `plan_id` (UUID v4) + `X-Plan-Token` almacenado como hash SHA-256, roles IAM acotados en CloudFormation y cero secretos en repo/frontend.
- **Principio VII (Calidad, SDD y Observabilidad)**: **PASA**. Flujo SDD respetado, pruebas `pytest`/Angular planificadas, logs JSON estructurados sin PII en Lambda y manejo resiliente de timeouts de SageMaker/Bedrock.

*Re-evaluación Post-Diseño (Phase 1)*: **PASA** sin violaciones ni excepciones en `Complexity Tracking`.

## Project Structure

### Documentation (this feature)

```text
specs/001-fitpilot-mvp/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── checklists/
│   └── requirements.md
└── contracts/
    ├── api-contract.yaml
    └── ai-contracts.md
```

### Source Code (repository root)

```text
infra/
└── template.yaml                 # AWS CloudFormation (S3 privado, IAM mínimo privilegio, Lambda, API Gateway, SageMaker Serverless)

ml/
├── README.md                     # Documentación explícita del dataset sintético y supuestos
├── generate_synthetic_data.py    # Generador reproducible (seed=42) de datos sintéticos
└── train_and_package.py          # Entrenamiento local/SageMaker XGBoost y empaquetado model.tar.gz para S3

backend/
├── catalog/
│   └── exercises.json            # Catálogo controlado de ejercicios y metadatos multimedia
├── src/
│   ├── handler.py                # Punto de entrada Lambda (enrutador API Gateway HTTP API)
│   ├── models.py                 # Validación de entrada, frecuencia objetivo vs. máxima, restricciones
│   ├── planner.py                # Constructor determinista del plan (1-4 semanas) + filtro multimedia
│   ├── sagemaker_client.py       # Invocación SageMaker Serverless + respaldo determinista
│   ├── bedrock_client.py         # Invocación Nova Micro + validador determinista + respaldo seguro
│   └── storage.py                # Persistencia S3 (planes, sesiones independientes, URLs prefirmadas, hashes)
└── tests/
    ├── test_planner.py
    ├── test_bedrock_validator.py
    └── test_api_handlers.py

frontend/
├── angular.json
├── package.json
└── src/
    └── app/
        ├── app.routes.ts
        ├── core/
        │   ├── api.service.ts
        │   └── plan-state.service.ts
        └── features/
            ├── profile-form/     # Formulario reactivo + carga de perfil demo
            └── plan-view/        # Vista de plan, imágenes/videos, estimación, recomendaciones y registro de sesiones
```

**Structure Decision**: Estructura modular dividida en cuatro carpetas raíz claras (`infra/`, `ml/`, `backend/`, `frontend/`) que reflejan directamente los componentes del stack oficial y facilitan el despliegue independiente con CloudFormation y AWS Amplify dentro del plazo de la hackathon.

## Complexity Tracking

*Sin violaciones a la Constitución; no se requieren justificaciones de complejidad.*

## Decisiones Técnicas, Supuestos, Riesgos y Preguntas Pendientes

### Decisiones Técnicas Clave
1. **SageMaker Serverless Inference (`MemorySizeInMB: 1024`, `MaxConcurrency: 3`)**: evita cargos por instancias encendidas 24/7 mientras mantiene inferencia real en SageMaker XGBoost.
2. **Frecuencia objetivo vs. frecuencia máxima**: `frecuencia_semanal_objetivo` fija el número exacto de sesiones semanales del plan; `frecuencia_semanal_maxima` define el techo permitido (`>= objetivo`); si `objetivo > dias_disponibles_semana`, se retorna `HTTP 422` sin alterar silenciosamente la indicación profesional.
3. **Seguridad sin autenticación**: `plan_id` (UUID v4) + `access_token` opaco (256 bits) verificado por hash SHA-256 en S3 vía header `X-Plan-Token`.
4. **Multimedia verificada con bucket S3 privado**: imágenes del catálogo almacenadas en S3 privado y servidas mediante URLs prefirmadas renovadas en cada `POST /plans` y `GET /plans/{planId}`; videos como URLs `https://` curadas.
5. **Persistencia de sesiones sin colisiones**: un objeto S3 por sesión (`plans/{plan_id}/sessions/{session_id}.json`) con `ETag`/`If-Match`.

### Supuestos
- La cuenta AWS utilizada para la hackathon tiene habilitado el acceso al modelo `amazon.nova-micro-v1:0` en Amazon Bedrock en la región de despliegue (p. ej. `us-east-1`).
- Las ~20–30 imágenes y URLs de videos demostrativos del catálogo inicial se curarán y verificarán manualmente antes de sincronizar el catálogo a S3.
- El volumen de tráfico durante la evaluación de la hackathon se mantiene dentro de la concurrencia configurada en SageMaker Serverless y Lambda.

### Riesgos y Mitigaciones
- **Cold start de SageMaker Serverless (2–6 s) o timeout**: mitigado con timeout explícito de 15 s en Lambda y respaldo determinista transparente que evita bloquear la entrega del plan.
- **Rechazo o formato inesperado de Amazon Nova Micro**: mitigado solicitando JSON estricto, aplicando validación determinista en Python y con respaldo curado en español.
- **Expiración de URLs prefirmadas de imágenes al consultar días después**: mitigado regenerando las URLs prefirmadas en cada llamada a `GET /plans/{planId}`.

### Preguntas Pendientes (Operativas para Tareas / Implementación)
1. ¿Cuál será la fuente exacta de las imágenes y enlaces de videos curados inicialmente (por ejemplo, imágenes propias/licencia libre subidas a `catalog/images/` y URLs verificadas de YouTube/Vimeo o recursos institucionales)?
2. ¿En qué región AWS específica (`us-east-1` recomendada por disponibilidad de Bedrock Nova Micro) se desplegará el stack de CloudFormation?
