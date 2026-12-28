"""Exercise the local cover art, responsive layout and discovery links in Edge."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


def verify_assets():
    root = Path(__file__).resolve().parents[1]
    versions = json.loads((root / 'src/sleeves.json').read_text(encoding='utf8'))
    releases = json.loads((root / 'sleeve-sources.json').read_text(encoding='utf8'))
    assert set(versions.values()) == set(releases)
    for release, source in releases.items():
        assert release.isdigit() and source['artworkUrl100'].startswith('https://')
        original = root / 'src/public/assets/sleeves' / (release + '.jpg')
        published = root / 'assets/sleeves' / original.name
        assert original.read_bytes() == published.read_bytes(), release
    print(f'{len(versions)} music versions, {len(releases)} local sleeve images')


def run(browser, origin, shots):
    pg = browser.new_page(viewport={'width':1366, 'height':840}, reduced_motion='reduce')
    pg.set_default_timeout(8000)
    errors = []

    def local_only(route):
        if route.request.url.startswith(origin):
            route.continue_()
        else:
            errors.append(route.request.url)
            route.abort()
    pg.route('**/*', local_only)
    pg.on('response', lambda r: errors.append((r.status, r.url)) if r.status >= 400 else None)
    pg.on('pageerror', lambda exc: errors.append(str(exc)))

    def shot(name):
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=shots / (name + '.png'), animations='disabled')

    def resize(width):
        pg.set_viewport_size({'width':width, 'height':840})
        pg.evaluate('document.fonts.ready')
        assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, pg.url)
        assert pg.evaluate('document.querySelector(".bar").scrollWidth <= document.querySelector(".bar").clientWidth + 1'), width

    def loaded(locator):
        locator.evaluate('e=>e.decode()')
        assert locator.evaluate('e=>e.naturalWidth>0')

    pg.goto(origin + '#/home')
    pg.locator('.feature-photo').wait_for()
    for poster in pg.locator('.cardgrid img:visible').all():
        loaded(poster)
    for width in (320,360,390,500,540,640,641,700,768,820,955,956,1024,1120,1366,1600):
        resize(width)
        expect(pg.locator('.writing-entry')).to_be_in_viewport()
        expect(pg.locator('.cardgrid a:visible')).to_have_count(6 if width <= 700 else 5)
        assert pg.locator('.spine:visible').evaluate_all('(es)=>es.every(e=>e.scrollWidth<=e.clientWidth+1)'), width
        if width in (320,390,768,1024,1366):
            shot(f'home-{width}')
    resize(320)
    pg.locator('.quick .icon').click()
    expect(pg.locator('.quick input')).to_be_focused()
    pg.locator('.quick input').fill('高松灯')
    pg.locator('.quick .icon').click()
    expect(pg.locator('.results a').first).to_be_visible()
    pg.goto(origin + '#/home')
    pg.get_by_role('button', name='配图出处').click()
    expect(pg.locator('.credits a')).to_have_count(6)
    pg.keyboard.press('Escape')
    pg.evaluate('window.scrollTo(0,0)')
    resize(1366)
    for index in range(4):
        loaded(pg.locator('.feature-photo'))
        song = pg.locator('.listen-link').get_attribute('href')
        pg.locator('.listen-link').click()
        expect(pg.locator('.music-row').first).to_be_visible()
        expect(pg.locator('.track-action.listen').first).to_be_visible()
        assert pg.url.endswith(song)
        pg.goto(origin + '#/home')
        pg.locator('.feature').wait_for()
        pg.locator('.feature-marks button').nth((index + 1) % 4).click()
    pg.goto(origin + '#/music?q=春日影')
    loaded(pg.locator('.track-glyph img').first)
    for width in (320,390,540,640,730,731,768,956,1024,1366):
        resize(width)
    pg.goto(origin + '#/people?world=KON')
    expect(pg.locator('.portrait-list a').first).to_contain_text('平泽唯')
    loaded(pg.locator('.portrait-list img').first)
    resize(390)
    shot('kon-390')
    for view, selector in (('context','.output'),('graph','.relation')):
        pg.goto(origin + '#/' + view)
        panel = pg.locator(selector)
        panel.wait_for()
        for width in (320,390):
            resize(width)
            assert panel.bounding_box()['width'] > width * 0.85, (width,view)
    assert not errors, errors
    pg.close()
    print('Responsive layouts, featured songs, static portraits and offline assets OK')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8765/')
    parser.add_argument('--shots', type=Path)
    args = parser.parse_args()
    if urlparse(args.url).hostname not in ('127.0.0.1','localhost'):
        raise SystemExit('Only local HTTP is supported.')
    verify_assets()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge',headless=True)
        run(browser, args.url.rstrip('/') + '/', args.shots)
        browser.close()
