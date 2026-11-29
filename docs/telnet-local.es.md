# Servidor Telnet local (tareas 8 y 9)

`server/telnet.py` es un transporte fino sobre la misma fachada `handle_command` que usa
`scripts/play_local.py`. Los bytes salen de `render/pipeline.py`; el adaptador no formatea nada.
Es solo para desarrollo y para el vídeo: escucha **solo en 127.0.0.1** y nunca se despliega.

## Conectar
```bash
make telnet                       # puerto 2323, 2400 baudios
make telnet BAUD=9600 PORT=2400   # otra velocidad u otro puerto
telnet localhost 2323             # cliente real: oculta la clave (macOS: brew install telnet)
make telnet-raw                   # sin negociación Telnet, para: nc localhost 2323
```
Los rombos `��` de `nc` son bytes de negociación Telnet (0xFF) que `nc` no entiende; `--raw` no
los envía.
Acceso de desarrollo: `guest` / `guest` (cámbialo con `WEB_USER` y `WEB_PASSWORD`). El
arranque lo avisa por stderr.

## Baudios
- `--baud N` simula una línea serie 8N1: 10 bits por byte, así 2400 baudios son 240 bytes por segundo.
- `--baud 0` o `--baud off` desactiva el ritmo (útil en pruebas).
- El ritmo vive solo en la capa de salida (`render/throttle.py`); el motor no lo sabe.
- Medido: la pantalla de login (280 bytes con color) tarda ~1,2 s a 2400 baudios.

## Límites
- `--max-sessions N` (por defecto 4) y `--idle SEGUNDOS` (por defecto 120): al pasarse se corta la línea.
- Sin negociación (`nc`) el cliente pinta lo que escribes, también la contraseña. Con `telnet`
  el servidor pide `WILL ECHO` y la contraseña no se ve. En modo `--raw` el servidor avisa de
  ello al empezar la sesión y por stderr.
- El ancho es fijo en 80 columnas (se ignora NAWS). UTF-8 por defecto; `/ascii` quita las cajas.
- `/restart` y los guardados funcionan igual que en el corredor local (`--saves DIR`).
