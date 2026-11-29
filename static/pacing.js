// Ritmo de baudios del navegador (R6.4). Solo decide CUANDO se pintan los bytes: nunca los cambia.
export const BAUD_CHOICES = [2400, 9600, 0]; // 0 = sin límite
export const TICK_MS = 50;

// Una línea serie manda 10 bits por byte (8 + inicio + parada): baud / 10 bytes por segundo.
export function bytesPerTick(baud, tickMs = TICK_MS) {
  return baud > 0 ? Math.max(1, Math.floor((baud / 10) * (tickMs / 1000))) : Infinity;
}

// Parte los bytes en trozos consecutivos; unidos dan exactamente la entrada.
export function planChunks(bytes, baud, tickMs = TICK_MS) {
  const size = bytesPerTick(baud, tickMs);
  if (size >= bytes.length) return bytes.length ? [bytes] : [];
  const chunks = [];
  for (let start = 0; start < bytes.length; start += size) {
    chunks.push(bytes.subarray(start, start + size));
  }
  return chunks;
}
