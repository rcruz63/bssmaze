# Guía para grabar el vídeo (macOS, primera vez)

Meta: un vídeo de **menos de 3:00** (apunta a 2:40), **público** en YouTube.
Guion y comandos: `video-script.md`. Aquí solo el cómo.

## 1. Herramientas
- **Grabar: QuickTime Player.** Ya lo tienes. Basta.
  1. Abre QuickTime Player. Menú *Archivo > Nueva grabación de pantalla* (o `Cmd+Shift+5`).
  2. Pulsa *Opciones*: elige tu micrófono y *Grabar porción seleccionada*.
  3. Dibuja la zona (solo la terminal o el navegador). Pulsa *Grabar*.
  4. Para parar: botón de parar en la barra de menú (o `Cmd+Control+Esc`).
  5. Por defecto el archivo queda en el Escritorio (o donde marques en *Opciones > Guardar en*).
- macOS puede pedir permiso: *Ajustes del Sistema > Privacidad y seguridad > Grabación de pantalla*. Actívalo para QuickTime y reinicia la app.
- QuickTime graba solo el audio del micrófono, no el del sistema. Está bien: no lo necesitamos.
- **Editar: iMovie** (gratis en la App Store). Cortes, títulos, subtítulos y exportar a 1080p.
- **OBS (opcional, no hace falta).** Si algún día lo quieres: 1) instálalo; 2) añade una *Fuente > Captura de pantalla*; 3) añade *Captura de audio de entrada*; 4) en *Ajustes > Salida* pon mp4 y 1080p; 5) concede permiso de grabación; 6) *Iniciar grabación*.

## 2. Preparación (10 minutos)
- [ ] Cierra todas las apps que no uses (chat, correo, Slack).
- [ ] Activa **No molestar / Foco** para que no salgan avisos.
- [ ] Oculta el Dock (`Option+Cmd+D`) y deja el escritorio limpio.
- [ ] Terminal: letra de **18-20 pt**, tema oscuro, ventana de unos **100x30**.
- [ ] Navegador: zoom 125-150 % (`Cmd +`), sin pestañas ni marcadores a la vista.
- [ ] Portátil enchufado.
- [ ] Haz un **ensayo completo sin grabar**.

### Lo que NUNCA debe verse
- La contraseña de la demo y las credenciales de AWS.
- Abrir `~/.telnet_tales` o la consola de AWS en cámara.
- Tu correo y el id de la cuenta AWS.
- La contraseña no se muestra al escribirla (ni en la terminal ni en la web). Aun así, si tienes que teclearla en cámara, **recorta la zona grabada** para que no se vea el teclado ni el campo. Mejor: en cámara usa el juego local con `guest` / `guest`.

## 3. Grabar en clips cortos
Un clip por escena del guion, de 15 a 40 s. Haz 2 o 3 tomas y quédate con la mejor.
Nombres: `scene-01.mov`, `scene-02.mov`... (igual que en el guion, 11 escenas).

| Clip | Qué grabar y qué escribir |
|---|---|
| scene-01 | Pantalla negra, luego `make telnet`; en otra pestaña `telnet localhost 2323`. Se ve `CONNECT 2400` y la pantalla de título |
| scene-02 | Editor: árbol `.kiro/`, abre `requirements.md`, `design.md`, `tasks.md` |
| scene-03 | `architecture-golden-rule.md`, la lista de `.kiro/hooks/`, la parte de arriba de `DEVLOG.md` |
| scene-04 | Kiro Crew (ver abajo): chat con Mate y sesiones de workers; `.kiro/steering/human-gates.md`; una entrada `[crew]` de `DEVLOG.md` |
| scene-05 | `telnet localhost 2323`, login `guest`/`guest`, handle, boletines, `1`, `look`, `go north`, `take lantern`, `map` |
| scene-06 | `go east`, `go north`, `go north`, `answer keyboard`, `go hatch`, `go east` |
| scene-07 | `TELNET_TALES_DEV=1 make telnet BAUD=9600`; juego nuevo: `go north`, `take lantern`, `go down`, `go east`, `attack`, `attack` |
| scene-08 | En la pelea escribe `/drop`. Sale `NO CARRIER`. Vuelve a entrar con el mismo handle y `1`: "Carrier restored" |
| scene-09 | Navegador con la URL de la demo, cambia ámbar/verde, login, `1`, `/baud off`, un movimiento |
| scene-10 | El diagrama Mermaid del README |
| scene-11 | `make check` en verde ("451 passed"), luego una tarjeta con repo y URL |

