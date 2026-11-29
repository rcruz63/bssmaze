# DEVLOG - The Telnet Tales

Build diary for the Kiroween 2026 judges (category **Resurrection**). It is the raw
material for the Devpost text. Entries are short and honest: only what exists today.
Rules for keeping it current: [`.kiro/steering/devlog.md`](.kiro/steering/devlog.md).

## Inspiration
Summoning the ghost of 1980s dial-up BBS doors to run AI-powered interactive
fiction. Connect at 2400 baud, explore ASCII labyrinths, and pray the SysOp doesn't
drop your carrier mid-combat. BBS door games were small, strange and social; an LLM
can give them a narrator again, if something strict keeps the rules fair.

## What it does
Planned (nothing playable yet): a Telnet BBS door game, "The Haunted Maze". You dial
in, pick a handle, read SysOp bulletins and enter a door menu. An LLM narrates and
reads free-text commands; the Python engine alone changes the game. Signature
feature: the **carrier drop**. The engine may cut your line mid-combat, saves the
state, and the same handle resumes the same round. Telnet and a web terminal show
the same bytes.

## How we built it
- Spec-driven: EARS requirements, a design with 17 correctness properties, and
  ordered tasks ([`.kiro/specs/telnet-tales/`](.kiro/specs/telnet-tales/)).
- Golden rule: the LLM never mutates state ([ADR 0001](docs/adr/0001-llm-nunca-modifica-el-estado.md)).
  Model output is a `ProposedAction` that the engine validates or rejects.
- Python 3.12, uv, Pydantic v2, `mypy --strict`, pytest + hypothesis.
- Narrator: a chain Amazon Bedrock, then Gemini, then a deterministic offline narrator
  that needs no key and runs all tests ([ADR 0006](docs/adr/0006-proveedor-llm-gemini.md)).
- Public demo: web terminal on serverless AWS (S3, CloudFront, HTTP API, Lambda,
  DynamoDB) behind a BBS-style login, with call caps that protect the credit
  ([ADR 0010](docs/adr/0010-serverless-aws.md), [ADR 0007](docs/adr/0007-demo-publica-cloud-run.md)).
- One render pipeline and one session facade under both transports
  ([ADR 0008](docs/adr/0008-dos-transportes-una-tuberia.md)).

## Challenges we ran into
Expected, not yet met: keeping an LLM useful while it has no power over state;
80 columns with ANSI colors; making a random carrier drop testable. Real failures
will be written in the Log, with the property-test counterexample.
Already hit: Gemini model ids from our notes conflict and are unverified; ids now come
only from `GEMINI_MODEL` and `BEDROCK_MODEL_ID`, and are checked with a list command.

## Accomplishments that we're proud of
So far, only the foundation: steering, spec, hooks that run real scripts with tests,
and a story-graph validator. No game result is claimed yet.

## What we learned
- Writing the rules down first (steering, EARS, properties) made decisions cheap.
- A model id copied from memory is a bug waiting to happen; check the docs.
- More lessons go here as the Log grows.

## What's next
Engine core and seeded dice, story loader, offline narrator, renderer, Telnet and
web transport, combat, carrier drop, the Bedrock/Gemini narrator chain, the AWS deploy, demo video.
Plan and dates: [`tasks.md`](.kiro/specs/telnet-tales/tasks.md).

## Kiro Workflow
| Feature | Use |
|---|---|
| Specs | requirements (EARS), design, tasks with requirement refs and a verify command |
| Steering | always-on product, tech, structure, golden rule, code style, retro terminal, testing, git, devlog; `fileMatch` for `engine/**` |
| Hooks | `run-tests-on-save` (ruff fix + pytest), `validate-story-graph`, format and file length, no nested loops, engine test reminder, `.kiro` guard, task gate (`make check`), `devlog-reminder` |
| Strategy | vertical slice first (engine, offline narrator, renderer, Telnet), LLM after |
| Property tests | P1-P17 in design.md; every engine change needs a hypothesis test |
| Kiro Crew | The user works with Mate (a Kiro Crew bot) and its workers. Their key requests, decisions and corrections are logged as `[crew]` entries in the Log. |

### Collaboration log
Convention: entries tagged `[crew]` record what the user asked or decided, what the
crew bot and workers did, corrections the user made, and what changed in the project.
Brief, no secrets, no raw chat dumps. Rules: [`devlog.md`](.kiro/steering/devlog.md).

## Log
Newest first.

