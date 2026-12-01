"""Playwright/Chromium acceptance for the actual offline viewer. Run from any directory."""
import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright, expect

ROOT = Path(os.environ.get('TOUR_SITE_ROOT', Path(__file__).resolve().parents[1])).resolve()


def launch(p):
    return p.chromium.launch(args=['--enable-unsafe-swiftshader', '--use-angle=swiftshader'])


def ready(page):
    page.wait_for_function('window.walkState?.().frames > 2', timeout=20000)


def links(page):
    page.goto((ROOT / 'index.html').as_uri())
    found = page.locator('#guided-tours a').evaluate_all('(a) => a.map(x => x.href)')
    assert len(found) == len(set(found)) == 4, f'Expected four distinct hub tours: {found}'
    return found


def state(page):
    return page.evaluate('walkState()')


def pose(page):
    s = state(page)
    return tuple(s[k] for k in ('x', 'z', 'yaw', 'pitch', 'upper'))


def progress(page, index):
    expect(page.locator('#tour-stop-name')).to_contain_text(f'{index} / 9', timeout=15000)
    return page.locator('#tour-stop-name').inner_text()


def full_tour(page, url):
    page.goto(url)
    ready(page)
    code = f"{'2' if state(page)['openHall'] else '1'}{'B' if state(page)['lamaMezz'] else 'A'}"
    assert not state(page)['fullShrine']
    expect(page.locator('#tour-configuration')).to_contain_text(code)
    expect(page.locator('#tour-condition')).to_contain_text('doors retained')
    progress(page, 1)
    page.evaluate('''() => {
      window.samples = [];
      function sample() {
        const {x,z,upper,canWalk} = walkState();
        if (document.querySelector('#tour-direction').textContent.startsWith('Moving'))
          samples.push({x,z,upper,clear:canWalk(x,z,upper)});
        requestAnimationFrame(sample);
      }
      requestAnimationFrame(sample);
    }''')
    start = pose(page)
    page.wait_for_function('walkState().x < 10.4', timeout=10000)
    assert pose(page)[4] == start[4] == 0
    for i in range(2, 10):
        name = progress(page, i)
        if i in [2, 3]:
            assert 'Cut to' not in page.locator('#tour-direction').inner_text()
        if i == 3:
            samples = page.evaluate('samples')
            assert all(s['clear'] and s['upper'] == 0 for s in samples)
            crossing = [s for s in samples if abs(s['z']) < .5]
            assert any(s['z'] > 0 for s in crossing) and any(s['z'] < 0 for s in crossing)
        if i == 7:
            expect(page.locator('#tour-direction')).to_contain_text('Roof cutaway (look only)')
            s = state(page)
            assert s['cutaway'] and s['level'] > 0
            if os.getenv('TOUR_EVIDENCE'):
                page.screenshot(path=Path(os.environ['TOUR_EVIDENCE']) / f'{code}-landing.png')
        if i == 8:
            assert state(page)['upper'] == 1 and ('Lama flat' in name) == code.endswith('B')
        if i == 9:
            assert state(page)['upper'] == 2 and ('Lama flat' in name) == code.endswith('A')
    if os.getenv('TOUR_EVIDENCE'):
        page.screenshot(path=Path(os.environ['TOUR_EVIDENCE']) / f'{code}-wing.png')
    expect(page.locator('#tour-player')).to_be_hidden(timeout=8000)
    print(f'{code}: all nine named stops reached automatically; both same-level legs continuous', flush=True)


