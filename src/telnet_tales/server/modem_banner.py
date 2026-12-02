"""Línea de módem que el Telnet local manda al conectar: `CONNECT 2400`.

Es un banner de TRANSPORTE (como el "Trying..." del cliente web), no salida del motor:
por eso no pasa por `render` ni por el manejador Lambda.
"""


def connect_banner(baud: int) -> str:
    # Sin ritmo (baud 0) un módem real no anunciaría velocidad: solo `CONNECT`.
    return ("CONNECT" if baud <= 0 else f"CONNECT {baud}") + "\r\n"
