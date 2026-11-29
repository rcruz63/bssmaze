"""Historia mínima con salida oculta, acertijo, búsqueda y pistas para las pruebas."""

from telnet_tales.engine.actions import ActionType, ProposedAction
from telnet_tales.engine.models import GameState, Player, Stats
from telnet_tales.engine.story_models import Exit, Riddle, SearchSpot, Story, StoryNode

RIDDLE = Riddle(
    question="What has keys but opens no door?",
    answers=("keyboard", "a keyboard", "piano"),
    reveals="hatch",
    success_line="The hatch groans open.",
    wrong_reply_pool=("Nope.", "Still no.", "Cold."),
    attempts=2,
)
SPOT = SearchSpot(reveals="gap", found_line="You find a gap.", nothing_line="Only dust.")


def make_riddle_story() -> Story:
    room = StoryNode(
        id="room",
        title="Room",
        text="A hatch asks a question.",
        exits=(
            Exit(label="out", target_id="end"),
            Exit(label="hatch", target_id="end", hidden=True),
            Exit(label="gap", target_id="end", hidden=True),
        ),
        riddle=RIDDLE,
        search=SPOT,
        hints=("Think of a desk.", "Think of typing.", "Ten letters or so."),
    )
    end = StoryNode(id="end", title="End", text="Done.", is_ending=True, outcome="victory")
    return Story(start="room", nodes={"room": room, "end": end})


def make_riddle_game() -> GameState:
    player = Player(
        handle="ana", hit_points=10, max_hit_points=20, stats=Stats(wits=1, brawn=1, luck=1)
    )
    return GameState(seed=1, player=player, node_id="room")


def act(kind: ActionType, target: str | None = None) -> ProposedAction:
    return ProposedAction(action_type=kind, target=target)
