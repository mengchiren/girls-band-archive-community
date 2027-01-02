"""P17 responsive layout, offline zero-external-requests and visual smoke checks."""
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
    pg = browser.new_page(viewport={'width': 1366, 'height': 840}, reduced_motion='reduce')
    pg.set_default_timeout(10000)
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
        pg.set_viewport_size({'width': width, 'height': 840})
        pg.evaluate('document.fonts.ready')
        assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, pg.url, 'overflow')
        bar = pg.locator('.bar')
        assert bar.evaluate('el => el.scrollWidth <= el.clientWidth + 1'), (width, 'bar overflow')

    def loaded(locator):
        locator.evaluate('e => e.decode()')
        assert locator.evaluate('e => e.naturalWidth > 0')

    # --- Home (3-block minimalist showcase, no P10-P15 codes) ---
    pg.goto(origin + '#/home')
    pg.locator('.showcase-grid').wait_for()
    expect(pg.locator('.showcase-card')).to_have_count(5)
    expect(pg.locator('.curated-card')).to_have_count(6)
    home_text = pg.locator('main').inner_text()
    for code in ('P10', 'P11', 'P12', 'P13', 'P14', 'P15'):
        assert code not in home_text, f'Internal code {code} leaked on homepage'
    for poster in pg.locator('.showcase-card img:visible').all():
        loaded(poster)
    for width in (320, 360, 390, 500, 540, 640, 641, 700, 768, 820, 955, 956, 1024, 1120, 1366, 1600):
        resize(width)
        if width in (320, 390, 768, 1024, 1366):
            shot(f'home-{width}')

    # Quick search on 320px
    resize(320)
    pg.locator('.quick .icon').click()
    expect(pg.locator('.quick input')).to_be_focused()
    pg.locator('.quick input').fill('高松灯')
    pg.locator('.quick .icon').click()
    expect(pg.locator('.results a').first).to_be_visible()

    # Credits dialog
    pg.goto(origin + '#/home')
    pg.get_by_role('button', name='配图出处').click()
    expect(pg.locator('.credits a')).to_have_count(6)
    pg.keyboard.press('Escape')

    # --- WorkHub ---
    pg.goto(origin + '#/work/btr')
    pg.locator('.hub-hero').wait_for()
    expect(pg.locator('.hub-hero h1')).to_have_text('孤独摇滚！')
    for width in (320, 390, 768, 1024, 1366):
        resize(width)
        if width in (390, 1366):
            shot(f'work-btr-{width}')

    # --- Full-bleed Tier 1 Person Stage ---
    pg.goto(origin + '#/person/BD-CHAR-0001')
    pg.locator('.profile.band-stage[data-skin="avemujica"]').wait_for()
    expect(pg.locator('.portrait-subbar .band-strip')).to_have_count(0)
    for width in (320, 390, 768, 1024, 1366):
        resize(width)
        if width in (390, 1366):
            shot(f'person-ave-{width}')

    # Also capture BTR full-bleed stage
    pg.goto(origin + '#/person/BTR-CHAR-0001')
    pg.locator('.profile.band-stage[data-skin="btr"]').wait_for()
    for width in (390, 1366):
        resize(width)
        shot(f'person-btr-{width}')

    # --- Reader with left work sidebar ---
    pg.goto(origin + '#/doc/DOC-000001')
    pg.locator('.markdown h1').wait_for()
    for width in (390, 1366):
        resize(width)
        shot(f'reader-{width}')

    # --- Music ---
    pg.goto(origin + '#/music?q=春日影')
    loaded(pg.locator('.track-glyph img').first)
    for width in (320, 390, 540, 640, 730, 731, 768, 956, 1024, 1366):
        resize(width)

    # --- People list ---
    pg.goto(origin + '#/people?world=KON')
    expect(pg.locator('.portrait-list a').first).to_contain_text('平泽唯')
    loaded(pg.locator('.portrait-list img').first)
    resize(390)
    shot('kon-390')

    # --- Studio workbench ---
    for view, selector in (('studio', '.output'), ('timeline', '.timeline'), ('graph', '.relation')):
        pg.goto(origin + '#/' + view)
        panel = pg.locator(selector)
        panel.wait_for()
        for width in (320, 390, 1366):
            resize(width)
            if width in (320, 390):
                assert panel.bounding_box()['width'] > width * 0.85, (width, view)
        if view == 'studio':
            resize(1366)
            shot('studio-1366')

    # --- Sepia & Dark theme spot check on Home ---
    pg.goto(origin + '#/home')
    pg.locator('.showcase-grid').wait_for()
    resize(1366)
    pg.locator('.theme-toggle').click()  # sepia
    shot('home-sepia-1366')
    pg.locator('.theme-toggle').click()  # dark
    shot('home-dark-1366')
    pg.locator('.theme-toggle').click()  # back to light

    assert not errors, errors
    pg.close()
    print('P17 responsive layouts, 3 themes, WorkHub, full-bleed stages, Reader, Studio and offline assets OK')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8765/')
    parser.add_argument('--shots', type=Path)
    args = parser.parse_args()
    if urlparse(args.url).hostname not in ('127.0.0.1', 'localhost'):
        raise SystemExit('Only local HTTP is supported.')
    verify_assets()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True)
        run(browser, args.url.rstrip('/') + '/', args.shots)
        browser.close()
