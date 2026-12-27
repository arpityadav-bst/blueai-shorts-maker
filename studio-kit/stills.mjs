// Test frames. Usage: node stills.mjs <CompositionId> <frames,comma,separated> [outDir] [scale] [plain]
// plain: without a look that draws the frame itself (a sketch, cubes): who checks where people stand and what they hold sees the setting as it was made.
// The wanted frames are drawn in one go as a short film of their own (the "-look" composition in src/index.tsx): the scene loads once per tab
// and is stepped through them. A build without that composition is drawn the old way, one picture after another.
import { bundle } from "@remotion/bundler";
import { renderFrames, renderStill, selectComposition } from "@remotion/renderer";
import path from "path"; import fs from "fs";
const [id, list, dir = "out/stills", scale = "0.5", plain = ""] = process.argv.slice(2);
const frames = list.split(",").map(Number);
const name = (frame) => `${dir}/f${String(frame).padStart(4, "0")}.jpg`;
fs.mkdirSync(dir, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.tsx") });
const inputProps = { look: frames, ...(plain === "plain" ? { plain: true } : {}) };
const opts = { serveUrl, inputProps, chromiumOptions: { gl: process.env.GL || "angle" }, timeoutInMilliseconds: 120000 };
let quick = false;
try {
  const composition = await selectComposition({ ...opts, id: id + "-look" });
  const all = `${dir}/.all`;
  fs.rmSync(all, { recursive: true, force: true });
  await renderFrames({ ...opts, composition, outputDir: all, imageFormat: "jpeg", jpegQuality: 86, scale: Number(scale), concurrency: Math.min(4, frames.length), muted: true, onStart: () => {}, onFrameUpdate: () => {} });
  const made = fs.readdirSync(all).filter((f) => /\.jpe?g$/.test(f)).sort();
  if (made.length !== frames.length) throw new Error(`asked for ${frames.length} pictures, got ${made.length}`);
  made.forEach((f, i) => fs.renameSync(`${all}/${f}`, name(frames[i])));
  fs.rmSync(all, { recursive: true, force: true });
  quick = true;
} catch (error) {
  if (!/-look|No composition|Could not find composition/i.test(String(error && error.message))) throw error;  // only a build without the look composition falls back
}
if (!quick) {
  const composition = await selectComposition({ ...opts, id });
  for (const frame of frames) await renderStill({ ...opts, composition, frame, output: name(frame), imageFormat: "jpeg", jpegQuality: 86, scale: Number(scale) });
}
for (const frame of frames) console.log("ok", frame);
process.exit(0);
