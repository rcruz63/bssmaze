// Paletas de fósforo y opciones fijas del emulador (80x24). Cambian el color, no el texto.
const BASE = { background: "#050a05", cursorAccent: "#050a05" };
const GREEN = { foreground: "#33ff66", cursor: "#33ff66", green: "#2bd458", brightGreen: "#7dffa0" };
const AMBER = { foreground: "#ffb000", cursor: "#ffb000", green: "#d18f00", brightGreen: "#ffd04a" };

// Con el interruptor ámbar, el verde y el amarillo del servidor se pintan ámbar: el color de
// pantalla lo manda el botón y el tema del servidor solo da los matices.
export const PALETTES = {
  green: { ...BASE, ...GREEN, yellow: GREEN.green, brightYellow: GREEN.brightGreen },
  amber: { ...BASE, ...AMBER, yellow: AMBER.green, brightYellow: AMBER.brightGreen },
};

export const TERMINAL_OPTIONS = {
  cols: 80,
  rows: 24,
  scrollback: 500,
  fontSize: 16,
  lineHeight: 1,
  screenReaderMode: true, // Región aria-live propia de xterm: lectores de pantalla sin tocar el texto.
  fontFamily: "'Perfect DOS VGA 437', 'Cascadia Mono', Menlo, Consolas, monospace",
  theme: PALETTES.green,
};
