# Devpost submission: every field

Paste each block into the matching Devpost field. Fill the placeholders in `<...>`
at the end. Facts were checked against the repo on 2026-11-29 (457 tests, 13 story
rooms, 7 hooks, 13 steering files).

## Project name
The Telnet Tales

## Tagline (elevator pitch)
Summoning the ghost of 1980s dial-up BBS doors to run AI-powered interactive fiction.
Connect at 2400 baud, explore ASCII labyrinths, and pray the SysOp doesn't drop your
carrier mid-combat.

## Category
Resurrection

## Inspiration
BBS door games were small, strange and social. You dialed a stranger's computer,
typed a handle, read the SysOp's bulletins and played a text adventure at 2400 baud,
while the line sometimes just died. We wanted that feeling back, with one modern
twist: an LLM that narrates and understands free text, kept on a very short leash.
The ghost we resurrect is the BBS itself, with the busy signal and the dropped carrier.

## What it does
You dial in through a CRT web terminal (or a real `telnet` client on your own machine).
You see a title screen, log in, pick a handle, read funny SysOp bulletins and enter the
door menu. "The Haunted Maze" is a 13-room story with a hidden hatch and a riddle, a
skeleton, and the SysOp's ghost. You type free text ("take the lantern", "go down",
"answer keyboard") and the game answers in 80 columns of green or amber phosphor, paced
at simulated modem speed. A `map` command draws only the rooms you have visited.

The signature feature is the **carrier drop**. During a fight, the engine may cut your
line. It saves the game, prints `+++ATH0` and `NO CARRIER`, and closes. Call back with
the same handle and the same round resumes with the same dice.

## How we built it
- **Rule 1: the LLM never changes the game.** The Python engine (Pydantic v2) owns hit
  points, dice, inventory, flags and the current room. The model only narrates what the
  engine decided, or turns free text into a `ProposedAction` that the engine validates
  against an allow-list and the rules. A bad or late model falls back to an offline,
  deterministic narrator, so the game never stops.
- **Specs first.** EARS requirements (R1-R13), a design with 17 correctness properties
  and ordered tasks, each with a verify command.
- **Steering.** 13 steering files: the golden rule, code style (200-line files, zero
  nested loops), retro terminal rules, testing, git, devlog and human gates.
- **Hooks.** Seven hooks run real scripts: tests and lint on save, file length, nested
  loops, story graph validation, `.kiro` must not be gitignored, and `make check` after
  every task.
- **Property-based tests.** `hypothesis` on engine rules, stores and the renderer.
- **Human gates.** The author played the game before each next step.
- **Kiro Crew.** The author worked with a Kiro Crew bot and its workers; every request,
  decision and correction is a `[crew]` entry in `DEVLOG.md`. Details in "Kiro Workflow"
  below.
- **Stack.** Python 3.12, uv, mypy strict, telnetlib3 for local Telnet, xterm.js for the
  web terminal. The public demo is serverless on AWS: S3, CloudFront, an HTTP API,
  Lambda and DynamoDB, with Amazon Bedrock (Nova Lite) as the narrator and daily and
  per-session call caps that keep the spend tiny.
- Telnet and the web terminal share one session facade and one render pipeline, and a
  test checks that both send the same bytes.

## Kiro Workflow
A Kiro Crew bot named Mate acted as the conductor of the build. It split the work into
items and started one worker session per item; workers drafted specs, steering and hooks,
and wrote the code. Mate tracked every item in a work ledger and did not take a worker's
"done" on trust: it ran an independent acceptance evaluator and re-ran `make check` itself.
Real example: a worker reported green, but a second run found an intermittent bug in the
render pipeline (a line of 81 columns in CP437 mode), caught by the property tests. The
item went back to the worker and was fixed.

The human gates live in a steering file, `.kiro/steering/human-gates.md`. The agent stops
before the first playable turn, combat, story tone, any AWS deploy and the submission,
until the human says go. After the human lifted the gates, Mate ran unattended for
several hours with written limits: no credentials only the human has, a spend cap, no
deletes, no push to `main`. It paused cleanly when asked (a VPN change). Two security
policies blocked it (an S3 upload and a git-push text); it did not bypass them, and the
human ran the upload. The human made the product decisions: the category, the
architecture rules, the Gemini and AWS choice, the humor and the riddle design.
Evidence: `[crew]` entries in `DEVLOG.md`.

## Challenges we ran into
- **80 columns, always.** Hypothesis broke our wrapper twice: a soft hyphen that some
  terminals draw as one column, and an accent that CP437 writes as `?`, making a box 81
  columns wide. We now measure the bytes we send, not the text we started with.
- **A cost cap that leaked.** Reading our DynamoDB condition showed that a daily cap of
  zero let one call through. Fixed and pinned with a test.
- **A flaky hang in `make check`.** We never reproduced the hang, but chasing it exposed
  a real race in the file store (two saves of one handle shared a temp file). We fixed
  it, added a thread test and a test timeout that prints the stack next time.
- **Model access is account state.** The model id we wanted failed in our AWS account, so
  ids live in one environment variable and a real call is the only proof.
- **Two transports, one truth.** Keeping Telnet and web byte-identical took a parity test.

## Accomplishments that we're proud of
- A fair game where the model has no way to change a number, and a test suite
  (457 tests, with property tests) that shows it.
- The carrier drop: a random disconnect that is decided by the seeded engine, saved,
  and resumed exactly.
- One DEVLOG that tells the truth, including the bugs the property tests found.
- A public demo that cannot run up a bill: reserved concurrency, API throttling,
  login lockout, and daily and session LLM caps.
- It runs with no API key at all.

## What we learned
- Writing the rules first (steering, EARS, properties) made decisions cheap and kept
  agents inside the lines.
- A green run of a random test is not proof; run it more than once.
- Hooks that run real scripts beat reminders.
- A model id copied from memory is a bug waiting to happen.

## What's next
More stories behind the same YAML format, a combat variant with 2d6 damage, fumbles and
critical hits, a spoken "modem handshake" intro, and more doors on the same board.

## Built with
Kiro (specs, steering, hooks, Kiro Crew), Python 3.12, uv, Pydantic v2, hypothesis,
pytest, ruff, mypy, telnetlib3, xterm.js, AWS (S3, CloudFront, API Gateway, Lambda,
DynamoDB, Bedrock, SAM), Gemini (optional fallback).

## Links
- Try it (web terminal): <DEMO_URL> (login in the testing instructions)
- Code repository: <GITHUB_REPO_URL> (public, MIT license)
- Demo video (YouTube, under 3 minutes): <YOUTUBE_URL>
- Blog post: <BLOG_URL>
- Social post: <SOCIAL_POST_URL>
