"""`DynamoStateStore` con cliente falso: conformidad con los otros almacenes (P15, P16, P17)."""

import tempfile
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from telnet_tales.engine.models import GameState
from telnet_tales.server.context import load_default_story
from telnet_tales.server.dynamo_state import DynamoStateStore
from telnet_tales.server.file_store import FileStore
from telnet_tales.server.game import new_game
from telnet_tales.server.login_attempts import lockout_seconds
from telnet_tales.server.memory_store import MemoryStore
from telnet_tales.server.saves import InvalidHandleError, SaveGame
from telnet_tales.server.state import StateStore
from tests.server.fake_dynamo import FakeDynamo
from tests.server.state_strategies import game_states

TABLE = "tales"


@contextmanager
def memory() -> Iterator[StateStore]:
    yield MemoryStore()


@contextmanager
def files() -> Iterator[StateStore]:
    with tempfile.TemporaryDirectory() as directory:
        yield FileStore(Path(directory))


@contextmanager
def dynamo() -> Iterator[StateStore]:
    yield DynamoStateStore(TABLE, FakeDynamo())


Maker = Callable[[], AbstractContextManager[StateStore]]
all_stores = pytest.mark.parametrize("make", [memory, files, dynamo])


@all_stores
@settings(max_examples=30, deadline=None)
@given(state=game_states)
def test_p11_p17_save_load_roundtrip_is_the_same_everywhere(make: Maker, state: GameState) -> None:
    with make() as store:
        store.save(state.player.handle, SaveGame(state=state))
        assert store.load(state.player.handle) == SaveGame(state=state)
        store.delete(state.player.handle)
        assert store.load(state.player.handle) is None


@all_stores
@settings(max_examples=100, deadline=None)
@given(cap=st.integers(0, 12), attempts=st.integers(0, 30))
@example(cap=0, attempts=1)
def test_p15_budget_never_exceeds_cap_everywhere(make: Maker, cap: int, attempts: int) -> None:
    with make() as store:
        granted = sum(store.try_consume("2026-11-29", cap) for _ in range(attempts))
    assert granted == min(cap, attempts)


@all_stores
def test_budget_days_are_independent_everywhere(make: Maker) -> None:
    with make() as store:
        assert store.try_consume("a", 1)
        assert not store.try_consume("a", 1)
        assert store.try_consume("b", 1)


@all_stores
@settings(max_examples=40, deadline=None)
@given(failures=st.integers(1, 12))
def test_p16_lockout_grows_like_memory_store(make: Maker, failures: int) -> None:
    with make() as store:
        for _ in range(failures):
            store.register_failure("1.2.3.4", 1000.0)
        assert store.blocked_until("1.2.3.4", 1000.5) == 1000.0 + lockout_seconds(failures)
        assert store.blocked_until("1.2.3.4", 1000.0 + lockout_seconds(failures)) is None
        store.reset("1.2.3.4")
        assert store.blocked_until("1.2.3.4", 1000.5) is None


@all_stores
def test_lockout_never_shrinks_when_the_clock_goes_back(make: Maker) -> None:
    with make() as store:
        store.register_failure("ip", 1000.0)
        store.register_failure("ip", 900.0)
        assert store.blocked_until("ip", 950.0) == 1002.0


@all_stores
@pytest.mark.parametrize("handle", ["", "../evil", "a b", "x" * 17, "ñ"])
def test_invalid_handle_is_refused_everywhere(make: Maker, handle: str) -> None:
    with make() as store, pytest.raises(InvalidHandleError):
        store.load(handle)


def test_keys_match_the_design_and_carry_a_ttl() -> None:
    client = FakeDynamo()
    store = DynamoStateStore(TABLE, client, now=lambda: 1_000_000.0)
    store.save("ana", SaveGame(state=_any_state()))
    store.try_consume("2026-11-29", 5)
    store.register_failure("9.9.9.9", 1_000_000.0)
    assert set(client.items) == {"SAVE#ana", "BUDGET#2026-11-29", "AUTH#9.9.9.9"}
    assert client.items["SAVE#ana"]["ttl"] == {"N": str(1_000_000 + 30 * 86400)}
    assert client.items["BUDGET#2026-11-29"]["ttl"] == {"N": str(1_000_000 + 2 * 86400)}
    assert client.items["AUTH#9.9.9.9"]["ttl"] == {"N": str(1_000_000 + 3600)}


def test_store_never_scans_or_queries_the_table() -> None:
    client = FakeDynamo()
    store = DynamoStateStore(TABLE, client)
    store.try_consume("d", 1)
    store.register_failure("ip", 1.0)
    store.blocked_until("ip", 1.0)
    assert not hasattr(client, "scan") and not hasattr(client, "query")
    assert set(client.calls) <= {"get_item", "put_item", "update_item", "delete_item"}


def test_corrupt_save_is_dropped_and_game_starts_fresh() -> None:
    client = FakeDynamo()
    client.items["SAVE#ana"] = {"pk": {"S": "SAVE#ana"}, "save": {"S": "{not json"}}
    assert DynamoStateStore(TABLE, client).load("ana") is None
    assert "SAVE#ana" not in client.items


def test_other_dynamo_errors_are_not_swallowed() -> None:
    class Broken(FakeDynamo):
        def update_item(self, **kwargs: object) -> dict[str, object]:
            raise RuntimeError("throttled")

    with pytest.raises(RuntimeError):
        DynamoStateStore(TABLE, Broken()).try_consume("d", 3)


def _any_state() -> GameState:
    return new_game("ana", load_default_story(), 7)
