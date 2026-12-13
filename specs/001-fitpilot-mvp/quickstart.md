# Quickstart Validation Guide: FitPilot AI MVP

**Feature**: `001-fitpilot-mvp` | **Date**: 2026-12-13 | **AWS Region**: `us-east-2` (US East - Ohio)

Esta guía describe los escenarios de validación end-to-end que demostrarán el cumplimiento de `spec.md` y la Constitución `v1.0.0` para el MVP de la hackathon.

## Prerrequisitos
- Stack desplegado en `us-east-2` vía AWS CloudFormation (S3 privado, API Gateway, Lambda Python, SageMaker Serverless XGBoost, permisos Bedrock Nova Micro).
- Acceso habilitado al modelo `amazon.nova-micro-v1:0` en Amazon Bedrock (`us-east-2`).
- Catálogo controlado `backend/catalog/exercises.json` empaquetado con Lambda, e imágenes verificadas cargadas en el bucket S3 privado bajo `catalog/images/`, junto con enlaces curados a videos de YouTube.
- Frontend Angular 22 desplegado en AWS Amplify (o ejecutándose localmente apuntando al endpoint de API Gateway).

## Escenarios de Validación

1. **Carga de perfil de demostración y generación de plan (P1)**
   - Abrir la aplicación web pública en español.
   - Hacer clic en **"Cargar perfil de demostración"**, seleccionar duración `2 semanas` y enviar.
   - **Resultado esperado**: En menos de 3 minutos (objetivo < 15 s de respuesta), se muestra un plan de 2 semanas durante la sesión actual donde cada sesión cumple `frecuencia_semanal_objetivo`, `duracion_max_sesion_min`, tipos permitidos/excluidos, y cada ejercicio muestra su imagen de referencia (desde S3 vía URL prefirmada) y enlace funcional al video demostrativo en YouTube.

2. **Validación de incompatibilidad de frecuencia profesional (P1)**
   - Configurar `dias_disponibles_semana = 2` y `frecuencia_semanal_objetivo = 4`.
   - **Resultado esperado**: El sistema rechaza la generación (`HTTP 422`), muestra un mensaje claro en español explicando la incompatibilidad y NO modifica silenciosamente la frecuencia profesional.

3. **Estimación experimental y recomendaciones validadas (P2)**
   - En la vista del plan generado, verificar el bloque de adherencia y recomendaciones.
   - **Resultado esperado**: Se muestra indicador numérico (`0–100`) y categoría orientativa junto al aviso visible de modelo experimental entrenado con datos sintéticos; se muestran entre 3 y 5 recomendaciones prácticas en español sin diagnósticos, nutrición ni cambios al plan.

4. **Resiliencia y respaldo determinista**
   - Simular indisponibilidad o timeout de SageMaker / Bedrock en pruebas de integración del backend.
   - **Resultado esperado**: El plan válido sigue entregándose para la sesión actual con `origen: "respaldo_determinista"`, manteniendo el aviso de transparencia y de 3 a 5 recomendaciones seguras.

> **Nota sobre alcance aplazado**: La persistencia de planes en S3, tokens de acceso y registro de cumplimiento de sesiones quedan aplazados para evolución futura (Post-MVP) y no forman parte de los criterios obligatorios de validación de la hackathon.
