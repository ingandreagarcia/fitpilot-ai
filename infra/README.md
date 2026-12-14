# FitPilot AI — Infraestructura AWS (`us-east-2`)

Plantilla CloudFormation: `infra/template.yaml`.

## Orden de despliegue

1. **Despliegue base (`DeploySageMakerEndpoint=false`)**:
   Crea S3 privado, roles IAM de mínimo privilegio, Lambda Python 3.12 (`Timeout: 25s`), HTTP API Gateway (`Timeout: 29s`) con rutas y permisos de invocación.
   ```bash
   aws cloudformation deploy \
     --region us-east-2 \
     --stack-name fitpilot-ai-mvp \
     --template-file infra/template.yaml \
     --capabilities CAPABILITY_IAM \
     --parameter-overrides DeploySageMakerEndpoint=false
   ```

2. **Subida de imágenes del catálogo a S3 privado (`catalog/images/`)**:
   ```bash
   BUCKET=$(aws cloudformation describe-stacks --region us-east-2 --stack-name fitpilot-ai-mvp \
     --query "Stacks[0].Outputs[?OutputKey=='BucketName'].OutputValue" --output text)
   aws s3 sync infra/catalog-images/ "s3://${BUCKET}/catalog/images/" --region us-east-2
   ```

3. **Entrenamiento y subida del modelo ML (`ml-artifacts/model.tar.gz`)**:
   Ejecutar `ml/generate_synthetic_data.py` y `ml/train_and_package.py --bucket "${BUCKET}" --region us-east-2`.

4. **Activación de SageMaker Serverless (`DeploySageMakerEndpoint=true`)**:
   ```bash
   aws cloudformation deploy \
     --region us-east-2 \
     --stack-name fitpilot-ai-mvp \
     --template-file infra/template.yaml \
     --capabilities CAPABILITY_IAM \
     --parameter-overrides DeploySageMakerEndpoint=true
   ```

5. **Empaquetado y despliegue del código Lambda** (incluyendo `backend/catalog/exercises.json` y `backend/src/`):
   ```bash
   python3 infra/package_lambda.py
   FN_NAME=$(aws cloudformation describe-stacks --region us-east-2 --stack-name fitpilot-ai-mvp \
     --query "Stacks[0].Outputs[?OutputKey=='LambdaFunctionName'].OutputValue" --output text)
   aws lambda update-function-code \
     --region us-east-2 \
     --function-name "${FN_NAME}" \
     --zip-file fileb://build/lambda.zip
   ```

6. **Despliegue de Frontend Angular 22 en AWS Amplify (`us-east-2`)**:
   - Utilizar el archivo [`amplify.yml`](../amplify.yml) en la raíz del repositorio (`appRoot: frontend`, `baseDirectory: dist/fitpilot-ai-frontend/browser`, Node `22`).
   - Configurar en AWS Amplify Hosting la variable de entorno `API_BASE_URL` con el valor del output `ApiEndpointUrl` del stack `fitpilot-ai-mvp` (por ejemplo, `https://oomd4logaa.execute-api.us-east-2.amazonaws.com`, sin `/` final obligatorio).
   - Configurar la regla de reescritura SPA para que las rutas de Angular Router (`/plan`) no devuelvan `404` al recargar:
     - **Source**: `</^[^.]+$|\.(?!(css|gif|ico|jpg|js|png|txt|svg|woff|woff2|ttf|map|json|webp)$)([^.]+$)/>`
     - **Target**: `/index.html`
     - **Type**: `200 (Rewrite)`
   - *Nota*: No se requieren roles IAM de backend Amplify Gen 2 porque la API, almacenamiento S3 y modelos de IA residen en el stack CloudFormation (`fitpilot-ai-mvp`).
