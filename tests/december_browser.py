"""Exercise the exact static release files in Chromium, without a preview server."""
from pathlib import Path
import json
from urllib.parse import urlsplit, unquote
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT.parent / 'public-briefing-evidence'


def local_target(url):
    from urllib.request import url2pathname
    return Path(url2pathname(urlsplit(url).path))


def main():
    EVIDENCE.mkdir(exist_ok=True)
    base = ROOT.as_uri() + '/'
    results = []
    with sync_playwright() as p, p.chromium.launch() as browser:
        for width in (1440, 390):
            ctx = browser.new_context(viewport={'width': width, 'height': 900},
                                      has_touch=width == 390, is_mobile=width == 390)
            page = ctx.new_page()
            requests = []
            page.on('request', lambda request: requests.append(request.url))
            page.goto(base + 'index.html')
            assert page.locator('main > section').count() == 9
            page.locator('#contents summary').click()
            page.locator('#contents a[href="#ground-floor"]').click()
            assert page.url.endswith('#ground-floor')
            for image in page.locator('img').all():
                image.scroll_into_view_if_needed()
                image.evaluate('(i) => i.decode()')
                assert image.evaluate('(i) => i.naturalWidth > 0')
            assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
            assert not any('future-shrine.html' in url for url in requests)
            count = page.locator('img').count()
            assert count == 13
            for picture in page.locator('figure .picture').all():
                original = picture.locator('img').evaluate('i=>i.src')
                assert local_target(original).is_file()
                picture.click()
                large = page.locator('dialog[open] .stage img')
                large.evaluate('i=>i.decode()')
                assert large.evaluate('i=>i.src') == original
                page.locator('[data-zoom]').click()
                assert page.locator('.stage.large').count() == 1
                page.locator('[data-close]').click()
                page.wait_for_selector('dialog .stage img', state='detached')
            if width == 390:
                assert page.locator('td[data-label]').count() == 26
            assert local_target(page.locator('a[href$=".pdf"]').evaluate('a=>a.href')).is_file()
            links = page.locator('a').evaluate_all('(a) => a.map(x=>x.href)')
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=str(EVIDENCE / f'hub-{width}.png'), full_page=True)
            page.locator('a[href="docs/earlier-studies.html"]').click()
            assert page.locator('#guided-tours a').count() == 4
            assert page.locator('[data-plan]').count() == 4
            assert page.locator('#plan-help').is_visible()
            for image in page.locator('img').all():
                image.scroll_into_view_if_needed()
                image.evaluate('(i) => i.decode()')
            assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
            for anchor in page.locator('a').all():
                url = anchor.evaluate('(a) => a.href')
                if url.startswith(base):
                    path = local_target(url)
                    assert path.exists(), url
                    fragment = urlsplit(url).fragment
                    if fragment and path.suffix == '.html' and fragment != 'guided-tour':
                        assert f'id="{fragment}"' in path.read_text(encoding='utf-8'), url
            archive_count = page.locator('img').count()
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=str(EVIDENCE / f'archive-{width}.png'), full_page=True)
            page.get_by_role('link', name='Return to the current member briefing').click()
            assert ' '.join(page.locator('h1').inner_text().split()) == 'Could Vining Hall work for us?'
            results.append(dict(width=width, current_images=count, archive_images=archive_count,
                                current_links=len(links), overflow=False, automatic_3D=False))
            ctx.close()
    print(json.dumps(dict(base=base, results=results, screenshots=str(EVIDENCE)), indent=2))


if __name__ == '__main__':
    main()
