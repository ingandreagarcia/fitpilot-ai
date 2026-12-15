# AI & ML Contracts: SageMaker XGBoost + Bedrock Nova Micro

**Feature**: `001-fitpilot-mvp` | **Date**: 2026-12-13 | **AWS Region**: `us-east-2` (US East - Ohio)

## 1. Contrato de Inferencia — Amazon SageMaker AI (XGBoost Serverless)

### Entrada (`text/csv` sin cabecera, 12 features numéricas ordenadas)
1. `edad_norm`: edad / 100.0 (si ausente, `0.32` como valor neutro imputado).
2. `tiene_edad`: `1` si informada, `0` si ausente.
3. `nivel_num`: `0` (principiante), `1` (intermedio), `2` (avanzado).
4. `lugar_casa`: `1` (casa), `0` (gimnasio).
5. `dias_disponibles`: `1..7`.
6. `frecuencia_objetivo`: `1..7`.
7. `margen_dias`: `dias_disponibles - frecuencia_objetivo` (`>= 0`).
8. `duracion_semanas`: `1..4`.
9. `holgura_tiempo_min`: `tiempo_max_sesion_efectivo - duracion_promedio_plan_min`.
10. `motivacion`: `1..10`.
11. `num_barreras`: `1..4`.
12. `tiene_barrera_tiempo`: `1` si `"falta_tiempo"` está en `barreras_principales`, `0` si no.

### Salida y Mapeo
- El modelo se entrena con objetivo binario `{0, 1}` y función objetivo `reg:squarederror`, por lo que SageMaker devuelve un float continuo `y_hat` (que puede salir de `[0, 1]`).
- El recorte de `y_hat` al rango `[0.05, 0.95]` es **únicamente una transformación para presentar un indicador experimental**, no una calibración estadística ni una probabilidad validada.
- `indicador_numerico = round(clip(y_hat, 0.05, 0.95) * 100)` (`5..95`).
- `categoria_orientativa`: `"Baja"` (`< 45`), `"Media"` (`45..74`), `"Alta"` (`>= 75`).
- `aviso_transparencia` (fijo): *"Estimación experimental y orientativa generada por un modelo entrenado con datos sintéticos. No representa una probabilidad clínica, calibrada ni científicamente validada."*

### Respaldo Determinista (si SageMaker falla o supera 15 s)
- Fórmula heurística determinista usando `motivacion`, `margen_dias`, `holgura_tiempo_min` y `num_barreras`, devolviendo `origen = "respaldo_determinista"` y el mismo `aviso_transparencia`.

---

## 2. Contrato Generativo — Amazon Bedrock (Amazon Nova Micro)

### Entrada (Contexto sanitizado, sin PII)
- Idioma requerido: **español**.
- Contexto entregado al modelo:
  - `objetivo`, `nivel_experiencia`, `lugar_entrenamiento`, `duracion_semanas`, `frecuencia_semanal_objetivo`, `duracion_sesion_min`.
  - `barreras_principales` y `motivacion`.
  - `indicador_numerico` y `categoria_orientativa` (estimación experimental).
  - Nombres de categorías musculares del plan (sin permitir que altere ejercicios, series ni multimedia).

### Salida esperada (JSON estricto)
```json
{
  "recomendaciones": [
    {
      "titulo": "Bloque fijo en tu agenda",
      "categoria": "organizacion_horarios",
      "detalle": "..."
    }
  ]
}
```

### Validación Determinista Obligatoria en Backend (Lambda)
1. Parseo JSON estricto y verificación de `3 <= len(recomendaciones) <= 5`.
2. Cada ítem tiene `titulo` (máx. 80 chars), `categoria` en `{"organizacion_horarios", "manejo_barreras", "constancia"}`, y `detalle` (máx. 280 chars).
3. **Filtro clínico/nutricional**: rechazo si contiene términos prohibidos (`diagnóstico`, `diagnosticar`, `recetar`, `medicamento`, `lesión clínica`, `dieta`, `calorías`, `suplemento`, `proteína`, `curar`, etc.).
4. **Filtro de inmutabilidad del plan y catálogo**: rechazo si incluye URLs (`http://`, `https://`, `www.`) o instrucciones que ordenen cambiar la frecuencia semanal, duración máxima o introducir ejercicios nuevos.
5. **Respaldo Determinista**: Si Bedrock falla, supera 12 s o la validación rechaza la salida, Lambda selecciona 3–4 recomendaciones pre-redactadas en español alineadas con `barreras_principales` y `categoria_orientativa` con `origen = "respaldo_determinista"`.
