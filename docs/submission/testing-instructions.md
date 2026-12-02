# Testing instructions for judges (Devpost field)

The credentials are placeholders here. The user pastes the real values only into the
Devpost testing-instructions field, never into this repository.

## Option A: the web terminal (no install)
1. Open <DEMO_URL> in a desktop browser.
2. Wait for the fake Telnet lines (`Trying 192.168.0.1...`). The text arrives at
   simulated 2400 baud, so it is slow on purpose. Too slow? Type `/baud off` and press
   Enter (or use the "Line speed" menu under the screen).
3. At `Username:` type `<USER>` and press Enter. At `Password:` type `<PASSWORD>`.
   The password is not shown.
4. You see the title screen (a boxed ghost) and a prompt for your handle. Type any
   handle: letters and digits, up to 16, starting with a letter (for example `JUDGE1`).
5. Two SysOp bulletins and the door menu appear. Type `1` to play "The Haunted Maze".
6. Try, in this order: `look`, `go north`, `take lantern`, `map`, `inventory`, `hint`.
7. Reach the fight: `go down`, `go east`. A skeleton attacks. Type `attack` (or `flee`).
8. The signature feature: in a fight, each round has an 8% chance of a **carrier drop**.
   You will see `+++ATH0` and `NO CARRIER`, and a Redial button. Press Enter or Redial,
   log in again with the **same handle**, type `1`: the same round resumes.
9. A way to win: after the skeleton falls, `take iron key`, `go north` (crypt door),
   `go north` (the SysOp's ghost: `attack` until it falls), then `go exit`.
10. Other commands: `/amber` and `/green` (colors), `/es` (system texts in Spanish),
    `/ascii` (plain boxes), `/restart` (new game). `help` lists everything.

What you should see: green text on a black CRT, no line wider than 80 columns, funny
error messages, and `NO CARRIER` when a call ends or drops. If the narrator service is
busy or capped, the game quietly uses its offline narrator and keeps working.

Notes: the login is rate limited (a few wrong passwords lock your address for a while).
The demo has daily call caps; if the AI narration looks plain, the cap is reached and
the offline narrator is on, which is by design.

## Option B: real Telnet on your machine (local)
Real Telnet is not deployed (the cloud demo has no raw TCP port). To see it:
```bash
git clone <GITHUB_REPO_URL> && cd bssmaze
uv sync
make telnet                 # 127.0.0.1:2323 at 2400 baud
telnet 127.0.0.1 2323       # login: guest / guest (local dev only)
# The first line you see from the game is `CONNECT 2400`, like a modem.
```
No `telnet` on macOS? `brew install telnet`, or run `make telnet-raw` and use
`nc 127.0.0.1 2323` (it shows your password while you type; that is `nc`, not the game).
Add `BAUD=0` to skip the modem pacing: `make telnet BAUD=0`.

To force the carrier drop at once: `TELNET_TALES_DEV=1 make telnet`, walk to the fight
(`go north`, `take lantern`, `go down`, `go east`) and type `/drop`.

## Option C: the tests
```bash
uv sync && make check       # lint, mypy --strict, 457 tests, repo rules
```
