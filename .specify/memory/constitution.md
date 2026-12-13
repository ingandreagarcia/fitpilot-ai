<!--
Sync Impact Report
- Version: 1.0.0 (Ratified: 2026-12-12, Last Amended: 2026-12-12)
- Action: Cleaned up leftover template placeholders and example comments; reorganized Principles I–VII with explicit Description, Mandatory Rules, and Verification Criteria; reinforced ML transparency (Principio III) and strict separation of responsibilities (Principio II).
- Pending architectural decisions (to be resolved in /speckit-specify and /speckit-plan without assuming):
  1. Concrete mechanism for secure unauthenticated plan lookup in Amazon S3 without enumeration risk.
  2. Concrete mechanism and object structure for session logging persistence in Amazon S3 without a database.
  3. Concrete deterministic validation rules / guardrails and fallback behavior for Amazon Bedrock (Amazon Nova Micro) outputs.
  4. Schema, generation assumptions, and documentation location for the initial synthetic dataset.
-->
# FitPilot AI Constitution

## Core Principles

### I. Autoridad Profesional, Restricciones de Entrenamiento y Límites Clínicos (NO NEGOCIABLE)

FitPilot AI es un copiloto inteligente orientado exclusivamente a mejorar la adherencia y la organización de los planes de entrenamiento. No es un dispositivo médico ni sustituye la orientación, prescripción o supervisión de profesionales de la salud o del entrenamiento físico. El sistema respeta de forma absoluta la autoridad del profesional que definió los objetivos y recomendaciones iniciales del usuario.

**Reglas obligatorias**:
- El sistema NO DEBE realizar diagnósticos médicos, prescribir tratamientos, emitir recomendaciones nutricionales ni predecir resultados clínicos o físicos.
- El backend DEBE construir las propuestas de entrenamiento (de hasta cuatro semanas) respetando estrictamente las restricciones, objetivos, disponibilidad, equipamiento, barreras y recomendaciones profesionales registradas por el usuario.
- El sistema NO DEBE modificar, relajar ni contradecir las restricciones o recomendaciones profesionales ingresadas.

**Criterios de verificación**:
- Pruebas automatizadas de reglas de negocio que demuestren que el 100 % de los planes generados respetan las restricciones y parámetros profesionales configurados.
- Revisión de esquemas de datos, prompts e interfaz de usuario para confirmar la ausencia total de diagnósticos, tratamientos, nutrición o promesas de resultados físicos/clínicos.

### II. Separación de Responsabilidades e IA Responsable (NO NEGOCIABLE)

La arquitectura de FitPilot AI separa estrictamente la construcción determinista del plan, la estimación estadística experimental y la generación de recomendaciones de organización, evitando que los modelos de IA tomen decisiones autónomas sobre la prescripción del entrenamiento.

**Reglas obligatorias**:
- **Backend (AWS Lambda con Python)**: ejecuta exclusivamente la lógica determinista de negocio y construye el plan de entrenamiento respetando las restricciones profesionales.
- **Machine Learning (Amazon SageMaker AI con XGBoost)**: realiza únicamente la estimación experimental de adherencia sobre el plan propuesto.
- **IA Generativa (Amazon Bedrock con Amazon Nova Micro)**: interpreta la estimación experimental y genera explicaciones y recomendaciones enfocadas en organización y constancia; NO DEBE modificar autónomamente la frecuencia, duración, ejercicios aprobados ni ninguna restricción profesional.
- **Validación obligatoria en Backend**: toda respuesta generada por Amazon Bedrock DEBE pasar por una validación determinista en el backend (estructura, formato y cumplimiento de restricciones) antes de mostrarse al usuario, activando una respuesta segura de respaldo si la validación falla.

**Criterios de verificación**:
- Pruebas unitarias y de contrato que verifiquen que ninguna salida de Bedrock puede alterar parámetros estructurales del plan.
- Pruebas de integración que confirmen el bloqueo o reemplazo automático de respuestas generativas inválidas antes de llegar al frontend.

### III. Transparencia del Modelo Predictivo y Datos Sintéticos

El modelo predictivo inicial de adherencia en Amazon SageMaker AI (XGBoost) se entrena exclusivamente con datos sintéticos y tiene carácter experimental. Su propósito es orientar al usuario y servir como insumo para las recomendaciones de organización, nunca como una medición clínica o científica validada.