Consejos:
- Ensaya una vez sin grabar. Usa `make telnet BAUD=2400` para que las pausas sean reales. Escribe `/baud off` solo donde haga falta.
- `/drop` es un comando **solo de desarrollo** (`TELNET_TALES_DEV=1`). En el vídeo di la verdad: en el juego real la caída es **aleatoria, 8 % en cada ronda de combate**.
- scene-04: abre Kiro Crew en el navegador o la app, muestra el chat con Mate y la lista de sesiones. No abras ajustes, claves ni cuentas.

## 4. Voz en off
Opción A: narras en inglés, frases cortas. Opción B: vídeo mudo con subtítulos (muchos jueces lo ven sin sonido). Puedes hacer las dos: voz y subtítulos.
Lee el texto en voz alta **una vez** antes de grabar. Habla despacio. Total: unas 163 palabras, caben en 2:45.
El texto por escena está en `video-script.md` (columna *Voice-over*).
Música: solo libre de derechos (YouTube Audio Library) o ninguna. Nada de canciones con copyright.
Grabar la voz: en QuickTime, *Archivo > Nueva grabación de audio*. O deja que iMovie grabe la voz sobre el clip.

## 5. Montaje en iMovie
1. *Crear nuevo > Película*. *Importar medios*: elige todos los `scene-XX.mov`.
2. Arrástralos a la línea de tiempo por orden (01 a 11).
3. Recorta el principio y el final de cada clip (arrastra el borde).
4. Pon un título al inicio ("The Telnet Tales") y una tarjeta final con repo y URL.
5. Acelera las partes lentas del módem: selecciona el clip, botón *Velocidad*, 2x. **No quites el tramo real a 2400 baudios**: es el chiste.
6. Añade voz y subtítulos (*Títulos > Subtítulos*).
7. Mira la duración abajo a la derecha. Debe ser **menor de 3:00**, mejor 2:40.
8. *Archivo > Compartir > Archivo*: resolución **1080p**, calidad alta. Guarda el `.mp4`.

## 6. Subir a YouTube
1. Entra en YouTube Studio, botón *Crear > Subir vídeo*.
2. Título: `The Telnet Tales - Kiroween 2026`.
3. Descripción: qué es, enlace al repo y enlace a la demo. Sin música con copyright.
4. Audiencia: "No, no es contenido para niños".
5. Visibilidad: **Público**. Las reglas piden vídeo "publicly visible on YouTube". **No listado es arriesgado**: no lo uses.
6. Comprueba que dura menos de 3:00 en la página de subida.
7. Abre el enlace en una ventana de incógnito para confirmar que se ve sin iniciar sesión.
8. Pega el enlace en Devpost (`devpost.md`).

## 7. Lista final del vídeo
- [ ] Dura menos de 3:00 (objetivo 2:40).
- [ ] Se ve el Telnet real, la adivinanza, el esqueleto y `NO CARRIER`.
- [ ] Se dice que la caída real es aleatoria (8 %) y que `/drop` es solo de desarrollo.
- [ ] Se muestra Kiro Crew y los *human gates*.
- [ ] No sale ninguna contraseña, clave, correo ni id de AWS.
- [ ] Música libre de derechos o sin música.
- [ ] 1080p, subtítulos puestos.
- [ ] YouTube en **Público**, abierto en incógnito.
- [ ] Enlace pegado en Devpost.
