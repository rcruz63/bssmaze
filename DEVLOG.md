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

### 2026-11-27 - [crew] Hypothesis counterexample in the wrapper (P9)
**What happened:** a repeat run of the P9 width property failed with the shrunk example text `"00\u00ad"` (a soft hyphen) at width 2: three characters, but `visible_width` counted 2. The soft hyphen has zero width in Unicode but many terminals draw it as one column. Fix: `render/wrap.py` now drops control and format characters, and the example is pinned with `@example`.
**Why it matters:** the width rule (80 columns) must hold on real terminals, not only in our own count.
A second shrunk example, `"00\u094d"` (a combining mark), failed the same test, but this time the test was wrong: its extra check counted code points, not columns. The test now allows combining marks; both examples are pinned.
**What we learned:** run a property test more than once before trusting a green run; the first green was luck.

### 2026-11-27 - [crew] Renderer pipeline (task 6)
**What happened:** a Kiro Crew worker added render/wrap.py (ANSI-aware width and wrap), theme.py (green and amber, 16 colors), boxes.py (UTF-8, CP437, ASCII), pipeline.py (the one view model to bytes function, CRLF, strips escape codes from story text) and i18n.py with en and es-ES catalogs. Hypothesis found no failure (P9, P13, P14 base pass). A unit test did catch one bug: a box title of 1 column came out empty; clip() was rewritten.
**Why it matters:** all game text can only leave through one function, so Telnet and web will match.
**What we learned:** never trust story or LLM text near a terminal: escape codes are removed before coloring.

### 2026-11-27 - [crew] Offline narrator and parser (task 5)
**What happened:** a Kiro Crew worker added narrator/provider.py (NarratorProvider, bounded NarrationContext), context.py, parser.py (keyword commands, 200-char cap) and offline.py (templates). Unknown or injection-style text becomes a help action. No hypothesis failure found (P8 passes).
**Why it matters:** the game can be narrated and commanded with no key, no network and no randomness.
**What we learned:** the narrator never sees GameState; it gets a copied context, so isolation holds by construction.

