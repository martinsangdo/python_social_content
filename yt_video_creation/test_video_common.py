import tempfile
import unittest
import wave
from pathlib import Path

from video_common import ease, music


class CommonTests(unittest.TestCase):
    def test_motion_stays_in_range(self):
        self.assertEqual([ease(t) for t in (-1, 0, .5, 1, 2)], [0, 0, .5, 1, 1])

    def test_short_music(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'short.wav'
            music(path, 1)
            with wave.open(str(path)) as audio:
                self.assertEqual(audio.getnframes(), audio.getframerate())
