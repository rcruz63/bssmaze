# Video script: under 3:00 (target 2:45)

Goal: show the idea, the Kiro work, the carrier drop and the live demo. Voice-over in
English, captions on. Total 165 s. Ready-made captions: `video-captions.srt`.
Recording steps, timings and fixes: `video-recording-guide.md` (Spanish) and
`video-recording-day.md` (checklist, retakes).

## Before you record
- **Sound is optional.** The narration works without a modem sound. If you add one, use
  only royalty-free sources (your own, CC0, YouTube Audio Library sound effects). If a file
  is CC-BY, put the credit in the YouTube description. No copyrighted songs.
- Screen 1920x1080, terminal font 20 pt or more, dark theme, notifications off.
- Record with QuickTime, then cut in iMovie (see `video-recording-guide.md`). Export mp4,
  upload to YouTube as **PUBLIC** (the rules say "publicly visible"; unlisted is risky).
  Check the length is under 3:00 on the upload page.
- Dry run once with `make telnet` (2400 baud is the default) so the pauses are real.
- Use `telnet 127.0.0.1 2323`, not `localhost`: macOS tries `::1` first and prints
  `connect to address ::1: Connection refused` on camera (seen in a real run).

## Commands to have ready (separate terminal tabs)
```bash
# Tab 1: repo tour
cd ~/Developer/Cloud/kiro/bbsmaze && code .
# Tab 2: the server at 2400 baud (leave it running)
make telnet
# Tab 3: the client (macOS: brew install telnet)
telnet 127.0.0.1 2323            # login guest / guest
# Tab 4: forced carrier drop (dev only), another port so it does not clash with tab 2
TELNET_TALES_DEV=1 make telnet BAUD=9600 PORT=2324
#   client for tab 4:  telnet 127.0.0.1 2324
# Tab 5: proof
make test
```
`nc 127.0.0.1 2323` also works after `make telnet-raw` (it shows the password you type).
Browser tab: <DEMO_URL>, already logged out. Credentials in a password manager, never
on screen.

## Storyboard
| Time | Picture | Voice-over |
|---|---|---|
| 0:00-0:10 | Black screen (iMovie), typed title `ATDT 555-0199`, then cut to the screen recording: `CONNECT 2400` and the title screen drawing slowly. Optional modem sound | *"1987 nineteen eighty-seven. You dial a stranger's computer. The line screeches. Welcome to The Telnet Tales."* |
| 0:10-0:25 | Editor: `.kiro/` tree. Open `specs/telnet-tales/requirements.md` (EARS), `design.md` (P1-P17), `tasks.md` | *"We built it spec first with Kiro: EARS requirements, 17 correctness properties, ordered tasks."* |
| 0:25-0:40 | `.kiro/steering/architecture-golden-rule.md`, then `.kiro/hooks/` list, then `DEVLOG.md` top entries | *"Steering says the LLM never changes the game. Seven hooks guard the repo."* |
| 0:40-0:56 | Kiro Crew chat with Mate and the worker sessions, then `.kiro/steering/human-gates.md`, then a `[crew]` entry in `DEVLOG.md` | *"A Kiro Crew bot, Mate, ran the build. One worker per task. It re-checked every done. Human gates stopped it until I said go."* |
| 0:56-1:12 | Real Telnet at 2400 baud. Login, handle, bulletins, menu `1`, `look`, `go north`, `take lantern`, `map` | *"Real Telnet at 2400 baud. The map shows only rooms you visited."* |
| 1:12-1:25 | Same call: `go east`, `go north`, `go north`, `answer keyboard` (hidden exit `hatch` appears), `go hatch`, `go east`. The skeleton appears: stop there | *"Free text goes to the narrator, but the engine decides. A riddle opens a hidden exit."* |
| 1:25-1:43 | Tab 4 at 9600, new handle: `go north`, `take lantern`, `go down`, `go east`, then `attack`, `attack` | *"Combat is dice only, owned by the Python engine. The model only colors the text."* |
| 1:43-2:06 | Type `/drop` (dev only). Screen: static, `+++ATH0`, `NO CARRIER`, closed. Reconnect: login, same handle, `1`: "Carrier restored", same round | *"The SysOp drops your carrier. In the real game it is random: 8% each combat round. Today I force it. Call back, and the same round resumes."* |
| 2:06-2:24 | Browser: demo URL, Amber/Green button, login, `1`, `/baud off`, a move | *"The same game runs on AWS in a web terminal."* |
| 2:24-2:32 | Mermaid diagram from README (architecture) | *"The model proposes, the engine disposes."* |
| 2:32-2:45 | Tab 5: `make test` ends with `457 passed`. Then logo/title card with repo and demo URL | *"457 tests, property tests included. Try it, and pray the SysOp doesn't drop your carrier."* |

Narration is 166 words over 165 s (about 60 words per minute; the densest scene is
0:40-0:56 at 24 words in 16 s). Read it aloud once before recording.

## Real screen time at 2400 baud (measured, 240 bytes per second)
| Scene | Bytes sent | Pure transfer | Slot | Verdict |
|---|---|---|---|---|
| 1 | about 1000 (CONNECT + title) | about 4 s | 10 s | fits (real run: title done at 4.4 s) |
| 5 | about 3200 | about 13 s, plus typing | 16 s | too tight: speed up 150-200% in iMovie, or use 9600 |
| 6 | about 1800 | about 8 s, plus typing | 13 s | fits if you type fast |
| 7 (9600) | about 1700 | under 2 s | 18 s | fits |

## Tips
- If something is slow on camera, speed up the clip in the editor; do not drop the real
  2400 baud shot, it is the joke.
- Say `NO CARRIER` out loud once; it lands.
- Keep the credentials, AWS account id and e-mail out of the frame.
- Add captions; many judges watch muted.
