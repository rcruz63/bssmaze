// Ritmo de baudios y edición de línea: se ejecuta con `node --test tests/web` (R6.4, R7.7).
import assert from "node:assert/strict";
import test from "node:test";
import { LineEditor, MAX_LINE, parseBaudCommand } from "../../static/editor.js";
import { bytesPerTick, planChunks } from "../../static/pacing.js";

// Generador con semilla: la prueba es repetible y no usa red ni reloj.
function lcg(seed) {
  let state = seed;
  return () => (state = (state * 1664525 + 1013904223) % 4294967296) / 4294967296;
}

function joined(chunks) {
  const out = [];
  chunks.forEach((chunk) => out.push(...chunk));
  return out;
}

test("pacing never changes the bytes: chunks joined equal the input (property)", () => {
  const random = lcg(7);
  for (let round = 0; round < 300; round++) {
    const bytes = Uint8Array.from({ length: Math.floor(random() * 600) }, () => Math.floor(random() * 256));
    for (const baud of [0, 300, 2400, 9600]) {
      assert.deepEqual(joined(planChunks(bytes, baud)), [...bytes]);
    }
  }
});

test("a chunk never exceeds baud/10 bytes per second worth of one tick", () => {
  const bytes = new Uint8Array(1000);
  const limit = bytesPerTick(2400);
  assert.equal(limit, 12); // 240 bytes/s a 50 ms por tic
  assert.ok(planChunks(bytes, 2400).every((chunk) => chunk.length <= limit));
  assert.equal(planChunks(bytes, 0).length, 1);
  assert.equal(planChunks(new Uint8Array(0), 2400).length, 0);
});

test("baud client command accepts only the offered speeds", () => {
  assert.equal(parseBaudCommand("/baud 9600"), 9600);
  assert.equal(parseBaudCommand("/baud OFF"), 0);
  assert.equal(parseBaudCommand("/baud 1"), null);
  assert.equal(parseBaudCommand("go north"), null);
});

test("line editor echoes, handles backspace and submits on enter", () => {
  const editor = new LineEditor();
  assert.deepEqual(editor.feed("ab"), { echo: "ab", lines: [] });
  assert.equal(editor.feed("\x7f").echo, "\b \b");
  assert.deepEqual(editor.feed("c\r"), { echo: "c\r\n", lines: ["ac"] });
  assert.equal(editor.feed("\x7f").echo, ""); // Nada que borrar en una línea vacía.
});

test("secret mode prints nothing while typing, not even asterisks", () => {
  const editor = new LineEditor();
  editor.secret = true;
  assert.deepEqual(editor.feed("hunter2\r"), { echo: "\r\n", lines: ["hunter2"] });
});

test("line editor caps the line and ignores special keys", () => {
  const editor = new LineEditor();
  editor.feed("x".repeat(MAX_LINE + 50));
  assert.equal(editor.buffer.length, MAX_LINE);
  assert.deepEqual(new LineEditor().feed("\x1b[A"), { echo: "", lines: [] });
});
