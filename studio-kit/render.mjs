// Full render. Usage: node render.mjs <composition> [gl] [concurrency, 4 at most]   -> out/<composition>/video.mp4
import { bundle } from "@remotion/bundler";
import { renderMedia, selectComposition } from "@remotion/renderer";
import path from "path"; import fs from "fs";
const id = process.argv[2] , gl = process.argv[3] || "angle", concurrency = Number(process.argv[4] || 4);
if (!id) throw new Error("which composition?");
const dir = `out/${id}`;
fs.mkdirSync(dir, { recursive: true });
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.tsx") });
const opts = { serveUrl, chromiumOptions: { gl } };
const composition = await selectComposition({ ...opts, id });
const t0 = Date.now();
await renderMedia({ ...opts, composition, codec: "h264", crf: 17, x264Preset: "medium", muted: true, concurrency, outputLocation: `${dir}/video_tmp.mp4` });
fs.renameSync(`${dir}/video_tmp.mp4`, `${dir}/video.mp4`);
const s = (Date.now() - t0) / 1000, n = composition.durationInFrames;
const line = `${new Date().toISOString()} ${id} gl=${gl} concurrency=${concurrency} frames=${n} total=${s.toFixed(1)}s per_frame=${(s * 1000 / n).toFixed(0)}ms`;
console.log(line);
process.exit(0);
