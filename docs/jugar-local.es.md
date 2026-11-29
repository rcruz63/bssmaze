# Jugar en local (primer turno jugable)

`scripts/play_local.py` es una herramienta de desarrollo: llama a la fachada de sesión
(`server/session.py`) en el mismo proceso. No abre sockets ni usa la red, y no es el transporte
del producto (Telnet es la tarea 8; la web, la tarea 14).

## Ejecutar
```bash
uv sync
uv run python scripts/play_local.py
```
- Acceso de desarrollo por defecto: usuario `guest`, contraseña `guest`. Se pueden cambiar con
  `WEB_USER` y `WEB_PASSWORD`; `AUTH_SECRET` es aleatorio en cada arranque.
- `--saves DIR` elige la carpeta de guardados (un JSON por alias; por defecto la carpeta temporal).
- `--seed N` fija la semilla de la partida nueva (mismas órdenes, mismo resultado).

## Qué probar
1. **Órdenes:** `look`, `go north`, `n`, `take lantern`, `inventory`, `help`, `quit` y texto libre.
2. **Tono del texto:** el relato sale del narrador offline y de la historia borrador.
3. **Pantalla:** cajas, 80 columnas, color verde (`/amber` cambia el tema, `/ascii` quita las cajas
   Unicode, `/es` pasa los avisos de la interfaz a español).

## Límites actuales
- El combate no está conectado (tarea 10, puerta G2): al entrar en un encuentro solo se avisa.
- No hay caída de portadora (tarea 12) ni ritmo de baudios (tarea 9).
- Cada orden cuenta como un turno de los 40 de la llamada; al agotarse sale `NO CARRIER`.
- Salir con `quit` guarda la partida; al volver con el mismo alias se retoma.
