import hashlib
import json
import re
import ssl
import subprocess
import time
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.request import HTTPSHandler, Request, build_opener
from zoneinfo import ZoneInfo

import certifi

from .buffer_media import stage_video
from .project import ROOT, read_json
from .review import verify_export
from .speech import NoRedirects


SERVICES = ('instagram', 'tiktok', 'youtube')
PUBLISHING_TIME_ZONE = ZoneInfo('America/New_York')
POST_FIELDS = '''
    id channelId status dueAt schedulingType text assets { type status }
    metadata {
      ... on InstagramPostMetadata { type }
      ... on YoutubePostMetadata { type title isAiGenerated }
    }
'''
CREATE_POST = f'''mutation ScheduleVideo($input: CreatePostInput!) {{
    createPost(input: $input) {{
      ... on PostActionSuccess {{ post {{ {POST_FIELDS} }} }}
      ... on MutationError {{ message }}
    }}
}}'''


class Buffer:
    def __init__(self):
        try:
            self.key = (ROOT / 'buffer.txt').read_text(encoding='utf-8').strip()
        except (OSError, UnicodeError):
            raise ValueError('Put the Buffer API key in the local buffer.txt file.') from None
        if not re.fullmatch(r'[A-Za-z0-9._~+/-]+=*', self.key):
            raise ValueError('The buffer.txt file must contain a single Buffer API key.')
        self.opener = build_opener(NoRedirects(), HTTPSHandler(
            context=ssl.create_default_context(cafile=certifi.where()),
        ))

    def error_message(self, value):
        message = str(value).replace(self.key, '[redacted]')
        return re.sub(r'https?://\S+', '[media URL]', message)[:350]

    def query(self, query, **variables):
        request = Request('https://api.buffer.com', data=json.dumps({
            'query': query, 'variables': variables,
        }).encode(), headers={
            'Authorization': f'Bearer {self.key}', 'Content-Type': 'application/json',
        })
        try:
            with self.opener.open(request, timeout=45) as response:
                reply = json.load(response)
        except HTTPError as error:
            error.close()
            raise ValueError(f'Buffer returned HTTP {error.code}.') from None
        except (OSError, ValueError, HTTPException):
            raise ValueError('Could not read a response from Buffer over HTTPS.') from None
        if not isinstance(reply, dict):
            raise ValueError('Buffer returned an invalid response.')
        if errors := reply.get('errors'):
            raise ValueError(f"Buffer: {self.error_message(errors[0].get('message', 'GraphQL request failed'))}")
        if not isinstance(reply.get('data'), dict):
            raise ValueError('Buffer returned an incomplete response.')
        return reply['data']

    def channels(self):
        organizations = self.query('query { account { organizations { id } } }')['account']['organizations']
        if len(organizations) != 1:
            raise ValueError('The Buffer key must have access to one publishing organization.')
        organization = organizations[0]['id']
        channels = self.query('''query TargetChannels($org: OrganizationId!) {
          channels(input: {organizationId: $org}) {
            id service type isDisconnected isLocked isQueuePaused allowedActions
            postingSchedule { paused times }
          }
        }''', org=organization)['channels']
        targets = {}
        for service in SERVICES:
            candidates = [channel for channel in channels if channel['service'] == service
                          and not channel['isDisconnected'] and not channel['isLocked']]
            if len(candidates) != 1:
                raise ValueError(f'Buffer needs exactly one active {service} channel in this organization.')
            channel = candidates[0]
            if service == 'instagram' and channel['type'] == 'profile':
                raise ValueError('Automatic Instagram Reels require a professional Instagram account in Buffer.')
            if (channel['isQueuePaused'] or 'scheduleUpdates' not in channel['allowedActions']
                    or not any(day['times'] and not day['paused'] for day in channel['postingSchedule'])):
                raise ValueError(f'The Buffer {service} channel needs an active posting schedule and queue access.')
            targets[service] = channel['id']
        return organization, targets

    def post(self, post_id):
        return self.query(f'''query ScheduledVideo($id: PostId!) {{
          post(input: {{id: $id}}) {{ {POST_FIELDS} }}
        }}''', id=post_id)['post']

    def recover_post(self, organization, channel, caption, started):
        then = datetime.fromisoformat(started)
        posts = self.query(f'''query RecentPosts($input: PostsInput!) {{
          posts(first: 50, input: $input) {{ edges {{ node {{ {POST_FIELDS} }} }}
            pageInfo {{ hasNextPage }} }}
        }}''', input={'organizationId': organization, 'filter': {
            'channelIds': [channel], 'createdAt': {'start': (then - timedelta(minutes=2)).isoformat(),
                                                  'end': (then + timedelta(minutes=10)).isoformat()},
        }})['posts']
        matches = [node for edge in posts['edges'] if (node := edge['node'])['text'] == caption
                   and any(asset['type'] == 'video' for asset in node['assets'])]
        if len(matches) != 1 or posts['pageInfo']['hasNextPage']:
            raise ValueError('A previous Buffer request could have queued a post. Check the queue before retrying.')
        return matches[0]


