# ADR 0011: Demo pública con topes de coste y seguridad

- Estado: aceptada
- Fecha: 2026-11-29
- Contexto: concreta la ADR 0010 en `infra/demo/template.yaml` (pila `telnet-tales-demo`).

## Decisión
- **Solo pago por uso:** sin NAT, ALB, WAF, concurrencia aprovisionada ni rendimiento
  aprovisionado de DynamoDB.
- **Topes en capas:** estrangulamiento de la API (ráfaga 10, 5 por segundo para todos),
  concurrencia reservada 5 en Lambda (el pool libre queda en 995, por encima de 100),
  tope de LLM por sesión (30) y por día (300) en DynamoDB, y bloqueo de login por IP
  de hasta 15 min.
- **IAM mínimo:** cuatro acciones de DynamoDB sobre la tabla; `bedrock:InvokeModel` solo
  sobre el perfil `us.amazon.nova-lite-v1:0` de esta cuenta y el modelo base
  `amazon.nova-lite-v1:0` en cualquier región (el perfil enruta a us-east-1, us-east-2
  y us-west-2).
- **Cabeceras:** HSTS, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`
  y CSP `default-src 'self'` (con `style-src 'unsafe-inline'`, que pide xterm.js).
- **Alarmas** por SNS: invocaciones, errores de Lambda y 5xx. El presupuesto mensual
  `telnet-tales-monthly` (10 USD) ya existía y no se duplica.
- **Secretos** como parámetros `NoEcho` desde un archivo local ignorado por git; copia
  en `~/.telnet_tales/demo-credentials.txt` (modo 600).

## Riesgos que quedan
- Los secretos viven en variables de entorno de la Lambda (las lee quien tenga
  `lambda:GetFunctionConfiguration`). SSM Parameter Store sería mejor, pero añade
  código y permisos.
- Sin WAF: alguien puede agotar el estrangulamiento compartido y dejar fuera al jurado.
  No cuesta dinero extra; se acepta.
- El estrangulamiento y la concurrencia son globales, no por usuario.
- El bloqueo de login es por IP: varias personas tras una misma IP se bloquean entre sí.
- La suscripción SNS no avisa hasta que el usuario confirma el correo.
