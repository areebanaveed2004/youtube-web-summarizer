"""Offline integration check. Only replace the network download with local FFmpeg."""
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from transcriber import whisper_transcribe


def local_audio(filename, directory):
    audio = Path(directory) / "audio.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", filename,
                    "-t", "35", "-ar", "16000", "-ac", "1", str(audio)], check=True)
    return audio


if __name__ == "__main__":
    os.environ["HF_HUB_OFFLINE"] = "1"
    with patch("transcriber.download_audio", local_audio):
        result = whisper_transcribe({"youtube_url": sys.argv[1]})
    if not result.get("transcript_text"):
        raise SystemExit(str(result["errors"]))
    text = result["transcript_text"]
    print("Whisper segments:", len(text.splitlines()), "characters:", len(text))