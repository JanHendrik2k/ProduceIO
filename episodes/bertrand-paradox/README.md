# One Circle, Three Answers

Bertrand’s paradox asks for the odds that a random chord beats the side of an inscribed equilateral triangle. The episode derives the half-radius cutoff and compares three distinct ways to sample a chord. [Episode spec](spec.json) · [Narration script](narration.txt)

The Manim scene supplies the geometric proof. Remotion assembles the portrait edit, scene titles, probability reveals, timed captions, and ElevenLabs narration.

From the project root, render and verify with the cached take:

    .venv/bin/python -B -m pipeline render bertrand-paradox --cached-only --local-only
    .venv/bin/python -B -m pipeline verify bertrand-paradox

The final MP4 is at outputs/bertrand-paradox/bertrand-paradox.mp4. The timeline, narration, draft, and frame reviews are under work/bertrand-paradox/.
