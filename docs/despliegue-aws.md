# Despliegue serverless en AWS

Decisión: ADR 0010. Diseño: `.kiro/specs/telnet-tales/design-aws.md`. Esta guía se
completa en las tareas S1 y 14.9; los comandos son los previstos.

## Qué debe hacer el usuario (acción humana)
1. Instalar AWS CLI y SAM CLI, y entrar en su terminal: `aws configure sso` (o un perfil).
   Las credenciales **nunca** van en el repositorio ni en `.env.example`.
2. Elegir la región y **activar el acceso a modelos de Amazon Bedrock** en esa región.
3. Guardar `AUTH_SECRET` y la contraseña de la demo en SSM Parameter Store (o en las
   variables de la Lambda) y copiar usuario y contraseña al campo *testing instructions* de Devpost.

## Pasos
```bash
make package                     # zip arm64 con uv (tarea 14.3)
sam build
sam deploy --guided --profile <perfil>
aws cloudformation describe-stacks --stack-name <pila> --query 'Stacks[0].Outputs'
uv run python -m telnet_tales.narrator.list_models   # comprueba BEDROCK_MODEL_ID
```
El resultado incluye la URL de CloudFront. La plantilla es `infra/template.yaml`
(Lambda, HTTP API, DynamoDB, S3, CloudFront y alerta de AWS Budgets).

## Despliegue de humo (sáb 28 nov)
Hecho el 27 nov (tarea S1). Pila `telnet-tales-smoke`, región `us-east-1`, perfil `casa`.
Recursos: Lambda python3.12 arm64 (`infra/smoke/handler.py`), HTTP API `POST /api/command`,
tabla DynamoDB (TTL `ttl`), bucket S3 privado y CloudFront con OAC y ruta `/api/*` sin
caché. IAM mínimo: solo `PutItem` y `GetItem` sobre la tabla; el permiso de Bedrock está
comentado en la plantilla.

- CloudFront: https://d2q60lhdk0h8ue.cloudfront.net
- API: https://62elw6oupa.execute-api.us-east-1.amazonaws.com
- Tabla: `telnet-tales-smoke-Table-R2P3D386VRYJ`
- Bucket: `telnet-tales-smoke-sitebucket-98dtgflapfi5`

Redespliegue, desde la raíz del repo:
```bash
export SAM_CLI_TELEMETRY=0   # sin esto sam se quedó colgado en esta máquina
make smoke-deploy            # sam build + sam deploy con infra/samconfig.toml
```
Subir la página es un paso manual del usuario (el agente tiene bloqueada la copia a S3):
```bash
aws s3 cp infra/web/index.html s3://telnet-tales-smoke-sitebucket-98dtgflapfi5/index.html --content-type text/html --profile casa --region us-east-1
```
Prueba de la API:
```bash
curl -s -X POST https://d2q60lhdk0h8ue.cloudfront.net/api/command -H 'content-type: application/json' -d '{}'
```
Medido con curl (tiempo total): 1.36 s en frío, 0.81 s y 0.53 s en caliente. En la Lambda:
`Init Duration` 369 ms, 155 ms la primera llamada y 20 ms las siguientes.

Borrar todo (solo lo ejecuta el usuario; primero hay que vaciar el bucket):
```bash
aws s3 rm s3://telnet-tales-smoke-sitebucket-98dtgflapfi5 --recursive --profile casa --region us-east-1
sam delete --stack-name telnet-tales-smoke --profile casa --region us-east-1
```
Pendiente del usuario: la alerta de AWS Budgets necesita su correo.

## Demo pública (pila `telnet-tales-demo`)
Hecho el 29 nov. Región `us-east-1`, perfil `casa`, plantilla `infra/demo/template.yaml`
(ADR 0011). Estado: `CREATE_COMPLETE`. El presupuesto mensual `telnet-tales-monthly`
(10 USD, avisa por correo) ya existía: no se creó otro.

- CloudFront: https://d12yfjxeuwko19.cloudfront.net
- API: https://yoozabqkl2.execute-api.us-east-1.amazonaws.com
- Tabla: `telnet-tales-demo-Table-4V2C8CFYS5XX`
- Bucket: `telnet-tales-demo-sitebucket-vc6cu45dcwex`
- Lambda: `telnet-tales-demo-handler` (concurrencia reservada 5; el pool libre queda en 995)

Alarmas (SNS por correo a rpublico@gmail.com): invocaciones > 2000 por hora, errores de
Lambda > 20 en 5 min, 5xx de la API > 20 en 5 min. **Pendiente del usuario:** abrir el
correo "AWS Notification - Subscription Confirmation" y pulsar *Confirm subscription*;
sin eso las alarmas no avisan.

### Subir la página (acción del usuario)
El agente tiene bloqueada la copia a S3. Desde la raíz del repo:
```bash
B=telnet-tales-demo-sitebucket-vc6cu45dcwex
aws s3 sync static/ s3://$B/ --exclude "*.js" --exclude "*.css" --profile casa --region us-east-1
aws s3 sync static/ s3://$B/ --exclude "*" --include "*.js" --content-type text/javascript --profile casa --region us-east-1
aws s3 sync static/ s3://$B/ --exclude "*" --include "*.css" --content-type text/css --profile casa --region us-east-1
```
Comprueba que `index.html` queda como `text/html` y que `vendor/` se sube también.

### Redesplegar
```bash
export SAM_CLI_TELEMETRY=0
make package
cd infra/demo
P=$(python3 -c "import json;print(' '.join(f'{k}={v}' for k,v in json.load(open('params.local.json')).items()))")
sam deploy -t template.yaml --stack-name telnet-tales-demo --region us-east-1 --profile casa \
  --capabilities CAPABILITY_IAM --no-confirm-changeset --resolve-s3 \
  --parameter-overrides $P --tags project=telnet-tales
```
`params.local.json` está ignorado por git (`infra/demo/*.local.*`).

### Cambiar la contraseña
Genera valores nuevos con `secrets.token_urlsafe`, actualiza `params.local.json` y
`~/.telnet_tales/demo-credentials.txt` (modo 600) y redespliega. Cambiar `AuthSecret`
invalida los tokens abiertos.

### Apagar el LLM en una emergencia (sin tocar código)
`update-function-configuration` reemplaza **todas** las variables, así que se cambia solo
`LLM_DISABLED` a `1` partiendo de las actuales (el script no imprime secretos):
```bash
aws lambda get-function-configuration --function-name telnet-tales-demo-handler \
  --profile casa --region us-east-1 --query Environment --output json > /tmp/env.json
python3 -c "import json;d=json.load(open('/tmp/env.json'));d['Variables']['LLM_DISABLED']='1';json.dump(d,open('/tmp/env.json','w'))"
aws lambda update-function-configuration --function-name telnet-tales-demo-handler \
  --profile casa --region us-east-1 --environment file:///tmp/env.json
rm /tmp/env.json
```
Para volver a encenderlo, repite con `'0'`.

### Borrar todo (solo lo ejecuta el usuario)
```bash
aws s3 rm s3://telnet-tales-demo-sitebucket-vc6cu45dcwex --recursive --profile casa --region us-east-1
sam delete --stack-name telnet-tales-demo --profile casa --region us-east-1
```

## Respaldo
Si el despliegue serverless no funciona el dom 29 nov, se usa una instancia Lightsail con el
mismo código (ADR 0010). Para borrar todo: `sam delete`.
