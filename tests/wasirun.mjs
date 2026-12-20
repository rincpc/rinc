// node wasirun.mjs program.wasm: a WASI program (wasm32-wasi, made by zig cc) run with this process's stdin,
// stdout and stderr; exits as it does
import { readFileSync } from "node:fs";
import { WASI } from "node:wasi";

const wasi = new WASI({ version: "preview1", args: process.argv.slice(2), returnOnExit: true });
const { instance } = await WebAssembly.instantiate(readFileSync(process.argv[2]), wasi.getImportObject());
process.exitCode = wasi.start(instance);
