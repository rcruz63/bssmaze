# Envío al hackathon: índice

Todo lo que va a Devpost está en inglés. Este índice está en español.

| Archivo | Para qué sirve |
|---|---|
| `devpost.md` | Todos los campos del formulario de Devpost, listos para pegar |
| `testing-instructions.md` | Campo *testing instructions* (solo jueces). Lleva `<USER>` y `<PASSWORD>`: pon los valores reales de `~/.telnet_tales/demo-credentials.txt` solo en Devpost |
| `video-recording-guide.md` | **Empieza aquí para el vídeo.** Guía paso a paso en español: QuickTime, preparación, clips, voz, iMovie y YouTube |
| `video-script.md` | Guion del vídeo (menos de 3:00), comandos, tiempos medidos y consejos |
| `video-recording-day.md` | Lista del día, tomas fallidas, cómo reiniciar partidas, dudas sin comprobar |
| `video-captions.srt` | Subtítulos en inglés listos para importar (ver nota en la guía) |
| `blog-post.md` | Entrada de blog (premio Bonus Blog). Publícala en dev.to, Medium o Hashnode |
| `social-post.md` | Tres textos que empiezan con `#KiroweenHackathon26` (premio Social Blitz) |
| `checklist-status.md` | Cada requisito con su estado (HECHO o ACCIÓN TUYA) y el comando exacto |

## Qué tienes que hacer, en orden
1. **Antes de las 21:00 (España) del martes 1 dic:** pide los créditos de Kiro (el plazo cierra a las 12:00 del Pacífico). Esa fecha ya pasó: confirma en `checklist-status.md` si está hecho.
2. Subir `static/` al bucket (comandos en `checklist-status.md`, paso 1). Un agente no puede escribir en S3.
3. Redesplegar la Lambda para que la demo tenga la pantalla de título, los boletines y `map` (`make package` y `sam deploy`, ver `docs/despliegue-aws.md`).
4. Abrir la URL de la demo en un navegador real y seguir `testing-instructions.md`. Es lo primero que hay que mirar: la página y el CSP no se han visto en un navegador real.
5. Confirmar el correo de SNS ("Subscription Confirmation") para que las alarmas avisen.
6. La pull request de `feature/kiro_config` ya está fusionada en `main` (PR #3). Comprueba que `main` sigue teniendo `.kiro/` y `LICENSE`.
7. Comprobar en GitHub que el repositorio es público y que *About* muestra la licencia MIT (hoy responde 200 sin login).
8. Grabar el vídeo con `video-recording-guide.md`, `video-recording-day.md` y `video-script.md` (música y efectos opcionales, libres de derechos; con CC-BY, crédito en la descripción) y subirlo a YouTube en **Público** (no "no listado"), siguiendo `video-recording-guide.md`.
9. Publicar el blog y una publicación social; guardar sus enlaces.
10. Rellenar los enlaces en `devpost.md`, pegar el login en *testing instructions* y enviar. Tu meta era el lunes 1 dic. Plazo máximo: jueves 4 dic, 23:00 (GMT+1).

Opcional: formulario de Anthropic (solo para modelos Claude; la demo usa Nova Lite y funciona sin él).
"Best Kiro Crew App" probablemente no aplica (es para apps creadas como apps de Kiro Crew); decides tú.
