import io
import json
import math
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .prepare import CHIME_SECONDS
from .project import FONTS, read_json, write_json


def pcm(episode, path):
    # Compare the speech band so codec changes in high-frequency phase do not obscure timing.
    return np.frombuffer(episode.run(
        'ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-af', 'lowpass=f=2500',
        '-ar', '8000', '-f', 'f32le', '-', stdout=subprocess.PIPE,
    ).stdout, dtype='<f4')


def verify_voice_sync(episode, video, timeline):
    voice, mixed = pcm(episode, episode.work / 'speech' / 'narration.wav'), pcm(episode, video)
    sample_rate = 8000
    lead = round(timeline['voiceFrom'] / timeline['fps'] * sample_rate)
    margin = sample_rate // 8
    drift = []
    length = min(sample_rate, len(voice) // 3)
    if not length:
        raise ValueError('The narration has no audible segment available for sync verification.')
    audible_norm = .001 * math.sqrt(length)
    chime_starts = [
        round(timeline['cues'][cue] / timeline['fps'] * sample_rate)
        for cue in episode.spec.get('chimes', {})
    ]
    chime_length = math.ceil(CHIME_SECONDS * sample_rate)

    def overlaps_chime(start):
        mixed_start = start + lead - margin
        mixed_end = start + lead + length + margin
        return any(mixed_start < chime + chime_length and mixed_end > chime for chime in chime_starts)

    def audible_at(start):
        return np.linalg.norm(voice[start:start + length]) >= audible_norm

    def measure(offset):
        phrase = voice[offset:offset + length]
        expected = offset + lead
        window_start = max(0, expected - margin)
        nearby = mixed[window_start:expected + margin + length]
        cross = np.correlate(nearby, phrase, mode='valid')
        best = int(np.argmax(cross))
        match = nearby[best:best + len(phrase)]
        denominator = np.linalg.norm(match) * np.linalg.norm(phrase)
        confidence = float(cross[best] / denominator) if denominator else 0.
        seconds = (window_start + best - expected) / sample_rate
        return confidence, seconds

    for offset in (length, len(voice) - 2 * length):
        audible = audible_at(offset)
        confidence, seconds = measure(offset) if audible else (0., 0.)
        if not audible or (confidence < .95 and overlaps_chime(offset)):
            # An intentional pause or chime can dominate a probe. Check nearby speech.
            last = len(voice) - length
            candidates = (*range(0, last, max(1, length // 2)), last)
            fallback = min(
                (start for start in candidates if not overlaps_chime(start) and audible_at(start)),
                key=lambda start: abs(start - offset), default=None,
            )
            if fallback is None:
                raise ValueError('The narration has no audible segment clear of chimes for sync verification.')
            confidence, seconds = measure(fallback)
        if confidence < .95 or abs(seconds) > 1 / timeline['fps']:
            raise ValueError('The rendered narration does not match the aligned source within one frame.')
        drift.append(round(seconds * 1000, 2))
    return drift


def inspect_export(episode, video, frames):
    fps = episode.spec['format']['fps']
    duration = frames / fps
    probe = json.loads(episode.run(
        'ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', video,
        stdout=subprocess.PIPE,
    ).stdout)
    streams = probe['streams']
    picture = next((stream for stream in streams if stream['codec_type'] == 'video'), {})
    sound = next((stream for stream in streams if stream['codec_type'] == 'audio'), {})
    expected = episode.spec['format']
    if (picture.get('codec_name'), picture.get('width'), picture.get('height'),
            picture.get('avg_frame_rate'), picture.get('nb_frames'), sound.get('codec_name')) != (
            'h264', expected['width'], expected['height'], f'{fps}/1', str(frames), 'aac'):
        raise ValueError('The exported MP4 has an unexpected video or audio format.')
    if any(abs(float(stream['duration']) - duration) > 1 / fps for stream in (picture, sound, probe['format'])):
        raise ValueError('The exported audio, video, or container has an incorrect duration.')
    return duration


def extract_frame(episode, video, frame, fps):
    png = episode.run(
        'ffmpeg', '-v', 'error', '-ss', f'{frame / fps:.9f}', '-i', video,
        '-frames:v', '1', '-vf', 'scale=540:960', '-c:v', 'png', '-f', 'image2pipe', '-',
        stdout=subprocess.PIPE,
    ).stdout
    with Image.open(io.BytesIO(png)) as frame_image:
        return frame_image.convert('RGB')


def sample_frames(episode, video, timeline, label):
    fps = timeline['fps']
    samples = episode.spec['review']['samples']
    columns = min(len(samples), 5)
    thumb_width, thumb_height, label_height = 180, 320, 26
    sheet = Image.new('RGB', (columns * thumb_width, math.ceil(len(samples) / columns) *
                            (thumb_height + label_height)), '#130f23')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(FONTS / 'InterDisplay-Medium.otf'), 14)
    images = {}
    timestamps = {}
    for index, sample in enumerate(samples):
        if 'cue' in sample:
            frame = timeline['cues'][sample['cue']] + sample.get('offsetFrames', 0)
        elif 'seconds' in sample:
            frame = round(sample['seconds'] * fps)
        else:
            frame = timeline['duration'] - sample['framesFromEnd']
        if not 0 <= frame < timeline['duration']:
            raise ValueError(f"Frame sample {sample['name']!r} is outside the edit.")
        image = extract_frame(episode, video, frame, fps)
        images[sample['name']] = image
        timestamps[sample['name']] = round(frame / fps, 3)
        x, y = (index % columns) * thumb_width, (index // columns) * (thumb_height + label_height)
        sheet.paste(image.resize((thumb_width, thumb_height), Image.Resampling.LANCZOS), (x, y))
        draw.text((x + 9, y + thumb_height + 5), f"{sample['name']} · {frame / fps:.2f}s",
                  font=font, fill='#f5f0ff')
    directory = episode.work / 'review'
    directory.mkdir(parents=True, exist_ok=True)
    sheet.save(directory / f'{label}.png')
    return images, timestamps


def review(episode, video, timeline, label):
    spec = episode.spec
    fps = timeline['fps']
    duration = inspect_export(episode, video, timeline['duration'])
    if not spec['format']['minSeconds'] <= duration <= spec['format']['maxSeconds']:
        raise ValueError('The export is outside the declared duration bound.')

    decoded = episode.run(
        'ffmpeg', '-hide_banner', '-nostats', '-v', 'info', '-xerror', '-i', video,
        '-af', 'loudnorm=I=-16:TP=-2:LRA=5:print_format=json', '-f', 'null', '-',
        stderr=subprocess.PIPE, text=True,
    ).stderr
    levels, _ = json.JSONDecoder().raw_decode(decoded[decoded.rfind('{'):])
    loudness, peak = float(levels['input_i']), float(levels['input_tp'])
    if not -20 <= loudness <= -13 or peak > -.8:
        raise ValueError(f'The mix is out of range ({loudness:.1f} LUFS, {peak:.1f} dBTP).')
    drift = verify_voice_sync(episode, video, timeline)

    captions = timeline['captions']
    font = ImageFont.truetype(str(FONTS / 'InterDisplay-Bold.otf'), timeline['captionFontSize'])
    words = [word for caption in captions for line in caption['lines'] for word in line]
    if [word['text'] for word in words] != episode.text.split():
        raise ValueError('Captions do not cover the full narration script.')
    if any(not 0 <= word['from'] < word['to'] <= timeline['duration'] for word in words):
        raise ValueError('There is a caption outside the edit.')
    for caption in captions:
        if len(caption['lines']) > 2 or any(font.getlength(' '.join(word['text'] for word in line)) >
                                             timeline['captionWidth'] for line in caption['lines']):
            raise ValueError('A caption wraps outside its safe area.')
    images, samples = sample_frames(episode, video, timeline, label)
    checks = {}
    if checker := spec['review'].get('checker'):
        checks = episode.module(checker, 'episode_math_review').check(images)

    issues = []
    if hold := spec['review'].get('minimumHold'):
        frame = timeline['cues'][hold['cue']]
        settled = frame + hold['settleFrames']
        minimum_end = settled + math.ceil(hold['seconds'] * fps)
        if minimum_end > timeline['duration']:
            actual = (timeline['duration'] - settled) / fps
            issues.append({
                'atSeconds': round(frame / fps, 2),
                'finding': f"The {hold['cue']} cue has {actual:.2f}s after settling. It needs {hold['seconds']:.2f}s.",
                'revision': {'duration': minimum_end},
            })
    result = {
        'durationSeconds': round(duration, 3), 'videoFrames': timeline['duration'],
        'captionGroups': len(captions), 'alignedWords': len(words),
        'audioLoudnessLufs': loudness, 'audioTruePeakDbtp': peak, 'audioSyncDriftMs': drift,
        'sampledFrames': samples, **checks, 'issues': issues,
    }
    write_json(episode.work / 'review' / f'{label}.json', result)
    print(f'Critic {label}: {duration:.2f}s, {len(captions)} caption groups, {loudness:.1f} LUFS.', flush=True)
    for issue in issues:
        print(f"At {issue['atSeconds']:.2f}s, {issue['finding']}", flush=True)
    return issues


def verify_legacy(episode, video):
    frames = episode.spec['durationSeconds'] * episode.spec['format']['fps']
    duration = inspect_export(episode, video, frames)
    episode.run('ffmpeg', '-v', 'error', '-xerror', '-i', video, '-f', 'null', '-')
    print(f'Verified {frames} frames and {duration:.2f}s of video and audio.', flush=True)


def verify_export(episode, video=None, label='export'):
    video = episode.output if video is None else video
    if episode.spec['pipeline'] == 'legacy-pillow':
        verify_legacy(episode, video)
    else:
        timeline = read_json(episode.work / 'timeline' / 'final.json')
        if review(episode, video, timeline, label):
            raise ValueError('The exported cut still has a review issue.')
