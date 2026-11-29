"""Pruebas de los almacenes: P11, P15, P16 y P17 (contrato de `StateStore`)."""

import tempfile
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.engine.models import GameState
from telnet_tales.server.context import load_default_story
from telnet_tales.server.file_store import FileStore
from telnet_tales.server.game import new_game
from telnet_tales.server.login_attempts import MAX_LOCKOUT_SECONDS, lockout_seconds
from telnet_tales.server.memory_store import MemoryStore
from telnet_tales.server.saves import InvalidHandleError, SaveGame
from telnet_tales.server.state import StateStore
from tests.server.state_strategies import game_states, handles


@contextmanager
def file_store() -> Iterator[StateStore]:
    with tempfile.TemporaryDirectory() as directory:
        yield FileStore(Path(directory))


@contextmanager
def memory_store() -> Iterator[StateStore]:
    yield MemoryStore()


STORES = [memory_store, file_store]
store_kinds = pytest.mark.parametrize("make_store", STORES)
Maker = Callable[[], AbstractContextManager[StateStore]]


@store_kinds
@settings(max_examples=100, deadline=None)
@given(state=game_states)
def test_p11_p17_load_after_save_returns_equal_save(make_store: Maker, state: GameState) -> None:
    # P11 y P17: guardar y cargar devuelve un `SaveGame` igual, para cualquier estado válido.
    with make_store() as store:
        store.save(state.player.handle, SaveGame(state=state))
        assert store.load(state.player.handle) == SaveGame(state=state)


@store_kinds
@settings(max_examples=50, deadline=None)
@given(handle=handles)
def test_p17_unknown_handle_is_none_and_delete_is_idempotent(
    make_store: Maker, handle: str
) -> None:
    with make_store() as store:
        assert store.load(handle) is None
        store.delete(handle)
        store.delete(handle)


@store_kinds
@pytest.mark.parametrize("handle", ["", "../evil", "a b", "x" * 17, "ñ", "a/b"])
def test_invalid_handle_never_reaches_a_key(make_store: Maker, handle: str) -> None:
    with make_store() as store, pytest.raises(InvalidHandleError):
        store.load(handle)


def test_corrupt_save_is_set_aside_and_game_starts_fresh(tmp_path: Path) -> None:
    store = FileStore(tmp_path)
    (tmp_path / "ana.json").write_text("{not json", encoding="utf-8")
    assert store.load("ana") is None
    assert (tmp_path / "ana.bad").exists()
    assert not (tmp_path / "ana.json").exists()


def test_invalid_schema_save_is_set_aside(tmp_path: Path) -> None:
    (tmp_path / "ana.json").write_text('{"version": 1, "state": {"seed": 1}}', encoding="utf-8")
    assert FileStore(tmp_path).load("ana") is None
    assert (tmp_path / "ana.bad").exists()


@settings(max_examples=100, deadline=None)
@given(cap=st.integers(0, 30), attempts=st.integers(0, 60))
def test_p15_budget_never_exceeds_cap(cap: int, attempts: int) -> None:
    store = MemoryStore()
    granted = sum(store.try_consume("2026-11-29", cap) for _ in range(attempts))
    assert granted == min(cap, attempts)


def test_p15_budget_holds_under_concurrent_increments() -> None:
    store = MemoryStore()
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: store.try_consume("d", 50), range(400)))
    assert sum(results) == 50


def test_budget_days_are_independent() -> None:
    store = MemoryStore()
    assert store.try_consume("a", 1)
    assert not store.try_consume("a", 1)
    assert store.try_consume("b", 1)


@settings(max_examples=100, deadline=None)
@given(failures=st.integers(0, 200))
def test_p16_lockout_is_monotonic_and_capped(failures: int) -> None:
    assert lockout_seconds(failures) <= lockout_seconds(failures + 1) <= MAX_LOCKOUT_SECONDS


@settings(max_examples=100, deadline=None)
@given(gaps=st.lists(st.floats(0, 5), min_size=1, max_size=15))
def test_p16_blocked_until_never_shrinks_after_a_failure(gaps: list[float]) -> None:
    store, now, previous = MemoryStore(), 1000.0, 0.0
    for gap in gaps:
        now += gap
        store.register_failure("1.2.3.4", now)
        until = store.blocked_until("1.2.3.4", now)
        assert until is not None and until >= previous
        previous = until


def test_lockout_ends_and_reset_clears_it() -> None:
    store = MemoryStore()
    store.register_failure("ip", 100.0)
    assert store.blocked_until("ip", 100.5) == 102.0
    assert store.blocked_until("ip", 102.0) is None
    store.reset("ip")
    assert store.blocked_until("ip", 100.5) is None


def test_old_save_without_combat_still_loads() -> None:
    # Un guardado anterior a la tarea 10 no tiene el campo `combat`: carga con `None`.
    state = {"seed": 1, "player": {"handle": "ana", "hit_points": 5, "max_hit_points": 20,
             "stats": {"wits": 1, "brawn": 1, "luck": 1}}, "node_id": "gate"}  # fmt: skip
    loaded = SaveGame.model_validate({"version": 1, "state": state})
    assert loaded.state.combat is None


def test_concurrent_saves_of_one_handle_never_fail_or_corrupt(tmp_path: Path) -> None:
    # Regresión del cuelgue/fallo intermitente: antes todos compartían un único `.tmp`.
    store = FileStore(tmp_path)
    state = new_game("ANA", load_default_story(), 7)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda _: store.save("ANA", SaveGame(state=state)), range(200)))
    loaded = store.load("ANA")
    assert loaded is not None and loaded.state == state
    assert list(tmp_path.glob("*.tmp")) == []
