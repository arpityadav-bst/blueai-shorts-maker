// Test frames. Usage: node stills.mjs <CompositionId> <frames,comma,separated> [outDir] [scale]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import path from "path"; import fs from "fs";
const [id, list, dir = "out/stills", scale = "0.5"] = process.argv.slice(2);
fs.mkdirSync(dir, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.tsx") });
const opts = { serveUrl, chromiumOptions: { gl: process.env.GL || "angle" }, timeoutInMilliseconds: 120000 };
const composition = await selectComposition({ ...opts, id });
for (const frame of list.split(",").map(Number)) {
  await renderStill({ ...opts, composition, frame, output: `${dir}/f${String(frame).padStart(4, "0")}.jpg`, imageFormat: "jpeg", jpegQuality: 86, scale: Number(scale) });
  console.log("ok", frame);
}
process.exit(0);
