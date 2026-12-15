import math
import re
import wave
from dataclasses import replace

import numpy as np
from PIL import ImageFont

from .project import FONTS, cue_character_offset, write_json
from .speech import NarrationError, synthesize


CAPTION_WIDTH = 540
CAPTION_FONT_SIZE = 56
CHIME_SECONDS = .27


def group_words(words, phrases):
    if phrases:
        start = 0
        for phrase in phrases:
            end = start + len(phrase.split())
            yield words[start:end]
            start = end
        return
    group = []
    for word in words:
        group.append(word)
        if len(group) == 5 or (len(group) >= 2 and word['text'].endswith(('.', '?', ',', '!'))):
            yield group
            group = []
    if group:
        yield group


def caption_lines(words, phrases=()):
    font = ImageFont.truetype(str(FONTS / 'InterDisplay-Bold.otf'), CAPTION_FONT_SIZE)
    captions = []
    for group in group_words(words, phrases):
        lines = [[]]
        for word in group:
            line = lines[-1]
            line_text = ' '.join(item['text'] for item in [*line, word])
            if line and font.getlength(line_text) > CAPTION_WIDTH - 12:
                lines.append([word])
            else:
                line.append(word)
        captions.append({'from': group[0]['from'], 'to': group[-1]['to'], 'lines': lines})
    for caption, following in zip(captions, captions[1:]):
        caption['to'] = min(following['from'], caption['to'] + 4)
    return captions


def write_chimes(path, frequencies, cues, fps, max_frames):
    sample_rate = 48000
    pcm = np.zeros(math.ceil(sample_rate * max_frames / fps))
    time = np.arange(round(sample_rate * CHIME_SECONDS)) / sample_rate
    envelope = np.minimum(1, time / .009) * np.exp(-time * 20)
    for name, frequency in frequencies.items():
        offset = round(cues[name] * sample_rate / fps)
        length = min(len(time), len(pcm) - offset)
        tone = np.sin(2 * np.pi * frequency * time) + .23 * np.sin(4 * np.pi * frequency * time)
        pcm[offset:offset + length] += (tone * envelope * .045)[:length]
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as track:
        track.setparams((1, 2, sample_rate, 0, 'NONE', 'not compressed'))
        track.writeframes((pcm * 32767).astype('<i2').tobytes())


