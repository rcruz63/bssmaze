# The Telnet Tales

> Summoning the ghost of 1980s dial-up BBS doors to run AI-powered interactive
> fiction. Connect at 2400 baud, explore ASCII labyrinths, and pray the SysOp
> doesn't drop your carrier mid-combat.

Kiroween 2026 entry, category **Resurrection**. Built between 30 Oct and 4 Dec 2026
with [Kiro](https://kiro.dev). No pre-existing code was reused.

**Status:** foundation committed (steering, specs, hooks, tooling). Game code
follows the plan in [`tasks.md`](.kiro/specs/telnet-tales/tasks.md).

_Screenshot: coming with the demo (task 16.1)._

## The idea
A text adventure that behaves like a Telnet BBS door game: login screen, SysOp
bulletins, 80 columns, green or amber phosphor, simulated modem speed. An LLM
narrates and understands free-text commands, but **the Python engine is the only
thing that can change the game**. The LLM proposes, the engine disposes.

Signature feature: **carrier drop.** The SysOp may cut your line mid-combat. Your
state is saved; call back and the fight resumes.

## How Kiro was used
| Kiro feature | What we did | Where |
|---|---|---|
| **Specs** | EARS requirements, design with 17 correctness properties for property tests, ordered tasks with day markers | [`.kiro/specs/telnet-tales/`](.kiro/specs/telnet-tales/) |
| **Steering** | Always-on product/tech/structure, architecture golden rule, code style, retro terminal rules, testing, git; `fileMatch` for `engine/**`; manual submission checklist | [`.kiro/steering/`](.kiro/steering/) |
| **Hooks** | `run-tests-on-save` (ruff fix + pytest), format + file-length, no-nested-loops, `validate-story-graph`, engine test reminder, task gate (`make check`), devlog reminder, `.kiro`-not-ignored guard | [`.kiro/hooks/`](.kiro/hooks/) |
| **Devlog** | `DEVLOG.md` is the build diary; steering rule `devlog.md` and hook `devlog-reminder` make the agent log each milestone and each property-test failure | [`DEVLOG.md`](DEVLOG.md) |
| **Strategy** | Vertical slice first (engine, offline narrator, renderer, Telnet) before the LLM | [`tasks.md`](.kiro/specs/telnet-tales/tasks.md) |
| **Agent rules** | Same rules for any agent | [`AGENTS.md`](AGENTS.md) |

Hooks are backed by real scripts with tests: [`scripts/`](scripts/).

## Architecture
```mermaid
flowchart LR
  Client[Web terminal / local Telnet] --> Server[server: Lambda or Telnet]
  Server --> Narrator[narrator: Bedrock, Gemini or offline]
  Server --> Engine[engine: rules + state]
  Server --> Render[render: 80 cols, ANSI]
  Server --> Store[(StateStore: DynamoDB)]
  Narrator -->|ProposedAction| Engine
  Stories[stories: YAML] --> Engine
```
The local Telnet adapter and the Lambda HTTP handler share one render pipeline and one session facade, so both send the same bytes. Deployment diagram: [design-aws.md](.kiro/specs/telnet-tales/design-aws.md).
Details: [design.md](.kiro/specs/telnet-tales/design.md). Spanish docs and ADRs are in [`docs/`](docs/).

## Quickstart
```bash
uv sync
make check          # ruff, mypy --strict, pytest + hypothesis, repo rules
cp .env.example .env   # optional: LLM_PROVIDER and model ids; works offline without it
```
Telnet (local only): see below. Planned: the web client against a local HTTP handler. Deploy: `sam build && sam deploy`
(see [`docs/despliegue-aws.md`](docs/despliegue-aws.md); `make package` arrives with task 14.3).

## Telnet server (local only, for the video demo)
```bash
make telnet                                   # 127.0.0.1:2323 at 2400 baud
make telnet BAUD=9600 PORT=2400               # other speed or port
uv run python -m telnet_tales.server.telnet --port 2323 --baud off   # no pacing
telnet localhost 2323     # real client: hides the password (macOS: brew install telnet)
make telnet-raw           # no Telnet negotiation, for: nc localhost 2323
```
Login is guest / guest (dev only). `nc` is not a Telnet client: against the normal server it prints the
negotiation bytes as `��` and shows the password you type. `make telnet-raw` sends no negotiation, so
the diamonds are gone, but the password stays visible. Use `telnet` for the real-looking demo.
It listens on 127.0.0.1 only and is never deployed. `--baud 0` or `off` turns the line-speed
pacing off. Options: `--saves DIR`, `--max-sessions N`, `--idle SECONDS`, `--seed N`.
Set `WEB_USER` and `WEB_PASSWORD` to change the login. Details (Spanish):
[`docs/telnet-local.es.md`](docs/telnet-local.es.md).

## Web terminal (CRT)
`make web` serves the CRT terminal at http://127.0.0.1:8080 (login `guest` / `guest`, offline
narrator). It calls the same Lambda handler as the deployed demo. Scanlines, phosphor glow,
green/amber switch, 2400/9600/off baud pacing in the browser, `NO CARRIER` and redial.
The server text is painted byte for byte; only the pace changes. `make package` builds
`dist/telnet-tales.zip` for Lambda. Details: [`docs/terminal-web.es.md`](docs/terminal-web.es.md).
Third party: xterm.js 6.0.0 (MIT), vendored in `static/vendor/` with its hashes.

