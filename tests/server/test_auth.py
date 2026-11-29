"""Pruebas de login y token: P16 (solo credenciales exactas, token íntegro y vigente)."""

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from telnet_tales.server.auth import AuthConfig, AuthConfigError, authenticate, credentials_match
from telnet_tales.server.memory_store import MemoryStore
from telnet_tales.server.token import TokenPayload, sign_token, verify_token

CONFIG = AuthConfig(user="sysop", password="hunter22", secret="s" * 32)
NOW = 1_000_000.0


def test_exact_credentials_log_in_and_reset_failures() -> None:
    store = MemoryStore()
    assert authenticate(store, CONFIG, "ip", ("nope", "nope"), NOW) == "bad_login"
    # Un fallo bloquea 2 s; dentro de la ventana ni las credenciales exactas entran.
    assert authenticate(store, CONFIG, "ip", ("sysop", "hunter22"), NOW + 1) == "locked"
    assert authenticate(store, CONFIG, "ip", ("sysop", "hunter22"), NOW + 3) == "ok"
    assert store.blocked_until("ip", NOW + 3) is None


@settings(max_examples=100, deadline=None)
@given(user=st.one_of(st.none(), st.text(max_size=20)), password=st.one_of(st.none(), st.text()))
@example(user="sysop", password=None)
@example(user=None, password="hunter22")
def test_p16_only_exact_credentials_match(user: str | None, password: str | None) -> None:
    expected = user == "sysop" and password == "hunter22"
    assert credentials_match(CONFIG, user, password) is expected


@settings(max_examples=100, deadline=None)
@given(count=st.integers(1, 12))
def test_p16_repeated_failures_never_shorten_the_lockout(count: int) -> None:
    store, previous = MemoryStore(), 0.0
    for _ in range(count):
        authenticate(store, CONFIG, "ip", ("x", "y"), NOW)
        until = store.blocked_until("ip", NOW)
        assert until is not None and until >= previous
        previous = until


def test_locked_ip_is_refused_even_with_right_password() -> None:
    store = MemoryStore()
    store.register_failure("ip", NOW)
    assert authenticate(store, CONFIG, "ip", ("sysop", "hunter22"), NOW) == "locked"
    assert authenticate(store, CONFIG, "other", ("sysop", "hunter22"), NOW) == "ok"


def test_config_from_env_requires_everything() -> None:
    good = {"WEB_USER": "a", "WEB_PASSWORD": "b", "AUTH_SECRET": "x" * 16}
    assert AuthConfig.from_env(good).user == "a"
    for broken in ({**good, "WEB_USER": ""}, {**good, "AUTH_SECRET": "short"}, {}):
        with pytest.raises(AuthConfigError):
            AuthConfig.from_env(broken)


def make_token(exp: float = NOW + 100) -> str:
    return sign_token(CONFIG.secret, TokenPayload(handle="ana", exp=exp))


def test_token_round_trip_and_expiry() -> None:
    payload = verify_token(CONFIG.secret, make_token(), NOW)
    assert payload is not None and payload.handle == "ana"
    assert verify_token(CONFIG.secret, make_token(), NOW + 100) is None  # caducado
    assert verify_token("z" * 32, make_token(), NOW) is None  # otro secreto


@settings(max_examples=100, deadline=None)
@given(position=st.integers(0, 400), replacement=st.characters(codec="ascii"))
def test_p16_tampered_token_is_refused(position: int, replacement: str) -> None:
    token = make_token()
    index = position % len(token)
    tampered = token[:index] + replacement + token[index + 1 :]
    if tampered != token:
        assert verify_token(CONFIG.secret, tampered, NOW) is None


@settings(max_examples=100, deadline=None)
@given(garbage=st.text(max_size=200))
def test_p16_garbage_never_raises_and_is_refused(garbage: str) -> None:
    assert verify_token(CONFIG.secret, garbage, NOW) is None
