"""Public December briefing regressions; no private source is needed to run."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DecemberHubTests(unittest.TestCase):
    def test_latest_plans_lead_and_do_not_jump_to_old_model(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        latest = html.split('id="latest-briefing"', 1)[1].split('id="earlier-studies"', 1)[0]
        self.assertIn('docs/december-ground.webp', latest)
        self.assertIn('docs/december-upper.webp', latest)
        self.assertNotIn('data-plan=', latest)
        self.assertIn('attached', latest)
        self.assertIn('private link', latest)
        for asset in ('ground', 'front', 'exterior'):
            target = f'docs/december-{asset}.webp?v=sketch-corner-3'
            self.assertIn(f'href="{target}"', latest)
            self.assertIn(f'src="{target}"', latest)
        self.assertNotIn('actual December drawing', latest)
        self.assertIn('sketch-led', latest)
        self.assertIn('separate retreat studio', latest)
        self.assertLess(html.index('docs/december-ground.webp'), html.index('id="guided-tours"'))


    def test_private_pdf_and_superseded_page_are_not_public(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        self.assertFalse(list(ROOT.rglob('*.pdf')))
        for forbidden in ('etloe-road-briefing.pdf', '£', '350,000', '200,000', '550,000', 'letting part', 'rented to the sangha'):
            self.assertNotIn(forbidden, html)
        self.assertNotIn('current exterior proposal', html)

    def test_viewer_is_labelled_as_earlier_study(self):
        html = (ROOT / 'future-shrine.html').read_text(encoding='utf-8')
        self.assertIn('<h1>Earlier-study walkthrough</h1>', html)
        self.assertIn('not an exact model of the December', html)
        self.assertNotIn('Current shrine proposal', html)

    def test_images_exist_and_have_real_dimensions(self):
        import re
        from PIL import Image
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        images = re.findall(r'<img[^>]+src="(docs/december-[^"]+)"[^>]+width="(\d+)" height="(\d+)"', html)
        self.assertEqual(len(images), 8)
        for path, width, height in images:
            with Image.open(ROOT / path.split("?", 1)[0]) as image:
                self.assertEqual(image.size, (int(width), int(height)))
                image.verify()


if __name__ == '__main__':
    unittest.main()
