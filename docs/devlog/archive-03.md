# DEVLOG archive 03

Log entries moved from [`DEVLOG.md`](../../DEVLOG.md) (newest first).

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
