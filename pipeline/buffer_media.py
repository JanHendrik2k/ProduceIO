import base64
import hashlib
import json
import os
import re
import ssl
import subprocess
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, unquote, urlsplit
from urllib.request import HTTPSHandler, Request, build_opener
from uuid import uuid4

import certifi

from .speech import NoRedirects


CHUNK_SIZE = 1024 * 1024
CLOUDINARY_UPLOAD_HOSTS = {
    'https://api.cloudinary.com',
    'https://api-eu.cloudinary.com',
    'https://api-ap.cloudinary.com',
}


def _verify_hosted_video(url, size, digest):
    try:
        location = urlsplit(url)
        if (location.scheme != 'https' or not location.hostname or location.username is not None
                or location.password is not None or location.fragment
                or any(ord(character) < 33 or ord(character) == 127 or character in '\\"' for character in url)):
            raise ValueError
    except ValueError:
        raise ValueError('Buffer requires a direct HTTPS video URL without login credentials.') from None

    received = 0
    checksum = hashlib.sha256()
    try:
        with subprocess.Popen(
            ['curl', '--disable', '--silent', '--max-time', '60', '--proto', '=https',
             '--header', 'Accept-Encoding: identity', '--write-out', '%{stderr}%{http_code}', '--config', '-'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ) as download:
            download.stdin.write(f'url = {json.dumps(url, ensure_ascii=False)}\n'.encode())
            download.stdin.close()
            while chunk := download.stdout.read(CHUNK_SIZE):
                received += len(chunk)
                if received > size:
                    download.kill()
                    raise ValueError('The hosted video does not match the verified MP4.')
                checksum.update(chunk)
            status = int(download.stderr.read() or b'0')
            result = download.wait()
    except OSError:
        raise ValueError('Could not retrieve the video with an unauthenticated HTTPS request.') from None
    if result:
        raise ValueError('Could not retrieve the video with an unauthenticated HTTPS request.')
    if 300 <= status < 400:
        raise ValueError('The video URL redirects. Supply the direct HTTPS address of the verified MP4.')
    if status != 200:
        raise ValueError(f'The video host returned HTTP {status} for the unauthenticated request.')
    if received != size or checksum.hexdigest() != digest:
        raise ValueError('The hosted video does not match the verified MP4.')


def _multipart_video(head, video, tail):
    yield head
    while chunk := video.read(CHUNK_SIZE):
        yield chunk
    yield tail


def _upload_cloudinary(opener, video, size, digest):
    config = os.environ.get('CLOUDINARY_URL')
    if not config:
        raise ValueError('Buffer needs a hosted MP4. Configure CLOUDINARY_URL or supply --video-url.')
    try:
        location = urlsplit(config)
        cloud = location.hostname or ''
        api_key = unquote(location.username or '')
        api_secret = unquote(location.password or '')
        host, = parse_qs(location.query).get('upload_prefix', ['https://api.cloudinary.com'])
        if (location.scheme != 'cloudinary' or not re.fullmatch(r'[A-Za-z0-9_-]+', cloud)
                or location.port is not None or location.path not in ('', '/') or location.fragment
                or not api_key or not api_secret or ':' in api_key or host not in CLOUDINARY_UPLOAD_HOSTS):
            raise ValueError
    except ValueError:
        raise ValueError('CLOUDINARY_URL must contain Cloudinary API credentials and a supported endpoint.') from None

    authorization = base64.b64encode(f'{api_key}:{api_secret}'.encode('utf-8')).decode('ascii')
    # Reuse the same original across retries and keep an existing asset intact.
    fields = {'public_id': f'producio/{digest}', 'overwrite': 'false', 'type': 'upload'}
    boundary = uuid4().hex
    parts = [
        f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'
        for name, value in fields.items()
    ]
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="episode.mp4"\r\n'
                 'Content-Type: video/mp4\r\n\r\n')
    head = ''.join(parts).encode('ascii')
    tail = f'\r\n--{boundary}--\r\n'.encode('ascii')

    try:
        with video.open('rb') as source:
            request = Request(f'{host}/v1_1/{cloud}/video/upload', data=_multipart_video(head, source, tail),
                              headers={'Authorization': f'Basic {authorization}',
                                       'Content-Type': f'multipart/form-data; boundary={boundary}',
                                       'Content-Length': str(len(head) + size + len(tail)),
                                       'Accept': 'application/json'})
            with opener.open(request, timeout=60) as response:
                asset = json.loads(response.read(65536))
    except HTTPError as error:
        code = error.code
        if error.fp is not None:
            error.close()
        if code == 413:
            raise ValueError('The MP4 exceeds the Cloudinary upload limit. Supply --video-url.') from None
        raise ValueError(f'Cloudinary rejected the video upload (HTTP {code}).') from None
    except (OSError, HTTPException):
        raise ValueError('Could not upload the MP4 to Cloudinary over HTTPS.') from None
    except ValueError:
        raise ValueError('Cloudinary returned an invalid upload response.') from None

    url = asset.get('secure_url') if isinstance(asset, dict) else None
    if not isinstance(url, str) or not url:
        raise ValueError('Cloudinary did not return a secure video URL.')
    return url


def stage_video(video, digest, video_url=None) -> str:
    """Return an anonymously downloadable HTTPS URL for the verified MP4."""
    if not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise ValueError('The verified MP4 must have a SHA-256 digest.')
    video = Path(video)
    size = video.stat().st_size
    opener = build_opener(NoRedirects(), HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where())))
    url = video_url if video_url is not None else _upload_cloudinary(opener, video, size, digest)
    _verify_hosted_video(url, size, digest)
    return url
