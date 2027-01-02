<script setup>
import { ref, computed, onMounted, watch, nextTick, onUnmounted } from 'vue'
import {
  ArrowLeft, ArrowRight, ChevronDown, ChevronRight, Link, List,
  Maximize2, Minimize2, Minus, PanelLeftClose, PanelLeftOpen, Plus, ShieldCheck, X
} from 'lucide-vue-next'
import {
  api, auditMode, brand, lib, route, by, docLink, order,
  preference, save, copyText, folderName, remember, toggleAuditMode
} from './library'
import { groupDocumentsBySection, workRoute } from './workCatalog'

const id = route.value.id, doc = by(id)
const data = ref(null), article = ref(), headings = ref([]), active = ref(''), open = ref(false), error = ref('')
const size = ref(preference('font', 17))
const focusMode = ref(preference('focus', false))
const workTocOpen = ref(preference('work-toc', true))
const workDrawerOpen = ref(false)
const copied = ref(''), missing = ref(false)

const AUDIT_BADGES = {
  primary_checked: 'audit-badge audit-primary',
  secondary_checked: 'audit-badge audit-secondary',
  qa_reference_only: 'audit-badge audit-text',
  text_checked: 'audit-badge audit-text',
  '⚠️存疑': 'audit-badge audit-warn',
}
const AUDIT_RE = /(⚠️存疑|\bprimary_checked\b|\bsecondary_checked\b|\bqa_reference_only\b|\btext_checked\b)/g

const folder = computed(() => doc?.folder || data.value?.folder || '')
const siblings = computed(() => {
  if (!folder.value || !lib.value?.documents) return []
  return lib.value.documents
    .filter(d => d.folder === folder.value)
    .slice()
    .sort((a, b) => order(a.path || a.id, b.path || b.id))
})
const docSections = computed(() => groupDocumentsBySection(siblings.value))
const activeSectionKey = computed(() => doc?.category || data.value?.category || '')
const expandedSections = ref({})
watch([docSections, activeSectionKey], ([sections, activeKey]) => {
  const next = { ...expandedSections.value }
  for (const s of sections) {
    if (!(s.key in next)) next[s.key] = s.key === activeKey || s.defaultOpen
  }
  if (activeKey) next[activeKey] = true
  expandedSections.value = next
}, { immediate: true })

function toggleSection(key) {
  expandedSections.value = { ...expandedSections.value, [key]: !expandedSections.value[key] }
}

const currentIndex = computed(() => siblings.value.findIndex(d => d.id === id))
const prevDoc = computed(() => currentIndex.value > 0 ? siblings.value[currentIndex.value - 1] : null)
const nextDoc = computed(() => currentIndex.value >= 0 && currentIndex.value < siblings.value.length - 1 ? siblings.value[currentIndex.value + 1] : null)
const workHref = computed(() => folder.value ? workRoute(folder.value) : '#/home')

const abort = new AbortController()
const tocButton = ref(), tocPanel = ref(), workTocBtn = ref(), workTocPanel = ref(), progress = ref(0)
const mobile = window.matchMedia('(max-width:955px)')
const narrowWork = window.matchMedia('(max-width:1199px)')

function closeContents(restore = true) {
  if (!open.value) return
  open.value = false
  if (restore) tocButton.value?.focus({ preventScroll: true })
}
function openContents() {
  workDrawerOpen.value = false
  open.value = true
  nextTick(() => tocPanel.value?.querySelector('button')?.focus())
}
function toggleWorkSidebar() {
  if (narrowWork.matches) {
    open.value = false
    workDrawerOpen.value = !workDrawerOpen.value
    if (workDrawerOpen.value) nextTick(() => workTocPanel.value?.querySelector('.work-toc-close')?.focus())
    else workTocBtn.value?.focus({ preventScroll: true })
  } else {
    workTocOpen.value = !workTocOpen.value
    save('work-toc', workTocOpen.value)
  }
}
function closeWorkDrawer(restore = true) {
  if (!workDrawerOpen.value) return
  workDrawerOpen.value = false
  if (restore) workTocBtn.value?.focus({ preventScroll: true })
}

