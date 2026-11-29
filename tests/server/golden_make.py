"""Regenera las transcripciones doradas; revisa el diff antes de confirmarlas."""

from tests.server import (
    test_combat_golden,
    test_drop_golden,
    test_golden_transcript,
    test_riddles,
    test_transport_parity,
)

if __name__ == "__main__":
    test_golden_transcript.GOLDEN.write_bytes(test_golden_transcript.transcript())
    test_combat_golden.GOLDEN.write_bytes(test_combat_golden.transcript())
    test_drop_golden.GOLDEN.write_bytes(test_drop_golden.transcript())
    test_riddles.GOLDEN.write_bytes(test_riddles.transcript())
    test_transport_parity.GOLDEN.write_bytes(test_transport_parity.lambda_stream())