def mobile_tour(browser):
    ctx = browser.new_context(offline=True, viewport={'width': 390, 'height': 844},
                              is_mobile=True, has_touch=True, reduced_motion='reduce')
    page = ctx.new_page()
    page.goto((ROOT / 'future-shrine.html').as_uri() + '?partition=open&window=yes')
    ready(page)
    page.locator('#mobile-menu').tap()
    page.locator('#tour-select').tap()
    expect(page.locator('#menu-sheet')).to_be_hidden()
    expect(page.get_by_role('dialog', name='Guided walkthroughs')).to_be_visible()
    page.get_by_role('button', name='Start 1A', exact=False).tap()
    progress(page, 1)
    s = state(page)
    assert not s['lamaMezz'] and s['fullShrine'] and s['newWindow'] and not s['closed']
    expect(page.locator('#tour-condition')).to_contain_text('alternative escape')
    expect(page.locator('#tour-direction')).to_contain_text('Reduced motion')
    expect(page.locator('#menu-sheet')).to_be_hidden()
    expect(page.locator('#tour-select-dialog')).to_be_hidden()
    assert page.locator('#view').bounding_box()['height'] > 350
    for selector in ['#tour-player', '.pad']:
        canvas = page.locator('#view').bounding_box()
        assert canvas['y'] + canvas['height'] <= page.locator(selector).bounding_box()['y'] + 1
    start = pose(page)
    page.locator('#tour-pause').tap()
    page.wait_for_timeout(3900)
    progress(page, 1)
    assert pose(page) == start
    page.locator('#tour-pause').tap()
    progress(page, 2)
    assert pose(page) != start
    page.locator('#tour-next').tap()
    progress(page, 3)
    if os.getenv('TOUR_EVIDENCE'):
        page.screenshot(path=Path(os.environ['TOUR_EVIDENCE']) / 'mobile-reduced.png')
    page.locator('#tour-stop').tap()
    expect(page.locator('#tour-player')).to_be_hidden()
    manual = pose(page)
    page.wait_for_timeout(3800)
    assert pose(page) == manual
    page.locator('#mobile-menu').tap()
    page.locator('#rear').tap()
    expect(page.locator('#menu-sheet')).to_be_hidden()
    page.set_viewport_size({'width': 667, 'height': 375})
    page.locator('#mobile-menu').tap()
    page.locator('#tour-select').tap()
    page.get_by_role('button', name='Start 1A', exact=False).tap()
    progress(page, 1)
    canvas = page.locator('#view').bounding_box()
    if os.getenv('TOUR_EVIDENCE'):
        page.screenshot(path=Path(os.environ['TOUR_EVIDENCE']) / 'landscape-reduced.png')
    assert canvas['height'] > 150, (canvas, page.locator('#tour-player').bounding_box(), page.locator('.pad').bounding_box())
    assert canvas['y'] + canvas['height'] <= page.locator('#tour-player').bounding_box()['y'] + 1
    page.touchscreen.tap(canvas['x'] + canvas['width'] / 2, canvas['y'] + canvas['height'] / 2)
    expect(page.locator('#tour-player')).to_be_hidden()
    print('Phone emulation: menu, chooser, independent shrine/window/partition, reduced-motion stops, pause/resume/next/stop and separated canvas', flush=True)
    ctx.close()


def desktop_takeover(page):
    page.goto((ROOT / 'future-shrine.html').as_uri() + '?ground=2&flat=mezz&shrine=retained')
    ready(page)
    page.locator('#tour-select').click()
    page.get_by_role('button', name='Start 2B', exact=False).click()
    page.wait_for_function('walkState().x < 10.35', timeout=10000)
    page.locator('#tour-pause').click()
    frozen = pose(page)
    page.wait_for_timeout(800)
    assert pose(page) == frozen
    page.locator('#tour-pause').click()
    page.wait_for_function('(x) => walkState().x < x - .1', arg=frozen[0])
    page.keyboard.down('ArrowRight')
    expect(page.locator('#tour-player')).to_be_hidden()
    page.wait_for_timeout(200)
    page.keyboard.up('ArrowRight')
    manual = pose(page)
    page.wait_for_timeout(500)
    assert pose(page) == manual
    page.reload()
    ready(page)
    expect(page.locator('#tour-player')).to_be_hidden()
    print('Desktop: paused and resumed during movement; keyboard took over; reload remained manual', flush=True)


def main():
    with sync_playwright() as p, launch(p) as browser:
        ctx = browser.new_context(offline=True, viewport={'width': 1280, 'height': 800})
        page = ctx.new_page()
        page.goto((ROOT / 'future-shrine.html').as_uri())
        ready(page)
        assert page.evaluate('walkState().fullShrine'), 'Manual default changed'
        expect(page.locator('#tour-player')).to_be_hidden()
        found = links(page)
        print('Four opt-in hub links; manual default preserved', flush=True)
        if '--smoke' not in sys.argv:
            for url in found:
                full_tour(page, url)
        desktop_takeover(page)
        mobile_tour(browser)


if __name__ == '__main__':
    main()
