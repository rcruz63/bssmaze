"""Estrategias hypothesis compartidas por las pruebas del servidor."""

from hypothesis import strategies as st

from telnet_tales.engine.models import CombatState, GameState, Player, Stats

handles = st.from_regex(r"[A-Za-z0-9_-]{1,16}", fullmatch=True)
stats = st.builds(Stats, wits=st.integers(0, 5), brawn=st.integers(0, 5), luck=st.integers(0, 5))
players = st.builds(
    Player,
    handle=handles,
    hit_points=st.integers(0, 10),
    max_hit_points=st.integers(10, 20),
    stats=stats,
    inventory=st.lists(
        st.sampled_from(["lantern", "iron_key", "rope"]), max_size=8, unique=True
    ).map(tuple),
)
combats = st.none() | st.builds(
    CombatState,
    encounter_id=st.sampled_from(["skeleton", "sysop_ghost"]),
    enemy_hit_points=st.integers(0, 20),
    retreat_to=st.sampled_from(["cellar", "crypt_door"]),
    round=st.integers(1, 50),
)
game_states = st.builds(
    GameState,
    seed=st.integers(-(2**63), 2**63),
    draw_count=st.integers(0, 1000),
    player=players,
    node_id=st.sampled_from(["gate", "hall", "cellar"]),
    flags=st.frozensets(st.sampled_from(["taken:lantern", "seen:ghost"])),
    turn=st.integers(0, 100),
    combat=combats,
)