**Reglas obligatorias**:
- La naturaleza sintética del dataset inicial DEBE documentarse explícitamente en el repositorio (esquema, supuestos y método de generación).
- La predicción de adherencia DEBE presentarse en la interfaz de usuario como experimental y orientativa.
- El sistema NO DEBE presentar la estimación como una probabilidad científicamente validada o calibrada, ni realizar afirmaciones sobre resultados reales de adherencia.
- El MVP excluye el reentrenamiento automático del modelo; cualquier actualización requiere versionado explícito de artefactos en Amazon S3 y validación manual previa.

**Criterios de verificación**:
- Existencia de documentación técnica del dataset sintético en el repositorio.
- Presencia de un aviso visible y explícito en la interfaz de usuario junto a la estimación de adherencia indicando su carácter experimental, orientativo y basado en datos sintéticos.
- Ausencia de flujos o pipelines de reentrenamiento automático en las plantillas de infraestructura.

### IV. Fidelidad al Stack Tecnológico Oficial

FitPilot AI DEBE construirse estrictamente sobre el conjunto de tecnologías definidas para el proyecto, evitando complejidad innecesaria o desviaciones arquitectónicas no aprobadas.

**Reglas obligatorias**:
- El sistema DEBE utilizar exclusivamente: Angular 22 (componentes standalone, Signals y formularios reactivos) alojado en AWS Amplify para el frontend; Amazon API Gateway como puerta de entrada API; AWS Lambda con Python para el backend; Amazon SageMaker AI con algoritmo XGBoost para ML; Amazon Bedrock con Amazon Nova Micro para IA Generativa; Amazon S3 para almacenamiento; AWS CloudFormation como Infraestructura como Código; y GitHub para control de versiones.
- NO DEBEN incorporarse bases de datos adicionales, frameworks alternativos, proveedores de IA externos ni herramientas de IaC distintas a AWS CloudFormation sin una enmienda previa a esta Constitución.

**Criterios de verificación**:
- Auditoría de dependencias (`package.json`, dependencias Python), plantillas de AWS CloudFormation y arquitectura en cada Pull Request para confirmar cero servicios o librerías fuera del stack autorizado.

### V. Contención Estricta del Alcance del MVP (YAGNI)

El desarrollo se limita al alcance funcional mínimo viable definido para demostrar el valor del copiloto de adherencia, bloqueando cualquier expansión no contemplada.

**Reglas obligatorias**:
- El MVP DEBE incluir únicamente: registro de perfil sin autenticación, configuración de objetivos y recomendaciones profesionales, generación de plan de hasta cuatro semanas, estimación de adherencia mediante SageMaker, recomendaciones de constancia con Bedrock, consulta del plan, registro básico de sesiones e interfaz web pública y demostrable.
- Quedan explícitamente excluidos del MVP: portal para profesionales, diagnósticos o tratamientos, nutrición, integraciones con wearables, aplicación móvil nativa, chatbot conversacional avanzado y reentrenamiento automático del modelo.

**Criterios de verificación**:
- Cada especificación (`/speckit-specify`), plan técnico (`/speckit-plan`) y Pull Request DEBE superar una revisión explícita de alcance que confirme la ausencia de funcionalidades excluidas.

### VI. Seguridad, Privacidad sin Autenticación y Mínimo Privilegio

Al operar mediante una interfaz web pública y sin autenticación de usuarios en el MVP, el diseño DEBE minimizar riesgos de exposición de datos y aplicar controles estrictos de acceso en la nube.

**Reglas obligatorias**:
- El sistema DEBE minimizar la recolección de datos personales identificables (PII) al mínimo indispensable para el flujo funcional.
- Los buckets de Amazon S3 DEBEN permanecer privados (bloqueo de acceso público activado) y ser accesibles únicamente desde AWS Lambda detrás de Amazon API Gateway.
- Toda política IAM definida en AWS CloudFormation DEBE aplicar el principio de mínimo privilegio entre API Gateway, Lambda, SageMaker, Bedrock, S3 y Amplify.
- Ninguna credencial, clave de API ni secreto DEBE residir en el frontend ni en el repositorio de GitHub.
- *Decisiones pendientes de definición*: Los mecanismos concretos para garantizar el acceso seguro a los planes sin autenticación (p. ej., prevención de enumeración) y la estrategia de persistencia de sesiones en Amazon S3 sin base de datos deberán definirse explícitamente en `/speckit-specify` y `/speckit-plan` antes de implementar.

