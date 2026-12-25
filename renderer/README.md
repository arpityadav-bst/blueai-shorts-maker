# Renderer setup

One-time setup for making video on this computer. Ideas, scripts and reviews do not need it. The local renderer is configured for Windows.

You need Node.js, FFmpeg with FFprobe, and Python 3.10 or newer. Then, in this folder:

```sh
npm ci
npx remotion browser ensure
```

```sh
python -m pip install numpy pillow faster-whisper kokoro-onnx yt-dlp
```

The free narrator voice is two files, `kokoro-v1.0.onnx` and `voices-v1.0.bin`, from the [kokoro-onnx model release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0). Put them in `renderer/voice`. If they or a Python with kokoro-onnx already live elsewhere, set `voice_models` and `voice_python` in `settings.json`. An ElevenLabs voice is optional and paid: set the `ELEVENLABS_API_KEY` environment variable. See `adapters/voice.py`.

The first command installs the exact versions in `package-lock.json`, about 1.3 GB with the browser. The second downloads the headless browser that Remotion renders with. Go back to the skill folder and check:

```sh
python -B ready.py --production
```

`"missing": []` means every file is in place. It does not promise a successful render.

`node_modules` and `v3-local` (the local builds) stay out of git. To keep the renderer somewhere else, set `renderer` in `settings.json`.

A bought narrator's voice (ElevenLabs through fal.ai) needs `FAL_KEY` in the environment, or `"fal_env"` in `settings.json` naming the file that holds it. It is used only when a run's `batch.json` names such a voice with the user's own yes.
