// Node 测试入口：读取 bundle 和用例 JSON，调用浏览器共用的 staticQuery.js 输出结果。
import { readFileSync, writeFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'

const [bundlePath, casesPath, outPath, modulePath] = process.argv.slice(2)
const { createStaticApi } = await import(pathToFileURL(resolve(modulePath)).href)
const bundle = JSON.parse(readFileSync(bundlePath, 'utf8'))
const cases = JSON.parse(readFileSync(casesPath, 'utf8'))
const api = createStaticApi(bundle)

const results = []
for (const c of cases) {
  let path
  if (c.kind === 'search') {
    const q = new URLSearchParams(Object.entries(c.params).map(([k, v]) => [k, String(v)])).toString()
    path = 'search?' + q
  } else if (c.kind === 'context') {
    const q = new URLSearchParams(Object.entries(c.params).map(([k, v]) => [k, String(v)])).toString()
    path = 'context?' + q
  } else if (c.kind === 'doc') {
    path = 'doc/' + encodeURIComponent(c.id)
  } else if (c.kind === 'passthrough') {
    path = c.path
  }
  try {
    const value = await api(path)
    results.push({ ok: true, value })
  } catch (e) {
    results.push({ ok: false, error: String(e && e.message !== undefined ? e.message : e) })
  }
}
writeFileSync(outPath, JSON.stringify(results))
console.log('node evaluated', results.length, 'cases')
