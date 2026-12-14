import unittest
from unittest.mock import Mock, patch

import research


class ResearchTests(unittest.TestCase):
    @patch('research.HTTP.get')
    @patch('research.query')
    def test_article_badge_and_citations(self, query, get):
        query.return_value = {'pages': {'1': {'title':'Topic', 'ns':0}}}
        get.return_value = Mock(content=b"""
          <div class="mw-parser-output">badge</div>
          <div class="mw-parser-output"><h2>Habitat</h2>
          <p>Red pandas live in mountain forests.<sup>[4]</sup></p>
          <blockquote><p>This quoted sentence should be ignored.</p></blockquote>
          <h2>References</h2><p>This sentence is from the references.</p></div>
          """, text='')
        _, _, body = research.article('Topic')
        groups, _ = research.sections(body)
        self.assertEqual(research.facts(groups,5), [('Habitat','Red pandas live in mountain forests.')])

    def test_ambiguous(self):
        with patch('research.query', return_value={'pages':{'1':{'ns':0,'pageprops':{'disambiguation':''}}}}):
            with self.assertRaisesRegex(ValueError,'Ambiguous'):
                research.article('Mercury')

    def test_license(self):
        values = dict(LicenseShortName='CC BY-SA 4.0', Artist='<a>Author</a>',
                      LicenseUrl='https://creativecommons.org/licenses/by-sa/4.0',
                      Categories='Taken with Nikon')
        def result(**changes):
            meta = {k:{'value':v} for k,v in (values | changes).items()}
            return research.approved({'mime':'image/jpeg','extmetadata':meta})
        self.assertIn('Author', result())
        self.assertIn('CC0', result(LicenseShortName='CC0',
            LicenseUrl='https://creativecommons.org/publicdomain/zero/1.0/deed.en'))
        for change in [dict(Artist=''),dict(LicenseShortName='CC BY-NC 4.0'),
                       dict(LicenseUrl='https://example.com/'),dict(Restrictions='trademark'),
                       dict(Categories='AI-generated photography'),dict(Categories='Diagrams')]:
            with self.subTest(change=change):
                self.assertIsNone(result(**change))

    def test_reject_external_download(self):
        with self.assertRaises(ValueError):
            research.download({'url':'https://example.com/foo.jpg'})
