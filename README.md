# The Telnet Tales

> Summoning the ghost of 1980s dial-up BBS doors to run AI-powered interactive
> fiction. Connect at 2400 baud, explore ASCII labyrinths, and pray the SysOp
> doesn't drop your carrier mid-combat.

Kiroween 2026 entry, category **Resurrection**. Built between 30 Oct and 4 Dec 2026
with [Kiro](https://kiro.dev). No pre-existing code was reused.

**Live demo:** https://d12yfjxeuwko19.cloudfront.net (a BBS-style login protects it;
the credentials are in the Devpost testing instructions, visible only to judges).

## Screenshots
Text captured from the real game output (the web terminal paints exactly these bytes).

| Title screen and menu | `map` command | First fight |
|---|---|---|
| ![Title screen](docs/img/title-screen.svg) | ![Map](docs/img/map-command.svg) | ![Fight](docs/img/first-fight.svg) |

## The idea
A text adventure that behaves like a Telnet BBS door game: login screen, SysOp
bulletins, 80 columns, green or amber phosphor, simulated modem speed. An LLM
narrates and understands free-text commands, but **the Python engine is the only
thing that can change the game**. The LLM proposes, the engine disposes.

**Signature feature: carrier drop.** In a fight, the engine may cut your line
(8% per round, drawn from the seeded game RNG). The game is saved, you see
`+++ATH0` and `NO CARRIER`, and when you call back with the same handle the same
round resumes with the same dice.

## How Kiro was used
| Kiro feature | What we did | Where |
|---|---|---|
| **Specs** | EARS requirements (R1-R13), a design with 17 correctness properties (P1-P17, plus P18 for the map), and ordered tasks with day markers and a `Verify` command per task | [requirements](.kiro/specs/telnet-tales/requirements.md), [design](.kiro/specs/telnet-tales/design.md), [tasks](.kiro/specs/telnet-tales/tasks.md), [AWS design](.kiro/specs/telnet-tales/design-aws.md) |
| **Steering** | 13 files: always-on product, tech, structure, the golden rule (LLM never mutates state), code style (200-line files, no nested loops), retro terminal rules, testing, git, devlog, human gates; `fileMatch` for `engine/**`; a manual `#submission-checklist` | [`.kiro/steering/`](.kiro/steering/) |
| **Hooks** | `run-tests-on-save` (ruff fix + pytest), `quality-on-save` (format, file length, no nested loops), `validate-story-graph` (story YAML), `engine-property-tests-reminder` (an engine edit needs hypothesis tests), `task-done-gate` (`make check` after every task), `devlog-reminder`, `kiro-not-ignored` (`.kiro` must stay committed) | [`.kiro/hooks/`](.kiro/hooks/), scripts in [`scripts/`](scripts/) |
| **Human gates** | Hard stops where the author plays the game before the next step (G1 to G5). A gate lifts only by a message from the user, and each lift is logged | [`human-gates.md`](.kiro/steering/human-gates.md) |
| **Property-based tests** | `hypothesis` on engine rules and on the renderer. They found real bugs, listed below | [`tests/`](tests/) |
| **Kiro Crew workflow** | Mate, a Kiro Crew bot, acted as conductor: it split the work into items, ran one worker session per item, tracked each in a work ledger, and checked every "done" with an independent acceptance evaluator and a re-run of `make check`. Example: a worker reported green; a second run found an intermittent 81-column bug (CP437, render pipeline) via property tests, and the item went back and was fixed. The human gates are a steering file; after the user lifted them, an unattended run kept safety limits (no user-only credentials, spend cap, no deletes, no push to main). It paused on request and did not bypass two security policies (an S3 upload and a git-push text were blocked; the user ran the upload). The user made the product calls (category, architecture rules, Gemini/AWS choice, humor, riddle design). | [`DEVLOG.md`](DEVLOG.md) `[crew]` entries, [`human-gates.md`](.kiro/steering/human-gates.md) |
| **Agent rules** | One `AGENTS.md` for any coding agent | [`AGENTS.md`](AGENTS.md) |

### Real findings from property tests and checks
- **P9, soft hyphen:** hypothesis shrank a width failure to `"00\u00ad"` at width 2: a
  zero-width character that many terminals draw as one column. The wrapper now drops
  control and format characters.
- **P9, CP437 widths:** a box with 76 zeros plus a combining accent was 81 columns wide in
  CP437, which writes `?` for the accent. Text is now converted to the final charset
  before it is measured.
- **Daily budget at cap 0:** reading the DynamoDB condition showed that
  `attribute_not_exists OR x < cap` lets one call through at cap 0. Fixed and pinned with `@example`.
- **File store race:** hunting a flaky hang in `make check` we found that two saves of the
  same handle shared one temp file and could crash. A thread test now fails without the fix.