def write_receipt(path, receipt):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            json.dump(receipt, file, ensure_ascii=False, indent=2)
            file.write('\n')
            file.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def file_digest(path):
    checksum = hashlib.sha256()
    with path.open('rb') as file:
        while block := file.read(1024 * 1024):
            checksum.update(block)
    return checksum.hexdigest()


def publishing_video(episode):
    video = episode.output
    audio = json.loads(episode.run(
        'ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=codec_name,bit_rate',
        '-of', 'json', video, stdout=subprocess.PIPE, text=True,
    ).stdout)['streams'][0]
    if audio['codec_name'] == 'aac' and 0 < int(audio.get('bit_rate', 0)) <= 128000:
        return video

    # Preserve every proof frame and make an Instagram-compatible copy of older exports.
    directory = episode.work / 'buffer'
    directory.mkdir(parents=True, exist_ok=True)
    ready = directory / f'{file_digest(video)}.mp4'
    if not ready.is_file():
        with NamedTemporaryFile(dir=directory, suffix='.mp4') as candidate:
            episode.run('ffmpeg', '-y', '-v', 'error', '-i', video, '-map', '0:v:0', '-map', '0:a:0',
                        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '120k', '-movflags', '+faststart', candidate.name)
            verify_export(episode, Path(candidate.name), 'buffer')
            from .produce import publish_file

            publish_file(candidate.name, ready)
    print(f'Buffer upload copy: {ready}', flush=True)
    return ready


def post_receipt(post, service):
    return {key: post[key] for key in ('id', 'channelId', 'status', 'dueAt')} | {'service': service}


def verify_post(post, service, channel, caption, title):
    if (not post or post['channelId'] != channel or post['schedulingType'] != 'automatic'
            or post['status'] not in ('scheduled', 'sending', 'sent') or not post['dueAt']
            or post['text'] != caption or [asset['type'] for asset in post['assets']] != ['video']):
        status = post['status'] if post else 'missing'
        raise ValueError(f'Buffer did not confirm the expected {service} video and caption (status: {status}).')
    if post['assets'][0]['status'] == 'failed':
        raise ValueError(f'Buffer could not process the {service} video.')
    metadata = post['metadata'] or {}
    if service == 'instagram' and metadata.get('type') != 'reel':
        raise ValueError('Buffer did not confirm the Instagram Reel format.')
    if service == 'youtube' and (metadata.get('type') != 'short' or metadata.get('title') != title):
        raise ValueError('Buffer did not confirm the YouTube Short format and title.')
    if service == 'youtube' and post['status'] == 'scheduled' and metadata.get('isAiGenerated') is not True:
        raise ValueError('Buffer did not confirm the AI-generated label on the scheduled YouTube Short.')