**Criterios de verificación**:
- Inspección de plantillas CloudFormation confirmando políticas IAM acotadas y bloqueo de acceso público en S3.
- Validación de esquemas de entrada en API Gateway/Lambda y escaneo de secretos en el repositorio.

### VII. Calidad de Ingeniería, SDD y Observabilidad

El desarrollo de FitPilot AI se rige por Specification-Driven Development (SDD), asegurando trazabilidad completa desde la especificación hasta la verificación automatizada.

**Reglas obligatorias**:
- Toda funcionalidad DEBE seguir el flujo SDD (`spec.md` → `plan.md` → `tasks.md` → implementación); no se implementará código de aplicación sin especificación y criterios de aceptación verificables.
- El frontend (Angular 22 con Signals, standalone y formularios reactivos) y el backend (AWS Lambda en Python) DEBEN contar con pruebas automatizadas para reglas de negocio, contratos de API y manejo resiliente de errores o tiempos de espera de SageMaker y Bedrock.
- El backend DEBE emitir logs estructurados (sin exponer PII) que permitan trazar cada solicitud entre API Gateway, Lambda, SageMaker y Bedrock.

**Criterios de verificación**:
- Ejecución satisfactoria de pruebas unitarias y de contrato en GitHub antes de integrar cambios en la rama principal.
- Verificación de logs estructurados y manejo de fallos en pruebas de integración del backend.

## Restricciones Tecnológicas y de Alcance

- **Frontend**: Angular 22 (componentes standalone, Signals y formularios reactivos) alojado en AWS Amplify como interfaz web pública y demostrable.
- **API y Backend**: Amazon API Gateway + AWS Lambda (Python), responsable de la lógica determinista, construcción del plan (máximo 4 semanas), orquestación de SageMaker/Bedrock y validación obligatoria de salidas generativas.
- **ML e IA Generativa**: Amazon SageMaker AI (XGBoost con datos sintéticos, estimación experimental) y Amazon Bedrock (Amazon Nova Micro para explicación y recomendaciones de organización).
- **Almacenamiento e IaC**: Amazon S3 (buckets privados) y AWS CloudFormation como única fuente de verdad de infraestructura.
- **Exclusiones del MVP**: Portal para profesionales, diagnósticos o tratamientos, nutrición, wearables, aplicación móvil nativa, chatbot conversacional avanzado y reentrenamiento automático.

## Flujo de Desarrollo y Puertas de Calidad

1. **Especificación (`/speckit-specify`)**: Define requisitos funcionales, límites clínicos y criterios de aceptación sin exceder el alcance del MVP.
2. **Planificación (`/speckit-plan`)**: Define contratos de API, arquitectura en CloudFormation, mecanismo concreto de acceso seguro a planes sin autenticación, estrategia de persistencia de sesiones en S3 y validación determinista de Bedrock, superando la verificación contra esta Constitución.
3. **Tareas e Implementación (`/speckit-tasks` → `/speckit-implement`)**: Desarrollo incremental respaldado por pruebas automatizadas y trazabilidad SDD.
4. **Revisión de Pull Requests**: Todo PR en GitHub DEBE validar el cumplimiento de los Principios I–VII, ausencia de secretos, validez de plantillas CloudFormation y aprobación de pruebas.

## Governance

Esta Constitución prevalece sobre cualquier otra práctica, guía ad-hoc o decisión de implementación en FitPilot AI. Toda especificación, plan técnico y Pull Request DEBE verificar explícitamente su cumplimiento; cualquier excepción o complejidad adicional requiere justificación documentada y aprobación previa.

Las enmiendas a esta Constitución requieren: (1) propuesta documentada con el motivo del cambio y su impacto en especificaciones o arquitectura existentes, (2) actualización de la versión siguiendo versionado semántico (`MAJOR` para cambios incompatibles o eliminación/redefinición de principios, `MINOR` para nuevos principios o ampliaciones materiales, `PATCH` para aclaraciones o correcciones menores), y (3) actualización de la fecha `Last Amended` en formato ISO `YYYY-MM-DD`.

**Version**: 1.0.0 | **Ratified**: 2026-12-12 | **Last Amended**: 2026-12-12
