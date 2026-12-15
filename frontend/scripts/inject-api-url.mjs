import fs from 'node:fs';
import { fileURLToPath } from 'node:url';

const distIndexPath = fileURLToPath(
  new URL('../dist/fitpilot-ai-frontend/browser/index.html', import.meta.url)
);

const rawApiUrl = (process.env.API_BASE_URL ?? '').trim().replace(/\/+$/, '');
const isDeployEnv = Boolean(
  process.env.AMPLIFY_ENVIRONMENT_NAME ||
    process.env.AMPLIFY_APP_NAME ||
    process.env.AMPLIFY_DEPLOYMENT_ID ||
    process.env.AWS_APP_ID ||
    process.env.AWS_BRANCH ||
    process.env.REQUIRE_API_BASE_URL === 'true'
);

if (!rawApiUrl) {
  if (isDeployEnv) {
    console.error(
      'Error: API_BASE_URL es obligatoria en entornos de despliegue de AWS Amplify y no fue definida.'
    );
    process.exit(1);
  }
  console.log(
    'API_BASE_URL no definida en entorno local; se conserva el fallback existente en dist/index.html.'
  );
  process.exit(0);
}

if (!fs.existsSync(distIndexPath)) {
  console.error(`Error: no existe el archivo generado esperado en ${distIndexPath}.`);
  process.exit(1);
}

const html = fs.readFileSync(distIndexPath, 'utf8');
const placeholderPattern =
  /window\.__FITPILOT_API_URL__\s*=\s*window\.__FITPILOT_API_URL__\s*\|\|\s*(['"])\1\s*;/;

if (!placeholderPattern.test(html)) {
  console.error(
    `Error: no se encontró el placeholder de window.__FITPILOT_API_URL__ en ${distIndexPath}.`
  );
  process.exit(1);
}

const updatedHtml = html.replace(
  placeholderPattern,
  `window.__FITPILOT_API_URL__ = ${JSON.stringify(rawApiUrl)};`
);
fs.writeFileSync(distIndexPath, updatedHtml, 'utf8');
console.log(`API_BASE_URL inyectada en ${distIndexPath}: ${rawApiUrl}`);