## Carrier drop (signature feature)
In a fight, the engine draws the drop at the start of each round (`DROP_CHANCE = 0.08` in
`engine/combat_tuning.py`). On a drop the game is saved, you see `+++ATH0` and `NO CARRIER`, and the
line closes. Dial in again with the same handle: the same fight resumes, same round, same dice.
To feel it fast: `TELNET_TALES_DEV=1 uv run python scripts/play_local.py --seed 7`, walk to the fight
(`go north`, `take lantern`, `go down`, `go east`, `go north`), then type `/drop`. The command exists
only with that env var (also works with `TELNET_TALES_DEV=1 make telnet`); it is never set in production.

## Play locally (first playable turn)
```bash
uv run python scripts/play_local.py          # login: guest / guest (local dev only)
uv run python scripts/play_local.py --seed 7 --saves ./my-saves
```
It runs the session facade in-process: no network, no sockets, offline narrator. It is a dev
tool, not the product transport (real Telnet is task 8). Try `look`, `go north`, `take lantern`,
`inventory`, `help`, `quit`, plus `/amber`, `/green`, `/es`, `/en`, `/ascii`, `/utf8`, and
`/restart` (wipes your save, new game, same handle). Saves are one JSON per handle in
`<tmp>/telnet_tales` (or `--saves DIR`); finishing the game (an ending) clears the save. Combat works: reach the
Ossuary (`go north`, `take lantern`, `go down`, `go east`) and use `attack` or `flee`. The
rules are dice only; numbers live in `engine/combat_tuning.py` and the story encounters.
Details (Spanish): [`docs/jugar-local.es.md`](docs/jugar-local.es.md).

## Hidden exits, riddles and hints
Some exits are hidden: they are not listed under `Exits:` until the engine reveals
them. Read the room, then try `answer <words>` (or `say <words>`) on a riddle,
`search` on a suspicious spot, or `hint` (3 per call, each one clearer). Try the
Riddle Hatch: `go north`, `go east`, `go north`, `go north`, then `answer keyboard`.
The engine compares the normalized answer; the narrator only tells the story.

## Demo and LLM
LLM chain: Amazon Bedrock first, Gemini as fallback, then a deterministic offline
narrator, with per-session and daily call caps (ADR 0006). Model ids are read only
from `BEDROCK_MODEL_ID` and `GEMINI_MODEL`; list the ids your account or key can use with
`uv run python -m telnet_tales.narrator.list_models`. The documented default is
`BEDROCK_MODEL_ID=us.amazon.nova-lite-v1:0` (works without forms); Claude Haiku 4.5 is
optional once the Anthropic use-case form is submitted in the Bedrock console.
The public demo is the web terminal only, behind a login. Demo URL:
https://d12yfjxeuwko19.cloudfront.net (credentials are provided to the judges in the
Devpost testing instructions). It runs serverless on AWS: S3 + CloudFront, API Gateway HTTP API,
Lambda and DynamoDB, described by one SAM template (ADR 0010). Kiro is an AWS product
and we have AWS credits; the hackathon gives no bonus for AWS. Real Telnet runs locally
and in the video, not in the cloud. Saves live in DynamoDB with a TTL, so a carrier-drop
resume works the next day (ADR 0009). Cloud Run and Lightsail are documented alternatives.

## Rules in one glance
- The LLM never mutates state; every action is validated by the engine.
- Files under 200 lines, zero nested loops, strict typing: enforced by scripts and hooks.
- Comments and `/docs` in Spanish; game text in English.

## License
[MIT](LICENSE) (c) The Telnet Tales contributors.
