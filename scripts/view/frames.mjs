// Steps a build with the probe in it (probe.ts) through some frames and writes what it saw. node frames.mjs ID FRAMES OUT.json BROWSER
import { bundle } from "@remotion/bundler"; import { renderFrames, selectComposition } from "@remotion/renderer"; import path from "path"; import fs from "fs";
const [id, list, out, browserExecutable] = process.argv.slice(2), frames = list.split(",").map(Number), rows = new Map();
if (!fs.existsSync(browserExecutable)) throw new Error("the local headless browser is not there, and nothing is downloaded");
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.tsx") }), opts = { serveUrl, inputProps: { look: frames, plain: true }, browserExecutable, chromiumOptions: { gl: process.env.GL || "angle" }, timeoutInMilliseconds: 120000 };
const composition = await selectComposition({ ...opts, id: id + "-look" }), outputDir = "out/sight"; fs.rmSync(outputDir, { recursive: true, force: true }); fs.mkdirSync(outputDir, { recursive: true });
await renderFrames({ ...opts, composition, outputDir, imageFormat: "jpeg", jpegQuality: 50, scale: 0.12, concurrency: Math.min(4, frames.length), muted: true, onStart: () => {}, onFrameUpdate: () => {}, onBrowserLog: (l) => { if (l.text.startsWith("SIGHT ")) { const r = JSON.parse(l.text.slice(6)); rows.set(r.f, r); } } });
fs.writeFileSync(out, JSON.stringify([...rows.values()].sort((a, b) => a.f - b.f)));
