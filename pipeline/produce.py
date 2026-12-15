import shutil
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from .prepare import prepare
from .project import FONTS, ROOT, write_json
from .review import review, verify_legacy


def render_manim(episode):
    scene = episode.spec['manim']
    math_dir = episode.work / 'math'
    math_dir.mkdir(parents=True, exist_ok=True)
    episode.run(
        sys.executable, '-B', '-m', 'manim', '--disable_caching', '--progress_bar', 'none',
        '--media_dir', math_dir / 'manim', '--format', 'mp4', '-r', f"{scene['width']},{scene['height']}",
        '--fps', str(episode.spec['format']['fps']), '-o', math_dir / 'proof.mp4',
        episode.source(scene['source']), scene['scene'],
        env={'PRODUCIO_TIMELINE': str(episode.work / 'timeline' / 'draft.json')},
    )


def stage_media(episode, timeline):
    staging = episode.work / 'remotion'
    public = staging / 'public'
    sources = {
        'math/proof.mp4': episode.work / 'math' / 'proof.mp4',
        'speech/narration.wav': episode.work / 'speech' / 'narration.wav',
        'audio/chimes.wav': episode.work / 'audio' / 'chimes.wav',
    }
    for weight in ('Bold', 'ExtraBold', 'Medium'):
        name = f'InterDisplay-{weight}.otf'
        sources[f'fonts/{name}'] = FONTS / name
    for pose in timeline['poses']:
        sources[f'character/{pose}.png'] = episode.poses[pose]
    for relative, source in sources.items():
        destination = public / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    if sound_design := episode.spec.get('soundDesign'):
        module = episode.module(sound_design, 'episode_sound_design')
        module.add_sound_design(public / 'audio' / 'chimes.wav', timeline)
    return staging


def assemble(episode, timeline_path, output, staging):
    output.parent.mkdir(parents=True, exist_ok=True)
    args = [timeline_path, output, episode.source(episode.spec['board']), staging]
    if layout := episode.spec.get('layout'):
        args.append(episode.source(layout))
    episode.run('node', ROOT / 'remotion' / 'render.mjs', *args)


def publish_file(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, suffix='.mp4', delete=False) as file:
        temporary = Path(file.name)
        try:
            shutil.copyfile(source, temporary)
            temporary.chmod(0o644)
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)


def render_episode(episode, *, cached_only=False, destination=None):
    output = destination if destination is not None else episode.output
    if episode.spec['pipeline'] == 'legacy-pillow':
        renderer = episode.module('render.py', 'legacy_episode_renderer')
        candidate = renderer.render(episode, cached_only=cached_only)
        verify_legacy(episode, candidate)
    else:
        timeline = prepare(episode, cached_only=cached_only)
        render_manim(episode)
        staging = stage_media(episode, timeline)
        draft = episode.work / 'renders' / 'draft.mp4'
        assemble(episode, episode.work / 'timeline' / 'draft.json', draft, staging)
        issues = review(episode, draft, timeline, 'draft')
        candidate = draft
        final_timeline = episode.work / 'timeline' / 'final.json'
        if issues:
            timeline.update(issues[0]['revision'])
            candidate = episode.work / 'renders' / 'revised.mp4'
            write_json(final_timeline, timeline)
            assemble(episode, final_timeline, candidate, staging)
        if review(episode, candidate, timeline, 'final'):
            raise ValueError('The final edit still has a review issue.')
        write_json(final_timeline, timeline)
    publish_file(candidate, output)
    print(f'Wrote {output}', flush=True)
    return output