### 2026-11-29 - [crew] Lambda handler (task 14.2)
**What happened:** a Kiro Crew worker wrote the thin Lambda entry point: `POST /api/command` only, JSON body under 2 KB, `CommandRequest` in and `CommandResponse` out, the client IP read from the HTTP API event, config from environment variables and cached for warm starts. If the secret or the web login is missing it answers 503 and serves no game (fail closed). Errors are generic JSON: no stack trace, no secret, no player text in the response or the log. The default provider is offline. A property test throws random bodies at it: always a JSON answer, never an exception.
**Why it matters:** the whole web demo is this one function; it must be boring and safe.
**What we learned:** the handler needs no game logic at all, because the session facade was already stateless.

### 2026-11-29 - [crew] DynamoDB state store (task 14.1)
**What happened:** a Kiro Crew worker added `DynamoStateStore`: one table, keys `SAVE#<handle>`, `BUDGET#<day>` and `AUTH#<ip>`, each with a `ttl`, and no table scans. The daily budget is one atomic `UpdateItem` with a condition, so two Lambdas cannot both take the last call. A fake client (no network) runs the same tests as `MemoryStore` and `FileStore`. P11, P15, P16, P17 pass. No hypothesis failure. The worker spotted a design flaw while reading it: with a cap of 0 the condition lets the first call through (the counter does not exist yet), so the store now refuses when the cap is 0 (pinned with `@example`).
**Why it matters:** the Lambda keeps nothing between requests, so these few calls are all that joins two of them.
**What we learned:** `attribute_not_exists(x) OR x < cap` hides an off-by-one at cap 0; check the empty case of every condition.

### 2026-11-29 - [crew] Default model switched to Nova Lite
**What happened:** the user checked at the shell that Claude Haiku 4.5 fails in this AWS account (the Anthropic use-case form was never submitted) while `us.amazon.nova-lite-v1:0` works. A Kiro Crew worker changed the documented `BEDROCK_MODEL_ID` default in `.env.example`, ADR 0006, the cost doc and the README. The env-var mechanism is unchanged.
**Why it matters:** the deployed demo must use a model that answers today.
**What we learned:** a model id is account state, not code; keep it in one env var.

### 2026-11-29 - [crew] LLM narrator chain with cost caps (task 13)
**What happened:** the user was away and had lifted the gates, so a Kiro Crew worker built Bedrock and Gemini adapters, a guard that turns model text into safe lines or a typed action, a chain (Bedrock, Gemini, offline) with a circuit breaker, and a per-session and daily call cap with a kill switch. It is off unless `LLM_PROVIDER` is set. Real smoke test on Nova Lite, 8 paid calls: narration 1.8 s, command reading 0.5 s, about 250 tokens in and 15 to 30 out each; an injection attempt came back as plain `help`. Haiku 4.5 is blocked until the Anthropic use-case form is filled in, a human step. Hypothesis found no failure (P7, P8, P15).
**Why it matters:** the model can only rephrase or propose; the engine still decides, and the worst day costs well under a dollar.
**What we learned:** a model id listed as available is not the same as usable, so only a real call proves it.

### 2026-11-29 - [crew] Humor pass, hidden exits and riddles (P1)
**What happened:** the user played the maze and noticed that the Riddle Hatch listed its exit `hatch` before the riddle was solved, which spoils it, and asked for jokes in messages and dialogues. A Kiro Crew worker (a) made exits hideable (`hidden: true`): they are not listed or usable until the engine reveals them, and the reveal is saved (old saves still load); (b) added `riddle` (`answer` / `say`, normalized answers, funny wrong replies, a free hint after a few misses), `search` and `hint` (3 per call, progressive, text in the story); (c) dropped the old `wits 2` check on the hatch because the riddle is now the key; (d) added one hidden hedge gap with `search`; (e) rewrote system and story lines in a dry BBS style (en, and es-ES for system text). The graph validator counts hidden exits for reachability and rejects a hidden exit that nobody reveals. Playtest bug found on the way: "the The SysOp's Ghost" in combat text, fixed by renaming the enemy. Goldens changed on purpose. Hypothesis: normalization never raises and is idempotent; wrong answers never change progress; a hidden exit is listed if and only if revealed. No counterexample.
**Why it matters:** a puzzle that shows its own answer door is not a puzzle; the engine now owns discovery, the LLM can only propose `answer`, `search`, `hint`.
**What we learned:** a text template that adds "the" before a name breaks names that already start with "The".

### 2026-11-29 - [crew] All gates lifted, with limits
**What happened:** the user wrote "levantamos todos los gates y continuas hasta donde puedas sin mi". Gates G1 to G5 are lifted (human-gates.md and tasks.md updated). These limits stay, as safety rules: no use of credentials or sign-ins only the user has, only pay-per-use spend under 15 USD until the user returns, no deleting AWS resources, no push to main, no secrets in the repo.
**Why it matters:** the crew can now touch story text and tone, and keep going while the user is away.
**What we learned:** a lifted gate and a safety limit are different things; the limits are written down so they survive the gates.

