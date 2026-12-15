# ProduceIO

ProduceIO turns a scripted math lesson into a narrated vertical video. Each episode describes a claim, a visual proof and the phrases that trigger changes on screen. The Python pipeline uses the actual timing of the narration to keep the animation, presenter and captions together.

<p align="center">
  <img width="30%" src="docs/rope-around-earth.png" alt="Illustration of adding one metre to a rope around the Earth">
  <img width="30%" src="docs/pythagorean-theorem.png" alt="Visual proof of the Pythagorean theorem by rearranging triangles">
  <img width="30%" src="docs/birthday-paradox.png" alt="Pairwise comparisons in the birthday paradox">
</p>

## Follow a lesson through the code

In [Can Two Slides Prove Pythagoras?](episodes/pythagorean-theorem/), four triangles leave a square gap. Sliding two triangles turns the gap into two smaller squares. The total empty area stays the same, which gives the identity a² + b² = c².

1. The [episode specification](episodes/pythagorean-theorem/spec.json) pairs the [spoken script](episodes/pythagorean-theorem/narration.txt) with the proof, shot order and review criteria. [Validation](pipeline/project.py) checks the schema, referenced files and cue order.
2. [ElevenLabs narration](pipeline/speech.py) provides audio and character timings. The [timing pass](pipeline/prepare.py) converts spoken phrases into frame numbers for captions, transitions and the animated presenter.
3. [Manim](episodes/pythagorean-theorem/manim/dissection.py) animates the geometric proof. [Remotion](episodes/pythagorean-theorem/remotion/Layout.tsx) combines it with the presenter, captions and audio in a 1080 × 1920 composition.
4. [Review](pipeline/review.py) checks the encoded video, including duration, sound levels, synchronization and caption fit. Some lessons add checks for individual frames, as in [Rope Around the Earth](episodes/rope-around-earth/review_math.py).
5. The [publishing stage](pipeline/buffer.py) checks the hosted video and queues it through Buffer for Instagram Reels, TikTok and YouTube Shorts. It verifies each scheduled post and records progress locally.

The script and visual explanation belong to each episode. The timing, assembly, quality checks and publication stages can be reused for other subjects. See [Meet Sigma](episodes/sigma-narrator/) for the presenter and [Odd Squares](episodes/odd-squares/) for two edits of one lesson. The [Monty Hall pilot](episodes/monty-hall/) uses the earlier Pillow and FFmpeg renderer.

## Validate the source locally

On macOS or Linux, use Python 3.10 or later. This check requires only the validation dependency. It runs without provider credentials or generated media.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install jsonschema==4.25.1
.venv/bin/python -B -m pipeline validate pythagorean-theorem
.venv/bin/python -B -m pipeline validate odd-squares --variant rhythm
```

For a full installation, add Node.js and npm, FFmpeg, Cairo and Pango. See the [Manim installation guide](https://docs.manim.community/en/stable/installation/uv.html). Remotion downloads a render browser on first use, or you can point `PRODUCIO_CHROME` to an existing executable.

```sh
mkdir -p work/_tooling/tmp
TMPDIR="$PWD/work/_tooling/tmp" .venv/bin/python -m pip install --no-cache-dir -r requirements.txt
npm_config_cache="$PWD/work/_tooling/npm-cache" npm ci
```

## Render a review copy

**Use `--local-only` for a local render.** Without this flag the production command also attempts to schedule posts after verification. The separate `--cached-only` flag prevents new ElevenLabs calls. A fresh checkout has no cached narration. To generate speech, provide your own ElevenLabs text-to-speech key in the ignored root file `elevenlabs` with permissions `600`. Generating a new take uses your provider quota.

```sh
.venv/bin/python -B -m pipeline render pythagorean-theorem --local-only
.venv/bin/python -B -m pipeline verify pythagorean-theorem
```

Inspect the review report and contact sheet in `work/pythagorean-theorem/review/` and play the MP4 in `outputs/pythagorean-theorem/`. Render only trusted episodes, as a lesson includes executable Python and TypeScript.

## Distribution

Scheduling requires a social caption, a Buffer key in the ignored file `buffer.txt`, and one active channel per supported service with a posting schedule in the America/New_York time zone. Either set `CLOUDINARY_URL` for hosting or supply a direct HTTPS link to the verified MP4 with `schedule <episode> --video-url <url>`. Scheduling creates real posts in the connected queues. Receipts, speech caches, credentials and generated exports stay local.
