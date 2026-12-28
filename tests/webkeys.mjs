// node webkeys.mjs page.html: a page made by rinc -web (an app that logs each key it gets), run as a browser
// would (as webplay.mjs runs one), keys pressed on it as a browser sends them (keydown events: their key,
// code and modifiers; an arrow, its time too); what it logged printed, and each key the page left to the browser (not prevented)
import { readFileSync } from "node:fs";
import vm from "node:vm";

const [page] = process.argv.slice(2);
process.on("unhandledRejection", () => {}); // (sound starting on a key: there is no sound here)
const script = readFileSync(page, "utf8").match(/<script>([\s\S]*)<\/script>/)[1];
const store = new Map();
const localStorage = {
  get length() { return store.size; },
  key: i => [...store.keys()][i] ?? null,
  getItem: k => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
  removeItem: k => store.delete(k),
};
const noop = () => {};
const listeners = {};
const element = { addEventListener: noop, getContext: () => ({ createImageData: (w, h) => ({ width: w, height: h, data: new Uint8ClampedArray(w * h * 4) }), putImageData: noop }),
                  getBoundingClientRect: () => ({ left: 0, top: 0, width: 320, height: 240 }), style: {} };
let tick = null, logged = "";
const errEl = { hidden: true, textContent: "" }, resetEl = { hidden: true, addEventListener: noop };
const context = {
  localStorage, performance, atob, Blob, Response, DecompressionStream, TextDecoder, TextEncoder, Uint8Array, WebAssembly, URL, Math, Promise,
  console: { log: s => { logged += s + "\n"; } },
  navigator: {},
  document: { querySelector: () => element, getElementById: id => (id === "reset" ? resetEl : errEl), addEventListener: noop, documentElement: {} },
  addEventListener: (type, f) => { (listeners[type] = listeners[type] || []).push(f); },
  devicePixelRatio: 1, innerWidth: 640, innerHeight: 480, matchMedia: () => ({ addEventListener: noop }), // (the window, for the canvas's size)
  requestAnimationFrame: f => { tick = f; },
  confirm: () => true, location: { reload: noop },
};
vm.runInNewContext(script, context);
for (let i = 0; i < 300 && !tick; i++) await new Promise(r => setTimeout(r, 10));
if (!tick) { console.log("FAIL: the page didn't start: " + errEl.textContent); process.exit(1); }
let t = 0;
const frames = n => { for (let i = 0; i < n; i++) { const f = tick; tick = null; t = Math.max(t + 1000 / 60, performance.now()); f(t); } };
frames(5);
const keys = [ // (key, code, Ctrl, Alt, Shift)
  ["=", "Equal", 1, 0, 0], ["+", "Equal", 1, 0, 1], ["0", "Digit0", 1, 0, 0], ["-", "Minus", 1, 0, 0], ["-", "NumpadSubtract", 1, 0, 0],
  ["1", "Digit1", 0, 1, 0], ["¡", "Digit1", 0, 1, 0], ["s", "KeyS", 1, 0, 0], ["Z", "KeyZ", 1, 0, 1], [" ", "Space", 1, 0, 0],
  ["é", "Digit2", 1, 0, 0], ["-", "Minus", 0, 0, 0], ["+", "Equal", 0, 0, 1]];
let free = "";
for (const [key, code, ctrl, alt, shift] of keys) {
  let prevented = false;
  const e = { key, code, ctrlKey: !!ctrl, altKey: !!alt, shiftKey: !!shift, metaKey: false, repeat: false, getModifierState: () => false, preventDefault: () => { prevented = true; } };
  for (const f of listeners.keydown || []) f(e);
  for (const f of listeners.keyup || []) f(e);
  if (!prevented && (ctrl || alt)) free += key + " ";
  frames(1);
}
frames(5);
{ // (an arrow pressed 5 ms before it's handled, between frames, as its event's own time says: pc.pressTime)
  const e = { key: "ArrowRight", code: "ArrowRight", ctrlKey: false, altKey: false, shiftKey: false, metaKey: false, repeat: false, timeStamp: performance.now() - 5,
              getModifierState: () => false, preventDefault: noop };
  for (const f of listeners.keydown || []) f(e);
  for (const f of listeners.keyup || []) f(e);
  frames(3);
}
{ // (the modifiers as each event has them: Shift held, End then Left with it; then a Shift whose let-go went
  // to another window, Left with none: Shift not held; Cmd+A on a Mac, which sends no let-go for A: let go with Cmd)
  const send = (type, key, code, mods) => {
    const e = { key, code, ctrlKey: false, altKey: false, shiftKey: !!(mods & 1), metaKey: !!(mods & 8), repeat: false, getModifierState: () => false, preventDefault: noop };
    for (const f of listeners[type] || []) f(e);
  };
  send("keydown", "Shift", "ShiftLeft", 1); frames(2);
  send("keydown", "End", "End", 1); send("keyup", "End", "End", 1); frames(1);
  send("keydown", "ArrowLeft", "ArrowLeft", 1); send("keyup", "ArrowLeft", "ArrowLeft", 1); frames(1);
  send("keyup", "Shift", "ShiftLeft", 0); frames(2);
  send("keydown", "Shift", "ShiftLeft", 1); frames(30); // (held a while: not a tap)
  send("keydown", "ArrowLeft", "ArrowLeft", 0); send("keyup", "ArrowLeft", "ArrowLeft", 0); frames(2);
  send("keydown", "Meta", "MetaLeft", 8); send("keydown", "a", "KeyA", 8); frames(2);
  send("keyup", "Meta", "MetaLeft", 0); frames(2);
}
console.log(logged + (free ? "left to the browser: " + free : "") + (errEl.hidden ? "" : "error: " + errEl.textContent));
