# The door you should abandon

Monty Hall is the original 90-second pilot. It renders graphics with Pillow and encodes them with FFmpeg. The shared ElevenLabs client supplies speech and character-level caption timing.

From the project root:

```sh
.venv/bin/python -B -m pipeline voice-test monty-hall --cached-only
.venv/bin/python -B -m pipeline render monty-hall --cached-only --local-only
.venv/bin/python -B -m pipeline verify monty-hall
```

The test clip is at `work/monty-hall/speech/narration-test.mp3`. The final MP4 is at `outputs/monty-hall/monty-hall.mp4`.

The car is placed uniformly at random, and the host knows the location, always opens an unselected goat door, and always offers a switch. Staying wins when the first pick was the car (1/3). Switching wins when the first pick was a goat (2/3). Probabilities conditional on seeing a particular door open can also depend on the host’s tie-breaking rule. [Episode spec](spec.json)
