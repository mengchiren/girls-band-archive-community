// 将完整版 Vue 前端打包为内联 IIFE 的 docs/index.html。
// 数据由同目录 bundle.js 通过普通 <script> 加载，从而同时支持 Pages 子路径和 file:// 双击离线打开。
import { build } from 'vite'
import vue from '@vitejs/plugin-vue'
import { mkdir, writeFile, readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const rootDir = fileURLToPath(new URL('..', import.meta.url))
const webSrc = resolve(rootDir, '资料库管理/web/src')

const result = await build({
  root: webSrc,
  base: './',
  configFile: false,
  plugins: [vue()],
  build: {
    write: false,
    cssCodeSplit: false,
    modulePreload: false,
    reportCompressedSize: false,
    // 源码 import 的封面图直接内联为 data URI，避免 file:// 下解析编译期资源相对路径差异
    assetsInlineLimit: 10 * 1024 * 1024,
    rollupOptions: {
      input: resolve(webSrc, 'main.js'),
      output: { format: 'iife', inlineDynamicImports: true },
    },
  },
})

const output = Array.isArray(result) ? result[0].output : result.output
const js = output.find(x => x.type === 'chunk' && x.isEntry)?.code
  || output.find(x => x.type === 'chunk')?.code
const cssAsset = output.find(x => x.fileName.endsWith('.css'))
const css = cssAsset ? String(cssAsset.source) : ''
if (!js) throw new Error('未找到入口 JS chunk')

const raw = await readFile(resolve(webSrc, 'index.html'), 'utf8')
const marker = '<script type="module" src="./main.js"></script>'
if (!raw.includes(marker)) throw new Error('index.html 中未找到入口脚本标记')

const notices = await Promise.all([
  readFile(resolve(rootDir, 'LICENSE'), 'utf8'),
  readFile(resolve(rootDir, 'THIRD_PARTY_LICENSES.txt'), 'utf8'),
])

const dataTag = '<script src="./bundle.js"></script>'
const inline = '<style>' + css + '</style>\n'
  + dataTag + '\n'
  + '<script>globalThis.__STATIC_BUILD__=true;\n' + js.replace(/<\/script/gi, '<\\/script') + '\n</script>'

const html = raw
  .replace('</head>', () => '<meta name="description" content="少女乐队资料库完整开源版：全文检索、人物图鉴、曲库、时间线与按视角筛选的创作检索。">\n'
    + '<!--\n' + notices.join('\n').replaceAll('--', '—') + '\n-->\n</head>')
  .replace(marker, () => inline)

await mkdir(resolve(rootDir, 'docs'), { recursive: true })
await writeFile(resolve(rootDir, 'docs/index.html'), html)
await writeFile(resolve(rootDir, 'docs/.nojekyll'), '')
console.log('built docs/index.html:', Buffer.byteLength(html), 'bytes')
