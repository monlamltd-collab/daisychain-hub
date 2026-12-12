"""Public briefing tests. No private documents or generator needed."""
import hashlib
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DecemberHubTests(unittest.TestCase):
    def test_public_journey(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'<section id="([^"]+)"', html), [
            'opportunity', 'latest-briefing', 'existing', 'ground-floor', 'gains-losses',
            'adaptation', 'location', 'costs', 'feedback'])
        for text in ('A place for practice', 'Children’s activities during practice',
                     'Use the existing building', 'Adapt the ground floor', 'Build upstairs',
                     'One centre, two buildings', 'Is it worth taking further?', 'no on-site parking',
                     'not like-for-like surveyed areas', 'corner WC proposal', 'private link',
                     'earlier 3D walkthroughs', 'href="docs/earlier-studies.html"'):
            self.assertTrue(text in html, text)
        self.assertFalse(any(t in html for t in ('data-plan=', 'plan-jump.js', '<iframe')))
        self.assertEqual(html.count('data-label='), 24)

    def test_storage_review(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        row = html.split('scope="row">Storage</th>', 1)[1].split('</tr>', 1)[0]
        for phrase in ('Measure', 'essential to keep', 'can dispose of', 'proposed store'):
            self.assertIn(phrase, row)
        self.assertNotRegex(row.lower(), r'shortfall|archiv')

    def test_activities_and_two_buildings(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        chapters = dict(re.findall(r'<section id="([\w-]+)">(.*?)</section>', html, re.S))
        self.assertEqual([k for k, v in chapters.items() if re.search(r'\bchildren', v, re.I)],
                         ['ground-floor'])
        for phrase in ('glass screen', 'acoustic glazing', 'floor', 'see the shrine', 'Downstairs'):
            self.assertIn(phrase, chapters['ground-floor'])
        self.assertIn('mezzanine', chapters['adaptation'])
        self.assertIn('both buildings at first', chapters['costs'])
        self.assertIn('Stay put', chapters['costs'])

    def test_visualization_labels(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        self.assertIn('<b>02</b>Visualizations</div>', html)
        for page in (html, (ROOT / 'docs/earlier-studies.html').read_text(encoding='utf-8')):
            self.assertFalse(re.search(r'\bimpressions?\b', page, re.I))

    def test_archive_preserves_tools(self):
        archive = ROOT / 'docs/earlier-studies.html'
        self.assertTrue(archive.exists())
        html = archive.read_text(encoding='utf-8')
        for text in ('<base href="../">', 'href="index.html"', 'id="guided-tours"', 'docs/plan-jump.js', 'exterior-front.webp', 'exterior-angle.webp', 'exterior-terrace.webp', 'shrine.webp'):
            self.assertIn(text, html)

    def test_legacy_navigation(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        ids = re.findall(r' id="([^"]+)"', html)
        self.assertEqual(len(set(ids)), len(ids))
        for page in ('docs/earlier-studies.html', 'future-shrine.html'):
            source = (ROOT / page).read_text(encoding='utf-8')
            for anchor in re.findall(r'href="index.html#([^"]+)"', source):
                self.assertIn(anchor, ids)
        for anchor in re.findall(r'href="#([^"]+)"', html):
            self.assertIn(anchor, ids)

    def test_only_reviewed_pdf_is_included(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        pdf = ROOT / 'docs/Vining-Hall.pdf'
        self.assertEqual(list(ROOT.rglob('*.pdf')), [pdf])
        self.assertIn('href="docs/Vining-Hall.pdf"', html)
        self.assertEqual(hashlib.sha256(pdf.read_bytes()).hexdigest(),
                         '5eb01c401d683d1746ec1ecba7f23b5cf5c5e712309ded607fe67b34f4e5fa65')
        self.assertFalse(re.search(r'£|\b\d{3},\d{3}\b|file:///|/private/|etloe-road-briefing.pdf', html))

    def test_viewer_is_labelled_as_earlier_study(self):
        html = (ROOT / 'future-shrine.html').read_text(encoding='utf-8')
        self.assertIn('<h1>Earlier-study walkthrough</h1>', html)
        self.assertIn('not an exact model of the December', html)
        self.assertNotIn('Current shrine proposal', html)

    def test_reviewed_artwork(self):
        from PIL import Image
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        images = re.findall(r'<img src="(docs/[^"?]+)\?v=([a-f0-9]+)" width="(\d+)" height="(\d+)"', html)
        self.assertEqual(len(images), 13)
        self.assertEqual(len({p for p, *_ in images}), 13)
        approved = {'ground': 'f10236a2ccc908ca', 'front': '0200e5423f227ffc',
                    'exterior': '26f26f71c9318b4e', 'shrine': '7dc135f9808f771f',
                    'social': '1f3e9d51c8b99c3e'}
        for key, prefix in approved.items():
            self.assertTrue(f'docs/december-{key}.webp?v={prefix}' in html, key)
        for path, version, width, height in images:
            data = (ROOT / path).read_bytes()
            if path.endswith('.svg'):
                data = data.replace(b'\r\n', b'\n')
                self.assertNotIn(b'<script', data.lower())
            else:
                with Image.open(ROOT / path) as image:
                    self.assertEqual(image.size, (int(width), int(height)))
                    image.verify()
            self.assertEqual(hashlib.sha256(data).hexdigest()[:16], version)


if __name__ == '__main__':
    unittest.main()
