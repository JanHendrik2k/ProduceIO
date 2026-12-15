import importlib.util
import fcntl
import json
import math
import os
import re
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / 'assets' / 'fonts' / 'inter-display'
KEY_FILE = ROOT / 'elevenlabs'
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
VARIANT_FIELDS = {'title', 'manim', 'board', 'layout', 'timing', 'cues', 'shots', 'chimes', 'review', 'socialCaption'}


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def project_file(directory, relative):
    path = (directory / relative).resolve()
    if not path.is_relative_to(directory) or not path.is_file():
        raise ValueError(f'Invalid source file {relative!r} in {directory.relative_to(ROOT)}.')
    return path


def cue_character_offset(script, cue):
    phrase = cue['phrase']
    matches = list(re.finditer(rf'(?<!\w){re.escape(phrase)}(?!\w)', script, re.IGNORECASE))
    if len(matches) != 1:
        raise ValueError(f"Cue {cue['id']!r} must match exactly once in the narration.")
    word_offset = re.search(r'\S+\s*$', phrase).start() if cue.get('anchor') == 'last-word' else 0
    return matches[0].start() + word_offset


@dataclass(frozen=True)
class Episode:
    directory: Path
    spec: dict
    voice: dict
    text: str = ''
    poses: dict[str, Path] | None = None
    variant: str | None = None
    caption_phrases: tuple[str, ...] = ()

    @property
    def id(self):
        return self.spec['id']

    @property
    def work(self):
        base = ROOT / 'work' / self.id
        return base / 'variants' / self.variant if self.variant else base

    @property
    def speech_cache(self):
        return ROOT / 'work' / self.id / 'speech' / 'cache'

    @property
    def output(self):
        stem = f'{self.id}-{self.variant}' if self.variant else self.id
        return ROOT / 'outputs' / self.id / f'{stem}.mp4'

    def source(self, path):
        return project_file(self.directory, path)

    def module(self, path, name):
        module_spec = importlib.util.spec_from_file_location(name, self.source(path))
        module = importlib.util.module_from_spec(module_spec)
        module_spec.loader.exec_module(module)
        return module

    def run(self, *command, **options):
        temporary = self.work / 'tmp'
        temporary.mkdir(parents=True, exist_ok=True)
        env = {**os.environ, 'TMPDIR': str(temporary), **options.pop('env', {})}
        env.pop('CLOUDINARY_URL', None)
        return subprocess.run(command, cwd=ROOT, env=env, check=True, **options)

    @contextmanager
    def lock(self):
        self.work.mkdir(parents=True, exist_ok=True)
        with (self.work / '.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError(f'{self.id} already has a running production command.') from None
            yield


def load_episode(slug, variant=None):
    if not SLUG.fullmatch(slug):
        raise ValueError('Use a lowercase, hyphenated episode ID.')
    directory = ROOT / 'episodes' / slug
    spec = read_json(project_file(directory, 'spec.json'))
    if variant is not None:
        if not SLUG.fullmatch(variant):
            raise ValueError('Use a lowercase, hyphenated cut variant name.')
        if spec.get('pipeline') != 'manim-remotion':
            raise ValueError('Cut variants require the Manim and Remotion pipeline.')
        overrides = read_json(project_file(directory, f'variants/{variant}.json'))
        if not isinstance(overrides, dict) or (set(overrides) - VARIANT_FIELDS):
            raise ValueError('A cut variant can override presentation and timing fields only.')
        spec = {**spec, **overrides}
    schema = read_json(ROOT / 'schemas' / 'episode.schema.json')
    error = next(Draft202012Validator(schema).iter_errors(spec), None)
    if error:
        raise ValueError(f'{slug} {error.json_path}: {error.message}')
    if spec['id'] != slug:
        raise ValueError(f'Episode ID must match directory {slug!r}.')
    if caption := spec.get('socialCaption'):
        if not project_file(directory, caption).read_text(encoding='utf-8').strip():
            raise ValueError('The social caption is empty.')

    voice = read_json(project_file(ROOT / 'assets' / 'voices', f"{spec['voice']}.json"))
    if voice['provider'] != 'elevenlabs' or not re.fullmatch(r'[A-Za-z0-9_-]+', voice['voiceId']):
        raise ValueError('Invalid ElevenLabs voice preset.')
    if spec['pipeline'] == 'legacy-pillow':
        project_file(directory, 'render.py')
        if len(spec['scenes']) * spec['sceneSeconds'] != spec['durationSeconds']:
            raise ValueError('Legacy scene lengths must add up to the episode duration.')
        return Episode(directory, spec, voice)

    text = project_file(directory, spec['script']).read_text(encoding='utf-8').strip()
    if not text:
        raise ValueError('The narration script is empty.')
    caption_phrases = ()
    if caption_source := spec.get('captionPhrases'):
        lines = project_file(directory, caption_source).read_text(encoding='utf-8').splitlines()
        caption_phrases = tuple(line.strip() for line in lines if line.strip())
        if ' '.join(caption_phrases).split() != text.split():
            raise ValueError('Caption phrases must match the narration word for word.')
    project_file(directory, spec['manim']['source'])
    project_file(directory, spec['board'])
    if layout := spec.get('layout'):
        project_file(directory, layout)
    if sound_design := spec.get('soundDesign'):
        project_file(directory, sound_design)
    if checker := spec['review'].get('checker'):
        project_file(directory, checker)

    character = ROOT / 'assets' / 'characters' / spec['character']
    manifest = read_json(project_file(character, 'character.json'))
    if manifest['id'] != spec['character']:
        raise ValueError('Character ID must match the asset directory.')
    for key in ('sheet', 'prompt'):
        project_file(character, manifest[key])
    poses = {pose: project_file(character, file) for pose, file in manifest['poses'].items()}
    if not all(SLUG.fullmatch(pose) for pose in poses):
        raise ValueError('Use lowercase, hyphenated pose IDs.')

    cues = spec['cues']
    cue_ids = ['open', *(cue['id'] for cue in cues)]
    offsets = [cue_character_offset(text, cue) for cue in cues]
    if len(cue_ids) != len(set(cue_ids)) or offsets != sorted(set(offsets)):
        raise ValueError('Cue IDs and narration anchors must be unique and in script order.')
    for cue, offset in zip(cues, offsets):
        if not abs(cue.get('offsetSeconds', 0)) < spec['format']['maxSeconds']:
            raise ValueError(f"The offset for cue {cue['id']!r} exceeds the available episode duration.")
        if 'minPauseBeforeSeconds' in cue:
            if cue.get('anchor', 'first-word') != 'first-word' or not offset or not text[offset - 1].isspace():
                raise ValueError(f"Cue {cue['id']!r} needs a first-word anchor after earlier narration for a pause.")
            minimum = cue['minPauseBeforeSeconds']
            if not math.isfinite(minimum) or minimum >= spec['format']['maxSeconds']:
                raise ValueError(f"The pause before cue {cue['id']!r} exceeds the available episode duration.")
    shot_cues = [shot['cue'] for shot in spec['shots']]
    if shot_cues[0] != 'open' or any(cue not in cue_ids for cue in shot_cues):
        raise ValueError('The first shot must start at open and every shot must reference a cue.')
    indexes = [cue_ids.index(cue) for cue in shot_cues]
    if indexes != sorted(set(indexes)) or len({shot['id'] for shot in spec['shots']}) != len(shot_cues):
        raise ValueError('Shots must have unique IDs and follow cue order.')
    if any(shot['pose'] not in poses for shot in spec['shots']):
        raise ValueError('Every shot must reference an existing character pose.')

    samples = spec['review']['samples']
    names = [sample['name'] for sample in samples]
    if len(names) != len(set(names)):
        raise ValueError('Review sample names must be unique.')
    references = [sample['cue'] for sample in samples if 'cue' in sample]
    if hold := spec['review'].get('minimumHold'):
        references.append(hold['cue'])
    if set(references + list(spec.get('chimes', {}))) - set(cue_ids):
        raise ValueError('Review samples, holds, and chimes must reference declared cues.')
    if spec['format']['minSeconds'] > spec['format']['maxSeconds']:
        raise ValueError('The minimum duration must be at most the maximum duration.')
    return Episode(directory, spec, voice, text, poses, variant, caption_phrases)
