# Modelo Predictivo Experimental de Adherencia (Datos Sintéticos)

## Naturaleza y Limitaciones del Dataset

- **Origen 100 % sintético**: El conjunto de datos (~2,500 filas, semilla `42`) se genera sintéticamente mediante `ml/generate_synthetic_data.py` porque el MVP no recopila historial previo de entrenamiento ni adherencia real (`FR-002`).
- **Variable objetivo binaria (`{0, 1}`)**: `adherencia_binaria` (`1` = adherencia esperada alta, `0` = riesgo de abandono) simulada a partir de supuestos de dominio sobre motivación, holgura de tiempo, margen de días disponibles y barreras declaradas, más ruido estocástico.
- **Función objetivo `reg:squarederror`**: Al entrenar XGBoost con `reg:squarederror` sobre un objetivo binario `{0, 1}`, la salida continua `y_hat` puede ubicarse fuera de `[0, 1]`. El recorte a `[0.05, 0.95]` en el backend es **únicamente una transformación para presentar un indicador experimental** (`5..95` y categoría `Baja < 45`, `Media 45..74`, `Alta >= 75`), **no** una calibración estadística ni una probabilidad validada.
- **Limitaciones**: No representa población clínica real, no incorpora historial previo ni variables fisiológicas, y no debe utilizarse para decisiones médicas o predicciones reales de adherencia.

## Evaluación del Modelo Empaquetado (`ml/model.tar.gz`)

- **Versión de entrenamiento**: `xgboost==1.7.6` (compatible con el contenedor `sagemaker-xgboost:1.7-1` en `us-east-2`).
- **Split de validación (20 % estratificado sobre 2,500 filas sintéticas, `seed=42`)**:
  - `RMSE`: `0.4545`
  - `ROC-AUC`: `0.7386`
  - `Accuracy` (umbral `0.5`): `0.692`
- Estas métricas únicamente miden ajuste interno sobre el dataset sintético simulado y **no** validan capacidad predictiva clínica ni empírica.

## 12 Variables Predictoras (en orden exacto para `text/csv`)

1. `edad_norm` (`edad / 100.0`, `0.32` si ausente)
2. `tiene_edad` (`1` o `0`)
3. `nivel_num` (`0=principiante`, `1=intermedio`, `2=avanzado`)
4. `lugar_casa` (`1=casa`, `0=gimnasio`)
5. `dias_disponibles` (`1..7`)
6. `frecuencia_objetivo` (`1..7`)
7. `margen_dias` (`dias_disponibles - frecuencia_objetivo >= 0`)
8. `duracion_semanas` (`1..4`)
9. `holgura_tiempo_min` (`tiempo_max_sesion_efectivo - duracion_promedio_plan_min`)
10. `motivacion` (`1..10`)
11. `num_barreras` (`1..4`)
12. `tiene_barrera_tiempo` (`1` o `0`)