def speech_envelope(path, fps):
    with wave.open(str(path), 'rb') as track:
        rate = track.getframerate()
        samples = np.frombuffer(track.readframes(track.getnframes()), dtype='<i2').astype(np.float32) / 32768
    count = math.ceil(len(samples) * fps / rate)
    boundaries = np.minimum(len(samples), np.arange(count + 1) * rate // fps)
    power = np.concatenate(([0.0], np.cumsum(samples**2, dtype=np.float64)))
    rms = np.sqrt(np.diff(power[boundaries]) / np.diff(boundaries))
    noise_floor = .015
    audible = rms[rms > noise_floor]
    if not len(audible):
        return [0.0] * count
    loud = max(np.percentile(audible, 90), .05)
    levels = np.clip((rms - noise_floor) / (loud - noise_floor), 0, 1) ** .65
    return np.round(levels, 3).tolist()


def add_cue_pauses(path, recording, cues, fps, max_seconds):
    pauses = []
    with wave.open(str(path), 'rb') as track:
        params = track.getparams()
        rate, sample_count = params.framerate, params.nframes
        voice_duration = sample_count / rate
        # Apply the 80 ms tolerance on the sample clock before converting to seconds.
        alignment_limit = (sample_count + round(.08 * rate)) / rate
        if voice_duration <= 0 or max(recording.ends) > alignment_limit:
            raise NarrationError('Voice or alignment duration is invalid.')

        inserted_samples = 0
        for cue in cues:
            if (minimum := cue.get('minPauseBeforeSeconds')) is None:
                continue
            offset = cue_character_offset(recording.text, cue)
            previous_word = re.search(r'(\S+)\s+$', recording.text[:offset])
            previous_start = recording.starts[previous_word.start(1)]
            previous_end = recording.ends[previous_word.end(1) - 1]
            word_start = recording.starts[offset]
            shift = inserted_samples / rate
            previous_end_frame = max(round((previous_start + shift) * fps) + 1, round((previous_end + shift) * fps))
            first_allowed_frame = previous_end_frame + math.ceil(minimum * fps)
            extra_frames = max(
                0, first_allowed_frame - round((word_start + shift) * fps),
                math.ceil((minimum - (word_start - previous_end)) * fps),
            )
            if extra_frames:
                cut = round((word_start + min(previous_end, word_start)) / 2 * rate)
                silence_samples = (extra_frames * rate + fps - 1) // fps
                # Half-frame timestamps can round differently after adding a whole frame.
                if round((word_start + (inserted_samples + silence_samples) / rate) * fps) < first_allowed_frame:
                    silence_samples += (rate + fps - 1) // fps
                pauses.append((offset, cut, silence_samples))
                inserted_samples += silence_samples

        if not pauses:
            return recording, voice_duration

        padded_duration = (sample_count + inserted_samples) / rate
        if padded_duration > max_seconds:
            raise ValueError('The aligned narration and cue pauses exceed the episode duration bound.')

        starts, ends, chunks = [], [], []
        character = added = 0
        bytes_per_sample = params.nchannels * params.sampwidth
        for offset, cut, silence_samples in pauses:
            if not track.tell() <= cut <= sample_count:
                raise NarrationError('A cue pause falls outside the aligned narration.')
            chunks.append(track.readframes(cut - track.tell()))
            chunks.append(bytes(silence_samples * bytes_per_sample))
            shift = added / rate
            starts.extend(time + shift for time in recording.starts[character:offset])
            ends.extend(time + shift for time in recording.ends[character:offset])
            character = offset
            added += silence_samples
        chunks.append(track.readframes(sample_count - track.tell()))
        shift = added / rate
        starts.extend(time + shift for time in recording.starts[character:])
        ends.extend(time + shift for time in recording.ends[character:])

    with wave.open(str(path), 'wb') as track:
        track.setparams(params)
        track.writeframes(b''.join(chunks))
    return replace(recording, starts=starts, ends=ends), padded_duration


def prepare(episode, *, cached_only=False):
    spec = episode.spec
    fps = spec['format']['fps']
    lead = round(spec['timing']['leadSeconds'] * fps)
    speech = episode.work / 'speech'
    recording = synthesize(episode.text, episode.voice, episode.speech_cache, cached_only=cached_only)
    speech.mkdir(parents=True, exist_ok=True)
    source = speech / 'narration.mp3'
    source.write_bytes(recording.audio)
    voice_track = speech / 'narration.wav'
    episode.run(
        'ffmpeg', '-v', 'error', '-xerror', '-y', '-i', source, '-af',
        'highpass=f=65,loudnorm=I=-16:TP=-2:LRA=5', '-ar', '48000', '-ac', '1',
        '-c:a', 'pcm_s16le', voice_track,
    )
    recording, voice_duration = add_cue_pauses(
        voice_track, recording, spec['cues'], fps, spec['format']['maxSeconds'],
    )

    words = []
    for word in re.finditer(r'\S+', recording.text):
        start = round(recording.starts[word.start()] * fps) + lead
        end = max(start + 1, round(recording.ends[word.end() - 1] * fps) + lead)
        words.append({'text': word.group(), 'from': start, 'to': end})
    captions = caption_lines(words, episode.caption_phrases)

    cues = {'open': 0}
    for cue in spec['cues']:
        offset = cue_character_offset(recording.text, cue)
        anchor = round(recording.starts[offset] * fps) + lead
        cues[cue['id']] = anchor + round(cue.get('offsetSeconds', 0) * fps)
    if list(cues.values()) != sorted(set(cues.values())):
        raise ValueError('Animation cues must resolve to distinct, chronological frames.')

    maximum = math.floor(spec['format']['maxSeconds'] * fps)
    draft_end = max(
        lead + math.ceil(voice_duration * fps) + round(spec['timing']['draftTailSeconds'] * fps),
        math.ceil(spec['format']['minSeconds'] * fps),
    )
    hold = spec['review'].get('minimumHold')
    required_end = cues[hold['cue']] + hold['settleFrames'] + math.ceil(hold['seconds'] * fps) if hold else 0
    if max(draft_end, required_end) > maximum or max(cues.values()) >= draft_end:
        raise ValueError('The aligned narration and closing hold exceed the episode duration bound.')

    write_chimes(episode.work / 'audio' / 'chimes.wav', spec.get('chimes', {}), cues, fps, maximum)
    timeline = {
        'episodeId': episode.id, 'title': spec['title'], 'fps': fps,
        'width': spec['format']['width'], 'height': spec['format']['height'],
        'duration': draft_end, 'maxFrames': maximum, 'voiceFrom': lead, 'voiceDuration': voice_duration,
        'cueFrames': spec['timing']['cueFrames'], 'captionWidth': CAPTION_WIDTH, 'captionFontSize': CAPTION_FONT_SIZE,
        'cues': cues, 'captions': captions, 'shots': spec['shots'],
        'poses': list(dict.fromkeys(shot['pose'] for shot in spec['shots'])),
    }
    if spec['timing'].get('speechMotion'):
        timeline['voiceEnvelope'] = speech_envelope(voice_track, fps)
    write_json(episode.work / 'timeline' / 'draft.json', timeline)
    status = 'cached' if recording.cached else 'generated'
    print(f"ElevenLabs {episode.voice['name']} ({status}): {voice_duration:.2f}s, "
          f'{len(words)} aligned words and {len(cues) - 1} visual cues.', flush=True)
    return timeline
