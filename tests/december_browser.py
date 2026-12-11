"""Actual-asset browser acceptance. Uses existing loopback preview; never starts a server."""
from pathlib import Path
import json
from urllib.request import urlopen
from urllib.parse import urlsplit, unquote
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT.parent / 'weekend-editor-evidence'


def local_target(url):
    path = urlsplit(url).path
    if url.startswith('file:'):
        return Path(unquote(path).lstrip('/'))
    return ROOT / unquote(path).lstrip('/')


def main():
    EVIDENCE.mkdir(exist_ok=True)
    base = 'http://127.0.0.1:41875/'
    try:
        with urlopen(base, timeout=3) as response:
            assert response.read() == (ROOT / 'index.html').read_bytes(), 'Preview serves a different index'
    except OSError:
        base = ROOT.as_uri() + '/'
        print('Port 41875 unavailable; using actual file URLs. No server started.', flush=True)
    results = []
    with sync_playwright() as p, p.chromium.launch() as browser:
        for width in (1440, 390):
            ctx = browser.new_context(viewport={'width': width, 'height': 900},
                                      has_touch=width == 390, is_mobile=width == 390)
            page = ctx.new_page()
            requests = []
            page.on('request', lambda request: requests.append(request.url))
            page.goto(base + 'index.html')
            page.locator('summary').click()
            for image in page.locator('img').all():
                image.scroll_into_view_if_needed()
                image.evaluate('(i) => i.decode()')
                assert image.evaluate('(i) => i.naturalWidth > 0')
            assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
            assert not any('future-shrine.html' in url for url in requests)
            count = page.locator('img').count()
            images = page.locator('img').evaluate_all('(a) => a.map(i => ({src:i.src, url:i.parentElement.href}))')
            for image in images:
                assert image['src'] == image['url'], 'Enlargement must open that exact drawing/image'
                target = ctx.new_page()
                target.goto(image['url'])
                target.wait_for_function('[...document.images].every(i=>i.complete && i.naturalWidth>0)')
                if base.startswith('http'):
                    assert ctx.request.get(image['url']).body() == local_target(image['url']).read_bytes()
                target.close()
            links = page.locator('a').evaluate_all('(a) => a.map(x=>x.href)')
            page.evaluate('window.scrollTo(0,0)')
            page.screenshot(path=str(EVIDENCE / f'weekend-hub-{width}.png'), full_page=True)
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
            page.screenshot(path=str(EVIDENCE / f'weekend-archive-{width}.png'), full_page=True)
            page.get_by_role('link', name='Return to the current member briefing').click()
            assert page.locator('h1').inner_text() == 'Could Vining Hall work for us?'
            results.append(dict(width=width, current_images=count, archive_images=archive_count,
                                current_links=len(links), overflow=False, automatic_3D=False))
            ctx.close()
    print(json.dumps(dict(base=base, results=results, screenshots=str(EVIDENCE)), indent=2))


if __name__ == '__main__':
    main()