### 2026-11-29 - [crew] Carrier drop (task 12) and tasks 11-12 approved
**What happened:** the user said "Adelante con las Tareas 11 y 12": the user approved tasks 11 and 12 (gates G3, G4 and G5 stay closed). Task 11 only lacked its log entry; resume and "an ending clears the save" already had tests. Task 12: `engine/carrier.py` decides the drop at the start of each fight round (`DROP_CHANCE = 0.08` in `combat_tuning.py`). The decision depends only on seed and draw count and spends exactly one draw. A dropped round is not played: the fight is saved as it was, the player sees line noise, `+++ATH0` and `NO CARRIER`, and the call ends with `carrier_dropped`. Calling again with the same handle resumes the same round with the same dice ("Carrier restored"). `/drop` forces it, but only with `TELNET_TALES_DEV=1`. Tests: hypothesis for P12 (save, load, continue equals continue), extremes 0 and 1, P4; a loopback Telnet test; a golden transcript. No counterexample found.
**Why it matters:** this is the signature feature, and it shows the state lives in the engine, not in the connection.
**What we learned:** a separate value from seed and draw count keeps the d20 stream untouched, so old games and goldens did not change.

### 2026-11-29 - [crew] Playtest findings: handle prompt, nc diamonds, carried item
**What happened:** the user played the local Telnet server and found three real problems. (1) The prompt was only
"Enter your handle:", so `help` and `1` became handles and the menu then looked like help never worked. (2) With
`nc` the screen starts with diamonds: those are Telnet negotiation bytes (0xFF) that `nc` prints because it is not
a Telnet client, and `nc` also shows the password; macOS no longer ships `telnet`. (3) In a resumed game
`take lantern` said "Nothing like that here." although the player already carried it. A Kiro Crew worker fixed all
three: the prompt states the rule with an example, command words are refused, `help` works at the prompt and in the
menu; `--raw` / `make telnet-raw` sends no negotiation (loopback test: no 0xFF byte); a new rejection says "You
already carry the X." Only system strings changed; the story text is untouched (gate G3). The golden transcripts
changed on purpose. One old test that expected `item_not_here` for a carried item now expects the new reason.
**Why it matters:** first impressions decide whether a judge keeps playing.
**What we learned:** a prompt must say what is expected; and test clients (`nc`) are not Telnet clients.

### 2026-11-29 - [crew] Combat (task 10)
**What happened:** `engine/combat.py` resolves rounds with the seeded dice only: attack (d20 + brawn against the enemy defense, fixed damage), flee (d20 + luck >= 12), enemy strike after the player. Encounters start when a node with an unbeaten enemy is entered; move, take and use are refused in a fight; winning sets a `defeated:` flag, losing moves the player to the defeat ending. `GameState` gained a `combat` field (old saves still load). Hypothesis: P4 bounds, same seed same log, bounded rounds, a won fight never leaves the player dead. One unrelated counterexample appeared in the width test (P9): `'00\U00011d95'` at width 2, a zero-width mark that `unicodedata.combining()` does not flag, so the test's own length heuristic failed, not `visible_width`. The test now uses the Mn/Me categories and pins the case. Simulating 2000 seeds with plain `attack`: the skeleton never wins, the ghost wins about 13%, so about 87% of full runs win.
**Why it matters:** the game now has stakes, and the carrier drop (task 12) has a pure round function to hook into.
**What we learned:** the defeat ending reuses the story node `trapped` ("Lost in the Static"); a combat-specific defeat text is a story change, so it waits for gate G3.

### 2026-11-29 - [crew] Gate G2 lifted for Task 10 (combat)
**What happened:** the user played the local Telnet server ("Lo probé, va bien") and said "Adelante con la Tarea 10, combate". G2 is lifted for combat only. G3, G4 and G5 stay closed.
**Why it matters:** combat balance is the user's call; every number sits in one place so it can be tuned.
**What we learned:** the user plays each step before lifting the next gate.

