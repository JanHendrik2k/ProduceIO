# Why odd numbers build squares

Four layers with 1, 3, 5, and 7 tiles form a 4 × 4 square. Each layer adds a row and a column that share one corner. The full statement, shot list, and timing anchors are in [the episode spec](spec.json).

From the project root:

```sh
.venv/bin/python -B -m pipeline validate odd-squares
.venv/bin/python -B -m pipeline render odd-squares --cached-only --local-only
.venv/bin/python -B -m pipeline verify odd-squares
```

The final MP4 is at `outputs/odd-squares/odd-squares.mp4`. The production timeline and critic reports are under `work/odd-squares/`. Mira’s transparent poses, original character sheet, and generation prompt are shared assets. [Mira’s character manifest](../../assets/characters/mira/character.json)

## Rhythm cut

The alternate cut uses the same proof and narration take. Remotion cuts between oversized digits on the spoken beats, pulls the camera back as the Manim square grows, then cuts to the general equation. [Rhythm shot list](variants/rhythm.json) · [Remotion layout](remotion/rhythm/Layout.tsx)

```sh
.venv/bin/python -B -m pipeline render odd-squares --variant rhythm --cached-only --local-only
.venv/bin/python -B -m pipeline verify odd-squares --variant rhythm
```

The Rhythm MP4 is at `outputs/odd-squares/odd-squares-rhythm.mp4`. Its review and render files are under `work/odd-squares/variants/rhythm/`.
