"""在已启动的本机服务上验证真实交互，所有非本站请求一律拦截。"""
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
    pg.route('**/*',guard)
    pg.on('pageerror', lambda exc:errors.append(str(exc)))
    pg.on('response',lambda r:bad.append((r.url,r.status)) if r.status>=400 else None)
    def shot(name):
        assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),(width,name,'overflow')
        if captures:
            captures.mkdir(parents=True,exist_ok=True)
            pg.screenshot(path=captures/f'{width}-{name}.png')
    def page(href, selector):
        pg.goto(url+'#/'+href)
        try:
            pg.locator(selector).first.wait_for()
        except Exception:
            print(pg.url,pg.locator('main').inner_text()[:280],bad,errors)
            raise
    page('home','.feature')
    shot('home')
    pg.locator('[aria-label="下一个专题"]').click()
    expect(pg.locator('h1')).to_contain_text('秘密')
    pg.locator('[aria-label="上一个专题"]').click()
    pg.locator('.feature .btn').click()
    expect(pg.locator('.event')).to_have_count(3)
    pg.locator('[aria-label="人物"]').select_option('BD-CHAR-0001')
    pg.locator('[aria-label="场景身份"]').select_option('audience')
    expect(pg.locator('.event')).to_have_count(1)
    pg.locator('.event-title').click()
    expect(pg.locator('.event-body')).to_contain_text('目击')
    shot('timeline')
    pg.locator('.event-body .proof a').first.click()
    pg.locator('.reading-here').wait_for()
    assert pg.evaluate("scrollY>500")
    shot('reader')
    for query in ('豊川祥子','丰川祥子','Oblivionis'):
        pg.keyboard.press('Control+k')
        pg.locator('.quick input').fill(query)
        pg.keyboard.press('Enter')
        expect(pg.locator('.chips a').first).to_contain_text('丰川祥子')
        pg.locator('.results a').first.wait_for()
        pg.locator('.results a').first.click()
        pg.locator('.markdown h1').wait_for()
        assert '/doc/DOC-000001' in pg.url,pg.url
        if pg.url.endswith('/DOC-000001'): expect(pg.locator('.markdown h1').first).to_contain_text('丰川祥子')
        else: pg.locator('.reading-here').wait_for()
    page('people','.person-list')
    pg.locator('[aria-label="搜索人物"]').fill('Oblivionis')
    expect(pg.locator('.person-list a')).to_have_count(1)
    pg.locator('.person-list a').click()
    expect(pg.locator('.profile h1')).to_have_text('丰川祥子')
    expect(pg.locator('.profile a[href*="/doc/"]')).to_have_count(3)
    shot('person')
    pg.locator('.chips a[href*="graph"]').first.click()
    pg.locator('.node rect').nth(2).click()
    expect(pg.locator('.relation .title-row').first).to_contain_text(pg.locator('.node text').nth(2).text_content())
    shot('graph')
    page('sources','.statement')
    pg.get_by_text('外部引用',exact=True).click()
    pg.locator('.ext').first.wait_for()
    pg.locator('.field input').fill('导演')
    expect(pg.locator('.statement').first).to_contain_text('导演')
    page('issues','.statement')
    pg.locator('.field input').fill('导演访谈')
    expect(pg.locator('.statement').first).to_contain_text('导演访谈')
    shot('issues')
    page('context','.form')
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
    pg.get_by_text('读者视角',exact=True).click()
    form.nth(4).select_option('all')
    expect(pg.locator('.output')).to_contain_text('不代表')
    expect(pg.locator('.output')).not_to_contain_text('正在检索')
    shot('game')
    page('works','.results a')
    pg.locator('.field input').fill('平泽唯')
    pg.locator('.controls select').first.select_option('01_轻音少女')
    expect(pg.locator('.results a').first).to_contain_text('平泽唯')
    shot('works')
    check_btr(pg, page, shot)
    check_writing_expansion(pg, page, shot, url)
    if width<956:
        pg.locator('.burger').click()
        pg.locator('nav a').first.click()
        pg.locator('.feature').wait_for()
    assert not any([errors,external,bad]),[errors,external,bad]
    print(width, 'OK · no external requests, page errors, unsuccessful responses, horizontal overflow')
    pg.close()

