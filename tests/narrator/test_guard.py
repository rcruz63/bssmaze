"""Guardia del LLM: P7 (lista blanca) y P8 (aislamiento); texto sin ANSI ni IAC."""

import json

from hypothesis import example, given, settings
from hypothesis import strategies as st

from telnet_tales.engine.actions import ALLOWED_ACTIONS
from telnet_tales.narrator.guard import (
    MAX_NARRATION_CHARS,
    clean_text,
    guard_action,
    guard_narration,
)


def test_clean_text_removes_ansi_and_iac() -> None:
    dirty = "\x1b[31mred\x1b[0m\xff\xfb\x01 text\x07\x1b"
    assert clean_text(dirty) == "red \xfb text"


def test_valid_narration_passes_and_is_cut() -> None:
    assert guard_narration('{"narration": "Hi there"}') == "Hi there"
    long = '{"narration": "' + "a" * 1000 + '"}'
    assert len(guard_narration(long) or "") == MAX_NARRATION_CHARS


def test_json_inside_a_fence_is_accepted() -> None:
    assert guard_narration('```json\n{"narration": "ok"}\n```') == "ok"


def test_garbage_or_extra_fields_fall_back() -> None:
    for raw in ("", "no json", "{", "[1]", '{"narration": 5}', '{"narration": "x", "hp": 99}'):
        assert guard_narration(raw) is None
    assert guard_narration("{" + " " * 3000 + "}") is None


def test_action_outside_the_allow_list_is_refused() -> None:
    assert guard_action('{"action_type": "teleport", "target": null}') is None
    assert guard_action('{"action_type": "set_hp", "target": "20"}') is None
    assert guard_action('{"action_type": "take", "target": "key", "hp": 20}') is None


def test_action_target_is_cleaned_and_capped() -> None:
    action = guard_action('{"action_type": "take", "target": "\\u001b[31mlamp\\u001b[0m"}')
    assert action is not None and action.target == "lamp"
    assert guard_action('{"action_type": "take", "target": "' + "x" * 41 + '"}') is None


@given(st.text(max_size=400))
@example("\x1b[2J\xff\xfd\x18")
@settings(max_examples=100, deadline=None)
def test_cleaned_text_has_no_control_or_iac(text: str) -> None:
    # P8: nada que salga del modelo puede inyectar escapes ni órdenes Telnet.
    cleaned = clean_text(text)
    assert "\x1b" not in cleaned and "\xff" not in cleaned
    assert all(ch.isprintable() for ch in cleaned)


@given(st.text(max_size=300))
@settings(max_examples=100, deadline=None)
def test_guard_never_raises_and_only_yields_allowed_actions(raw: str) -> None:
    # P7: cualquier salida, válida o no, produce `None` o una acción de la lista blanca.
    action = guard_action(raw)
    assert action is None or action.action_type in ALLOWED_ACTIONS
    narration = guard_narration(raw)
    assert narration is None or len(narration) <= MAX_NARRATION_CHARS


@given(st.sampled_from(sorted(ALLOWED_ACTIONS)), st.text(max_size=60))
@settings(max_examples=100, deadline=None)
def test_json_actions_with_any_target(kind: str, target: str) -> None:
    raw = json.dumps({"action_type": kind, "target": target})
    action = guard_action(raw)
    assert action is None or "\x1b" not in (action.target or "")
