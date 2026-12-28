// 公开仓离线检查：数据包与文件一致性、静态查询冒烟、敏感路径红线、全仓 Markdown 相对链接闭合。
import { readFileSync, existsSync, readdirSync, statSync } from 'node:fs'
import { resolve, join, dirname, posix } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import vm from 'node:vm'

const root = fileURLToPath(new URL('..', import.meta.url))
const bs = String.fromCharCode(92)
let failures = []
function check(cond, msg) {
  if (!cond) failures.push(msg)
}

// 1. 必要发布文件
const mustFiles = [
  'docs/index.html', 'docs/.nojekyll', 'docs/bundle.js',
  'docs/legacy/bandori.html', 'docs/legacy/duet.html', 'docs/legacy/game.html',
  'docs/legacy/kon-review.html', 'docs/legacy/kon-sources.html', 'docs/legacy/home.html',
  'README.md', 'NOTICE.md', 'LICENSE',
]
for (const f of mustFiles) check(existsSync(join(root, f)), '缺少必要文件: ' + f)

// 1.5 docs/legacy/*.html 内部链接不得在 file:// 下失效（禁止目录 hash 与裸 .md 相对链接）
for (const f of mustFiles.filter(x => x.startsWith('docs/legacy/') && x.endsWith('.html'))) {
  const t = readFileSync(join(root, f), 'utf8')
  for (const m of t.matchAll(/href="([^"]+)"/g)) {
    const h = m[1].trim()
    check(!h.startsWith('./#') && !h.startsWith('../#'), `legacy 页含目录 hash 链接（file:// 下指向目录）: ${f} -> ${h}`)
    if (!/^https?:\/\//i.test(h)) {
      check(!/\.md(#|$)/i.test(h), `legacy 页含未改写 .md 链接: ${f} -> ${h}`)
    }
  }
}

// 2. 读取 bundle.js
const sandbox = { window: {} }
vm.runInNewContext(readFileSync(join(root, 'docs/bundle.js'), 'utf8'), sandbox)
const bundle = sandbox.window.__STATIC_ARCHIVE__
check(!!bundle, 'bundle.js 未设置 window.__STATIC_ARCHIVE__')

if (bundle) {
  check(bundle.library.documents.length === 860, '正文篇数应为 860，实际 ' + bundle.library.documents.length)
  check(bundle.music.length === 2330, '曲目版本应为 2330，实际 ' + bundle.music.length)

  // 人物图索引、物理文件、bundle 三方一致，且无孤儿图片
  let totalImages = 0
  const worlds = ['BD', 'KON', 'GBC', 'BTR']
  const diskFiles = new Set()
  for (const w of worlds) {
    const dir = join(root, '06_歌曲与人物图片/人物图片', w)
    const rows = JSON.parse(readFileSync(join(dir, 'index.json'), 'utf8'))
    const registered = new Set()
    for (const r of rows) {
      for (const im of r.images) {
        totalImages++
        registered.add(im.file)
        const p1 = join(dir, im.file)
        const p2 = join(root, 'docs/media/portraits', w, im.file)
        check(existsSync(p1) && existsSync(p2), `缺少图片文件: ${w}/${im.file}`)
        if (existsSync(p1)) check(existsSync(p2), `docs 未同步图片: ${w}/${im.file}`)
      }
    }
    for (const f of readdirSync(dir)) {
      if (/\.(png|jpe?g|gif|webp)$/i.test(f)) {
        check(registered.has(f), `存在未登记孤儿图片: ${w}/${f}`)
        diskFiles.add(w + '/' + f)
      }
    }
  }
  const bundleImageCount = bundle.portraits.reduce((s, r) => s + r.images.length, 0)
  check(bundleImageCount === totalImages, `bundle 图数 ${bundleImageCount} 与索引图数 ${totalImages} 不一致`)
  check(diskFiles.size === totalImages, `磁盘图片总数 ${diskFiles.size} 与登记数 ${totalImages} 不一致`)
  check(totalImages === 221, `公开版预期 221 张人物图，实际 ${totalImages}`)
  check(bundle.portraits.every(p => p.images.every(im => im.src.startsWith('/media/portraits/'))),
    'portraits src 格式应为 /media/portraits/...（前端会转换为相对路径）')

  // 静态查询冒烟
  const { createStaticApi } = await import(pathToFileURL(join(root, '资料库管理/web/src/staticQuery.js')).href)
  const api = createStaticApi(bundle)
  const lib = await api('library')
  check(lib === bundle.library, 'library 接口透传失败')
  const s = await api('search?q=' + encodeURIComponent('春日影') + '&limit=30&offset=0')
  check(s.total > 0 && Array.isArray(s.items), '搜索「春日影」无结果')
  const docId = bundle.library.documents[0].id
  const doc = await api('doc/' + docId)
  check(doc.html && doc.html.length > 50, '读取文档 HTML 失败: ' + docId)
  const ctx = await api('context?person=' + encodeURIComponent('伊地知虹夏') + '&unit=btr/8&mode=perspective&kind=fact')
  check(Array.isArray(ctx.items) && ctx.items.length > 0, '创作检索冒烟无结果')

  // 隐私与内部路径红线（bundle 序列化文本）
  const bundleText = JSON.stringify(bundle)
  for (const bad of ['小说skills', 'F:' + bs, 'C:' + bs + 'Users', '侯晓岳', 'test_bridge.py', 'girls-band-archive"位于']) {
    check(!bundleText.includes(bad), '数据包包含禁止字符串: ' + bad)
  }
  const htmlText = readFileSync(join(root, 'docs/index.html'), 'utf8')
  for (const bad of ['小说skills', 'F:' + bs, '侯晓岳']) {
    check(!htmlText.includes(bad), 'index.html 包含禁止字符串: ' + bad)
  }
}

// 3. 全仓文本文件隐私红线 & Markdown 相对链接闭合（排除 .git、node_modules、.venv、var、backups、dist）
const SKIP_DIRS = new Set(['.git', 'node_modules', '.venv', 'var', 'backups', '__pycache__', 'dist', '.pi', '.scratch'])
const mdFiles = []
const textFiles = []
function walk(dir) {
  for (const name of readdirSync(dir)) {
    const full = join(dir, name)
    if (statSync(full).isDirectory()) {
      if (!SKIP_DIRS.has(name)) walk(full)
    } else {
      if (/\.(md|py|js|mjs|vue|json|yml|yaml|toml|txt|cmd)$/.test(name) || name === 'LICENSE') {
        textFiles.push(full)
        if (name.endsWith('.md')) mdFiles.push(full)
      }
    }
  }
}
walk(root)

const driveRe = /(?<![A-Za-z0-9])[A-Za-z]:[\\/]/
for (const f of textFiles) {
  const relPosix = posix.relative(root.replaceAll(bs, '/'), f.replaceAll(bs, '/'))
  // bundle.js 已在上方按 bundle 对象扫描；检查器自身含规则字面量需豁免
  if (relPosix === 'docs/bundle.js' || relPosix === 'tools/check_public.mjs') continue
  const t = readFileSync(f, 'utf8')
  if (driveRe.test(t)) failures.push(`文件 ${relPosix} 包含盘符路径`)
  for (const bad of ['小说skills', 'F:' + bs, 'C:' + bs + 'Users', '侯晓岳', 'test_bridge', '原作资料查询.py', '.pi/', 'backups/']) {
    if (!t.includes(bad)) continue
    if (relPosix === '.gitignore' && bad === '.pi/') continue
    failures.push(`文件 ${relPosix} 包含禁止字符串 ${bad}`)
  }
}

const relLinkRe = /!?\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g
let checkedLinks = 0
for (const f of mdFiles) {
  const t = readFileSync(f, 'utf8')
  for (const m of t.matchAll(relLinkRe)) {
    let u = m[2].trim()
    if (u.startsWith('<') && u.endsWith('>')) u = u.slice(1, -1)
    if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(u) || u.startsWith('#')) continue
    let targetRel = u.split('#')[0]
    try { targetRel = decodeURIComponent(targetRel) } catch {}
    if (!targetRel) continue
    const abs = resolve(dirname(f), targetRel)
    const rel = posix.relative(root.replaceAll(bs, '/'), abs.replaceAll(bs, '/'))
    check(rel !== '..' && !rel.startsWith('../') && !posix.isAbsolute(rel), `Markdown 链接越出仓库根: ${f} -> ${u}`)
    check(existsSync(abs), `Markdown 死链: ${rel || f} -> ${u}`)
    checkedLinks++
  }
}

if (failures.length) {
  console.error('公开检查未通过（' + failures.length + ' 项）：')
  for (const f of failures.slice(0, 30)) console.error(' - ' + f)
  process.exit(1)
}
console.log(`公开检查通过：860 篇正文、221 张人物图、2330 曲目版本，校验 ${checkedLinks} 条相对链接无死链，隐私红线 0 命中。`)
