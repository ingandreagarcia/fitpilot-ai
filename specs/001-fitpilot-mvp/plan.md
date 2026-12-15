# Implementation Plan: FitPilot AI MVP

**Branch**: `001-fitpilot-mvp` | **Date**: 2026-12-13 | **Spec**: [spec.md](file:///home/andreag/proyects/fitpilot-ai/specs/001-fitpilot-mvp/spec.md)

**Input**: Feature specification from `/specs/001-fitpilot-mvp/spec.md`

## Summary

FitPilot AI MVP se implementa como una aplicación web pública en español desplegada en **AWS `us-east-2` (US East - Ohio)** sobre el stack oficial: frontend en Angular 22 (standalone, Signals y formularios reactivos) alojado en AWS Amplify, API HTTP en Amazon API Gateway conectada a AWS Lambda (Python 3.12) con el catálogo JSON empaquetado junto al código, almacenamiento privado en Amazon S3 **exclusivamente** para las imágenes del catálogo (servidas vía URLs prefirmadas de 3600 s) y los artefactos del modelo ML, inferencia económica en Amazon SageMaker Serverless Inference (XGBoost entrenado con datos sintéticos binarios `{0, 1}` y `reg:squarederror`) y generación de recomendaciones en Amazon Bedrock (Amazon Nova Micro) protegida por validación determinista y respaldos seguros en Lambda. El plan generado se visualiza en la sesión actual del navegador; la persistencia de planes, los tokens de acceso y el registro de cumplimiento de sesiones quedan aplazados como evolución futura (Post-MVP). Toda la infraestructura se define en AWS CloudFormation.

## Technical Context

**Language/Version**: Frontend TypeScript / Angular 22; Backend Python 3.12 (AWS Lambda); IaC YAML (AWS CloudFormation).

**Primary Dependencies**: Angular 22 (`@angular/core` Signals, standalone components, `@angular/forms` ReactiveFormsModule), `boto3` (AWS SDK para S3, SageMaker Runtime y Bedrock Runtime), `xgboost` / `scikit-learn` / `pandas` (solo para generación y entrenamiento offline del modelo sintético en `ml/`).

**Storage**: Amazon S3 en `us-east-2` (bucket privado único con bloqueo de acceso público) utilizado exclusivamente para imágenes del catálogo (`catalog/images/`) y artefactos del modelo ML (`ml-artifacts/`). El catálogo `backend/catalog/exercises.json` se empaqueta con Lambda; sin persistencia de planes ni sesiones en el MVP.

**Testing**: `pytest` (reglas deterministas de plan, validación de frecuencia objetivo vs. máxima, validador de Bedrock, respaldos y contratos API en backend); pruebas unitarias Angular (`Jasmine`/`Karma` o `Vitest` según CLI de Angular 22) para formularios y Signals.

**Target Platform**: Navegador web moderno (desktop y móvil responsivo) vía AWS Amplify + serverless AWS en **`us-east-2` (US East - Ohio)** (disponibilidad verificada de Bedrock `amazon.nova-micro-v1:0` y SageMaker Serverless Inference).

**Project Type**: Web application (frontend SPA + backend serverless API + pipeline ML offline).

**Performance Goals**: Generación de plan + inferencia + recomendaciones < 15 s (incluyendo posible *cold start* de SageMaker Serverless).

**Constraints**: Presupuesto acotado de hackathon (SageMaker Serverless Inference para evitar instancias 24/7); sin base de datos adicional; sin autenticación ni PII innecesaria; timeout API Gateway HTTP API (máx. 30 s).

**Scale/Scope**: MVP demostrable de hackathon (decenas/cientos de evaluadores concurrentes bajos, planes de 1 a 4 semanas, catálogo curado inicial de ~20–30 ejercicios verificados).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Principio I (Autoridad Profesional y Límites Clínicos)**: **PASA**. El backend valida `frecuencia_semanal_objetivo <= frecuencia_semanal_maxima` y `frecuencia_semanal_objetivo <= dias_disponibles_semana`, devolviendo `HTTP 422` ante incompatibilidades sin modificar restricciones. Sin diagnósticos, tratamientos ni nutrición.
- **Principio II (Separación de Responsabilidades e IA Responsable)**: **PASA**. Backend Python construye el plan deterministamente; SageMaker XGBoost solo estima adherencia experimental; Bedrock Nova Micro solo redacta 3–5 recomendaciones de organización/constancia y pasa por un validador determinista obligatorio con respaldo seguro.
- **Principio III (Transparencia del Modelo Predictivo y Datos Sintéticos)**: **PASA**. Dataset sintético documentado (`ml/README.md` + `research.md`), sin historial previo de usuario, sin reentrenamiento automático, y aviso fijo obligatorio en API y UI indicando carácter experimental y orientativo.
- **Principio IV (Fidelidad al Stack Tecnológico Oficial)**: **PASA**. Angular 22, Amplify, API Gateway, Lambda Python, SageMaker XGBoost, Bedrock Nova Micro, S3, CloudFormation y GitHub. Cero servicios o bases de datos adicionales.
- **Principio V (Contención del Alcance del MVP)**: **PASA**. Incluye exactamente el flujo principal del MVP (perfil, restricciones, generación determinista, catálogo controlado S3/YouTube, SageMaker, Bedrock y visualización en sesión actual) y aplaza persistencia, tokens y seguimiento de sesiones sin violar el enfoque YAGNI.
- **Principio VI (Seguridad, Privacidad y Mínimo Privilegio)**: **PASA**. S3 privado (`BlockPublicAcls` y `BlockPublicPolicy`), acceso a imágenes vía URLs prefirmadas generadas en Lambda, sin almacenamiento de datos de planes o sesiones de usuario en servidor (minimización máxima de PII), roles IAM acotados en CloudFormation y cero secretos en repo/frontend.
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
│   └── catalog_store.py          # Lectura de catálogo empaquetado y generación de URLs prefirmadas S3 (3600 s)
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
            └── plan-view/        # Vista de plan en sesión actual, imágenes S3, videos YouTube, estimación y recomendaciones
```

**Structure Decision**: Estructura modular dividida en cuatro carpetas raíz claras (`infra/`, `ml/`, `backend/`, `frontend/`) que reflejan directamente los componentes del stack oficial y facilitan el despliegue independiente con CloudFormation y AWS Amplify dentro del plazo de la hackathon.

## Complexity Tracking

*Sin violaciones a la Constitución; no se requieren justificaciones de complejidad.*

## Decisiones Técnicas, Supuestos, Riesgos y Preguntas Pendientes

### Decisiones Técnicas Clave
1. **Región AWS `us-east-2` (US East - Ohio)**: verificada la disponibilidad nativa de Amazon Bedrock `amazon.nova-micro-v1:0` y Amazon SageMaker Serverless Inference.
2. **SageMaker Serverless Inference (`MemorySizeInMB: 1024`, `MaxConcurrency: 3`)**: evita cargos por instancias encendidas 24/7 mientras mantiene inferencia real en SageMaker XGBoost.
3. **Frecuencia objetivo vs. frecuencia máxima**: `frecuencia_semanal_objetivo` fija el número exacto de sesiones semanales del plan; `frecuencia_semanal_maxima` define el techo permitido (`>= objetivo`); si `objetivo > dias_disponibles_semana`, se retorna `HTTP 422` sin alterar silenciosamente la indicación profesional.
4. **Visualización en sesión actual (alcance MVP simplificado)**: `POST /plans` devuelve el plan completo al frontend (Angular Signals). Persistencia de planes en S3, tokens de acceso y registro de sesiones quedan aplazados a evolución futura (Post-MVP).
5. **Multimedia verificada con bucket S3 privado + YouTube**: imágenes del catálogo almacenadas en S3 privado y servidas mediante URLs prefirmadas generadas en `POST /plans` con vigencia de **3600 segundos** desde su generación (después de expirar, las imágenes pueden dejar de estar disponibles aunque el plan siga visible); videos como URLs verificadas de YouTube. El archivo `exercises.json` se empaqueta con el código de Lambda.

### Supuestos
- La cuenta AWS utilizada para la hackathon tiene habilitado el acceso al modelo `amazon.nova-micro-v1:0` en Amazon Bedrock en `us-east-2`.
- Las ~20–30 imágenes y enlaces de YouTube del catálogo inicial se curarán y verificarán manualmente antes de sincronizar el catálogo a S3.
- El volumen de tráfico durante la evaluación de la hackathon se mantiene dentro de la concurrencia configurada en SageMaker Serverless y Lambda.

### Riesgos y Mitigaciones
- **Cold start de SageMaker Serverless (2–6 s) o timeout**: mitigado con timeout explícito de 15 s en Lambda y respaldo determinista transparente que evita bloquear la entrega del plan.
- **Rechazo o formato inesperado de Amazon Nova Micro**: mitigado solicitando JSON estricto, aplicando validación determinista en Python y con respaldo curado en español.
- **Expiración de URL prefirmada tras 3600 segundos**: las URLs prefirmadas tienen vigencia de 3600 s desde su generación; pasado ese tiempo las imágenes pueden dejar de cargar aunque el plan siga visible en memoria, lo cual se documenta y mitiga permitiendo generar nuevamente el plan si se requiere.

### Decisiones y Limitaciones Pendientes de Validación
1. **Acceso al modelo en Bedrock (`us-east-2`)**: confirmar en la consola AWS de la cuenta objetivo que `amazon.nova-micro-v1:0` está habilitado y sin restricciones de cuota antes del despliegue.
2. **Curaduría de activos multimedia**: definir y verificar manualmente el conjunto exacto de ~20–30 imágenes libres/propias para `catalog/images/` en S3 y sus enlaces correspondientes en YouTube.
3. **Evolución Post-MVP**: cuando se retome la persistencia de planes y registro de sesiones, validar el mecanismo de `access_token` y almacenamiento en S3 sin afectar el alcance actual.
