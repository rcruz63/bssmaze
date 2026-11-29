"""Regenera las transcripciones doradas; revisa el diff antes de confirmarlas."""

from tests.server import test_combat_golden, test_golden_transcript

if __name__ == "__main__":
    test_golden_transcript.GOLDEN.write_bytes(test_golden_transcript.transcript())
    test_combat_golden.GOLDEN.write_bytes(test_combat_golden.transcript())
