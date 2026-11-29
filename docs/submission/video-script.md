# Video script: under 3:00 (target 2:45)

Goal: show the idea, the Kiro work, the carrier drop and the live demo. Voice-over in
English, captions on. Total 165 s.

## Before you record
- **Music and sound effects must be royalty-free** (your own, CC0, or the YouTube Audio
  Library). A modem handshake sound from a free library is fine. No copyrighted songs.
- Screen 1920x1080, terminal font 20 pt or more, dark theme, notifications off.
- Record with QuickTime or OBS, then cut. Export mp4, upload to YouTube as public or
  unlisted. Check the length is under 3:00 on the upload page.
- Do the dry run once with `make telnet BAUD=2400` so the pauses are real.

## Commands to have ready (separate terminal tabs)
```bash
# Tab 1: repo tour
cd ~/Developer/Cloud/kiro/bbsmaze && code . 
# Tab 2: real Telnet at 2400 baud
make telnet                      # then, in tab 3:
# Tab 3
telnet localhost 2323            # login guest / guest   (macOS: brew install telnet)
nc localhost 2323                # alternative, after: make telnet-raw
# Tab 4: forced carrier drop (dev only)
TELNET_TALES_DEV=1 make telnet BAUD=9600
# Tab 5: proof
make check
```
Browser tab: <DEMO_URL>, already logged out. Credentials in a password manager, never on screen.

## Storyboard
| Time | Picture | Voice-over |
|---|---|---|
| 0:00-0:10 | Black screen, modem handshake sound (royalty-free), then `ATDT 555-0199`, `CONNECT 2400`, the title screen drawing slowly | "1987. You dial a stranger's computer. The line screeches. Welcome to The Telnet Tales." |
| 0:10-0:30 | Editor: `.kiro/` tree. Open `specs/telnet-tales/requirements.md` (EARS), `design.md` (P1-P17), `tasks.md` | "We built it spec first with Kiro: EARS requirements, 17 correctness properties, ordered tasks." |
| 0:30-0:45 | `.kiro/steering/architecture-golden-rule.md`, then `.kiro/hooks/` list, then `DEVLOG.md` top entries | "Steering says the LLM never changes the game. Seven hooks run real scripts on every save. The DEVLOG tells the truth, including the bugs." |
| 0:45-1:05 | Tab 3: real `telnet localhost 2323` at 2400 baud. Login, handle, bulletins, menu `1`, `look`, `go north`, `take lantern`, `map` | "This is real Telnet at 2400 baud. The text arrives as fast as a 1987 modem. The map shows only rooms you visited." |
| 1:05-1:20 | `go east`, `go north`, `go north`, type `answer keyboard` at the hatch (hidden exit appears), then `go hatch`, `go east` | "Free text goes to the narrator, but the engine decides. A riddle opens a hidden exit." |
| 1:20-1:40 | Tab 4 at 9600 (fresh game: `go north`, `take lantern`, `go down`, `go east`), skeleton fight: `attack`, `attack` | "Combat is dice only, seeded, and owned by the Python engine. The model only colors the text." |
| 1:40-2:05 | Type `/drop`. Screen: noise, `+++ATH0`, `NO CARRIER`, closed. Reconnect: login, same handle, `1`: "Carrier restored", same round | "The signature feature: the SysOp drops your carrier. The engine saves the state. Call back and the same round resumes." |
| 2:05-2:25 | Browser: demo URL, amber/green switch, login, `1`, `/baud off`, a move | "The same game runs in a CRT web terminal on AWS: CloudFront, Lambda, DynamoDB. Same bytes as Telnet, tested." |
| 2:25-2:35 | Mermaid diagram from README (architecture) | "Browser or Telnet, one session facade, one engine. The model proposes, the engine disposes." |
| 2:35-2:50 | Tab 5: `make check` finishing green: "451 passed". Then logo/title card with repo and demo URL | "451 tests, property tests included. Try it, and pray the SysOp doesn't drop your carrier." |

## Tips
- If something is slow on camera, speed up the clip in the editor; do not drop the real
  2400 baud shot, it is the joke.
- Say `NO CARRIER` out loud once; it lands.
- Keep the credentials, AWS account id and e-mail out of the frame.
- Add captions; many judges watch muted.
