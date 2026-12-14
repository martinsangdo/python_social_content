import json
import tempfile
import unittest
from pathlib import Path

from video import load, number, frame


class TopicTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'test.json'

    def topic(self, **options):
        self.path.write_text(json.dumps({'title':'Example','scenes':[{'title':'Test', **options}]}))
        return load(self.path)

    def test_format(self):
        self.assertEqual(number({'prefix':'$', 'decimals':2, 'suffix':'M'}, 1234.5), '$1,234.50M')

    def test_bad_scenes(self):
        for bad in [{'duration':0}, {'value':True}, {'bars':[]}, {'bars':[{'label':'A','value':-1}]},
                    {'image':'missing.jpg'}, {'titel':'typo'}, {'text':'a\nb\nc\nd'}]:
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'scene 1'):
                self.topic(**bad)

    def test_zero_chart(self):
        self.topic(bars=[{'label':'A','value':0}])

    def test_proportional_bars(self):
        data = self.topic(bars=[{'label':'A','value':1},{'label':'B','value':2}])
        im = frame(data, 1, 1, None)
        self.assertEqual(im.getpixel((1007,565)), im.getpixel((1454,715)))
        self.assertNotEqual(im.getpixel((1008,565)), im.getpixel((1454,715)))
