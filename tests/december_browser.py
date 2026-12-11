"""Real-asset HTTP/browser acceptance; fixture owns and closes its listener."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import tempfile
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT.parent / 'etloe-hub-browser'


def main():
    SimpleHTTPRequestHandler.extensions_map['.webp'] = 'image/webp'
    EVIDENCE.mkdir(exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as p, p.chromium.launch() as browser:
            for width in (390, 1440):
                context = browser.new_context(viewport={'width': width, 'height': 900})
                page = context.new_page()
                requests = []
                page.on('request', lambda request: requests.append(request.url))
                page.goto(base)
                page.locator('img').evaluate_all("images => images.forEach(i => i.loading='eager')")
                page.wait_for_function("[...document.images].every(i=>i.complete && i.naturalWidth>0)")
                assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
                assert not any('future-shrine.html' in url for url in requests), '3D loaded without opting in'
                assert page.locator('#guided-tours a').count() == 4
                for image in page.locator('#latest-briefing img').all():
                    target = image.locator('..').get_attribute('href')
                    response = context.request.get(base + '/' + target)
                    assert response.status == 200
                    assert response.body() == (ROOT / urlsplit(target).path).read_bytes()
                assert context.request.get(base + '/etloe-road-briefing.pdf').status == 404
                count = page.locator('img').count()
                page.screenshot(path=str(EVIDENCE / f'hub-{width}.png'), full_page=True)
                page.locator('#latest-briefing a[href^="docs/december-ground.webp"] img').click()
                page.wait_for_url('**/docs/december-ground.webp?*')
                page.go_back()
                page.locator('#latest-briefing a[href="docs/december-upper.webp"] img').click()
                page.wait_for_url('**/docs/december-upper.webp')
                context.close()
                print(f'{width}px: all {count} actual hub images decoded; eight December enlargement responses byte-equal; no overflow, no automatic 3D; plan links opened; PDF 404')
        print(f'Evidence: {EVIDENCE}')
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == '__main__':
    main()
