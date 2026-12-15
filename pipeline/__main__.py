import argparse
import subprocess

from .project import load_episode
from .speech import NarrationError


def main():
    parser = argparse.ArgumentParser(description='Validate, produce, review, and schedule NOVA math videos.')
    actions = parser.add_subparsers(dest='action', required=True)
    for action, help_text in (
        ('validate', 'Check an episode spec and its source references.'),
        ('prepare', 'Generate or load the narration and compile the modern timeline.'),
        ('render', 'Produce, review, and export an episode.'),
        ('verify', 'Recheck a finished export against its timeline.'),
        ('schedule', 'Verify and schedule an existing export on all three Buffer channels.'),
        ('voice-test', 'Check the opening narration clip of the Monty Hall pilot.'),
    ):
        command = actions.add_parser(action, help=help_text)
        command.add_argument('episode', help='Episode directory ID, for example odd-squares.')
        if action != 'voice-test':
            command.add_argument('--variant', help='Named cut under the episode’s variants directory.')
        if action in ('prepare', 'render', 'voice-test'):
            command.add_argument('--cached-only', action='store_true', help='Use local takes without calling ElevenLabs.')
        if action == 'render':
            command.add_argument('--local-only', action='store_true', help='Export a review copy without scheduling it.')
        if action == 'schedule':
            command.add_argument('--video-url', help='Direct public HTTPS URL for the verified MP4.')
    args = parser.parse_args()

    try:
        episode = load_episode(args.episode, getattr(args, 'variant', None))
        if args.action == 'validate':
            selected = f'{episode.id}/{episode.variant}' if episode.variant else episode.id
            print(f"Validated {selected} ({episode.spec['pipeline']})")
            return
        legacy = episode.spec['pipeline'] == 'legacy-pillow'
        with episode.lock():
            if args.action == 'render':
                if not args.local_only:
                    from .buffer import scheduling_started

                    if scheduling_started(episode):
                        raise ValueError('This cut already has a Buffer record. Use schedule to check or resume it.')
                from .produce import render_episode

                render_episode(episode, cached_only=args.cached_only)
                if not args.local_only:
                    from .buffer import schedule_episode

                    schedule_episode(episode)
            elif args.action == 'verify':
                from .review import verify_export

                verify_export(episode)
            elif args.action == 'schedule':
                from .buffer import schedule_episode
                from .review import verify_export

                verify_export(episode)
                schedule_episode(episode, video_url=args.video_url)
            elif args.action == 'prepare':
                from .prepare import prepare

                if legacy:
                    raise ValueError('Use voice-test for the legacy Monty Hall pilot.')
                prepare(episode, cached_only=args.cached_only)
            else:
                if not legacy:
                    raise ValueError('Use prepare to check a Manim and Remotion episode’s narration.')
                renderer = episode.module('render.py', 'legacy_episode_renderer')
                renderer.test_narration(episode, cached_only=args.cached_only)
    except (OSError, ValueError, NarrationError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
