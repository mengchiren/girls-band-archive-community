"""P17 interactive smoke tests against local server (all external requests aborted)."""
from playwright.sync_api import sync_playwright, expect
from pathlib import Path
from urllib.parse import urlparse
import argparse
import re


def check(browser, url, width, captures):
    pg = browser.new_page(viewport={'width': width, 'height': 840})
    pg.set_default_timeout(10000)
    errors, external, bad = [], [], []

    def guard(route):
        if route.request.url.startswith(url):
            route.continue_()
        else:
            external.append(route.request.url)
            route.abort()

    pg.route('**/*', guard)
    pg.on('pageerror', lambda exc: errors.append(str(exc)))
    pg.on('response', lambda r: bad.append((r.url, r.status)) if r.status >= 400 else None)

    def shot(name):
        assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth'), (width, name, 'overflow')
        if captures:
            captures.mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=captures / f'{width}-{name}.png')

    def page(href, selector):
        pg.goto(url + '#/' + href)
        try:
            pg.locator(selector).first.wait_for()
        except Exception:
            print(pg.url, pg.locator('main').inner_text()[:280], bad, errors)
            raise

    # 1. Home & navigation to WorkHub
    page('home', '.showcase-grid')
    expect(pg.locator('.showcase-card')).to_have_count(5)
    expect(pg.locator('.curated-card')).to_have_count(6)
    shot('home')

    # 2. Legacy route compat: #/timeline -> Studio timeline
    page('timeline?songs=BD-SONG-0001&person=BD-CHAR-0001&order=story', '.studio-shell .timeline')
    expect(pg.locator('.event')).to_have_count(3)
    pg.locator('[aria-label="场景身份"]').select_option('audience')
    expect(pg.locator('.event')).to_have_count(1)
    pg.locator('.event-title').click()
    expect(pg.locator('.event-body')).to_contain_text('目击')
    shot('timeline')
    pg.locator('.event-body .proof a').first.click()
    pg.locator('.reading-here').wait_for()
    assert pg.evaluate('scrollY>500')

    # 3. Reader: left work directory sidebar & audit mode toggle
    audit_btn = pg.locator('.audit-toggle')
    expect(audit_btn).to_have_attribute('aria-pressed', 'false')
    audit_btn.click()
    expect(audit_btn).to_have_attribute('aria-pressed', 'true')
    expect(pg.locator('.reading.is-audit-mode')).to_have_count(1)
    audit_btn.click()
    expect(audit_btn).to_have_attribute('aria-pressed', 'false')
    if width >= 1200:
        expect(pg.locator('.work-sidebar')).to_be_visible()
    else:
        pg.locator('.work-toc-toggle').click()
        expect(pg.locator('.work-sidebar.open')).to_be_visible()
        pg.locator('.work-toc-close').click()
    shot('reader')

    # 4. Global search (Ctrl+K) routes to Studio full-text search
    for query in ('豊川祥子', '丰川祥子', 'Oblivionis'):
        pg.keyboard.press('Control+k')
        pg.locator('.quick input').fill(query)
        pg.keyboard.press('Enter')
        pg.locator('.studio-shell').wait_for()
        expect(pg.locator('.chips a').first).to_contain_text('丰川祥子')
        pg.locator('.results a').first.wait_for()
        pg.locator('.results a').first.click()
        pg.locator('.markdown h1').wait_for()
        assert '/doc/DOC-000001' in pg.url, pg.url
        if pg.url.endswith('/DOC-000001'):
            expect(pg.locator('.markdown h1').first).to_contain_text('丰川祥子')
        else:
            pg.locator('.reading-here').wait_for()

    # 5. People list & Tier 1 Person detail (no duplicate BandStrip, tabbed lower section)
    page('people', '.person-list')
    pg.locator('[aria-label="搜索人物"]').fill('Oblivionis')
    expect(pg.locator('.person-list a')).to_have_count(1)
    pg.locator('.person-list a').click()
    expect(pg.locator('.profile h1')).to_have_text('丰川祥子')
    expect(pg.locator('.profile a[href*="/doc/"]')).to_have_count(3)
    expect(pg.locator('.portrait-subbar .band-strip')).to_have_count(0)
    expect(pg.locator('.person-tabs [role="tab"]')).to_have_count(4)
    pg.get_by_role('tab', name=re.compile('出场场景')).click()
    expect(pg.locator('.linked-events a').first).to_be_visible()
    pg.get_by_role('tab', name=re.compile('人物关系')).click()
    expect(pg.locator('.relation-card').first).to_be_visible()
    pg.get_by_role('tab', name=re.compile('人物档案')).click()
    shot('person')

    # 6. Studio Graph, Sources, Issues, Context
    page('graph?person=BD-CHAR-0001', '.studio-shell .map')
    pg.locator('.node rect').nth(2).click()
    expect(pg.locator('.relation .title-row').first).to_contain_text(pg.locator('.node text').nth(2).text_content())
    shot('graph')

    page('sources', '.studio-shell .statement')
    pg.get_by_text('外部引用', exact=True).click()
    pg.locator('.ext').first.wait_for()
    pg.locator('.field input').fill('导演')
    expect(pg.locator('.statement').first).to_contain_text('导演')

    page('issues', '.studio-shell .statement')
    pg.locator('.field input').fill('导演访谈')
    expect(pg.locator('.statement').first).to_contain_text('导演访谈')
    shot('issues')

    page('context', '.studio-shell .form')
    form = pg.locator('.form select')
    expect(form.nth(0)).to_have_value('BD-TV')
    assert '妹妹' not in form.nth(1).text_content()
    form.nth(2).select_option('BD-UNIT-0001')
    form.nth(1).select_option('BD-CHAR-0005')
    expect(pg.locator('.output')).to_contain_text('祥子在五人演奏')
    assert '妹妹' not in form.nth(1).text_content()
    form.nth(1).select_option('BD-CHAR-0008')
    expect(pg.locator('.output')).to_contain_text('电话')
    expect(pg.locator('.output')).not_to_contain_text('乐奈先起奏')
    shot('context')

    form.nth(0).select_option('BD-GAME')
    form.nth(2).select_option('BD-UNIT-0801')
    expect(form.nth(2)).to_have_value('BD-UNIT-0801')
    pg.get_by_text('读者视角', exact=True).click()
    form.nth(4).select_option('all')
    expect(pg.locator('.output')).to_contain_text('不代表')
    expect(pg.locator('.output')).not_to_contain_text('正在检索')

    # Studio docs search with search params stays in Studio
    page('works?q=平泽唯', '.studio-shell .results a')
    pg.locator('.controls select').first.select_option('01_轻音少女')
    expect(pg.locator('.results a').first).to_contain_text('平泽唯')

    # 7. WorkHub (legacy #/works?folder=... seamlessly opens WorkHub)
    check_workhub_btr(pg, page, shot)

    # 8. Writing expansion & cross-media spoiler boundaries
    check_writing_expansion(pg, page, shot, url)

    if width < 956:
        pg.locator('.burger').click()
        pg.locator('nav a').first.click()
        pg.locator('.showcase-grid').wait_for()

    assert not any([errors, external, bad]), [errors, external, bad]
    print(width, 'OK · P17 WorkHub, Reader sidebar/audit toggle, Studio, Person tabs, anti-spoiler and legacy routes')
    pg.close()


