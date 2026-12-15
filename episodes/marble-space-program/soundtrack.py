"""Synthesize the launch chamber's score and effects on the episode clock."""

import wave

import numpy as np


def time_axis(seconds, rate):
    return np.arange(round(seconds * rate)) / rate


def sine(time, frequency, acceleration=0):
    return np.sin(2 * np.pi * (frequency * time + 0.5 * acceleration * time**2))


def decay(time, attack, damping):
    return np.minimum(time / attack, 1) * np.exp(-time * damping)


def fade_out(time, seconds):
    return np.clip((time[-1] - time) / seconds, 0, 1)


def bell(rate, frequency, seconds):
    time = time_axis(seconds, rate)
    resonance = sine(time, frequency) + .29 * sine(time, 2.53 * frequency)
    return resonance * decay(time, .003, 24) * fade_out(time, .02)


def motor(rate, frequency, acceleration, seconds):
    time = time_axis(seconds, rate)
    tone = sine(time, frequency, acceleration) + .3 * sine(time, 2 * frequency, 2 * acceleration)
    flutter = .8 + .2 * sine(time, 26)
    return tone * flutter * decay(time, .016, 7) * fade_out(time, .06)


def pad(rate, frequency, seconds):
    time = time_axis(seconds, rate)
    filtered = sine(time, frequency) + .34 * sine(time, 2 * frequency) + .16 * sine(time, 4 * frequency)
    return filtered * decay(time, .011, 9) * fade_out(time, .045)


def add_sound_design(path, timeline):
    """Mix a procedural soundtrack into a fresh copy of the pipeline's chime track."""
    with wave.open(str(path), "rb") as source:
        params = source.getparams()
        if params.nchannels != 1 or params.sampwidth != 2 or params.comptype != "NONE":
            raise ValueError("Marble soundtrack requires mono, uncompressed, 16-bit PCM.")
        chimes = np.frombuffer(source.readframes(params.nframes), dtype="<i2") / 32768.

    rate = params.framerate
    fps = timeline["fps"]
    cues = timeline["cues"]
    score = np.zeros_like(chimes)
    effects = np.zeros_like(chimes)

    def mix(track, frame, signal, gain):
        start = round(frame / fps * rate)
        end = min(len(track), start + len(signal))
        if 0 <= start < end:
            track[start:end] += gain * signal[:end - start]

    def hit(cue, frame_offset, signal, gain):
        mix(effects, cues[cue] + frame_offset, signal, gain)

    # A sparse recurring pulse cuts out for the prediction beat, the height reveal
    # and the last line. Accent frequencies follow each instrument's own rhythm.
    subdivision = round(fps / 2)
    pitches = [98, 116.54, 98, 146.83, 98, 130.81, 87.31, 116.54]
    clock = time_axis(.095, rate)
    click = (sine(clock, 2110) + .4 * sine(clock, 3280)) * decay(clock, .002, 52)
    for start, stop in (("open", "guess"), ("replay", "launch")):
        for step, frame in enumerate(range(cues[start], cues[stop] - subdivision // 2, subdivision)):
            mix(score, frame, pad(rate, pitches[step % len(pitches)], .32), .024 if step % 2 == 0 else .014)
            if step % 2:
                mix(score, frame + round(fps / 4), click, .009)

    hit("open", 0, motor(rate, 215, 1180, .20), .031)
    hit("solo", 21, bell(rate, 1280, .16), .080)

    time = time_axis(.23, rate)
    floor_hit = (sine(time, 121, -265) + .28 * sine(time, 260, -400)) * decay(time, .004, 21)
    hit("stack", 42, floor_hit, .122)
    hit("stack", 43, bell(rate, 965, .23), .017)
    hit("guess", 1, motor(rate, 440, -1200, .18), .029)
    hit("replay", 0, motor(rate, 365, -1120, .22), .035)
    hit("relative", 0, bell(rate, 740, .15), .031)
    hit("return", 0, bell(rate, 988, .17), .034)

    # A short impact transient leads into an accelerating tail, with its own
    # pitched harmonics so the launch still reads on a phone speaker.
    time = time_axis(.73, rate)
    rng = np.random.default_rng(34)
    noise = rng.uniform(-1, 1, len(time))
    air = np.convolve(noise, np.ones(9) / 9, mode="same")
    air *= decay(time, .029, 5) * fade_out(time, .07)
    hit("launch", 0, bell(rate, 950, .20), .090)
    hit("launch", 1, motor(rate, 205, 1550, .60), .082)
    hit("launch", 1, air, .120)
    hit("height", 13, bell(rate, 1568, .25), .058)
    hit("space", 2, motor(rate, 892, -1250, .16), .054)
    hit("space", 8, motor(rate, 740, 1090, .19), .046)

    if len(envelope := timeline.get("voiceEnvelope", ())) > 0:
        speech = np.convolve(envelope, np.ones(7) / 7, mode="same")
        speech_frames = timeline["voiceFrom"] + np.arange(len(speech))
        speech_by_sample = np.interp(np.arange(len(chimes)) * fps / rate, speech_frames, speech, left=0, right=0)
        score *= 1 - .57 * speech_by_sample
        effects *= 1 - .30 * speech_by_sample

    # Keep the Soft Pop on its own level and leave headroom for the separate
    # narration track that Remotion adds later.
    output = np.clip(chimes + score + effects, -.18, .18)
    with wave.open(str(path), "wb") as target:
        target.setparams(params)
        target.writeframes(np.rint(output * 32768).astype("<i2").tobytes())
