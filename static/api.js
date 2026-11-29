// Cliente de `POST /api/command` (mismo origen, sin CORS). No guarda nada: el token vive en memoria.
const TIMEOUT_MS = 30000;
const FAILURES = [
  "+++ATH0\r\nNO CARRIER\r\nThe SysOp tripped over the phone cord.",
  "+++ATH0\r\nNO CARRIER\r\nA squirrel has chewed through the line. Again.",
  "+++ATH0\r\nNO CARRIER\r\nSomeone picked up the extension and the modem screamed.",
];

export async function api(body) {
  const control = new AbortController();
  const timer = setTimeout(() => control.abort(), TIMEOUT_MS);
  try {
    const reply = await fetch("/api/command", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body),
      signal: control.signal,
    });
    return await reply.json();
  } finally {
    clearTimeout(timer);
  }
}

// Mensaje propio del cliente (no es texto del servidor) para cortes de red, con su toque BBS.
export function networkFailure() {
  return `\r\n${FAILURES[Math.floor(Math.random() * FAILURES.length)]}\r\n`;
}