### 2026-11-27 - [crew] Draft of The Haunted Maze (task 4)
**What happened:** a Kiro Crew worker wrote stories/haunted_maze.yaml: 13 nodes, 2 encounters (skeleton, SysOp's ghost), one key item (iron_key), one victory ending and one defeat ending. It is marked status: draft. It passes scripts/validate_story_graph.py and the runtime validator, and the engine walks the winning path. The old sample story was removed.
**Why it matters:** the story is data, so the loader and validators check it on every make check.
**What we learned:** tone and difficulty were NOT tuned: a human must review the text and the balance (gate G3 blocks any rewrite).

### 2026-11-27 - [crew] Story loader and validator (task 3)
**What happened:** a Kiro Crew worker added stories/schema.py (StoryFile, status draft or final), loader.py (YAML load, all errors listed together) and graph.py (unknown ids, dead ends, unreachable nodes, nodes that cannot reach an ending, items required but nowhere to be found, item-aware winnability). Same vocabulary as scripts/validate_story_graph.py. No hypothesis failure found (P6 passes).
**Why it matters:** a bad story is refused with every error at once, before a player meets it.
**What we learned:** the nested-loop rule pushed the graph code into small helpers (exit_pairs, edge_pairs); it also made the code easier to read.

### 2026-11-27 - [crew] Actions and rules (task 2)
**What happened:** a Kiro Crew worker added ProposedAction with a closed allow-list, typed rejections, and pure rules for move, look, take and inventory. Story data models (Exit, Requirement, Encounter, StoryNode, Story) live in engine/story_models.py so rules do not import stories. No hypothesis failure found (P2, P3, P4, P5, P7 pass).
**Why it matters:** rejected actions provably leave the state equal, and unknown action types never apply.
**What we learned:** the story models belong to engine because dependencies point from stories to engine; stories/schema.py will re-export them.

### 2026-11-27 - [crew] Smoke deploy on AWS (S1)
**What happened:** a Kiro Crew worker built `infra/template.yaml` (SAM) and deployed it to the
user's account: a hello-world Lambda behind `POST /api/command`, a DynamoDB table, a private
S3 bucket and CloudFront. Through CloudFront the Lambda wrote one item and read it back.
Measured: 1.36 s for the first call (Lambda cold start, 369 ms init), then 0.81 s and
0.53 s warm; the Lambda itself takes 20 ms warm, the rest is the network and TLS.
**Why it matters:** the serverless path works, so the Lightsail fallback is not needed so far.
**What we learned:** `sam` hung once on this machine until telemetry was turned off. A security
rule blocks the agent from copying files to S3, so the user uploads `index.html` by hand.

### 2026-11-27 - [crew] User picks serverless AWS and fixes four decisions
**What happened:** the user and the crew bot compared Cloud Run, a Lightsail instance and
serverless AWS. The user chose serverless AWS and fixed four technical decisions: (1) an
HTTP API with `POST /api/command` instead of WebSockets, with baud pacing painted by the
browser; (2) one DynamoDB table for saves, an exact daily LLM counter and login lockout;
(3) a plain uv-built `.zip` with one SAM template; (4) real Telnet stays local, with a
byte-parity test against the Lambda handler. Bedrock is the primary LLM, Gemini the
fallback, offline last. A Kiro Crew worker rewrote ADR 0006, 0007, 0009, new ADR 0010,
R4/R6/R7/R10/R13, the design (new `design-aws.md`), the tasks and the checklists.
**Why it matters:** Kiro is an AWS product and the user has AWS credits. There is no
hackathon bonus for using AWS, so this is a story choice, not a score choice. It also
removes the old Cloud Run caveat: the daily counter no longer resets on restart.
**What we learned:** a turn-based game does not need a live connection. Plan: smoke deploy
on Sat 28 Nov; if serverless fails by Sun 29 Nov, fall back to Lightsail.

### 2026-11-26 - Engine core: models and seeded dice
**What happened:** `Stats`, `Player` and `GameState` are frozen Pydantic models that reject
bad values (stat over 5, more than 8 items, hit points above max). `roll_d20` and `check`
take a state and return the next one; the seed plus a draw count rebuild the dice, so a
saved game continues the same rolls. Tests: unit tests plus hypothesis for P1 (range and
rule) and P2 (same seed, same result, also after save and reload). No counterexample found.
**Why it matters:** every later rule can be replayed and tested from a seed.
**What we learned:** rebuilding the generator by replaying draws is simple but linear; fine
for a 40-turn call, noted as a shortcut in the code.

### 2026-11-26 - [crew] User pushes SaveStore and GEMINI_MODEL
**What happened:** the user asked for two spec changes and for crew work to be logged here.
(1) The model id is read only from `GEMINI_MODEL`, and must be checked with the real key
(`client.models.list()`, `list_models` command); an earlier worker had called
`gemini-3.5-flash-lite` current and `gemini-2.5-flash` deprecated, while the user believes
`gemini-2.5-flash-lite` is the standard light id. Neither is verified, so ADR 0006 now says so.
(2) Saves go through a `SaveStore` Protocol with a local store and an optional GCS store
([ADR 0009](docs/adr/0009-save-store.md)), because Cloud Run disk is ephemeral. A Kiro
Crew worker made the edits (R4.8-R4.10, R10.4-R10.6, P17, tasks 11.1, 13.1, 14.11, 14.12).
**Why it matters:** a judge returning the next day would lose a carrier-drop save without a bucket.
**What we learned:** a model id from any source, even a worker, is unverified until the key says so.

### Older entries
Moved to [`docs/devlog/archive-01.md`](docs/devlog/archive-01.md): 2026-11-26, from "Spec aligned" back to "Project bootstrap", plus "Earlier decisions by the user".
