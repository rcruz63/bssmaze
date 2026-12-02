# Día de grabación: lista, tomas fallidas y reinicio

Complementa `video-recording-guide.md` (el cómo) y `video-script.md` (el guion).
Todo lo de abajo se probó en local sin red (servidor Telnet local y cliente `telnet`).

## Lista del día
- [ ] `brew install telnet` hecho (`telnet` no viene con macOS).
- [ ] `make check` en verde antes de empezar (hoy: `457 passed`).
- [ ] Notificaciones apagadas, Dock oculto, letra 18-20 pt.
- [ ] Carpeta con los clips `scene-01.mov`... `scene-11.mov`.
- [ ] Tab 2 (`make telnet`) abierta; tab 4 (`PORT=2324`) abierta cuando toque.
- [ ] URL de la demo abierta y con la sesión cerrada.
- [ ] Un handle nuevo para cada toma (ver abajo).
- [ ] Ensayo completo sin grabar.

## Una partida nueva para cada toma
Cada handle tiene su propio guardado. Si repites una toma con el mismo handle, el juego
te devuelve donde lo dejaste ("The SysOp found your old call") y la escena no sale igual.
Tres formas de empezar de cero:
1. **Handle nuevo** (lo más simple): `rec5a`, `rec5b`... (letras y números, hasta 16).
2. **`/restart`** dentro del juego: empieza una llamada nueva con el mismo handle.
3. **Carpeta de guardados nueva** al arrancar el servidor:
   `uv run python -m telnet_tales.server.telnet --port 2323 --saves /tmp/tomas-2`.
   Por defecto los guardados están en la carpeta temporal del sistema, dentro de
   `telnet_tales`. Para ver cuál es en tu Mac:
   `python3 -c "import tempfile; print(tempfile.gettempdir())"` (luego añade `/telnet_tales`).
   No hace falta borrar nada.

Una llamada dura **40 turnos** (cada orden cuenta). Si ensayas mucho con el mismo handle
y la misma llamada, saldrá `NO CARRIER` antes de tiempo: cuelga y vuelve a entrar.

## Si una toma sale mal
| Problema | Qué hacer |
|---|---|
| Te equivocas al teclear | Corta el clip en iMovie; o repite con handle nuevo |
| La escena 5 va demasiado lenta | Está medido: unos 13 s de transferencia a 2400. Acelera 150-200 % en iMovie, o graba a 9600 con `make telnet BAUD=9600` |
| Sale `NO CARRIER` sin querer | En combate hay 8 % de caída aleatoria por ronda: es el juego. Repite la toma, o úsalo si es la escena 8 |
| `Address already in use` | Otro servidor usa ese puerto. Cambia `PORT=` o para el otro con `Ctrl+C` |
| `Connection refused` con `localhost` | Usa `telnet 127.0.0.1 2323` |
| Los dos ataques fallan (escena 7) | Son dados reales: repite con handle nuevo hasta que impacte |
| Tarda mucho el `make test` (unos 20 s) | Acelera el clip 2x; el contador final `457 passed` debe verse |
| La web no responde | Prueba otra pestaña de incógnito; si sigue, graba la escena 9 más tarde |

## Dudas que no pude comprobar
- Nombres exactos de menús de QuickTime e iMovie en tu versión de macOS: verifícalo en tu Mac.
- La demo web real (necesita la URL y el login): no se probó aquí, solo `static/terminal.js`
  (`/baud off` existe y responde `[line speed: unlimited]`).
- Que un archivo de sonido concreto exista o tenga licencia CC0: míralo tú en la fuente.
