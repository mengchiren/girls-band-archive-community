<script setup>
import { ref, computed, watch, onMounted, nextTick, onUnmounted } from 'vue'
import {
  Search, Menu, X, ArrowUp, ArrowUpRight, RefreshCw, Headphones,
  ChevronRight, Sun, BookOpen, Moon, FlaskConical
} from 'lucide-vue-next'
import { api, brand, by, lib, readRoute, route, routeTo, toAnchor, folderName } from './library'
import { getWorkByFolder } from './workCatalog'
import { resolveBandSkin } from './bandSkins'
import { currentTrack } from './player'
import Home from './Home.vue'
import WorkHub from './WorkHub.vue'
import People from './People.vue'
import Reader from './Reader.vue'
import Music from './Music.vue'
import Studio from './Studio.vue'
import MiniPlayer from './MiniPlayer.vue'
import RecordMark from './RecordMark.vue'

const PAGE_TITLES = {
  home: '首页',
  work: '作品',
  works: '作品',
  music: '曲库',
  people: '人物',
  person: '人物',
  studio: '研究台',
  timeline: '剧情时间线',
  graph: '人物关系图',
  sources: '资料来源',
  issues: '疑点清单',
  context: '创作检索',
  search: '全库文档检索',
}

const STUDIO_ROUTES = new Set(['studio', 'context', 'timeline', 'graph', 'sources', 'issues', 'search'])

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

/* Determine whether #/works should open WorkHub (single folder hub) or Studio docs search */
const isWorkFolderHub = computed(() => {
  const r = route.value
  if (r.name !== 'works') return false
  const folder = r.params.folder || ''
  if (!folder || !getWorkByFolder(folder)) return false
  return !r.params.q && !r.params.category && !r.params.page
})

const inStudio = computed(() => {
  const name = route.value.name
  return STUDIO_ROUTES.has(name) || (name === 'works' && !isWorkFolderHub.value)
})

const page = computed(() => {
  const name = route.value.name
  if (name === 'home') return Home
  if (name === 'work' || isWorkFolderHub.value) return WorkHub
  if (name === 'people' || name === 'person') return People
  if (name === 'music') return Music
  if (name === 'doc') return Reader
  if (inStudio.value) return Studio
  return null
})

const isFullBleedPerson = computed(() => {
  if (route.value.name !== 'person' || !lib.value) return false
  const p = by(route.value.id)
  if (!p) return false
  return resolveBandSkin(p).tier === 1
})

const navId = computed(() => {
  const name = route.value.name
  if (name === 'person') return 'people'
  if (name === 'doc' || name === 'work' || isWorkFolderHub.value) return 'home'
  if (inStudio.value) return 'studio'
  return name
})

const credits = ref(), burger = ref(), nav = ref(), main = ref(), headerEl = ref()
const key = ref(0)
const menu = ref(false), scrolled = ref(false), error = ref(''), q = ref(''), search = ref()

function closeMenu(restore = true) {
  if (!menu.value) return
  menu.value = false
  if (restore) burger.value?.focus()
}

async function toggleMenu() {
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
    : PAGE_TITLES[to.name] || PAGE_TITLES[navId.value] || '搜索'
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
  const from = route.value
  const to = readRoute()
  const sameDoc = to.name === 'doc' && from.name === 'doc' && from.id === to.id
  const sameWork = to.name === 'work' && from.name === 'work' && from.id === to.id
  const sameStudio = (STUDIO_ROUTES.has(to.name) || to.name === 'works') && (STUDIO_ROUTES.has(from.name) || from.name === 'works') && from.name === to.name && from.id === to.id
  if (!sameDoc && !sameWork && !sameStudio) key.value++
  route.value = to
  menu.value = false
  if (!sameDoc && !sameWork) {
    window.scrollTo(0, 0)
    nextTick(() => main.value?.focus({ preventScroll: true }))
  }
}

function shortcut(e) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k' && !document.querySelector('dialog[open], [aria-modal=true]')) {
    e.preventDefault()
    menu.value = false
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
    if (menu.value) closeMenu()
    else if (document.activeElement === search.value && !q.value) search.value.blur()
  }
}

