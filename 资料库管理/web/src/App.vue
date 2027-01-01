<script setup>
import { ref, computed, watch, onMounted, nextTick, onUnmounted } from 'vue'
import {
  Search, Menu, X, ArrowUp, ArrowUpRight, RefreshCw, Headphones,
  ChevronRight, ChevronDown, Sun, BookOpen, Moon
} from 'lucide-vue-next'
import { api, brand, lib, readRoute, route, routeTo, toAnchor, folderName } from './library'
import Home from './Home.vue'
import Catalog from './Catalog.vue'
import People from './People.vue'
import Timeline from './Timeline.vue'
import Graph from './Graph.vue'
import Evidence from './Evidence.vue'
import Writing from './Writing.vue'
import Reader from './Reader.vue'
import Music from './Music.vue'
import RecordMark from './RecordMark.vue'

const PAGE_TITLES = {
  home: '总览',
  works: '作品',
  music: '曲库',
  people: '人物',
  timeline: '剧情时间线',
  graph: '人物关系图',
  sources: '资料来源',
  issues: '疑点清单',
  context: '创作检索',
}

const THEME_META = {
  light: { label: '浅色白纸', next: 'sepia', color: '#f8f8f5', scheme: 'light', icon: Sun },
  sepia: { label: '护眼暖纸', next: 'dark', color: '#f4efe6', scheme: 'light', icon: BookOpen },
  dark: { label: '暗夜舞台', next: 'light', color: '#12151c', scheme: 'dark', icon: Moon },
}

const THEME_ORDER = ['light', 'sepia', 'dark']

function resolveInitialTheme() {
  const existing = document.documentElement.dataset.theme
  if (THEME_ORDER.includes(existing)) return existing
  try {
    const saved = localStorage.getItem('gba-theme')
    if (THEME_ORDER.includes(saved)) return saved
  } catch {}
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

const theme = ref(resolveInitialTheme())
function applyTheme(next) {
  const meta = THEME_META[next] || THEME_META.light
  const resolved = THEME_META[next] ? next : 'light'
  theme.value = resolved
  document.documentElement.dataset.theme = resolved
  const scheme = document.querySelector('meta[name="color-scheme"]')
  if (scheme) scheme.content = meta.scheme
  const themeColor = document.querySelector('meta[name="theme-color"]')
  if (themeColor) themeColor.content = meta.color
  try { localStorage.setItem('gba-theme', resolved) } catch {}
}
applyTheme(theme.value)

function cycleTheme() {
  applyTheme(THEME_META[theme.value].next)
}

const themeIcon = computed(() => THEME_META[theme.value].icon)
const themeAriaLabel = computed(() => {
  const current = THEME_META[theme.value]
  const next = THEME_META[current.next]
  return `当前：${current.label}，点击切换${next.label}`
})

const components = {
  home: Home, works: Catalog, music: Music, people: People, person: People,
  timeline: Timeline, graph: Graph, sources: Evidence, issues: Evidence,
  context: Writing, doc: Reader, search: Catalog
}
const page = computed(() => components[route.value.name])
const credits = ref(), burger = ref(), nav = ref(), main = ref(), headerEl = ref()
const storyTrigger = ref(), evidenceTrigger = ref()
const openDropdown = ref(null)

const key = ref(0)
const navId = computed(() => ({ person: 'people', doc: 'works' }[route.value.name] || route.value.name))
const storyActive = computed(() => navId.value === 'timeline' || navId.value === 'graph')
const evidenceActive = computed(() => navId.value === 'sources' || navId.value === 'issues')

const menu = ref(false), scrolled = ref(false), error = ref(''), q = ref(''), search = ref()

function getTriggerEl(name) {
  return name === 'story' ? storyTrigger.value : name === 'evidence' ? evidenceTrigger.value : null
}

function closeDropdown(restore = false) {
  if (!openDropdown.value) return
  const prev = openDropdown.value
  openDropdown.value = null
  if (restore) getTriggerEl(prev)?.focus()
}

function toggleDropdown(name) {
  openDropdown.value = openDropdown.value === name ? null : name
}

async function onTriggerKeydown(name, e) {
  if (e.key === 'ArrowDown') {
    e.preventDefault()
    openDropdown.value = name
    await nextTick()
    const menuEl = document.getElementById('nav-menu-' + name)
    menuEl?.querySelector('a')?.focus()
  }
}

function leaveDropdown(name, e) {
  if (openDropdown.value === name && e.relatedTarget && !e.currentTarget.contains(e.relatedTarget)) {
    openDropdown.value = null
  }
}

function onOutsideClick(e) {
  if (!openDropdown.value) return
  if (!headerEl.value?.contains(e.target)) {
    openDropdown.value = null
    return
  }
  const activeGroup = e.target.closest?.('.nav-group')
  if (!activeGroup) {
    openDropdown.value = null
  }
}

function closeMenu(restore = true) {
  if (!menu.value) return
  menu.value = false
  if (restore) burger.value?.focus()
}

async function toggleMenu() {
  openDropdown.value = null
  if (menu.value) return closeMenu()
  menu.value = true
  await nextTick()
  const target = nav.value?.querySelector('[aria-current="page"]') ?? nav.value?.querySelector('a')
  target?.focus()
}

function leaveHeader(e) {
  if (menu.value && e.relatedTarget && !e.currentTarget.contains(e.relatedTarget)) closeMenu(false)
}

function skip() {
  main.value.focus({ preventScroll: true })
  window.scrollTo(0, 0)
}

const imageSources = [
  ['MyGO!!!!! 舞台插画与高松灯特写', 'Craft Egg · 少女乐团派对！', 'https://prtimes.jp/main/html/rd/p/000000067.000091141.html'],
  ['MyGO!!!!! 与 Ave Mujica 乐队合照', 'BanG Dream! Our Notes', 'https://bang-dream-on.bushimo.jp/'],
  ['轻音少女', 'TBS · 第二季第 11、22 话', 'https://www.tbs.co.jp/tbs-ch/item/a0086/'],
  ['哭泣少女乐队', '东映动画 · 第 4、11 话', 'https://girls-band-cry.com/story/'],
  ['孤独摇滚！专题', '《ギターと孤独と蒼い惑星》影像封面', 'https://www.youtube.com/watch?v=B7BxrAAXl94'],
  ['孤独摇滚！作品索引', '纽带乐队 · LIVE at STARRY', 'https://www.youtube.com/watch?v=p010N38zFrA'],
]

watch(route, (to) => {
  q.value = to.name === 'search' ? to.params.q || '' : ''
  const title = to.name === 'works' && to.params.folder
    ? folderName(to.params.folder)
    : PAGE_TITLES[navId.value] || '搜索'
  document.title = to.name === 'doc' ? brand : [title, brand].join(' · ')
}, { immediate: true })

function go() {
  if (!q.value.trim() && window.matchMedia('(max-width:360px)').matches && document.activeElement !== search.value) {
    search.value?.focus()
    return
  }
  const hash = routeTo('search', { q: q.value.trim() })
  if (location.hash === hash) skip()
  else {
    search.value.blur()
    location.hash = hash
  }
}

async function boot() {
  error.value = ''
  try { lib.value = await api('library') }
  catch (e) { error.value = e.message }
}

function change() {
  const to = readRoute()
  const isDoc = to.name === 'doc' && route.value.id === to.id
  if (!isDoc) key.value++
  route.value = to
  menu.value = false
  openDropdown.value = null
  if (!isDoc) {
    window.scrollTo(0, 0)
    nextTick(() => main.value?.focus({ preventScroll: true }))
  }
}

function shortcut(e) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && !document.querySelector('dialog[open], [aria-modal=true]')) {
    e.preventDefault()
    menu.value = false
    openDropdown.value = null
    search.value?.focus()
    search.value?.select()
  }
  if (menu.value && e.key === 'Tab') {
    const items = [...nav.value.querySelectorAll('a')].filter(el => el.getClientRects().length > 0)
    if (items.length) {
      const edge = e.shiftKey ? items[0] : items[items.length - 1]
      if (document.activeElement === edge) {
        e.preventDefault()
        closeMenu()
      }
    }
  }
  if (e.key === 'Escape') {
    if (openDropdown.value) closeDropdown(true)
    else if (menu.value) closeMenu()
    else if (document.activeElement === search.value && !q.value) search.value.blur()
  }
}

