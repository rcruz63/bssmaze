"""Topes de gasto: P15 (nunca se superan, ni con incrementos concurrentes)."""

from concurrent.futures import ThreadPoolExecutor

from hypothesis import given, settings
from hypothesis import strategies as st

from telnet_tales.narrator.budget import TurnBudget, utc_day
from telnet_tales.server.memory_store import MemoryStore
from tests.narrator.fakes import FakeClock

CLOCK = FakeClock()


class BrokenStore:
    def try_consume(self, day: str, cap: int) -> bool:
        raise RuntimeError("table down")


def spend_all(budget: TurnBudget, attempts: int) -> int:
    return sum(budget.try_spend() for _ in range(attempts))


def test_utc_day_format() -> None:
    assert utc_day(0) == "1970-01-01"


def test_session_cap_stops_spending_and_notice_is_due_once() -> None:
    budget = TurnBudget(MemoryStore(), CLOCK, session_cap=2, daily_cap=99, used=0)
    assert spend_all(budget, 2) == 2
    assert not budget.notice_due
    assert not budget.try_spend() and budget.notice_due
    budget.notice_due = False
    assert not budget.try_spend() and not budget.notice_due


def test_a_new_turn_with_the_saved_count_stays_off_without_a_second_notice() -> None:
    first = TurnBudget(MemoryStore(), CLOCK, 1, 99, used=1)
    assert not first.try_spend() and first.notice_due
    second = TurnBudget(MemoryStore(), CLOCK, 1, 99, used=first.used)
    assert not second.try_spend() and not second.notice_due


def test_daily_cap_and_broken_store_fall_back() -> None:
    store = MemoryStore()
    assert store.try_consume(utc_day(CLOCK()), 1)
    full = TurnBudget(store, CLOCK, 30, 1, used=0)
    assert not full.try_spend() and full.notice_due
    broken = TurnBudget(BrokenStore(), CLOCK, 30, 99, used=0)
    assert not broken.try_spend() and broken.notice_due


@given(st.integers(0, 12), st.integers(0, 12), st.lists(st.integers(1, 15), max_size=6))
@settings(max_examples=100, deadline=None)
def test_calls_never_exceed_the_session_or_daily_cap(
    session_cap: int, daily_cap: int, attempts_per_turn: list[int]
) -> None:
    # P15: la suma de llamadas permitidas respeta ambos topes en cualquier secuencia de turnos.
    store, used, total = MemoryStore(), 0, 0
    for attempts in attempts_per_turn:
        budget = TurnBudget(store, CLOCK, session_cap, daily_cap, used)
        total += spend_all(budget, attempts)
        used = budget.used
    assert total <= min(session_cap, daily_cap)


def test_concurrent_sessions_never_exceed_the_daily_cap() -> None:
    store, daily_cap = MemoryStore(), 25

    def session(_: int) -> int:
        return spend_all(TurnBudget(store, CLOCK, 30, daily_cap, used=0), 30)

    with ThreadPoolExecutor(max_workers=8) as pool:
        spent = sum(pool.map(session, range(16)))
    assert spent == daily_cap