function repeat(e) {
  const a = e.target.closest('a')
  if (!a?.hash || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
  const fromMenu = menu.value
  menu.value = false
  if (a.hash === location.hash && a.origin === location.origin) {
    if (fromMenu) nextTick(skip)
    else if (!route.value.anchor || !toAnchor(route.value.anchor)) window.scrollTo(0, 0)
  }
}

const onScroll = () => { scrolled.value = window.scrollY > 420 }
const wide = window.matchMedia('(min-width:956px)')
const closeWide = () => { closeMenu(false) }

onMounted(() => {
  window.addEventListener('hashchange', change)
  window.addEventListener('keydown', shortcut)
  window.addEventListener('scroll', onScroll, { passive: true })
  wide.addEventListener('change', closeWide)
  boot()
})
onUnmounted(() => {
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('hashchange', change)
  window.removeEventListener('keydown', shortcut)
  wide.removeEventListener('change', closeWide)
})
function top() { skip() }
</script>

<template>
<div class="app-shell" :class="{ 'has-mini-player': Boolean(currentTrack), 'in-studio': inStudio }" @click="repeat">
  <button class="skip-link" @click="skip">跳至正文</button>
  <header ref="headerEl" class="top" @focusout="leaveHeader">
    <div class="wrap bar">
      <a class="brand" href="#/home" aria-label="少女乐队资料库">
        <RecordMark/>
        <span class="brand-text">
          <strong class="brand-title">少女乐队资料库</strong>
          <small class="brand-sub" aria-hidden="true">GIRLS BAND ARCHIVE</small>
        </span>
      </a>
      <nav ref="nav" id="main-navigation" :class="{open:menu}" aria-label="主菜单">
        <a href="#/home" :aria-current="navId==='home'?'page':undefined">首页<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
        <a href="#/people" :aria-current="navId==='people'?'page':undefined">人物<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
        <a href="#/music" :aria-current="navId==='music'?'page':undefined">曲库<ChevronRight class="small-only" :size="16" aria-hidden="true" /></a>
        <div class="mobile-studio-group small-only" role="group" aria-label="后台研究台">
          <span class="mobile-nav-label">研究台工具</span>
          <a href="#/context" :aria-current="route.name==='context'?'page':undefined">创作检索<ChevronRight :size="16" aria-hidden="true" /></a>
          <a href="#/timeline" :aria-current="route.name==='timeline'?'page':undefined">剧情时间线<ChevronRight :size="16" aria-hidden="true" /></a>
          <a href="#/graph" :aria-current="route.name==='graph'?'page':undefined">人物关系图<ChevronRight :size="16" aria-hidden="true" /></a>
          <a href="#/sources" :aria-current="route.name==='sources'?'page':undefined">资料来源<ChevronRight :size="16" aria-hidden="true" /></a>
          <a href="#/issues" :aria-current="route.name==='issues'?'page':undefined">疑点清单<ChevronRight :size="16" aria-hidden="true" /></a>
          <a href="#/search" :aria-current="route.name==='search'?'page':undefined">全库文档检索<ChevronRight :size="16" aria-hidden="true" /></a>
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
      <a
        href="#/studio"
        class="studio-entry"
        :class="{ 'is-active': inStudio }"
        :aria-current="inStudio ? 'page' : undefined"
        title="进入研究台（创作检索、时间线、关系图、来源与疑点）"
      >
        <FlaskConical :size="15" aria-hidden="true" />
        <span>研究台</span>
      </a>
      <button class="icon burger" ref="burger" aria-controls="main-navigation" @click="toggleMenu" :aria-expanded="menu" aria-label="导航菜单">
        <X v-if="menu"/><Menu v-else/>
      </button>
    </div>
  </header>
  <button v-if="menu" tabindex="-1" aria-label="关闭菜单" class="scrim small-only" @mousedown.prevent @click="closeMenu"></button>
  <main ref="main" tabindex="-1" class="wrap" :class="['view-'+(page?route.name:'missing'), { 'is-full-bleed': isFullBleedPerson }]">
    <div v-if="error" role="alert" class="empty"><p>{{error}}</p><button class="btn" @click="boot"><RefreshCw :size="15"/>重新连接</button></div>
    <div v-else-if="!lib" class="empty" role="status"><Headphones/> 正在打开资料库…</div>
    <component v-else-if="page" :is="page" :key="key"/>
    <div v-else class="empty">没有找到这个页面。<a href="#/home" class="link">返回首页</a></div>
  </main>
  <footer class="wrap">
    <a class="footer-brand" href="#/home"><RecordMark/><span class="footer-brand-title">少女乐队资料库</span></a>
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
  <MiniPlayer />
  <button v-show="scrolled" class="to-top icon" @click="top" aria-label="回到顶部"><ArrowUp :size="20"/></button>
</div>
</template>
