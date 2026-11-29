# Terminal web CRT y paquete Lambda (tarea 14)

## Probar la terminal en local
```
make web            # http://127.0.0.1:8080, usuario y clave: guest / guest
make web PORT=8081  # otro puerto
```
`scripts/serve_web.py` sirve `static/` y envía `POST /api/command` al mismo manejador Lambda
(`telnet_tales.server.lambda_handler`) dentro del proceso. Guardados en archivos temporales,
narrador offline (la misma fábrica de entorno que la Lambda: poner `LLM_PROVIDER=bedrock` y `BEDROCK_MODEL_ID` solo si se quiere gastar). Solo escucha en
127.0.0.1. No es el producto desplegado: es para ver y tocar la pantalla.

Qué mirar: banner falso de Telnet, pantalla de login, clave sin eco, ritmo de 2400 baudios
(selector "Line speed" o la orden `/baud 9600`, `/baud off`), botón verde/ámbar, líneas de
barrido y brillo, `NO CARRIER` al acabar la llamada y botón "Redial" (o ENTER, o `ATDT`).
Con `TELNET_TALES_DEV=1` la orden `/drop` fuerza la caída de portadora.

## Cómo está hecha (`static/`)
| Archivo | Papel |
|---|---|
| `index.html` | Pantalla 80x24, controles y un campo de texto visible de respaldo |
| `crt.css` | Adorno: barrido, brillo, parpadeo (se apaga con `prefers-reduced-motion`) |
| `terminal.js` | Máquina de estados: login, juego, colgar y remarcar |
| `pacing.js` | Parte los bytes en trozos de `baud / 10` por segundo, sin cambiarlos |
| `editor.js` | Edición de lo que escribe el jugador (retroceso, clave sin eco) |
| `api.js` | `fetch` a `/api/command` del mismo origen (sin CORS) |
| `vendor/` | xterm.js 6.0.0 vendorizado, licencia MIT y hashes en `vendor/README.md` |

Reglas que cumple:
- **El texto del servidor no se transforma** (R7.7): llega entero y va a `term.write` tal cual;
  solo cambia el ritmo. Lo vigila `tests/web/test_static_files.py` (busca `replace`, `trim`,
  `toUpperCase`, `text-transform`, etc.) y las pruebas JS de `tests/web/*.test.mjs`
  (se ejecutan con `node --test`; la prueba de Python las lanza si hay `node`).
- El token firmado vive solo en memoria (nunca `localStorage` ni cookies).
- Accesibilidad: `screenReaderMode` de xterm (región `aria-live`), campo de texto visible
  con etiqueta y manejo solo con teclado.
- Un corte de red muestra un mensaje de módem y el botón de remarcar; no se ve ningún error técnico.

## Paquete de Lambda
```
make package   # dist/telnet-tales.zip (unos 3 MB, arm64)
```
Instala `pydantic` y `pyyaml` con las versiones de `uv.lock` (ruedas `aarch64-manylinux2014`),
y añade `telnet_tales/` y `stories/`. No lleva `boto3` (ya está en el runtime), ni
`google-genai`, ni `telnetlib3`. Manejador: `telnet_tales.server.lambda_handler.handler`.

Variables de entorno de la función: `STATE_TABLE_NAME`, `AUTH_SECRET` (16 caracteres o más),
`WEB_USER`, `WEB_PASSWORD`, `LLM_PROVIDER` (`offline` por defecto), `BEDROCK_MODEL_ID`,
`AWS_REGION`, `SESSION_LLM_CALL_CAP`, `DAILY_LLM_CALL_CAP`, `LLM_DISABLED`. Si faltan las tres
primeras credenciales la función responde 503 y no sirve el juego.
