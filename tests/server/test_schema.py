"""Pruebas del esquema HTTP: rechaza campos extra y textos largos (R7.8)."""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from telnet_tales.server.schema import MAX_TEXT, CommandRequest, CommandResponse


def test_valid_command_parses_with_defaults() -> None:
    request = CommandRequest.model_validate({"action": "command", "token": "t", "text": "look"})
    assert request.user is None and request.text == "look"


@pytest.mark.parametrize(
    "body",
    [
        {"action": "login", "admin": True},
        {"action": "dance"},
        {},
        {"action": "command", "text": "x" * (MAX_TEXT + 1)},
        {"action": "login", "user": "u" * 65},
        {"action": "command", "text": 5},
    ],
)
def test_bad_requests_are_rejected(body: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        CommandRequest.model_validate(body)


@settings(max_examples=100, deadline=None)
@given(text=st.text(max_size=400))
def test_text_cap_is_exact(text: str) -> None:
    body = {"action": "command", "text": text}
    if len(text) <= MAX_TEXT:
        assert CommandRequest.model_validate(body).text == text
    else:
        with pytest.raises(ValidationError):
            CommandRequest.model_validate(body)


def test_response_forbids_extra_fields_and_negative_baud() -> None:
    with pytest.raises(ValidationError):
        CommandResponse.model_validate({"ok": True, "output": "", "secret": 1})
    with pytest.raises(ValidationError):
        CommandResponse(ok=True, output="", baud=-1)
