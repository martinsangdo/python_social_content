import json
import unittest
from unittest.mock import call, patch

import youtube_clip


class ClipTests(unittest.TestCase):
    @patch('sys.argv', ['youtube_clip.py'])
    @patch('youtube_clip.Path.read_text')
    @patch('youtube_clip.save_clip')
    def test_batch_continues_after_failure(self, save, read):
        read.return_value = json.dumps([
            dict(video_id='abcdefghijk', start='13:08', end=None, name='first'),
            dict(video_id='12345678901', start='1:20', end='3:05', name='second'),
            dict(video_id='ABCDEFGHIJK', start='0:10'),
        ])
        save.side_effect = ['first.mp4', OSError('download failed'), 'last.mp4']
        with self.assertRaises(SystemExit) as result:
            youtube_clip.main()
        self.assertEqual(result.exception.code, 1)
        self.assertEqual(save.call_args_list, [
            call('abcdefghijk', 788, 848, 'first'),
            call('12345678901', 80, 185, 'second'),
            call('ABCDEFGHIJK', 10, 70, None),
        ])

    @patch('sys.argv', ['youtube_clip.py', 'abcdefghijk', '1:02', 'My Clip'])
    @patch('youtube_clip.save_clip', return_value='clip.mp4')
    def test_single_clip(self, save):
        youtube_clip.main()
        save.assert_called_once_with('abcdefghijk', 62, 122, 'My Clip')

    def test_invalid_entries(self):
        for entry in [None, {}, dict(video_id='abcdefghijk', start=10),
                      dict(video_id='abcdefghijk', start='1:20', end='0:10')]:
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                youtube_clip.download_entry(entry)
