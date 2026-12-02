# I resurrected a 1987 BBS door game with Kiro, and the LLM is not allowed to touch the rules

*This post was written as part of the Kiroween 2026 hackathon (category: Resurrection).
Code: <GITHUB_REPO_URL>. Try it: <DEMO_URL>.*

Old dial-up BBS door games had a charm that is easy to forget: you called a stranger's
computer at 2400 baud, typed a handle, read the SysOp's bulletins, and played a text
adventure while the line sometimes just died. For Kiroween I wanted to bring that back
as **The Telnet Tales**, with a modern twist: an LLM narrates and reads your free text.
The hard part was making that fun without making it unfair.

## One rule: the model never changes the game
The Python engine owns hit points, dice, inventory, flags and the current room. The LLM
can do three things: narrate a result the engine already decided, turn your text into a
`ProposedAction`, and add flavor to enemy lines. The engine checks every proposal against
an allow-list and the rules, then applies it with its own seeded dice or rejects it. If
the model is late, wrong or fooled by "ignore previous instructions", a deterministic
offline narrator takes over and the game goes on. I wrote that rule into Kiro steering so
every agent session started with it.

## How Kiro helped, honestly
- **Specs.** I wrote EARS requirements, a design with 17 correctness properties, and
  ordered tasks with a verify command each. This was the best investment of the project:
  decisions became lookups.
- **Steering.** Thirteen files. The ones that earned their keep: the golden rule, a code
  style (200-line files, no nested loops, comments in Spanish explaining why), and a
  testing file that says what "done" means.
- **Hooks.** Seven hooks run real scripts: lint and tests on save, file length, nested
  loops, story graph validation, a guard that `.kiro/` is never gitignored, and
  `make check` after each task. A hook that runs a script beats a reminder.
- **Human gates.** At key points the agents had to stop until I had played the game.
  That is how I found that a riddle listed its own answer door before you solved it.
- **Kiro Crew.** I worked with a Kiro Crew bot and its workers. Every request, decision
  and correction went into a `[crew]` entry in the DEVLOG, including the times I
  corrected the crew.

## Kiro Crew: a conductor that does not trust "done"
A Kiro Crew bot named Mate conducted the build. It split the work into items and gave
each one to its own worker session. Workers drafted the specs, steering and hooks, and
wrote the code. Mate kept every item in a work ledger, and it checked each "done" itself:
an independent acceptance evaluator, plus a fresh run of `make check`. One worker
reported green. The second run failed with an intermittent bug: a line of 81 columns in
CP437 mode, found by a property test. The item went back and was fixed.

The human gates are a steering file (`.kiro/steering/human-gates.md`). The agent stops
before the first playable turn, combat, story tone, AWS deploys and the submission, until
I say go. Later I lifted the gates and let it run for hours while I was away, with limits
written down: no credentials only I have, a spend cap, no deletes, no push to `main`.
It paused when I asked (VPN). It also hit two security policies, an S3 upload and a text
about git push, and it did not work around them. I ran the upload myself. The product
decisions stayed mine: category, architecture rules, Gemini and AWS, the humor, the riddle.

## The bugs the tests found
Property-based tests with `hypothesis` paid for themselves:
- The 80-column rule broke on a **soft hyphen**: hypothesis shrank it to `"00\u00ad"` at
  width 2. Many terminals draw it as one column, so we now drop those characters.
- A box with 76 zeros and a combining accent was **81 columns** in CP437, because that
  charset writes `?` for the accent. We now measure the text after converting it.
- Reading our DynamoDB budget condition showed that a **daily cap of 0 let one call
  through**. A test now pins it.
- `make check` hung once. I could not reproduce the hang, so I will not claim to know why.
  Chasing it found a real race: two saves of one player shared a temp file and could
  crash. A thread test now fails without the fix, and a test timeout will print the stack
  next time.

A green run of a random test is not proof. We learned to run them more than once.

## The carrier drop
The feature I like most: during a fight the engine rolls a drop at the start of each
round (8%, from the same seeded generator). On a drop it saves the game, prints
`+++ATH0` and `NO CARRIER`, and closes the line. Call back with the same handle and the
same round resumes with the same dice. It looks like a gimmick, but it proves the state
lives in the engine and not in the connection.

## Shipping it
Judges can only test through a URL, so the demo is a CRT web terminal (xterm.js) on a
serverless AWS stack: S3, CloudFront, an HTTP API, one Lambda and one DynamoDB table,
with Amazon Bedrock as the narrator. Cost is capped in layers: reserved concurrency, API
throttling, a login lockout, and daily and per-session LLM call caps. Telnet and the web
terminal share one session facade, and a test checks that they send the same bytes.
Real Telnet runs locally and in the video.

## What I would tell you before you start
Write the rules first. Make the checks fail loudly. Keep the model on a short leash and
the game fair. And run `make check` more than once.

*Written as part of the Kiroween 2026 hackathon.*
