# Renderer setup

One-time setup for making video on this computer. Ideas, scripts and reviews do not need it. The local renderer is configured for Windows.

You need Node.js, FFmpeg with FFprobe, and Python with NumPy. Then, in this folder:

```sh
npm ci
npx remotion browser ensure
```

The first command installs the exact versions in `package-lock.json`, about 1.5 GB with the browser. The second downloads the headless browser that Remotion renders with. Go back to the skill folder and check:

```sh
python -B ready.py --production
```

`"missing": []` means every file is in place. It does not promise a successful render.

`node_modules` and `v3-local` (the local builds) stay out of git. To keep the renderer somewhere else, set `renderer` in `settings.json`.