function tocKeys(e) {
  if (e.key === 'Escape') {
    if (open.value) { e.preventDefault(); closeContents() }
    else if (workDrawerOpen.value) { e.preventDefault(); closeWorkDrawer() }
    return
  }
  if (open.value && e.key === 'Tab') {
    const items = tocPanel.value.querySelectorAll('a[href],button')
    if (e.shiftKey && document.activeElement === items[0]) {
      e.preventDefault(); items[items.length - 1].focus()
    } else if (!e.shiftKey && document.activeElement === items[items.length - 1]) {
      e.preventDefault(); items[0].focus()
    }
  }
}

const resize = () => {
  if (!mobile.matches) closeContents(false)
  if (!narrowWork.matches) closeWorkDrawer(false)
  queueScroll()
}
let frame = 0
function queueScroll() {
  if (frame === 0) frame = requestAnimationFrame(() => { frame = 0; scroll() })
}
const fontChange = step => { size.value += step; save('font', size.value) }
function toggleFocus() {
  focusMode.value = !focusMode.value
  save('focus', focusMode.value)
  nextTick(queueScroll)
}
async function share() {
  copied.value = (await copyText(location.href)) ? '链接已复制' : '请复制地址栏链接'
  setTimeout(() => (copied.value = ''), 2500)
}
function scroll() {
  if (!article.value) return
  const available = document.documentElement.scrollHeight - window.innerHeight
  progress.value = available > 0 ? Math.min(1, Math.max(0, window.scrollY / available)) : 0
  let current = ''
  for (const item of headings.value) {
    if (item.el.getBoundingClientRect().top > 130) break
    current = item.id
  }
  if (current !== active.value) {
    active.value = current
    nextTick(() => {
      const side = tocPanel.value
      const toc = side?.querySelector('.active')
      if (toc && !side.contains(document.activeElement)) side.scrollTop = Math.max(toc.offsetTop - side.clientHeight / 2, 0)
    })
  }
}
function followEntry(e) {
  if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
  const same = e.currentTarget.hash === location.hash
  closeContents(false)
  if (same) {
    e.preventDefault()
    nextTick(point)
  }
}
function point() {
  if (!data.value || !article.value) return
  closeContents(false)
  const anchor = route.value.anchor
  const block = anchor && document.getElementById(anchor)
  missing.value = !!anchor && (!block || !article.value.contains(block))
  article.value.querySelector('.reading-here')?.classList.remove('reading-here')
  if (!anchor || missing.value) {
    window.scrollTo(0, 0)
    if (mobile.matches || !tocPanel.value?.contains(document.activeElement)) {
      article.value.focus({ preventScroll: true })
    }
  } else {
    let target = block
    while (target.matches('a:empty,span:empty') && (target.nextElementSibling || target.parentElement.nextElementSibling)) {
      target = target.nextElementSibling || target.parentElement.nextElementSibling
    }
    target.classList.add('reading-here')
    if (!tocPanel.value?.contains(document.activeElement) || mobile.matches) {
      target.setAttribute('tabindex', '-1')
      target.focus({ preventScroll: true })
    }
    target.scrollIntoView({ block: 'start' })
  }
  remember(id, missing.value ? '' : anchor)
  scroll()
}
function prepare() {
  const root = article.value
  for (const el of root.querySelectorAll('a[href]')) {
    const href = el.getAttribute('href')
    if (/^https?:\/\//i.test(href)) { el.target = '_blank'; el.rel = 'noreferrer noopener' }
    else if (href.startsWith('/legacy/')) {
      if (globalThis.__STATIC_ARCHIVE__) {
        const m = href.match(/^\/legacy\/([^#?]+)(.*)$/)
        if (m) el.setAttribute('href', './legacy/' + m[1] + '.html' + (m[2] || ''))
      }
      el.target = '_blank'; el.rel = 'noreferrer noopener'
    } else if (href.startsWith('#') && !href.startsWith('#/')) {
      let anchor = href.slice(1)
      try { anchor = decodeURIComponent(anchor) } catch {}
      el.setAttribute('href', docLink(id, anchor))
    }
  }
  for (const table of root.querySelectorAll('table')) {
    const wrap = document.createElement('div')
    wrap.className = 'table-wrap'
    wrap.tabIndex = 0
    wrap.setAttribute('role', 'region')
    wrap.setAttribute('aria-label', '资料表格，可横向滚动')
    table.before(wrap)
    wrap.append(table)
  }
  for (const code of root.querySelectorAll('code')) {
    if (code.closest('pre')) continue
    const cls = AUDIT_BADGES[code.textContent.trim()]
    if (cls) code.classList.add(...cls.split(' '))
  }
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
  const textNodes = []
  let node
  while ((node = walker.nextNode())) {
    if (!node.nodeValue || !node.parentElement) continue
    if (node.parentElement.closest('pre,code,a,script,style,.audit-badge')) continue
    AUDIT_RE.lastIndex = 0
    if (AUDIT_RE.test(node.nodeValue)) textNodes.push(node)
  }
  for (const target of textNodes) {
    const text = target.nodeValue
    const frag = document.createDocumentFragment()
    let lastIndex = 0, match
    AUDIT_RE.lastIndex = 0
    while ((match = AUDIT_RE.exec(text)) !== null) {
      if (match.index > lastIndex) frag.append(text.slice(lastIndex, match.index))
      const span = document.createElement('span')
      span.className = AUDIT_BADGES[match[0]]
      span.textContent = match[0]
      frag.append(span)
      lastIndex = match.index + match[0].length
    }
    if (lastIndex < text.length) frag.append(text.slice(lastIndex))
    target.replaceWith(frag)
  }
  for (const bq of root.querySelectorAll('blockquote')) {
    const text = bq.textContent || ''
    if (text.includes('核查日期') || text.includes('⚠️存疑')) {
      bq.classList.add('blockquote-audit')
      if (text.includes('⚠️存疑')) bq.classList.add('blockquote-audit-warn')
    }
  }
  headings.value = [...root.querySelectorAll('h2,h3,h4')].map((el, i) => {
    el.id = el.id || 'section-' + i
    return { el, id: el.id, text: el.textContent, sub: el.tagName !== 'H2' }
  })
}
onMounted(async () => {
  try {
    data.value = await api('doc/' + encodeURIComponent(id), abort.signal)
    document.title = data.value.title + ' · ' + brand
    await nextTick()
    if (!article.value) return
    prepare()
    window.addEventListener('scroll', queueScroll, { passive: true })
    window.addEventListener('resize', resize)
    window.addEventListener('keydown', tocKeys)
    requestAnimationFrame(point)
  } catch (e) { if (!abort.signal.aborted) error.value = e.message }
})
watch(() => route.value.anchor, () => nextTick(point))
watch(size, () => nextTick(queueScroll))
onUnmounted(() => {
  abort.abort()
  cancelAnimationFrame(frame)
  window.removeEventListener('scroll', queueScroll)
  window.removeEventListener('resize', resize)
  window.removeEventListener('keydown', tocKeys)
})
function back() { if (history.length > 1) history.back(); else location.hash = workHref.value }
</script>

<template>
  <div v-if="error" role="alert" class="empty">{{ error }} <a class="link" href="#/home">返回首页</a></div>
  <div v-else-if="!data" role="status" class="empty">正在打开原文…</div>
  <template v-else>
    <div class="reading-progress" aria-hidden="true" :style="{ transform: 'scaleX(' + progress + ')' }"></div>
    <div class="crumbs reader-crumbs">
      <button type="button" @click="back" class="more"><ArrowLeft :size="16" />返回</button>
      <ChevronRight :size="14" aria-hidden="true" />
      <a v-if="folder" :href="workHref">{{ folderName(folder) }}</a>
      <div class="readerTools">
        <button
          ref="workTocBtn"
          type="button"
          class="icon work-toc-toggle"
          :aria-pressed="workTocOpen || workDrawerOpen"
          :aria-expanded="workDrawerOpen"
          aria-controls="work-contents"
          :title="workTocOpen ? '收起作品目录' : '展开作品目录'"
          aria-label="本作品目录"
          @click="toggleWorkSidebar"
        >
          <PanelLeftClose v-if="workTocOpen && !narrowWork.matches" :size="16" />
          <PanelLeftOpen v-else :size="16" />
        </button>
        <button
          type="button"
          class="audit-toggle"
          :aria-pressed="auditMode"
          :title="auditMode ? '当前为考据模式，点击切回纯净阅读' : '点击开启考据模式（显示核查徽章与来源标签）'"
          @click="toggleAuditMode"
        >
          <ShieldCheck :size="14" aria-hidden="true" />
          <span>考据模式</span>
        </button>
        <button class="icon" @click="fontChange(-1)" aria-label="减小字号" :disabled="size <= 14"><Minus :size="15" /></button>
        <small>{{ size }}</small>
        <button class="icon" @click="fontChange(1)" aria-label="增大字号" :disabled="size >= 25"><Plus :size="15" /></button>
        <button class="icon" aria-label="复制本页链接" title="复制本页链接" @click="share"><Link :size="16" /></button>
        <button class="icon focus-toggle" :aria-pressed="focusMode" :title="focusMode ? '退出专注阅读' : '专注阅读'" :aria-label="focusMode ? '退出专注阅读' : '专注阅读'" @click="toggleFocus">
          <Minimize2 v-if="focusMode" :size="16" /><Maximize2 v-else :size="16" />
        </button>
        <button class="icon showtoc" ref="tocButton" :aria-expanded="open" aria-controls="contents" @click="openContents" aria-label="文章目录"><List :size="18" /></button>
      </div>
    </div>
    <div v-if="copied" class="message" role="status">{{ copied }}</div>
    <div v-if="missing" role="alert" class="warning">段落标记已变化，请在当前原文中查找。</div>

    <div
      class="reading"
      :class="{
        'focus-mode': focusMode,
        'with-work-toc': workTocOpen && !focusMode,
        'is-audit-mode': auditMode,
      }"
    >
      <button v-if="workDrawerOpen" class="scrim work-toc-scrim" tabindex="-1" @click="closeWorkDrawer()" aria-label="收起作品目录"></button>
      <aside
        v-if="docSections.length"
        id="work-contents"
        ref="workTocPanel"
        class="work-sidebar"
        :class="{ open: workDrawerOpen }"
        aria-label="本作品目录"
      >
        <div class="work-sidebar-head">
          <a :href="workHref" class="work-sidebar-title">{{ folderName(folder) }}</a>
          <button type="button" class="icon work-toc-close" aria-label="关闭作品目录" @click="closeWorkDrawer()">
            <X :size="17" />
          </button>
        </div>
        <div class="work-sidebar-scroll">
          <div v-for="sec in docSections" :key="sec.key" class="work-sec">
            <button
              type="button"
              class="work-sec-head"
              :aria-expanded="Boolean(expandedSections[sec.key])"
              @click="toggleSection(sec.key)"
            >
              <span>{{ sec.label }}</span>
              <small>{{ sec.docs.length }}</small>
              <ChevronDown :size="14" class="work-sec-arrow" :class="{ rotated: expandedSections[sec.key] }" aria-hidden="true" />
            </button>
            <div v-show="expandedSections[sec.key]" class="work-sec-list">
              <a
                v-for="item in sec.docs"
                :key="item.id"
                :href="docLink(item.id)"
                :class="{ active: item.id === id }"
                :aria-current="item.id === id ? 'page' : undefined"
                @click="closeWorkDrawer(false)"
              >
                {{ item.title }}
              </a>
            </div>
          </div>
        </div>
      </aside>

      <article :inert="open || workDrawerOpen" tabindex="-1" ref="article" class="markdown" :style="{ 'font-size': size + 'px' }" v-html="data.html"></article>

      <button v-if="open" class="scrim" tabindex="-1" @click="closeContents()" aria-label="收起目录"></button>
      <aside id="contents" ref="tocPanel" class="docnav" :class="{ open }" aria-label="文内目录" :role="open ? 'dialog' : undefined" :aria-modal="open || undefined">
        <h3>文内目录 <button class="icon showtoc" aria-label="关闭目录" @click="closeContents()"><X :size="18" /></button></h3>
        <a :href="docLink(id)" @click="followEntry" :class="{ active: !active }">{{ data.title }}</a>
        <a v-for="h in headings" :href="docLink(id, h.id)" :class="{ sub: h.sub, active: h.id === active }" :key="h.id" @click="followEntry">{{ h.text }}</a>
        <h3 v-if="doc?.subjects?.length">相关人物</h3>
        <template v-for="subject in doc?.subjects" :key="subject">
          <a v-if="subject.includes('-CHAR-')" :href="'#/person/' + subject">{{ by(subject)?.name }}</a>
        </template>
        <h3 v-if="data.backlinks?.length">引用本文 · {{ data.backlinks.length }}</h3>
        <a v-for="item in data.backlinks" :key="item.id" :href="docLink(item.id)">{{ item.title }}</a>
      </aside>
    </div>

    <nav v-if="prevDoc || nextDoc" class="doc-pager" aria-label="同目录上下篇">
      <a v-if="prevDoc" class="doc-pager-card prev" :href="docLink(prevDoc.id)">
        <small><ArrowLeft :size="14" aria-hidden="true" />上一篇</small>
        <strong>{{ prevDoc.title }}</strong>
      </a>
      <span v-else class="doc-pager-spacer" aria-hidden="true"></span>
      <a v-if="nextDoc" class="doc-pager-card next" :href="docLink(nextDoc.id)">
        <small>下一篇<ArrowRight :size="14" aria-hidden="true" /></small>
        <strong>{{ nextDoc.title }}</strong>
      </a>
    </nav>
    <p class="path">{{ data.id }}　·　{{ data.path }}</p>
  </template>
</template>

<style>
.reader-crumbs {
  flex-wrap: wrap;
}
.readerTools .audit-toggle {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  height: 30px;
  padding: 0 10px;
  border-radius: 999px;
  border: 1px solid var(--line);
  background: var(--surface);
  color: var(--muted);
  font-size: .78rem;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
}
.readerTools .audit-toggle:hover {
  border-color: var(--accent);
  color: var(--ink);
}
.readerTools .audit-toggle[aria-pressed="true"] {
  background: var(--soft);
  border-color: var(--accent);
  color: var(--accent);
}
.readerTools .focus-toggle[aria-pressed="true"],
.readerTools .work-toc-toggle[aria-pressed="true"] {
  background: var(--soft);
  border-color: var(--accent);
  color: var(--accent);
}

/* Pure reading mode hides machine audit badges by default; warn stays subtle */
.reading:not(.is-audit-mode) .markdown .audit-primary,
.reading:not(.is-audit-mode) .markdown .audit-secondary,
.reading:not(.is-audit-mode) .markdown .audit-text {
  display: none;
}
.reading:not(.is-audit-mode) .markdown .audit-warn {
  background: transparent;
  color: var(--badge-warn-ink);
  border: 1px solid color-mix(in srgb, var(--badge-warn-ink) 35%, transparent);
  padding: 0 5px;
  font-size: .74em;
  border-radius: 3px;
}
.reading.is-audit-mode .markdown .audit-badge {
  font-size: .78em;
  vertical-align: baseline;
}
.reading.is-audit-mode .markdown code.audit-badge {
  padding: 1px 7px;
  border-radius: 3px;
}
.reading.is-audit-mode .markdown blockquote.blockquote-audit {
  border-left: 4px solid var(--accent);
  background: color-mix(in srgb, var(--soft) 55%, var(--paper));
  color: var(--ink-body);
  padding: .75em 1.15em;
  border-radius: 0 6px 6px 0;
}
.reading.is-audit-mode .markdown blockquote.blockquote-audit-warn {
  border-left-color: var(--badge-warn-ink);
  background: var(--badge-warn-bg);
}

.reading .table-wrap {
  overflow-x: auto;
  max-width: 100%;
  margin: 1.25em 0;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--surface);
  box-shadow: var(--shadow-sm), inset -10px 0 10px -10px color-mix(in srgb, var(--control) 45%, transparent);
}
.reading .markdown table { border: 0; margin: 0; }
.reading .markdown th, .reading .markdown td { border-color: var(--line); }
.reading .markdown th {
  background: var(--paper);
  color: var(--ink);
  font-weight: 700;
  border-bottom: 2px solid var(--control);
}
.reading .markdown tr:nth-child(even) td { background: color-mix(in srgb, var(--paper) 65%, transparent); }
.reading .markdown tbody tr:hover td { background: color-mix(in srgb, var(--soft) 55%, transparent); }
.reading .markdown th:first-child, .reading .markdown td:first-child { border-left: 0; min-width: 9em; }
.reading .markdown th:last-child, .reading .markdown td:last-child { border-right: 0; }
.reading .markdown thead tr:first-child th { border-top: 0; }
.reading .markdown tbody tr:last-child td { border-bottom: 0; }

.reading .docnav a { border-left-width: 3px; }
.reading .docnav a.active {
  color: var(--accent);
  background: var(--soft);
  border-left: 3px solid var(--accent);
  font-weight: 650;
  border-radius: 0 4px 4px 0;
}

/* Left collapsible work directory sidebar */
.work-sidebar {
  font-size: .88rem;
  color: var(--ink-body);
}
.work-sidebar-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-bottom: 10px;
  margin-bottom: 10px;
  border-bottom: 1px solid var(--line);
}
.work-sidebar-title {
  font-family: var(--display);
  font-weight: 700;
  font-size: 1rem;
  color: var(--ink);
}
.work-sidebar-title:hover { color: var(--accent); }
.work-toc-close { display: none; }
.work-sec { margin-bottom: 6px; }
.work-sec-head {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  border-radius: 4px;
  background: transparent;
  color: var(--ink);
  font-weight: 600;
  font-size: .84rem;
  text-align: left;
  cursor: pointer;
}
.work-sec-head:hover { background: var(--paper); }
.work-sec-head small {
  margin-left: auto;
  color: var(--muted);
  font-weight: 500;
  font-size: .75rem;
}
.work-sec-arrow {
  color: var(--muted);
  transition: transform .18s var(--ease);
}
.work-sec-arrow.rotated { transform: rotate(180deg); }
.work-sec-list {
  display: flex;
  flex-direction: column;
  padding: 2px 0 6px 10px;
  border-left: 1px solid var(--line);
  margin-left: 10px;
}
.work-sec-list a {
  padding: 4px 8px;
  border-radius: 4px;
  color: var(--muted);
  font-size: .82rem;
  line-height: 1.45;
  overflow-wrap: anywhere;
}
.work-sec-list a:hover { color: var(--ink); background: var(--paper); }
.work-sec-list a.active {
  color: var(--accent);
  background: var(--soft);
  font-weight: 650;
}

@media (min-width: 1200px) {
  .reading.with-work-toc {
    grid-template-columns: 240px minmax(0, 1fr) 216px;
    gap: 28px;
  }
  .reading:not(.with-work-toc) .work-sidebar { display: none; }
  .reading.with-work-toc .work-sidebar {
    position: sticky;
    top: calc(var(--nav) + 18px);
    max-height: calc(100vh - var(--nav) - 42px);
    overflow-y: auto;
    padding-right: 16px;
    border-right: 1px solid var(--line);
  }
}
@media (max-width: 1199px) {
  .work-sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: min(300px, 86vw);
    z-index: 60;
    background: var(--surface);
    border-right: 1px solid var(--line);
    padding: 18px 14px;
    box-shadow: 8px 0 28px rgba(0, 0, 0, .18);
    display: flex;
    flex-direction: column;
    transform: translateX(-105%);
    transition: transform .22s var(--ease);
  }
  .work-sidebar.open { transform: translateX(0); }
  .work-sidebar-scroll { overflow-y: auto; flex: 1; }
  .work-toc-close { display: inline-flex; }
}
@media (min-width: 956px) {
  .reading.focus-mode {
    grid-template-columns: minmax(0, 1fr);
  }
  .reading.focus-mode .docnav,
  .reading.focus-mode .work-sidebar {
    display: none;
  }
  .reading.focus-mode .markdown {
    max-width: 48em;
    justify-self: center;
  }
}
@media (max-width: 955px) {
  .readerTools .focus-toggle { display: none; }
}
@media (max-width: 640px) {
  .readerTools .audit-toggle span { display: none; }
  .readerTools .audit-toggle { padding: 0 8px; }
}

.doc-pager {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin: 34px 0 18px;
  padding-top: 22px;
  border-top: 1px solid var(--line);
}
.doc-pager-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 14px 18px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 6px;
  box-shadow: var(--shadow-sm);
  min-width: 0;
}
.doc-pager-card small {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: .8rem;
  font-weight: 600;
  color: var(--muted);
}
.doc-pager-card strong {
  font-size: .98rem;
  color: var(--ink);
  line-height: 1.45;
  overflow-wrap: anywhere;
}
.doc-pager-card.next { text-align: right; align-items: flex-end; }
.doc-pager-card:hover, .doc-pager-card:focus-visible {
  border-color: var(--accent);
  background: var(--soft);
  color: var(--deep);
}
.doc-pager-card:hover strong, .doc-pager-card:focus-visible strong { color: var(--deep); }
@media (max-width: 640px) {
  .doc-pager { grid-template-columns: minmax(0, 1fr); gap: 10px; }
  .doc-pager-spacer { display: none; }
  .doc-pager-card.next { text-align: left; align-items: flex-start; }
}
</style>