def check_btr(pg, page, shot):
    folder = '05_孤独摇滚_BTR'
    page('home','.feature')
    pg.get_by_role('button',name='上一个专题').click()
    expect(pg.locator('.feature h1')).to_have_text('从房间到 STARRY')
    shot('btr-feature')
    shelf = pg.locator('.cardgrid a').filter(has_text='孤独摇滚！')
    expect(shelf).to_have_count(1)
    catalog_route = shelf.get_attribute('href')[2:]
    shelf.click()
    expect(pg.locator('main h1')).to_have_text('孤独摇滚！')
    expect(pg.get_by_role('combobox',name='作品目录')).to_have_value(folder)
    reading = pg.get_by_role('navigation',name='孤独摇滚阅读路径')
    tools = pg.get_by_role('navigation',name='孤独摇滚检索工具')
    for name in ('电视第一季','剧场总集篇','漫画与外传','音乐与演出'):
        expect(reading.get_by_role('link',name=name)).to_be_visible()
    shot('btr-works')
    pg.get_by_role('link',name='打开作品索引').click()
    expect(pg.locator('.markdown h1')).to_contain_text('作品索引')
    pg.locator('.markdown').get_by_role('link',name='第 1 话',exact=True).first.click()
    expect(pg.locator('.markdown h1')).to_contain_text('転がるぼっち')
    expect(pg.locator('.reading-here')).to_be_visible()
    shot('btr-reader')
    pg.locator('.crumbs').get_by_role('link',name='孤独摇滚！').click()

    tools.get_by_role('link',name='人物',exact=True).click()
    expect(pg.get_by_role('combobox',name='世界')).to_have_value('BTR')
    pg.get_by_role('searchbox',name='搜索人物').fill('guitarhero')
    expect(pg.locator('.person-list a')).to_have_count(1)
    pg.locator('.person-list a').click()
    expect(pg.locator('.profile h1')).to_have_text('后藤一里')
    expect(pg.get_by_role('link',name='阅读主档')).to_be_visible()
    shot('btr-person')
    pg.locator('.chips').get_by_role('link',name='人物关系').click()
    expect(pg.get_by_role('combobox',name='中心人物')).to_have_value('BTR-CHAR-0001')
    pg.get_by_role('combobox',name='作品',exact=True).select_option('BTR-WORK-0001')
    pg.get_by_role('button',name='查看与伊地知虹夏的关系').click()
    expect(pg.locator('.relation h2')).to_contain_text('伊地知虹夏')
    shot('btr-graph')

    page(catalog_route,'.collection-feature')
    tools.get_by_role('link',name='时间线',exact=True).click()
    expect(pg.get_by_role('combobox',name='世界')).to_have_value('BTR')
    pg.get_by_role('combobox',name='作品',exact=True).select_option('BTR-WORK-0001')
    pg.get_by_role('searchbox',name='检索剧情').fill('あのバンド')
    performance = pg.get_by_role('button',name='一里抢先独奏，把乐队带进《あのバンド》')
    performance.click()
    expect(pg.locator('.event-body')).to_contain_text('演出曲目')
    shot('btr-timeline')

    page(catalog_route,'.collection-feature')
    tools.get_by_role('link',name='来源',exact=True).click()
    expect(pg.get_by_role('combobox',name='作品目录')).to_have_value(folder)
    pg.get_by_role('searchbox',name='关键词').fill('SRC-010015')
    expect(pg.locator('.statement')).to_have_count(1)
    pg.get_by_role('link',name='回到原文').click()
    expect(pg.locator('.reading-here')).to_contain_text('芒果纸箱')
    pg.go_back()
    pg.get_by_role('button',name='外部引用').click()
    pg.get_by_role('searchbox',name='关键词').fill('bocchi.rocks')
    expect(pg.locator('.ext').first).to_be_visible()
    shot('btr-sources')

    page(catalog_route,'.collection-feature')
    tools.get_by_role('link',name='按进度创作检索').click()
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
    shot('btr-tv-context')

    track.select_option('BTR-MANGA')
    person.select_option('BTR-CHAR-0001')
    expect(unit).to_have_value('BTR-UNIT-1001')
    expect(out).to_contain_text('纽带乐队接纳了一里')
    expect(out).not_to_contain_text('晴天娃娃')
    expect(out.get_by_role('link',name='查看原文').first).to_have_attribute('href',re.compile('/DOC-011002/'))
    shot('btr-manga-context')

    track.select_option('BTR-SPIN')
    person.select_option('BTR-CHAR-0007')
    expect(unit).to_have_value('BTR-UNIT-1101')
    pg.get_by_role('button',name='读者视角').click()
    expect(out).to_contain_text('外传第一话')
    expect(out).not_to_contain_text('SICK HACK 的组团往事')
    unit.select_option('BTR-UNIT-1104')
    expect(out).to_contain_text('SICK HACK 的组团往事')
    shot('btr-spin-context')

    track.select_option('BTR-FILM')
    person.select_option('BTR-CHAR-0002')
    pg.get_by_role('button',name='人物所知').click()
    unit.select_option('BTR-UNIT-2002')
    expect(out).to_contain_text('第一首《ギターと孤独と蒼い惑星》失稳')
    expect(out).not_to_contain_text('ドッペルゲンガー')
    unit.select_option('BTR-UNIT-2004')
    expect(out).to_contain_text('ドッペルゲンガー')
    expect(out).not_to_contain_text('晴天娃娃')
    shot('btr-film-context')

    pg.keyboard.press('Control+k')
    pg.get_by_role('searchbox',name='搜索全库').fill('STARRY')
    pg.keyboard.press('Enter')
    pg.get_by_role('combobox',name='作品目录').select_option(folder)
    expect(pg.locator('.results a').first).to_contain_text('孤独摇滚！')
    shot('btr-search')

