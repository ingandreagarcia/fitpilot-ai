# Quickstart Validation Guide: FitPilot AI MVP

**Feature**: `001-fitpilot-mvp` | **Date**: 2026-12-12

Esta guía describe los escenarios de validación end-to-end que demostrarán el cumplimiento de `spec.md` y la Constitución `v1.0.0` una vez implementada la aplicación.

## Prerrequisitos
- Stack desplegado vía AWS CloudFormation (S3 privado, API Gateway, Lambda Python, SageMaker Serverless XGBoost, permisos Bedrock Nova Micro).
- Catálogo controlado `catalog/exercises.json` e imágenes verificadas cargadas en el bucket S3 privado.
- Frontend Angular 22 desplegado en AWS Amplify (o ejecutándose localmente apuntando al endpoint de API Gateway).

## Escenarios de Validación

1. **Carga de perfil de demostración y generación de plan (P1)**
   - Abrir la aplicación web pública en español.
   - Hacer clic en **"Cargar perfil de demostración"**, seleccionar duración `2 semanas` y enviar.
   - **Resultado esperado**: En menos de 3 minutos (objetivo < 15 s de respuesta), se muestra un plan de 2 semanas donde cada sesión cumple `frecuencia_semanal_objetivo`, `duracion_max_sesion_min`, tipos permitidos/excluidos, y cada ejercicio muestra su imagen de referencia visible y enlace funcional a video demostrativo.

2. **Validación de incompatibilidad de frecuencia profesional (P1)**
   - Configurar `dias_disponibles_semana = 2` y `frecuencia_semanal_objetivo = 4`.
   - **Resultado esperado**: El sistema rechaza la generación (`HTTP 422`), muestra un mensaje claro en español explicando la incompatibilidad y NO modifica silenciosamente la frecuencia profesional.

3. **Estimación experimental y recomendaciones validadas (P2)**
   - En la vista del plan generado, verificar el bloque de adherencia y recomendaciones.
   - **Resultado esperado**: Se muestra indicador numérico (`0–100`) y categoría orientativa junto al aviso visible de modelo experimental entrenado con datos sintéticos; se muestran entre 3 y 5 recomendaciones prácticas en español sin diagnósticos, nutrición ni cambios al plan.

4. **Consulta posterior sin cuenta y registro básico de sesiones (P3)**
   - Copiar el enlace de recuperación o recargar la página usando el almacenamiento local del navegador.
   - Marcar la primera sesión como `"Parcialmente completada"` con motivo `"Falta de tiempo"` y la segunda como `"Completada"`.
   - Recargar la vista del plan.
   - **Resultado esperado**: El plan se recupera sin autenticación, las imágenes prefirmadas y videos siguen funcionando, y los estados y motivos de las sesiones persisten correctamente.

5. **Resiliencia y respaldo determinista**
   - Simular indisponibilidad o timeout de SageMaker / Bedrock en pruebas de integración del backend.
   - **Resultado esperado**: El plan válido sigue entregándose con `origen: "respaldo_determinista"`, manteniendo el aviso de transparencia y de 3 a 5 recomendaciones seguras.