def check_workhub_btr(pg, page, shot):
    folder = '05_孤独摇滚_BTR'
    page('home', '.showcase-grid')
    pg.locator('.showcase-card').filter(has_text='孤独摇滚！').click()
    expect(pg.locator('.hub-hero h1')).to_have_text('孤独摇滚！')
    assert '/work/btr' in pg.url, pg.url
    shot('workhub-btr')

    # Check 4 tabs
    pg.get_by_role('tab', name=re.compile('人物')).click()
    expect(pg.locator('.portrait-list a').first).to_be_visible()
    pg.get_by_role('tab', name=re.compile('曲库')).click()
    expect(pg.locator('.hub-music-row').first).to_be_visible()
    pg.get_by_role('tab', name=re.compile('剧情与专题')).click()
    expect(pg.locator('.hub-doc-section').first).to_be_visible()
    shot('workhub-btr-docs')

    # Legacy #/works?folder=05_孤独摇滚_BTR opens WorkHub directly
    page(f'works?folder={folder}', '.workhub')
    expect(pg.locator('.hub-hero h1')).to_have_text('孤独摇滚！')

    # Open index doc -> Episode 1
    pg.get_by_role('link', name=re.compile('作品索引')).first.click()
    expect(pg.locator('.markdown h1')).to_contain_text('作品索引')
    pg.locator('.markdown').get_by_role('link', name='第 1 话', exact=True).first.click()
    expect(pg.locator('.markdown h1')).to_contain_text('転がるぼっち')
    expect(pg.locator('.reading-here')).to_be_visible()

    # Check BTR Person detail & lower tabs
    page('people?world=BTR', '.person-list')
    pg.get_by_role('searchbox', name='搜索人物').fill('guitarhero')
    expect(pg.locator('.person-list a')).to_have_count(1)
    pg.locator('.person-list a').click()
    expect(pg.locator('.profile h1')).to_have_text('后藤一里')
    expect(pg.get_by_role('link', name='阅读主档').first).to_be_visible()
    shot('btr-person')

    # BTR anti-spoiler checks inside Studio
    page('context?track=BTR-TV', '.studio-shell .form')
    track = pg.get_by_label(re.compile('^作品与媒介'))
    person = pg.get_by_label(re.compile('^人物'))
    unit = pg.get_by_label(re.compile('^观看进度'))
    out = pg.locator('.output')
    expect(track).to_have_value('BTR-TV')
    person.select_option('BTR-CHAR-0002')
    unit.select_option('BTR-UNIT-0007')
    expect(out).to_contain_text('晴天娃娃')
    expect(out).not_to_contain_text('guitarhero')
    unit.select_option('BTR-UNIT-0008')
    expect(out).to_contain_text('网络吉他视频投稿者 guitarhero 是后藤一里')
    pg.get_by_label('故事时点').select_option('BTR-EVT-0040')
    expect(out).to_contain_text('第二曲《あのバンド》')
    expect(out).not_to_contain_text('guitarhero')

    track.select_option('BTR-MANGA')
    person.select_option('BTR-CHAR-0001')
    expect(unit).to_have_value('BTR-UNIT-1001')
    expect(out).to_contain_text('纽带乐队接纳了一里')
    expect(out).not_to_contain_text('晴天娃娃')

    track.select_option('BTR-SPIN')
    person.select_option('BTR-CHAR-0007')
    expect(unit).to_have_value('BTR-UNIT-1101')
    pg.get_by_role('button', name='读者视角').click()
    expect(out).to_contain_text('外传第一话')
    expect(out).not_to_contain_text('SICK HACK 的组团往事')
    unit.select_option('BTR-UNIT-1104')
    expect(out).to_contain_text('SICK HACK 的组团往事')

    track.select_option('BTR-FILM')
    person.select_option('BTR-CHAR-0002')
    pg.get_by_role('button', name='人物所知').click()
    unit.select_option('BTR-UNIT-2002')
    expect(out).to_contain_text('第一首《ギターと孤独と蒼い惑星》失稳')
    expect(out).not_to_contain_text('ドッペルゲンガー')
    unit.select_option('BTR-UNIT-2004')
    expect(out).to_contain_text('ドッペルゲンガー')
    expect(out).not_to_contain_text('晴天娃娃')