### 2026-11-29 - [crew] Local Telnet server and baud throttle (tasks 8-9)
**What happened:** the user said "Adelante con la Tarea 8 y la 9" (G1 lifted for these two only). A Kiro Crew
worker added `server/telnet.py` (telnetlib3 5.0.3, 127.0.0.1 only, session cap, idle timeout, password echo off)
and `render/throttle.py` (8N1, 10 bits per byte). Both ride on the same session facade. Loopback tests and a
hypothesis property (P10) pass; no counterexample. At 2400 baud the 280-byte login screen took 1.44 s on a real socket.
**Why it matters:** the demo video can show a real `telnet` call at modem speed.
**What we learned:** telnetlib3 waits 4 s for negotiation by default, which `nc` never answers; `connect_maxwait` fixes it.

### 2026-11-29 - [crew] Playtest fixes and gate G1 lifted for tasks 8-9
**What happened:** the user played `scripts/play_local.py` and asked for three fixes: `/restart`
(wipes the save, new game on the same handle), a `help` that lists the `/` settings, and no
room reprint after `take` and `inventory`. Then the user said "Adelante con la Tarea 8 y la 9":
gate G1 is lifted for tasks 8 and 9 only. G2 to G5 stay closed. A Kiro Crew worker did it.
**Why it matters:** the golden transcript changed twice on purpose (help lines, shorter turns).
**What we learned:** a catalog text over 78 columns fails `test_every_text_fits_80_columns`; long help lines are split in two keys.

### 2026-11-29 - [crew] Hypothesis counterexample: CP437 text wider than 80 (P9)
**What happened:** the user re-ran `make check` and one test failed, although my first report said green: the property test is random and had not hit the case. Shrunk example: a box holding 76 zeros plus a combining accent, in CP437. The accent counts as 0 columns, but CP437 has no such character and writes `?` (1 column), so the line grew to 81. The rule broken was P9 (every line at most 80 columns). Fix: text is now converted to the final charset before it is wrapped and measured (`representable` in `render/boxes.py`). The example is pinned with `@example`, and the render and session properties passed 3000 examples each over all charsets and both themes.
**Why it matters:** 80 columns is a hard rule, and a green run is not proof for a random test.
**What we learned:** measure what you send, not what you started with; run properties more than once before saying green.

### 2026-11-29 - [crew] First playable turn (task 7)
**What happened:** after the user lifted G1, a Kiro Crew worker added the session facade (`server/session.py`, stateless per command: login, handle, bulletins, menu, turns), HMAC-signed tokens with expiry, login lockout, the strict request/response schema, the `Transport` Protocol and `scripts/play_local.py` (in-process, no network). Calls last 40 commands, then `NO CARRIER`. Combat is not wired (placeholder). A golden transcript pins the exact bytes. Hypothesis found no failure (P3, P9, P14 base, P16). A unit test did catch a real bug: the bare login screen returned a signed token, so anyone could skip the password; replies without a payload now carry no token.
**Why it matters:** the whole BBS flow runs through the same render pipeline the web and Telnet will use.
**What we learned:** an auth gate needs a test for "what can I get without credentials", not only for wrong passwords.

### 2026-11-29 - [crew] State stores first (tasks 11.1 and 11.2)
**What happened:** a Kiro Crew worker did only the two store subtasks, because the session facade is tested with `MemoryStore`: Protocols `SaveStore`, `DailyBudget`, `LoginAttempts`, the `StateStore` composition, `SaveGame`, `MemoryStore` and `FileStore` (one JSON per handle, corrupt file moved to `.bad`, atomic write). Handles must match `[A-Za-z0-9_-]{1,16}` before they reach a path or key. P11, P15, P16, P17 pass; no hypothesis failure.
**Why it matters:** the Lambda will be stateless, so these few methods are the only thing that joins two requests.
**What we learned:** the rest of task 11 (resume) and the DynamoDB store stay open on purpose.

### 2026-11-29 - [crew] Human gate G1 lifted
**What happened:** the user wrote "Proceded con la tarea 7!" in chat, which lifts gate G1 (playtest feel, before the session facade). The marker in `tasks.md` is ticked with the date. Gates G2 to G5 stay in force.
**Why it matters:** the first playable turn is built with the user present, as the gate asked.
**What we learned:** a gate is lifted only by a user message; a brief or a worker never does it.

### Older entries
Moved to [`docs/devlog/archive-03.md`](docs/devlog/archive-03.md): 2026-11-27 entries from "Hypothesis counterexample in the wrapper" back to "Actions and rules".

Moved to [`docs/devlog/archive-02.md`](docs/devlog/archive-02.md): 2026-11-27 and 2026-11-26 entries from "Smoke deploy on AWS (S1)" back to "User pushes SaveStore and GEMINI_MODEL".

Moved to [`docs/devlog/archive-01.md`](docs/devlog/archive-01.md): 2026-11-26, from "Spec aligned" back to "Project bootstrap", plus "Earlier decisions by the user".
