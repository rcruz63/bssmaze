"""Regenera la transcripción dorada; revisa el diff antes de confirmarla."""

from tests.server.test_golden_transcript import GOLDEN, transcript

if __name__ == "__main__":
    GOLDEN.write_bytes(transcript())