def check_writing_expansion(pg, page, shot, url):
    catalog = pg.request.get(url + 'api/library').json()
    docs = {d['path']: d['id'] for d in catalog['documents']}
    works = {w['id']: w for w in catalog['works']}
    units_by_track = {}
    for u in catalog['units']:
        units_by_track.setdefault(works[u['work']]['track'], set()).add(u['id'])
    people = {p['name']: p['id'] for p in catalog['entities'] if '-CHAR-' in p['id']}

    page('home', '.showcase-grid')
    pg.get_by_role('link', name=re.compile('跨作品关联')).click()
    expect(pg.locator('.hub-hero h1')).to_have_text('跨作品关联')
    pg.get_by_role('link', name=re.compile('少女乐队写作总导航')).first.click()
    expect(pg.locator('.markdown h1')).to_have_text('少女乐队写作总导航')
    pg.get_by_role('link', name='邦多利逐团索引').first.click()
    expect(pg.locator('.markdown h1')).to_contain_text('写作')
    for path in [
        '01_十人与旧团/00_十人与旧团.md',
        '02_前三季与三团/00_前三季与三团.md',
        '03_四团与手游/00_四团与手游.md',
        '04_梦限大与新企划/00_梦限大与新企划.md',
        '05_Our_Notes/00_Our_Notes.md',
    ]:
        doc = docs['BanG Dream!/11_乐队写作资料/' + path]
        expect(pg.locator('.markdown a[href="#/doc/' + doc + '"]').first).to_be_visible()

    page('timeline', '.studio-shell .timeline')
    work_select = pg.get_by_role('combobox', name='作品', exact=True)
    registered = work_select.locator('option').evaluate_all(
        '(rows)=>Object.fromEntries(rows.filter(o=>o.value).map(o=>[o.value,!o.disabled]))'
    )
    works_with_units = {u['work'] for u in catalog['units']}
    assert registered == {work: work in works_with_units for work in works}

    page('context', '.studio-shell .form')
    track = pg.get_by_role('combobox', name='作品与媒介')
    unit = pg.get_by_role('combobox', name='观看进度')
    person = pg.locator('.form').get_by_role('combobox', name='人物', exact=True)
    at = pg.get_by_role('combobox', name='故事时点')
    out = pg.locator('.output')
    choices = track.locator('option').evaluate_all('(rows)=>Object.fromEntries(rows.map(o=>[o.value,o.textContent]))')
    assert set(choices) == set(units_by_track)
    assert len(set(choices.values())) == len(choices), choices

    track.select_option('KON-FILM')
    person.select_option(people['平泽唯'])
    unit.select_option('KON-UNIT-1049')
    at.select_option('KON-EVT-1171')
    expect(out).to_contain_text('按平常的方式写')
    person.select_option(people['中野梓'])
    expect(out).to_contain_text('无法确认用途')
    expect(out).not_to_contain_text('按平常的方式写')

    track.select_option('BD-NOTES')
    for uid, gid, who, title in [
        ('BD-UNIT-5101', 'BD-EVT-5101', '汐见萤', 'millsage'),
        ('BD-UNIT-5201', 'BD-EVT-5201', '马桥心玖', '家团'),
        ('BD-UNIT-5001', 'BD-EVT-5001', '千早爱音', 'MyGO续篇'),
        ('BD-UNIT-5011', 'BD-EVT-5011', '丰川祥子', 'Ave续篇'),
        ('BD-UNIT-5021', 'BD-EVT-5021', '峰月律', '梦限大续篇'),
    ]:
        unit.select_option(uid)
        person.select_option(people[who])
        expect(unit.locator('option:checked')).to_contain_text(title)
        at.select_option(gid)
        expect(out).not_to_contain_text('故事时点超出')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8765/')
    parser.add_argument('--shots', type=Path)
    parser.add_argument('--widths', nargs='+', type=int, default=[1366, 390])
    args = parser.parse_args()
    if urlparse(args.url).hostname not in ('127.0.0.1', 'localhost'):
        raise SystemExit('Only local HTTP is supported.')
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True)
        for w in args.widths:
            check(browser, args.url.rstrip('/') + '/', w, args.shots)
        browser.close()
