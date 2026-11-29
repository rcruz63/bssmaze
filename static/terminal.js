// Terminal CRT del navegador (R6.4, R7.2, R7.7). El texto del servidor llega junto y se pinta
// tal cual, solo con ritmo de baudios: aquí no se reemplaza, recorta ni cambia ningún carácter.
import { api, networkFailure } from "./api.js";
import { LineEditor, parseBaudCommand } from "./editor.js";
import { TICK_MS, planChunks } from "./pacing.js";
import { PALETTES, TERMINAL_OPTIONS } from "./palettes.js";

const BANNER = [
  "Trying 192.168.0.1...",
  "Connected to bbs.telnettales.example.",
  "Escape character is '^]'.",
  "(Too slow? Type /baud off to skip the modem.)",
];
const PROMPTS = { user: "Username: ", pass: "Password: ", play: "> " };
const HANG_UP_HINT = "\r\nPress ENTER or type ATDT to redial.\r\n";
const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (id) => document.getElementById(id);
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
const encoder = new TextEncoder();

const term = new Terminal({ ...TERMINAL_OPTIONS, cursorBlink: !reduced });
term.open($("screen"));
const editor = new LineEditor();
// El token firmado vive solo aquí, en memoria: ni localStorage ni cookies.
const session = { mode: "offline", token: null, user: "", baud: 2400, queue: Promise.resolve() };

async function paced(text) {
  for (const chunk of planChunks(encoder.encode(text), session.baud)) {
    term.write(chunk);
    if (session.baud > 0) await sleep(TICK_MS);
  }
}

function prompt(mode) {
  session.mode = mode;
  editor.secret = mode === "pass";
  $("line").type = editor.secret ? "password" : "text";
  term.write(PROMPTS[mode]);
}

function goOffline(message) {
  session.mode = "offline";
  session.token = null;
  editor.secret = false;
  term.write(message);
  $("redial").hidden = false;
}

async function show(data) {
  if (typeof data.output !== "string") return goOffline(networkFailure() + HANG_UP_HINT);
  await paced(data.output);
  session.token = data.token ?? null;
  if (data.carrier_dropped || data.ending) return goOffline(HANG_UP_HINT);
  return prompt(data.token ? "play" : "user");
}

async function exchange(body) {
  try {
    await show(await api(body));
  } catch {
    goOffline(networkFailure() + HANG_UP_HINT);
  }
}

async function dial() {
  $("redial").hidden = true;
  for (const line of BANNER) {
    term.write(line + "\r\n");
    await sleep(reduced ? 0 : 350);
  }
  await exchange({ action: "login" });
}

function setBaud(baud) {
  session.baud = baud;
  $("baud").value = String(baud);
  term.write(`\r\n[line speed: ${baud || "unlimited"}]\r\n`);
  if (PROMPTS[session.mode]) term.write(PROMPTS[session.mode]);
}

async function handleLine(line) {
  const baud = session.mode === "pass" ? null : parseBaudCommand(line);
  if (baud !== null) return setBaud(baud);
  if (session.mode === "offline") return dial();
  if (session.mode === "user") {
    session.user = line;
    return prompt("pass");
  }
  if (session.mode === "pass") {
    return exchange({ action: "login", user: session.user, password: line });
  }
  return exchange({ action: "command", token: session.token, text: line });
}

function enqueue(line) {
  session.queue = session.queue.then(() => handleLine(line));
}

function submit({ echo, lines }) {
  if (echo) term.write(echo);
  lines.forEach(enqueue);
}

function setPhosphor(name) {
  document.body.dataset.phosphor = name;
  term.options.theme = PALETTES[name];
  $("phosphor").textContent = name === "green" ? "Amber" : "Green";
}

term.onData((data) => submit(editor.feed(data)));
$("fallback").addEventListener("submit", (event) => {
  event.preventDefault();
  const value = $("line").value;
  $("line").value = "";
  submit(editor.feed(`${value}\r`));
});
$("baud").addEventListener("change", (event) => setBaud(Number(event.target.value)));
$("redial").addEventListener("click", () => session.mode === "offline" && enqueue(""));
$("phosphor").addEventListener("click", () => {
  setPhosphor(document.body.dataset.phosphor === "green" ? "amber" : "green");
});
setPhosphor("green");
term.focus();
session.queue = dial();
