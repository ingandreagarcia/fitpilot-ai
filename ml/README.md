# Modelo Predictivo Experimental de Adherencia (Datos Sintéticos)

## Naturaleza y Limitaciones del Dataset

- **Origen 100 % sintético**: El conjunto de datos (`2,500` filas × `13` columnas, semilla `42`) se genera sintéticamente mediante `ml/generate_synthetic_data.py` porque el MVP no recopila historial previo de entrenamiento ni adherencia real (`FR-002`).
- **Variable objetivo binaria (`{0, 1}`)**: `adherencia_binaria` (`1` = adherencia esperada alta, `0` = riesgo de abandono) simulada mediante una función logística de supuestos de dominio (motivación, holgura de tiempo, margen de días disponibles, duración y barreras declaradas) más ruido gaussiano (`sigma=0.6`).
  - Distribución observada en `ml/synthetic_data.csv`: `1,393` positivos (`55.72 %`) y `1,107` negativos (`44.28 %`).
- **Función objetivo `reg:squarederror`**: Al entrenar XGBoost con `reg:squarederror` sobre un objetivo binario `{0, 1}`, la salida continua `y_hat` puede ubicarse fuera de `[0, 1]`. El recorte a `[0.05, 0.95]` en el backend es **únicamente una transformación para presentar un indicador experimental** (`5..95` y categoría `Baja < 45`, `Media 45..74`, `Alta >= 75`), **no** una calibración estadística ni una probabilidad validada.
- **Limitaciones explícitas**:
  - No representa población clínica ni usuarios reales de entrenamiento.
  - No incorpora historial previo de adherencia, lesiones, estado psicológico ni variables fisiológicas.
  - Las relaciones entre variables reflejan únicamente las reglas heurísticas usadas al generar el dataset sintético.
  - Sus métricas **no** constituyen evidencia de precisión real en personas ni deben utilizarse para decisiones médicas o predicciones clínicas.

## Procedimiento de Entrenamiento y Evaluación (`T022`)

1. **Generación del dataset**: `ml/.venv/bin/python ml/generate_synthetic_data.py --output ml/synthetic_data.csv --rows 2500 --seed 42`.
2. **Separación entrenamiento / validación**: split estratificado `80 / 20` (`random_state=42`) → `2,000` filas de entrenamiento y `500` filas de validación.
3. **Hiperparámetros (`xgboost==1.7.6`, compatible con `sagemaker-xgboost:1.7-1`)**:
   - `objective`: `reg:squarederror`
   - `max_depth`: `4`, `eta`: `0.08`, `subsample`: `0.85`, `colsample_bytree`: `0.85`, `num_boost_round`: `120`, `seed`: `42`
4. **Métricas en split de validación (tras recorte `[0.05, 0.95]`)**:
   - **`RMSE`**: `0.4545`
   - **`ROC-AUC`**: `0.7386`
   - **`Accuracy`** (umbral `0.5`): `0.692`
5. **Empaquetado (`ml/model.tar.gz`)**:
   - Serialización nativa de XGBoost (`Booster.save_model("xgboost-model")`, sin `pickle`, conforme al requisito de `sagemaker-xgboost:1.7-1`).
   - Estructura del archivo comprimido: `xgboost-model` en la raíz (`51,369` bytes empaquetado; SHA-256 `60088f226c8a79757ee6cb15f2b29b085d1268319f8a2100e3503a2be0620e8c`).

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
