"""P17 browser test for persistent MiniPlayer, music library and portrait gallery."""
import argparse
import io
from pathlib import Path
import re
from urllib.parse import urlparse
import wave

from playwright.sync_api import expect, sync_playwright


def silent_preview():
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as wav:
        wav.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
        wav.writeframes(bytes(8000 * 2 * 9))
    return buffer.getvalue()


def check(browser, url, width, shots):
    context = browser.new_context(viewport={'width': width, 'height': 840})
    page = context.new_page()
    page.set_default_timeout(10000)
    local = urlparse(url).netloc
    visits, unexpected, errors, bad, previews = [], [], [], [], []
    preview_mode = None
    failed_previews = 0
    link = None
    preview_bytes = silent_preview()

    def guard(route):
        nonlocal failed_previews
        target = route.request.url
        parsed = urlparse(target)
        visits.append(target)
        if parsed.netloc == local:
            route.continue_()
        elif (preview_mode and parsed.hostname == 'audio-ssl.itunes.apple.com' and
              route.request.resource_type == 'media' and '/AudioPreview' in parsed.path):
            previews.append(target)
            if preview_mode == 'fail' or failed_previews:
                failed_previews = max(0, failed_previews - 1)
                route.abort()
            else:
                route.fulfill(status=200, content_type='audio/wav', body=preview_bytes)
        elif link and target == link:
            route.fulfill(status=200, content_type='text/html; charset=utf-8', body='<title>来源验证替身</title>')
        else:
            unexpected.append(target)
            route.abort()

    context.route('**/*', guard)
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response', lambda r: bad.append((r.url, r.status)) if r.status >= 400 else None)
    page.add_init_script("""
      window.smokeAudio = [];
      const BrowserAudio = Audio;
      window.Audio = function(...args) {
        const audio = new BrowserAudio(...args);
        audio.muted = true;
        window.smokeAudio.push(audio);
        audio.addEventListener('error', () => {
          if (!window.stopPreviewOnError) return;
          window.stopPreviewOnError = false;
          setTimeout(() => document.querySelector('.preview-controls button:last-child')?.click(), 0);
        });
        return audio;
      };
    """)

    def shot(name):
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, name, 'overflow')
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=shots / f'{width}-{name}.png', animations='disabled')

    def verify_popup(anchor):
        nonlocal link
        link = anchor.get_attribute('href')
        assert link.startswith('https://'), link
        with page.expect_popup() as opened:
            anchor.click()
        popup = opened.value
        expect(popup).to_have_title('来源验证替身')
        popup.close()
        link = None

    home = page.goto(url + '#/home')
    assert "media-src 'self' https://audio-ssl.itunes.apple.com" in home.headers['content-security-policy']
    page.locator('.showcase-grid').wait_for()
    assert not any('/api/music' in target or '/api/portraits' in target for target in visits)
    shot('home')

    if width < 956:
        page.get_by_role('button', name='导航菜单').click()
    page.get_by_role('navigation', name='主菜单').get_by_role('link', name='曲库', exact=True).click()
    rows = page.locator('.music-row')
    rows.first.wait_for()
    assert len([target for target in visits if target.endswith('/api/music')]) == 1
    assert not any('/api/portraits' in target for target in visits)
    expect(rows).to_have_count(18)

    song_filter = page.get_by_role('searchbox', name='搜索曲库')
    song_filter.fill('春日影')
    expect(rows.first.locator('.track-version')).to_have_text('MyGO!!!!! 乐队版')
    assert page.evaluate('smokeAudio.length') == 0, '未点击试听就出现了播放器'

    preview_mode = 'ok'
    first = rows.first.get_by_role('button', name=re.compile('^试听 春日影'))
    first.focus()
    page.keyboard.press('Enter')
    player = page.get_by_role('complementary', name='官方短试听播放器')
    expect(player).to_contain_text('播放中')
    expect(player.locator('progress')).to_have_attribute('value', re.compile(r'^(?:0\.[1-9]|[1-9])'))
    shot('music-preview')

    # Pause & resume
    player.get_by_role('button', name='暂停').click()
    expect(player).to_contain_text('已暂停')
    player.get_by_role('button', name='继续').click()
    expect(player).to_contain_text('播放中')

    # Retry once on transient failure
    player.get_by_role('button', name='停止').click()
    expect(player).to_have_count(0)

    before = len(previews)
    failed_previews = 1
    first.click()
    expect(player).to_contain_text('播放中')
    assert len(previews) == before + 2, '起播失败应仅重试一次'
    player.get_by_role('button', name='停止').click()

    before = len(previews)
    failed_previews = 1
    page.evaluate('window.stopPreviewOnError = true')
    first.click()
    expect(player).to_have_count(0)
    page.wait_for_timeout(600)
    assert len(previews) == before + 1, '停止后不应继续重试试听'

    before = len(previews)
    preview_mode = 'fail'
    first.click()
    expect(player).to_contain_text('短试听暂不可用')
    assert len(previews) == before + 2, '网络持续失败应收敛到错误提示'
    preview_mode = 'ok'
    player.get_by_role('button', name='重试').click()
    expect(player).to_contain_text('播放中')

    # --- P17 KEY TEST: Navigate to People while playing — MiniPlayer MUST persist! ---
    if width < 956:
        page.get_by_role('button', name='导航菜单').click()
    page.get_by_role('navigation', name='主菜单').get_by_role('link', name='人物', exact=True).click()
    expect(page.locator('.portrait-list a').first).to_be_visible()
    expect(player).to_contain_text('播放中')
    assert not page.evaluate('smokeAudio.at(-1).paused'), '切页后试听不应中断'
    shot('people-playing')

    # Now stop explicitly before portrait checks
    player.get_by_role('button', name='停止').click()
    expect(player).to_have_count(0)

    # Portrait gallery checks
    gallery_api = page.request.get(url + 'api/portraits')
    assert gallery_api.ok, gallery_api.text()
    portraits = gallery_api.json()
    test = next(p for p in portraits if p['name'] == '丰川祥子')
    no_image = next(p for p in portraits if not p['images'] and p['note'])
    collage = next(p for p in portraits if p['images'] and p['images'][0]['kind'] == '合照' and p['images'][0]['note'])

    # Expand filters panel in P17 People list
    page.get_by_role('button', name='筛选').click()
    expect(page.get_by_role('combobox', name='图片情况')).to_be_enabled()
    cards = page.locator('.portrait-list a')
    expect(cards).to_have_count(24)

    people_filter = page.get_by_role('searchbox', name='搜索人物')
    people_filter.fill('Oblivionis')
    expect(cards).to_have_count(1)
    cards.first.click()
    expect(page.locator('.profile h1')).to_have_text(test['name'])
    expect(page.locator('.portrait-credit')).to_contain_text('官方')
    shot('portrait')

    # Gallery modal MUST open at images[0] and ArrowRight -> images[1]
    opener = page.get_by_role('button', name='打开人物图鉴')
    opener.focus()
    page.keyboard.press('Enter')
    dialog = page.get_by_role('dialog', name=re.compile('丰川祥子'))
    expect(dialog).to_be_visible()
    first_src = dialog.locator('img').get_attribute('src')
    page.keyboard.press('ArrowRight')
    expect(dialog.locator('img')).not_to_have_attribute('src', first_src)
    original_path = re.escape(test['images'][1]['src'])
    expect(dialog.get_by_role('link', name='打开原图')).to_have_attribute('href', re.compile(r'^\.?' + original_path + '$'))
    shot('portrait-gallery')
    verify_popup(dialog.get_by_role('link', name='官方来源'))
    page.keyboard.press('Escape')
    expect(dialog).not_to_be_visible()
    expect(opener).to_be_focused()

    # Return to list & missing image check
    page.get_by_role('link', name='人物图鉴').first.click()
    expect(people_filter).to_have_value('Oblivionis')
    page.get_by_role('button', name='筛选').click()
    page.get_by_role('combobox', name='图片情况').select_option('missing')
    people_filter.fill(no_image['name'])
    expect(cards.first.locator('.portrait-fallback')).to_have_text('暂无图片')
    cards.first.click()
    expect(page.get_by_role('region', name='图片缺失说明')).to_contain_text(no_image['note'])
    shot('portrait-missing')

    page.goto(url + '#/person/' + collage['id'])
    expect(page.locator('.portrait-credit')).to_contain_text('合照')
    expect(page.locator('.portrait-note').first).to_have_text(collage['images'][0]['note'])

    assert not unexpected and not errors and not bad, (unexpected, errors, bad)
    print(f'{width} OK · P17 persistent MiniPlayer, music, sources, portraits, zero overflow or external requests')
    context.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8765/')
    parser.add_argument('--shots', type=Path)
    parser.add_argument('--widths', type=int, nargs='+', default=[1366, 390, 320])
    args = parser.parse_args()
    if urlparse(args.url).hostname not in ('127.0.0.1', 'localhost'):
        raise SystemExit('Only local HTTP is supported.')
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel='msedge', headless=True)
        for width in args.widths:
            check(browser, args.url.rstrip('/') + '/', width, args.shots)
        browser.close()
