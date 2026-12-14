# FitPilot AI

Copiloto inteligente orientado a mejorar la adherencia de las personas a sus planes de entrenamiento, combinando lógica determinista, Machine Learning experimental en **Amazon SageMaker AI (XGBoost Serverless)** e IA Generativa en **Amazon Bedrock (Amazon Nova Micro)** sobre **AWS (`us-east-2` — US East, Ohio)**.

> **Límites Clínicos**: FitPilot AI es una herramienta de organización y constancia. No realiza diagnósticos médicos, no prescribe tratamientos, no emite recomendaciones nutricionales y no sustituye la orientación de profesionales de la salud o del entrenamiento.

## Arquitectura y Stack Tecnológico (`us-east-2`)

- **Frontend**: Angular 22 (componentes standalone, Signals y formularios reactivos) alojado en **AWS Amplify** (`frontend/`).
- **API & Backend**: **Amazon API Gateway (HTTP API)** + **AWS Lambda (Python 3.12)** (`backend/`).
- **Machine Learning**: **Amazon SageMaker Serverless Inference (XGBoost)** (`ml/`).
- **IA Generativa**: **Amazon Bedrock (`amazon.nova-micro-v1:0`)** con validador determinista en Lambda y respaldo seguro.
- **Almacenamiento**: **Amazon S3** (bucket privado exclusivamente para `catalog/images/` y `ml-artifacts/`).
- **Infraestructura como Código**: **AWS CloudFormation** (`infra/template.yaml`).

## Transparencia del Modelo Predictivo (Datos Sintéticos)

- El modelo XGBoost (`reg:squarederror`) se entrena con un dataset **100 % sintético** (~2,500 registros, `seed=42`, objetivo binario `{0, 1}`) generado por `ml/generate_synthetic_data.py` porque el MVP no recopila historial previo de entrenamiento ni adherencia.
- La salida continua se recorta a `[0.05, 0.95]` únicamente para mostrar un **indicador experimental y orientativo** (`5–95` y categoría `Baja` / `Media` / `Alta`), **nunca** una probabilidad calibrada o validada científicamente.
- Si SageMaker no responde dentro del presupuesto de tiempo (`10 s`), el backend devuelve explícitamente `estado: "no_disponible"` (`indicador_numerico: null`) sin inventar estimaciones y sin bloquear la entrega del plan determinista.
- Consulta todos los detalles y limitaciones en [`ml/README.md`](ml/README.md).

## Ejecución de Pruebas Locales

### Backend (Python)
```bash
python3 -m unittest discover -s backend/tests -p "test_*.py" -v
```

### Generación de Datos Sintéticos
```bash
python3 ml/generate_synthetic_data.py --output ml/synthetic_data.csv --rows 2500 --seed 42
```

## Despliegue en AWS (`us-east-2`)

Sigue los pasos detallados en [`infra/README.md`](infra/README.md):
1. Desplegar el stack base (`DeploySageMakerEndpoint=false`).
2. Sincronizar las imágenes de `infra/catalog-images/` a `s3://<bucket>/catalog/images/`.
3. Entrenar, evaluar y subir `ml-artifacts/model.tar.gz` con `ml/train_and_package.py`.
4. Activar el endpoint SageMaker Serverless (`DeploySageMakerEndpoint=true`).
5. Empaquetar y actualizar el código de Lambda (`backend/src/` + `backend/catalog/exercises.json`).
6. Conectar `frontend/` a AWS Amplify definiendo la variable de entorno `API_BASE_URL` con la URL de salida de API Gateway.
