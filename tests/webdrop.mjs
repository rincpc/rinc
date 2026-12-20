// node webdrop.mjs page.html bundle.zip [reset]: a page made by rinc -web, run as a browser would (its
// script, with a stand-in for the DOM and localStorage), a bundle of apps dropped on it, and some frames
// run; then (reset) its Reset button clicked, and yes to its question. Prints what the page logged, then
// each storage key, a line each (with RINC_VALUES set, each key's value too, after a tab, as JSON)
import { readFileSync } from "node:fs";
import vm from "node:vm";

const [page, zip, reset] = process.argv.slice(2);
const script = readFileSync(page, "utf8").match(/<script>([\s\S]*)<\/script>/)[1];
const store = new Map();
const localStorage = {
  get length() { return store.size; },
  key: i => [...store.keys()][i] ?? null,
  getItem: k => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
  removeItem: k => store.delete(k),
};
const on = {}, noop = () => {};
let lit = 0; // (the pixels drawn last that aren't the top left one's color: whether there's anything on the screen)
const shown = img => { const d = new Uint32Array(img.data.buffer); lit = d.filter(c => c !== d[0]).length; };
const element = { addEventListener: noop, getContext: () => ({ createImageData: (w, h) => ({ data: new Uint8ClampedArray(w * h * 4) }), putImageData: shown }), getBoundingClientRect: () => ({ left: 0, top: 0, width: 320, height: 240 }), style: {} };
let tick = null, logged = "";
const errEl = { hidden: true, textContent: "" }, resetEl = { hidden: true, on: {}, addEventListener(type, f) { this.on[type] = f; } };
let reloaded = false;
const context = {
  localStorage, performance, atob, Blob, Response, DecompressionStream, TextDecoder, TextEncoder, Uint8Array, WebAssembly, URL, Math, Promise,
  console: { log: s => { logged += s + "\n"; } },
  navigator: {},
  document: { querySelector: () => element, getElementById: id => (id === "reset" ? resetEl : errEl), addEventListener: noop, documentElement: {} },
  addEventListener: (type, f) => { on[type] = f; },
  devicePixelRatio: 1, innerWidth: 640, innerHeight: 480, matchMedia: () => ({ addEventListener: noop }), // (the window, for the canvas's size)
  requestAnimationFrame: f => { tick = f; },
  confirm: () => true, location: { reload: () => { reloaded = true; } },
};
vm.runInNewContext(script, context);
for (let i = 0; i < 200 && !tick; i++) await new Promise(r => setTimeout(r, 10));
if (!tick) { console.log("FAIL: the page didn't start: " + errEl.textContent); process.exit(1); }
let t = 0;
// (a frame's time on from the page's clock, performance.now(), which it started its frames by: on a slow
// machine, that's well past 0 by now)
const frames = n => { for (let i = 0; i < n; i++) { const f = tick; tick = null; t = Math.max(t + 1000 / 60, performance.now()); f(t); } };
frames(5);
logged += lit ? "something on the screen\n" : "nothing on the screen\n";
const bytes = readFileSync(zip);
await on.drop({ preventDefault: noop, dataTransfer: { files: [{ name: zip.split(/[\\/]/).pop(), arrayBuffer: async () => bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length) }] } });
frames(30);
if (reset) {
  if (resetEl.hidden || !resetEl.on.click) { console.log("FAIL: no Reset button"); process.exit(1); }
  resetEl.on.click();
  for (let i = 0; i < 50 && !reloaded; i++) await new Promise(r => setTimeout(r, 10)); // (once storage is saved)
  logged += reloaded ? "reset, reloaded\n" : "reset, not reloaded\n";
} else if (!resetEl.hidden) logged += "a Reset button\n";
console.log(logged + (errEl.hidden ? "" : "error: " + errEl.textContent + "\n") + "keys:");
for (const k of [...store.keys()].sort()) console.log(process.env.RINC_VALUES ? k + "\t" + JSON.stringify(store.get(k)) : k);
