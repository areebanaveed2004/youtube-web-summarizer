"""Video URL validation, timed captions and local speech recognition."""
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from youtube_transcript_api import YouTubeTranscriptApi
from setting import Session, failure


def _extract_video_id(url):
    url = url.strip()
    part = urlsplit(url if "://" in url else "https://" + url)
    path = part.path.strip("/").split("/")
    host = part.hostname
    video_id = ""
    if part.scheme in ("http", "https") and not part.username:
        if host in ("youtu.be", "www.youtu.be") and len(path) == 1:
            video_id = path[0]
        elif host in ("youtube.com", "www.youtube.com", "m.youtube.com",
                      "music.youtube.com", "www.youtube-nocookie.com"):
            if path == ["watch"]:
                video_id = parse_qs(part.query).get("v", [""])[0]
            elif len(path) == 2 and path[0] in ("embed", "shorts", "live"):
                video_id = path[1]
    if not re.fullmatch(r"[\w-]{11}", video_id, re.ASCII):
        raise ValueError("Enter a valid YouTube video URL.")
    return video_id


def parse_video_id(state):
    video_id = _extract_video_id(state["youtube_url"])
    url = "https://www.youtube.com/watch?v=" + video_id
    return {"video_id": video_id, "youtube_url": url, "sources": [url]}


def timed(segments):
    lines = []
    for segment in segments:
        if segment.text.strip():
            lines.append(f"[{int(segment.start)}s] {segment.text.strip()}")
    if not lines:
        raise ValueError("Empty transcript")
    return "\n".join(lines)


def try_captions(state):
    try:
        with Session() as http:
            tracks = YouTubeTranscriptApi(http_client=http).list(state["video_id"])
            choice = min(tracks, key=lambda t: (t.is_generated, t.language_code != "en"))
            return {"transcript_text": timed(choice.fetch()), "transcript_source": "captions",
                    "detected_language": choice.language_code}
    except Exception as exc:
        return failure(state, "Captions", exc)


def download_audio(url, directory):
    subprocess.run([
        sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-playlist",
        "--socket-timeout", "20", "--retries", "2", "-x", "--audio-format", "wav",
        "-o", str(Path(directory) / "audio.%(ext)s"), "--", url,
    ], capture_output=True, check=True, timeout=600)
    return Path(directory) / "audio.wav"


def whisper_transcribe(state):
    try:
        with TemporaryDirectory(prefix="yt_audio_") as directory:
            audio = download_audio(state["youtube_url"], directory)
            from faster_whisper import WhisperModel
            engine = WhisperModel(os.getenv("WHISPER_MODEL", "small"), device="cpu",
                                  compute_type="int8")
            segments, info = engine.transcribe(str(audio), vad_filter=True)
            return {"transcript_text": timed(segments), "transcript_source": "whisper",
                    "detected_language": info.language}
    except Exception as exc:
        return failure(state, "Audio download or Whisper (check FFmpeg)", exc)