import base64
import hashlib
import json
import math
import re
import ssl
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.request import HTTPSHandler, HTTPRedirectHandler, Request, build_opener

import certifi

from .project import KEY_FILE

OUTPUT_FORMAT = "mp3_44100_128"


class NarrationError(RuntimeError):
    pass


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def caption_starts(recording):
    words = list(re.finditer(r"\S+", recording.text))
    captions = []
    for offset in range(0, len(words), 5):
        group = words[offset:offset + 5]
        start = recording.starts[group[0].start()]
        if not math.isfinite(start) or start < 0 or (captions and start <= captions[-1][0]):
            raise ValueError("invalid caption timestamp")
        captions.append((start, " ".join(word.group() for word in group)))
    return captions


@dataclass(frozen=True)
class Recording:
    audio: bytes
    text: str
    starts: list[float]
    ends: list[float]
    cached: bool


def unpack(data, text, cached):
    audio = base64.b64decode(data['audio_base64'], validate=True)
    alignment = data['alignment']
    characters = ''.join(alignment['characters'])
    starts = alignment['character_start_times_seconds']
    ends = alignment['character_end_times_seconds']
    if characters.strip() != text or len(characters) != len(starts) or len(starts) != len(ends):
        raise ValueError('ElevenLabs alignment did not match the narration.')
    if not all(math.isfinite(start) and math.isfinite(end) and 0 <= start <= end
               for start, end in zip(starts, ends)):
        raise ValueError('ElevenLabs returned invalid character timing.')
    if not audio:
        raise ValueError('ElevenLabs returned an empty voice track.')
    return Recording(audio, characters, starts, ends, cached)


def request_audio(url, payload, key_path):
    try:
        key = key_path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        raise NarrationError("Could not read the local elevenlabs key file.") from None
    if not re.fullmatch(r"[A-Za-z0-9_-]+", key):
        raise NarrationError("The elevenlabs file must contain the API key on a single line.")

    request = Request(url, data=payload, headers={
        "xi-api-key": key,
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
    opener = build_opener(NoRedirects(), HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where())))
    try:
        with opener.open(request, timeout=40) as response:
            return json.load(response)
    except HTTPError as error:
        # The service error body can contain request data. Only report recognized codes.
        with error:
            try:
                detail = json.loads(error.read(8192)).get("detail", {})
                status = detail.get("status") if isinstance(detail, dict) else None
            except (ValueError, AttributeError):
                status = None
        known_codes = (
            "invalid_api_key", "missing_permissions", "quota_exceeded", "voice_not_found",
            "unusual_activity", "detected_unusual_activity", "too_many_concurrent_requests",
        )
        reason = f" ({status})" if status in known_codes else ""
        raise NarrationError(f"ElevenLabs returned HTTP {error.code}{reason}.") from None
    except (URLError, OSError):
        raise NarrationError("Could not connect to ElevenLabs over HTTPS.") from None
    except ValueError:
        raise NarrationError("ElevenLabs returned invalid JSON.") from None


def synthesize(text, voice, cache_dir, *, cached_only=False, prefix='voice-', previous=None, following=None):
    payload = {
        "text": text,
        "model_id": voice['model'],
        "voice_settings": voice['settings'],
    }
    if previous is not None:
        payload['previous_text'] = previous
    if following is not None:
        payload['next_text'] = following

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice['voiceId']}/with-timestamps?output_format={OUTPUT_FORMAT}"
    body = json.dumps(payload, sort_keys=True).encode("utf-8")
    fingerprint = hashlib.sha256(url.encode("utf-8") + body).hexdigest()[:16]
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached = cache_dir / f'{prefix}{fingerprint}.json'
    if cached.is_file():
        try:
            return unpack(json.loads(cached.read_text(encoding='utf-8')), text, True)
        except (OSError, KeyError, TypeError, ValueError):
            pass

    if cached_only:
        raise NarrationError(f'No usable cached ElevenLabs take for {cached.name}.')
    data = request_audio(url, body, KEY_FILE)
    try:
        recording = unpack(data, text, False)
    except (KeyError, TypeError, ValueError):
        raise NarrationError('ElevenLabs returned unusable audio or alignment.') from None

    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=cache_dir, delete=False) as file:
        try:
            json.dump({"audio_base64": data["audio_base64"], "alignment": data["alignment"]}, file)
            file.close()
            Path(file.name).replace(cached)
        finally:
            Path(file.name).unlink(missing_ok=True)
    return recording


def scene_narration(scenes, index, voice, cache_dir, *, cached_only=False):
    recording = synthesize(
        scenes[index][2], voice, cache_dir, cached_only=cached_only, prefix=f'scene_{index + 1:02}_',
        previous=scenes[index - 1][2] if index > 0 else None,
        following=scenes[index + 1][2] if index + 1 < len(scenes) else None,
    )
    return recording.audio, caption_starts(recording), recording.cached
