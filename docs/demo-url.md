# URL de la demo

- URL pública (no es secreta): https://d12yfjxeuwko19.cloudfront.net
- Usuario: `judge`
- Contraseña: guardada solo en local, en `~/.telnet_tales/demo-credentials.txt`
  (modo 600). Va al campo *testing instructions* de Devpost, nunca al repositorio.
- Último despliegue: 2026-11-29 (código con pantalla de título, boletines y `map`).
- Pila: `telnet-tales-demo`, `us-east-1`. Guía: `docs/despliegue-aws.md`.
- La subida de `static/` a S3 es una acción del usuario (ver la guía). Hasta entonces
  `/` responde 403; la API ya funciona.