def confirmed_post(buffer, post_id, service, channel, caption, title):
    for attempt in range(6):
        if attempt:
            time.sleep(2)
        post = buffer.post(post_id)
        verify_post(post, service, channel, caption, title)
        if post['assets'][0]['status'] == 'ready':
            return post
    raise ValueError(f'Buffer is still processing the {service} video. Retry with the schedule command.')


def schedule_path(episode):
    return episode.work / 'buffer' / 'schedule.json'


def scheduling_started(episode):
    path = schedule_path(episode)
    if not path.is_file():
        return False
    receipt = read_json(path)
    return bool(receipt['posts'] or receipt.get('pending'))


def schedule_episode(episode, *, video_url=None):
    if not (source := episode.spec.get('socialCaption')):
        raise ValueError(f'{episode.id} needs a socialCaption file in its episode spec before scheduling.')
    caption = episode.source(source).read_text(encoding='utf-8').strip()
    title = episode.spec['title']
    buffer = Buffer()
    organization, channels = buffer.channels()
    path = schedule_path(episode)
    receipt = read_json(path) if path.is_file() else {'posts': {}}
    posts = receipt['posts']
    digest = file_digest(episode.output)
    if (posts or receipt.get('pending')) and (receipt['exportSha256'] != digest or receipt['caption'] != caption):
        raise ValueError('This cut already has a Buffer scheduling record for a different export or caption.')
    receipt.update(exportSha256=digest, caption=caption)

    if pending := receipt.get('pending'):
        service = pending['service']
        if pending['channelId'] != channels[service]:
            raise ValueError(f'The Buffer channel for a previous {service} request has changed.')
        post = buffer.recover_post(organization, channels[service], caption, pending['startedAt'])
        posts[service] = post_receipt(post, service)
        del receipt['pending']
        write_receipt(path, receipt)

    confirmed = {
        service: confirmed_post(buffer, record['id'], service, channels[service], caption, title)
        for service, record in posts.items()
    }
    if missing := [service for service in SERVICES if service not in posts]:
        media = publishing_video(episode)
        url = stage_video(media, file_digest(media), video_url)
        metadata = {
            'instagram': {'type': 'reel', 'shouldShareToFeed': True, 'isAiGenerated': False},
            'tiktok': {'isAiGenerated': False},
            'youtube': {'type': 'short', 'title': title, 'categoryId': '27', 'privacy': 'public',
                        'isAiGenerated': True},
        }
        for service in missing:
            channel = channels[service]
            receipt['pending'] = {'service': service, 'channelId': channel,
                                  'startedAt': datetime.now(timezone.utc).isoformat()}
            write_receipt(path, receipt)
            result = buffer.query(CREATE_POST, input={
                'channelId': channel, 'mode': 'addToQueue', 'schedulingType': 'automatic',
                'needsApproval': False, 'text': caption, 'assets': [{'video': {'url': url}}],
                'metadata': {service: metadata[service]},
            })['createPost']
            if not (post := result.get('post')):
                del receipt['pending']
                write_receipt(path, receipt)
                raise ValueError(f"Buffer rejected {service}: {buffer.error_message(result.get('message', 'unknown error'))}")
            posts[service] = post_receipt(post, service)
            del receipt['pending']
            write_receipt(path, receipt)
            confirmed[service] = confirmed_post(buffer, post['id'], service, channel, caption, title)
            print(f"Buffer queued {service}: {post['id']}", flush=True)

    for service in SERVICES:
        post = confirmed[service]
        posts[service] = post_receipt(post, service)
        due = datetime.fromisoformat(post['dueAt'].replace('Z', '+00:00')).astimezone(PUBLISHING_TIME_ZONE)
        print(f"Buffer {service}: {post['status']} for {due:%Y-%m-%d %H:%M %Z} ({post['id']})", flush=True)
    write_receipt(path, receipt)
