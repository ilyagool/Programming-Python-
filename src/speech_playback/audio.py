"""Read local recordings into bounded, mono 16 kHz PCM files."""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO

SAMPLE_RATE = 16_000
BYTES_PER_FRAME = 2
MAX_FRAMES = 30 * 60 * SAMPLE_RATE


class AudioError(Exception):
    """An audio file could not be opened or decoded."""


@dataclass(frozen=True)
class Recording:
    job_id: str
    source_path: Path
    format: str
    pcm_path: Path
    sample_rate: int
    frame_count: int

    @property
    def duration(self) -> float:
        return self.frame_count / self.sample_rate


def _check_container(source: Path, expected: str) -> None:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-protocol_whitelist", "file",
            "-f", expected, "-select_streams", "a:0",
            "-show_entries", "stream=codec_type:format=duration",
            "-of", "json", str(source),
        ],
        capture_output=True,
        check=True,
        timeout=30,
    )
    metadata = json.loads(result.stdout)
    if not metadata.get("streams"):
        raise AudioError("В файле не найдена звуковая дорожка.")
    # MP3 duration estimates can be rounded, so decoding enforces the limit.
    duration = metadata.get("format", {}).get("duration")
    if duration not in (None, "N/A") and float(duration) > 1801:
        raise AudioError("Длительность записи превышает 30 минут.")


def _decode(source: Path, expected: str, destination: BinaryIO) -> int:
    command = [
        "ffmpeg", "-nostdin", "-v", "error", "-xerror",
        "-protocol_whitelist", "file", "-f", expected, "-i", str(source),
        "-map", "0:a:0", "-ac", "1", "-ar", str(SAMPLE_RATE),
        "-c:a", "pcm_s16le", "-f", "s16le", "pipe:1",
    ]
    total_bytes = 0
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        assert process.stdout is not None
        try:
            while chunk := process.stdout.read(64 * 1024):
                total_bytes += len(chunk)
                if total_bytes > MAX_FRAMES * BYTES_PER_FRAME:
                    raise AudioError("Длительность записи превышает 30 минут.")
                destination.write(chunk)
            if process.wait() or not total_bytes or total_bytes % BYTES_PER_FRAME:
                raise AudioError("Не удалось декодировать звуковую дорожку.")
        finally:
            if process.poll() is None:
                process.kill()
    return total_bytes // BYTES_PER_FRAME


def decode_recording(source: Path, output_dir: Path, job_id: str) -> Recording:
    """Return decoded metadata. The caller owns the PCM file after success."""
    source = source.resolve()
    expected = source.suffix.lower().removeprefix(".")
    if expected not in {"wav", "mp3"}:
        raise AudioError("Поддерживаются только файлы WAV и MP3.")
    if not source.is_file():
        raise AudioError("Аудиофайл не найден.")

    pcm_path = None
    committed = False
    try:
        _check_container(source, expected)
        with NamedTemporaryFile(dir=output_dir, suffix=".pcm", delete=False) as output:
            pcm_path = Path(output.name)
            frame_count = _decode(source, expected, output)
        recording = Recording(job_id, source, expected, pcm_path, SAMPLE_RATE, frame_count)
        committed = True
        return recording
    except FileNotFoundError as error:
        raise AudioError("Проверьте наличие FFmpeg, FFprobe и папки для временных файлов.") from error
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise AudioError("Не удалось прочитать или декодировать аудиофайл.") from error
    finally:
        if pcm_path is not None and not committed:
            pcm_path.unlink(missing_ok=True)
