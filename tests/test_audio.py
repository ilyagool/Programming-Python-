import shutil
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from speech_playback import audio

HAS_FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")


class AudioTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def test_unsupported_format(self):
        with self.assertRaisesRegex(audio.AudioError, "WAV и MP3"):
            audio.decode_recording(self.directory / "recording.ogg", self.directory, "job")

    def test_failed_decode_removes_partial_output(self):
        source = self.directory / "recording.wav"
        source.touch()
        with (
            patch.object(audio, "_check_container"),
            patch.object(audio, "_decode", side_effect=audio.AudioError("Ошибка")),
            self.assertRaises(audio.AudioError),
        ):
            audio.decode_recording(source, self.directory, "job")
        self.assertEqual(list(self.directory.iterdir()), [source])

    def make_wav(self, frames):
        path = self.directory / "recording.wav"
        with wave.open(str(path), "wb") as stream:
            stream.setparams((1, 2, audio.SAMPLE_RATE, 0, "NONE", "not compressed"))
            stream.writeframes(b"\x00\x00" * frames)
        return path

    @unittest.skipUnless(HAS_FFMPEG, "FFmpeg and FFprobe are required")
    def test_wav_and_mp3(self):
        source = self.make_wav(16_000)
        mp3 = source.with_suffix(".mp3")
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(source), str(mp3)], check=True)
        for path in (source, mp3):
            with self.subTest(path=path):
                before = path.read_bytes()
                recording = audio.decode_recording(path, self.directory, "job")
                if path == source:
                    self.assertEqual(recording.frame_count, 16_000)
                else:
                    # Encoder delay and padding depend on the MP3 encoder.
                    self.assertAlmostEqual(recording.duration, 1.0, delta=0.1)
                self.assertEqual(
                    recording.pcm_path.stat().st_size,
                    recording.frame_count * audio.BYTES_PER_FRAME,
                )
                self.assertEqual(path.read_bytes(), before)

    @unittest.skipUnless(HAS_FFMPEG, "FFmpeg and FFprobe are required")
    def test_corrupted_wav(self):
        source = self.directory / "broken.wav"
        source.write_bytes(b"not audio")
        with self.assertRaises(audio.AudioError):
            audio.decode_recording(source, self.directory, "job")
        self.assertEqual(list(self.directory.glob("*.pcm")), [])

    @unittest.skipUnless(HAS_FFMPEG, "FFmpeg and FFprobe are required")
    def test_frame_limit_is_inclusive(self):
        source = self.make_wav(16_000)
        with patch.object(audio, "MAX_FRAMES", 16_000):
            recording = audio.decode_recording(source, self.directory, "job")
            recording.pcm_path.unlink()
            source = self.make_wav(16_001)
            with self.assertRaisesRegex(audio.AudioError, "30 минут"):
                audio.decode_recording(source, self.directory, "job")
        self.assertEqual(list(self.directory.glob("*.pcm")), [])