def check_writing_expansion(pg, page, shot, url):
    catalog = pg.request.get(url+'api/library').json()
    docs = {d['path']:d['id'] for d in catalog['documents']}
    works = {w['id']:w for w in catalog['works']}
    units_by_track = {}
    for u in catalog['units']:
        units_by_track.setdefault(works[u['work']]['track'],set()).add(u['id'])
    people = {p['name']:p['id'] for p in catalog['entities'] if '-CHAR-' in p['id']}
    page('home','.feature')
    guide = pg.get_by_role('link',name=re.compile('少女乐队写作总导航'))
    expect(guide).to_be_in_viewport()
    if pg.viewport_size['width'] == 1366:
        title = pg.locator('.tape strong').get_by_text('哭泣少女乐队')
        assert title.evaluate('(el)=>el.offsetHeight<=Math.ceil(parseFloat(getComputedStyle(el).lineHeight))')
    shot('writing-home')
    guide.click()
    expect(pg.locator('.markdown h1')).to_have_text('少女乐队写作总导航')
    pg.get_by_role('link',name='邦多利逐团索引').first.click()
    expect(pg.locator('.markdown h1')).to_contain_text('写作')
    for path in [
        '01_十人与旧团/00_十人与旧团.md',
        '02_前三季与三团/00_前三季与三团.md',
        '03_四团与手游/00_四团与手游.md',
        '04_梦限大与新企划/00_梦限大与新企划.md',
        '05_Our_Notes/00_Our_Notes.md'
    ]:
        doc = docs['BanG Dream!/11_乐队写作资料/'+path]
        expect(pg.locator('.markdown a[href="#/doc/'+doc+'"]').first).to_be_visible()
    shot('writing-guide')

    page('timeline','.timeline')
    work_select = pg.get_by_role('combobox',name='作品',exact=True)
    registered = work_select.locator('option').evaluate_all('(rows)=>Object.fromEntries(rows.filter(o=>o.value).map(o=>[o.value,!o.disabled]))')
    works_with_units = {u['work'] for u in catalog['units']}
    assert registered == {work:work in works_with_units for work in works}
    pg.get_by_role('combobox',name='世界').select_option('GBC')
    for work, title in [('GBC-WORK-0003','天桥和解之后加的交谈'),('GBC-WORK-0004','后篇最终演出的全长版本'),('GBC-WORK-0005','退社两个月后继续打工和组团')]:
        work_select.select_option(work)
        expect(pg.get_by_role('button',name=title)).to_be_visible()
    shot('gbc-film-timeline')

    page('context','.form')
    pg.get_by_role('link',name='按时点查询示例').click()
    expect(pg.locator('.markdown h1')).to_contain_text('按时点查人物')
    page('context','.form')
    track = pg.get_by_role('combobox',name='作品与媒介')
    unit = pg.get_by_role('combobox',name='观看进度')
    person = pg.locator('.form').get_by_role('combobox',name='人物',exact=True)
    at = pg.get_by_role('combobox',name='故事时点')
    out = pg.locator('.output')
    choices = track.locator('option').evaluate_all('(rows)=>Object.fromEntries(rows.map(o=>[o.value,o.textContent]))')
    assert set(choices) == set(units_by_track)
    assert len(set(choices.values())) == len(choices), choices
    if pg.viewport_size['width'] == 1366:
        for key, ids in units_by_track.items():
            track.select_option(key)
            assert set(unit.locator('option').evaluate_all('(rows)=>rows.map(o=>o.value)')) == ids, key

    track.select_option('KON-FILM')
    person.select_option(people['平泽唯'])
    unit.select_option('KON-UNIT-1049')
    expect(unit.locator('option:checked')).to_have_text('第9段')
    expect(unit).not_to_contain_text('礼物终于有了方向')
    at.select_option('KON-EVT-1171')
    expect(out).to_contain_text('按平常的方式写')
    person.select_option(people['中野梓'])
    expect(out).to_contain_text('无法确认用途')
    expect(out).not_to_contain_text('按平常的方式写')
    shot('kon-film-perspective')

    track.select_option('GBC-RECAP')
    person.select_option(people['井芹仁菜'])
    unit.select_option('GBC-UNIT-3001')
    expect(at.locator('option[value="GBC-EVT-3001"]')).to_have_count(1)
    expect(at.locator('option[value="GBC-EVT-3003"]')).to_have_count(0)
    unit.select_option('GBC-UNIT-3002')
    expect(at.locator('option[value="GBC-EVT-3003"]')).to_have_count(1)
    track.select_option('GBC-CINEMA')
    expect(unit.locator('option:checked')).to_have_text('公映前官方故事简介')
    expect(at.locator('option[value="GBC-EVT-3005"]')).to_have_count(1)
    expect(at.locator('option[value="GBC-EVT-3003"]')).to_have_count(0)
    shot('gbc-film-context')

    track.select_option('BD-NOTES')
    for uid, gid, who, title in [
        ('BD-UNIT-5101','BD-EVT-5101','汐见萤','millsage'),
        ('BD-UNIT-5201','BD-EVT-5201','马桥心玖','家团'),
        ('BD-UNIT-5001','BD-EVT-5001','千早爱音','MyGO续篇'),
        ('BD-UNIT-5011','BD-EVT-5011','丰川祥子','Ave续篇'),
        ('BD-UNIT-5021','BD-EVT-5021','峰月律','梦限大续篇')
    ]:
        unit.select_option(uid)
        person.select_option(people[who])
        expect(unit.locator('option:checked')).to_contain_text(title)
        expect(at.locator('option[value="'+gid+'"]')).to_have_count(1)
        if gid != 'BD-EVT-5101':
            expect(at.locator('option[value="BD-EVT-5101"]')).to_have_count(0)
        at.select_option(gid)
        expect(out).not_to_contain_text('故事时点超出')
    expect(unit).not_to_contain_text('奏多死讯')
    expect(at).not_to_contain_text('休整远足')
    unit.select_option('BD-UNIT-5405')
    person.select_option(people['矢仓蓬咲'])
    expect(unit.locator('option:checked')).to_have_text('活动选段 05')
    expect(at.locator('option[value="BD-EVT-5201"]')).to_have_count(1)
    expect(at.locator('option[value="BD-EVT-5221"]')).to_have_count(0)
    expect(at.locator('option[value="BD-EVT-5101"]')).to_have_count(0)
    shot('our-notes')
    track.select_option('BD-GAME')
    expect(track.locator('option:checked')).to_contain_text('少女乐团派对')
    assert set(unit.locator('option').evaluate_all('(rows)=>rows.map(o=>o.value)')) == units_by_track['BD-GAME']

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--url',default='http://127.0.0.1:8765/')
    parser.add_argument('--shots',type=Path)
    parser.add_argument('--widths',nargs='+',type=int,default=[1366,390])
    args=parser.parse_args()
    if urlparse(args.url).hostname not in ('127.0.0.1','localhost'):
        raise SystemExit('Only local HTTP is supported.')
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='msedge',headless=True)
        for w in args.widths:
            check(browser,args.url.rstrip('/')+'/',w,args.shots)
        browser.close()
