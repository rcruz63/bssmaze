# DEVLOG archive 02

Log entries moved from [`DEVLOG.md`](../../DEVLOG.md) (newest first).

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
