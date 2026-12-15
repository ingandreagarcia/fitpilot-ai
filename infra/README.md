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

6. **Despliegue de Frontend Angular 22 en AWS Amplify Gen 3 (`us-east-2`)**:
   - Utilizar el archivo [`amplify.jsonc`](../amplify.jsonc) en la raíz del repositorio (*Root directory* = raíz del repo, aplicación `fitpilot-ai-mvp`, sin bloque `backend`, base de datos ni autenticación).
   - El build instala dependencias con `npm --prefix frontend ci`, compila en `frontend/dist/fitpilot-ai-frontend/browser` y ejecuta `node frontend/scripts/inject-api-url.mjs` para inyectar `API_BASE_URL` exclusivamente en `frontend/dist/fitpilot-ai-frontend/browser/index.html` (sin modificar `frontend/src/index.html`).
   - Configurar en AWS Amplify la variable de entorno `API_BASE_URL` con el valor del output `ApiEndpointUrl` del stack `fitpilot-ai-mvp` (`https://oomd4logaa.execute-api.us-east-2.amazonaws.com`); el script falla el build si falta en entorno de despliegue.
   - El fallback SPA para Angular Router (`/plan`) queda declarado directamente en `amplify.jsonc` mediante `"spa_fallback": "/index.html"`.
   - *Nota*: El backend (API Gateway, Lambda, SageMaker, Bedrock y S3) reside en el stack CloudFormation (`fitpilot-ai-mvp`); no se crea backend ni roles IAM de Amplify Gen 3.
