// node websharp.mjs page.html: a page made by rinc -web, its canvas sized as each window and screen has it
// (as webplay.mjs runs a page): printed, a line each, "w h dpr: width height left top" in device pixels
import { readFileSync } from "node:fs";
import vm from "node:vm";

const [page] = process.argv.slice(2);
const script = readFileSync(page, "utf8").match(/<script>([\s\S]*)<\/script>/)[1];
const noop = () => {}, listeners = {}, scaleWatch = [];
const style = {};
const element = { addEventListener: noop, style, getContext: () => ({ createImageData: (w, h) => ({ data: new Uint8ClampedArray(w * h * 4) }), putImageData: noop }),
                  getBoundingClientRect: () => ({ left: 0, top: 0, width: 320, height: 240 }) };
const errEl = { hidden: true, textContent: "" }, resetEl = { hidden: true, addEventListener: noop };
const context = {
  localStorage: { length: 0, key: () => null, getItem: () => null, setItem: noop, removeItem: noop },
  performance, atob, Blob, Response, DecompressionStream, TextDecoder, TextEncoder, Uint8Array, WebAssembly, URL, Math, Promise,
  console: { log: noop }, navigator: {},
  document: { querySelector: () => element, getElementById: id => (id === "reset" ? resetEl : errEl), addEventListener: noop, documentElement: {} },
  addEventListener: (type, f) => { (listeners[type] = listeners[type] || []).push(f); },
  requestAnimationFrame: noop, confirm: () => true, location: { reload: noop },
  devicePixelRatio: 1, innerWidth: 640, innerHeight: 480,
  matchMedia: q => ({ addEventListener: (type, f) => scaleWatch.push([q, f]) }),
};
vm.runInNewContext(script, context);
const px = v => Math.round(parseFloat(v) * context.devicePixelRatio * 1000) / 1000; // (device pixels)
const say = how => console.log(`${context.innerWidth} ${context.innerHeight} ${context.devicePixelRatio} ${how}: ${px(style.width)} ${px(style.height)} ${px(style.left)} ${px(style.top)}`);
for (const [w, h, d] of [[1920, 1080, 1], [1536, 864, 1.25], [1280, 720, 1.5], [1280, 800, 2], [800, 600, 1], [300, 200, 1]]) {
  Object.assign(context, { innerWidth: w, innerHeight: h, devicePixelRatio: d });
  for (const f of listeners.resize || []) f();
  say("resized");
}
// (moved to another screen, its scale another, the window's size in CSS pixels the same: no resize, the scale's query changes)
Object.assign(context, { innerWidth: 1280, innerHeight: 720, devicePixelRatio: 1.5 });
const [q, f] = scaleWatch[scaleWatch.length - 1];
f();
say("rescaled from " + q);
