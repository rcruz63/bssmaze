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
- Guardados: por defecto en `<tmp>/telnet_tales/<alias>.json`. Un final de la historia borra el guardado.
- `--seed N` fija la semilla de la partida nueva (mismas órdenes, mismo resultado).

## Qué probar
1. **Órdenes:** `look`, `go north`, `n`, `take lantern`, `inventory`, `help`, `quit` y texto libre.
2. **Tono del texto:** el relato sale del narrador offline y de la historia borrador.
3. **Pantalla:** cajas, 80 columnas, color verde (`/amber` cambia el tema, `/ascii` quita las cajas
   Unicode, `/es` pasa los textos del sistema a español; la historia sigue en inglés a propósito).
4. **`/restart`:** borra el guardado de tu alias y empieza una partida nueva con el mismo alias.
   `help` lista todas las órdenes `/`.

## Combate (tarea 10)
- Camino rápido al primer combate: `go north`, `take lantern`, `go down`, `go east` (Osario, esqueleto).
  `--seed 7` repite siempre la misma partida.
- Órdenes: `attack` (`hit`, `fight`) y `flee` (`run`). En pelea `go`, `take` y `use` se rechazan.
- Cada ronda: tú primero, luego el enemigo. Solo el motor tira los dados; el narrador no cambia nada.
- Ganar marca al enemigo como vencido y libera salidas y objetos. Huir te devuelve al nodo anterior
  (si fallas, el enemigo ataca). Perder a 0 de vida lleva al final de derrota y borra el guardado.
- Perillas de equilibrio: `engine/combat_tuning.py` (daño del jugador, huida, dificultad base del
  enemigo) y los campos `hit_points`, `attack_bonus`, `damage`, `defense` de cada encuentro en
  `stories/haunted_maze.yaml`.

## Límites actuales
- No hay caída de portadora (tarea 12). El ritmo de baudios solo existe en el servidor Telnet.
- Cada orden cuenta como un turno de los 40 de la llamada; al agotarse sale `NO CARRIER`.
- Salir con `quit` guarda la partida; al volver con el mismo alias se retoma.