- Hypothesis also caught a wrong test of ours (a combining-mark heuristic), fixed in the test.

The full story, with dates, is in [`DEVLOG.md`](DEVLOG.md).

## Architecture
```mermaid
flowchart LR
  Browser[Web terminal: xterm.js CRT] -->|POST /api/command| CF[CloudFront]
  CF --> Lambda[Lambda handler]
  Telnet[telnet / nc, local] --> Adapter[Telnet adapter]
  Adapter --> Facade
  Lambda --> Facade[Session facade]
  Facade --> Narrator[narrator: Bedrock, Gemini or offline]
  Facade --> Engine[engine: rules, dice, state]
  Facade --> Render[render: 80 cols, 16 colors, baud]
  Facade --> Store[(StateStore: DynamoDB or files)]
  Narrator -->|ProposedAction| Engine
  Stories[stories: YAML] --> Engine
```
Telnet and the web handler share one session facade and one render pipeline, so both send
the same bytes (a parity test checks it). Details: [design.md](.kiro/specs/telnet-tales/design.md),
[design-aws.md](.kiro/specs/telnet-tales/design-aws.md), ADRs in [`docs/adr/`](docs/adr/).

## Repository structure
```
src/telnet_tales/
  engine/    pure rules and state (no I/O, no LLM, no clock)
  narrator/  LLM chain (Bedrock, Gemini), prompts, guard, offline narrator
  stories/   YAML loader and graph validator
  server/    session facade, Telnet adapter, Lambda handler, stores
  render/    80-column wrapper, themes, boxes, baud throttle, i18n catalogs
stories/     "The Haunted Maze" (YAML data)
static/      web terminal (xterm.js vendored, CRT CSS, baud pacing)
infra/       SAM templates for the AWS demo
tests/       pytest + hypothesis, mirrors src/
scripts/     repo-rule checkers used by hooks and `make check`
docs/        Spanish docs, ADRs, screenshots
.kiro/       specs, steering, hooks (committed on purpose)
```

## Quickstart
```bash
uv sync
make check          # ruff, mypy --strict, pytest + hypothesis, repo rules (457 tests)
make telnet         # local Telnet on 127.0.0.1:2323 at 2400 baud; login guest / guest
telnet localhost 2323     # or: make telnet-raw  and  nc localhost 2323
# The local Telnet greets like a modem: first line is `CONNECT 2400` (plain `CONNECT` if BAUD=0).
make web            # CRT web terminal on http://127.0.0.1:8080 (guest / guest)
```
Everything works offline with no API key. To try the LLM narrator copy `.env.example`
to `.env` and set `LLM_PROVIDER` and the model id (see ADR 0006). In the game type
`help`; try `look`, `go north`, `take lantern`, `map`, `hint`.

Try the carrier drop fast: `TELNET_TALES_DEV=1 make telnet`, walk to the fight
(`go north`, `take lantern`, `go down`, `go east`) and type `/drop`.

## Game notes
- **Map:** `map` draws only the rooms you have visited; it costs no turn.
- **Hidden exits and riddles:** `search`, `hint` (3 per call), `answer <words>`.
- **Settings:** `/amber`, `/green`, `/es`, `/en`, `/ascii`, `/utf8`, `/restart`.
- **Speed:** 2400 baud is the default (the slow modem is the joke). In the web terminal
  type `/baud off` to skip the modem. The full winning path is 7060 bytes: 29 s at 2400
  baud and 7 s at 9600 (`uv run python scripts/playtest_baud.py`).

## Demo and cost control
The public demo is serverless on AWS: S3 and CloudFront, an HTTP API, one Lambda and one
DynamoDB table, described by one SAM template ([ADR 0010](docs/adr/0010-serverless-aws.md),
[ADR 0011](docs/adr/0011-demo-publica-topes.md)). The LLM chain is Amazon Bedrock, then
Gemini, then the offline narrator, with per-session and daily call caps and a kill switch.
Real Telnet runs locally and in the video, not in the cloud. Deploy guide (Spanish):
[`docs/despliegue-aws.md`](docs/despliegue-aws.md).

## Rules in one glance
- The LLM never mutates state; every action is validated by the engine.
- Files under 200 lines, zero nested loops, strict typing: enforced by scripts and hooks.
- Comments and `/docs` in Spanish; game text in English.

## Third party
xterm.js 6.0.0 (MIT), vendored in `static/vendor/` with its hashes. Python dependencies
are listed in `pyproject.toml` and `uv.lock`.

## License
[MIT](LICENSE) (c) The Telnet Tales contributors.

## Credits
Built by Raul de la Cruz with Kiro and Kiro Crew (the bot Mate and its workers), for
Kiroween 2026.
