import { BAUD_CHOICES } from "./pacing.js";
// Edición de línea del jugador (solo lo que ESCRIBE el jugador, nunca el texto del servidor).
export const MAX_LINE = 200; // Mismo tope que el servidor (R5.4).
const BACKSPACE = "\b \b";

export class LineEditor {
  constructor() {
    this.buffer = "";
    this.secret = false; // En la clave no se imprime nada, ni asteriscos.
  }

  // Procesa lo que llega del teclado. Devuelve el eco para la pantalla y las líneas terminadas.
  feed(data) {
    const result = { echo: "", lines: [] };
    // Teclas especiales (flechas, F1...) llegan como `ESC [ ...` en un solo trozo: se descartan.
    if (data.startsWith("\x1b")) return result;
    for (const char of data) this.#key(char, result);
    return result;
  }

  #key(char, result) {
    if (char === "\r" || char === "\n") {
      result.echo += "\r\n";
      result.lines.push(this.buffer);
      this.buffer = "";
    } else if (char === "\x7f" || char === "\b") {
      if (this.buffer.length) {
        this.buffer = this.buffer.slice(0, -1);
        if (!this.secret) result.echo += BACKSPACE;
      }
    } else if (char >= " " && char !== "\x7f" && this.buffer.length < MAX_LINE) {
      this.buffer += char;
      if (!this.secret) result.echo += char;
    }
  }
}

// Orden del cliente `/baud 2400`, `/baud 9600`, `/baud off`. Devuelve null si no es válida.
export function parseBaudCommand(line) {
  const match = /^\/baud\s+(\d+|off)$/i.exec(line.trim());
  if (!match) return null;
  const baud = match[1].toLowerCase() === "off" ? 0 : Number(match[1]);
  return BAUD_CHOICES.includes(baud) ? baud : null;
}
