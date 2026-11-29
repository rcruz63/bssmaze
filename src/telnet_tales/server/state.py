"""`StateStore`: composición de guardados, tope diario e intentos de login (ADR 0009)."""

from typing import Protocol

from telnet_tales.server.budget_store import DailyBudget
from telnet_tales.server.login_attempts import LoginAttempts
from telnet_tales.server.saves import SaveStore


class StateStore(SaveStore, DailyBudget, LoginAttempts, Protocol):
    """La sesión solo conoce este tipo; no sabe si detrás hay memoria, archivo o DynamoDB."""