function repeat(e) {
  const a = e.target.closest('a')
  if (!a?.hash || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
  const fromMenu = menu.value
  menu.value = false
  openDropdown.value = null
  if (a.hash === location.hash && a.origin === location.origin) {
    if (fromMenu) nextTick(skip)
    else if (!route.value.anchor || !toAnchor(route.value.anchor)) window.scrollTo(0, 0)
  }
}

const onScroll = () => { scrolled.value = window.scrollY > 420 }
const wide = window.matchMedia('(min-width:956px)')
const closeWide = () => { closeMenu(false); openDropdown.value = null }

onMounted(() => {
  window.addEventListener('hashchange', change)
  window.addEventListener('keydown', shortcut)
  window.addEventListener('scroll', onScroll, { passive: true })
  document.addEventListener('click', onOutsideClick)
  wide.addEventListener('change', closeWide)
  boot()
})
onUnmounted(() => {
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('hashchange', change)
  window.removeEventListener('keydown', shortcut)
  document.removeEventListener('click', onOutsideClick)
  wide.removeEventListener('change', closeWide)
})
function top() { skip() }
</script>

<template>
<div @click="repeat">
  <button class="skip-link" @click="skip">跳至正文</button>
  <header ref="headerEl" class="top" @focusout="leaveHeader">
    <div class="wrap bar">
      <a class="brand" href="#/home" aria-label="少女乐队资料库">
        <RecordMark/>
        <span>少女乐队资料库<small aria-hidden="true">GIRLS BAND ARCHIVE</small></span>
      </a>
      <nav ref="nav" id="main-navigation" :class="{open:menu}" aria-label="主菜单">
        <a href="#/home" :aria-current="navId==='home'?'page':undefined">总览<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
        <a href="#/works" :aria-current="navId==='works'?'page':undefined">作品<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
        <a href="#/music" :aria-current="navId==='music'?'page':undefined">曲库<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
        <a href="#/people" :aria-current="navId==='people'?'page':undefined">人物<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
        <div class="nav-group" @focusout="leaveDropdown('story', $event)">
          <button
            ref="storyTrigger"
            type="button"
            class="nav-group-trigger"
            :class="{'is-active': storyActive}"
            :aria-expanded="openDropdown==='story'"
            aria-haspopup="menu"
            aria-controls="nav-menu-story"
            :aria-current="storyActive ? 'true' : undefined"
            @click="toggleDropdown('story')"
            @keydown="onTriggerKeydown('story', $event)"
          >
            <span>剧情与关系</span><ChevronDown class="nav-chevron" :size="14" aria-hidden="true" />
          </button>
          <div id="nav-menu-story" class="nav-dropdown" :class="{open: openDropdown==='story'}">
            <a href="#/timeline" :aria-current="navId==='timeline'?'page':undefined">剧情时间线<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
            <a href="#/graph" :aria-current="navId==='graph'?'page':undefined">人物关系图<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
          </div>
        </div>
        <a href="#/context" :aria-current="navId==='context'?'page':undefined">创作检索<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
        <div class="nav-group" @focusout="leaveDropdown('evidence', $event)">
          <button
            ref="evidenceTrigger"
            type="button"
            class="nav-group-trigger"
            :class="{'is-active': evidenceActive}"
            :aria-expanded="openDropdown==='evidence'"
            aria-haspopup="menu"
            aria-controls="nav-menu-evidence"
            :aria-current="evidenceActive ? 'true' : undefined"
            @click="toggleDropdown('evidence')"
            @keydown="onTriggerKeydown('evidence', $event)"
          >
            <span>考据</span><ChevronDown class="nav-chevron" :size="14" aria-hidden="true" />
          </button>
          <div id="nav-menu-evidence" class="nav-dropdown" :class="{open: openDropdown==='evidence'}">
            <a href="#/sources" :aria-current="navId==='sources'?'page':undefined">资料来源<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
            <a href="#/issues" :aria-current="navId==='issues'?'page':undefined">疑点清单<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
          </div>
        </div>
      </nav>
      <form class="quick" @submit.prevent="go" role="search">
        <button aria-label="搜索全库" class="icon"><Search :size="18" /></button>
        <input v-model="q" ref="search" type="search" name="q" autocomplete="off" aria-keyshortcuts="Control+k Meta+k" spellcheck="false" aria-label="搜索全库" placeholder="搜索全库…" />
        <kbd v-if="!q" aria-hidden="true">Ctrl K</kbd>
      </form>
      <button
        type="button"
        class="icon theme-toggle"
        :aria-label="themeAriaLabel"
        :title="themeAriaLabel"
        @click="cycleTheme"
      >
        <component :is="themeIcon" :size="17" aria-hidden="true" />
      </button>
      <button class="icon burger" ref="burger" aria-controls="main-navigation" @click="toggleMenu" :aria-expanded="menu" aria-label="导航菜单">
        <X v-if="menu"/><Menu v-else/>
      </button>
    </div>
  </header>
  <button v-if="menu" tabindex="-1" aria-label="关闭菜单" class="scrim small-only" @mousedown.prevent @click="closeMenu"></button>
  <main ref="main" tabindex="-1" class="wrap" :class="'view-'+(page?route.name:'missing')">
    <div v-if="error" role="alert" class="empty"><p>{{error}}</p><button class="btn" @click="boot"><RefreshCw :size="15"/>重新连接</button></div>
    <div v-else-if="!lib" class="empty" role="status"><Headphones/> 正在打开资料库…</div>
    <component v-else-if="page" :is="page" :key="key"/>
    <div v-else class="empty">没有找到这个页面。<a href="#/home" class="link">返回总览</a></div>
  </main>
  <footer class="wrap">
    <a class="footer-brand" href="#/home"><RecordMark/>少女乐队资料库</a>
    <span>资料与解读含后续剧情<button @click="credits.showModal()" aria-haspopup="dialog">配图出处</button></span>
  </footer>
  <dialog class="credits" ref="credits" aria-labelledby="credit-title" @click.self="credits.close()">
    <div>
      <div class="title-row"><h2 id="credit-title">配图出处</h2>
        <button class="icon" aria-label="关闭出处" @click="credits.close()" autofocus><X :size="20"/></button>
      </div>
      <div class="lines">
        <a v-for="[subject,source,url] in imageSources" :key="url" :href="url" target="_blank" rel="noreferrer noopener">
          <span>{{subject}}<small>{{source}}</small></span><ArrowUpRight :size="16"/>
        </a>
      </div>
      <p class="hint">曲库封面来自对应的 Apple Music 发行页。人物图片的出处列在各自的图鉴中。</p>
    </div>
  </dialog>
  <button v-show="scrolled" class="to-top icon" @click="top" aria-label="回到顶部"><ArrowUp :size="20"/></button>
</div>
</template>
