# DEVLOG archive 04

Log entries moved from [`DEVLOG.md`](../../DEVLOG.md) (newest first).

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
