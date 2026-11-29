# DEVLOG archive 05

Log entries moved from [`DEVLOG.md`](../../DEVLOG.md) (newest first).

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
