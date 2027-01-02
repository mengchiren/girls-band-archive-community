<script setup>
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import {
  ArrowLeft, ArrowRight, ArrowUpRight, BookOpen, ChevronDown, CirclePause,
  Disc3, FlaskConical, Headphones, Image as ImageIcon, Route, Search, UsersRound, X
} from 'lucide-vue-next'
import { by, docLink, lib, order, pathLink, people, personMatch, readRoute, route, routeTo } from './library'
import { covers } from './covers'
import { getCharTheme } from './charThemes'
import { indexTrack, localPortrait, mediaData, musicWords, titleRank } from './media'
import { isTrackActive, songDisplayName, toggleTrack } from './player'
import { getWorkByFolder, getWorkBySlug, groupDocumentsBySection, trackMatchesWork, workRoute } from './workCatalog'
import PortraitImage from './PortraitImage.vue'
import MediaPager from './MediaPager.vue'
import sleeveIds from './sleeves.json'

const VALID_TABS = new Set(['overview', 'people', 'music', 'docs'])
const WORK_COLOR_VARS = {
  KON: 'var(--work-kon)',
  MyGO: 'var(--work-mygo)',
  AveMujica: 'var(--work-avemujica)',
  GBC: 'var(--work-gbc)',
  BTR: 'var(--work-btr)',
  BD: 'var(--work-bd)',
}

const hub = computed(() => {
  if (route.value.name === 'work') return getWorkBySlug(route.value.id)
  if (route.value.name === 'works' && route.value.params.folder) {
    return getWorkByFolder(route.value.params.folder)
  }
  return null
})

const tab = ref(VALID_TABS.has(route.value.params.tab) ? route.value.params.tab : 'overview')
watch(() => route.value.params.tab, val => {
  tab.value = VALID_TABS.has(val) ? val : 'overview'
})

function switchTab(next) {
  if (!VALID_TABS.has(next)) return
  tab.value = next
  if (hub.value && route.value.name === 'work') {
    const hash = workRoute(hub.value.slug, next)
    if (hash !== location.hash) {
      history.replaceState(history.state, '', hash)
      route.value = readRoute()
    }
  }
}

const accentVar = computed(() => WORK_COLOR_VARS[hub.value?.workKey] || 'var(--accent)')
const cover = computed(() => hub.value ? covers[hub.value.folder] : null)

/* Documents */
const workDocs = computed(() => hub.value
  ? lib.value.documents.filter(d => d.folder === hub.value.folder)
  : [])
const docQuery = ref('')
const filteredDocs = computed(() => {
  const q = docQuery.value.trim().toLowerCase()
  if (!q) return workDocs.value
  return workDocs.value.filter(d =>
    String(d.title || '').toLowerCase().includes(q) ||
    String(d.path || '').toLowerCase().includes(q) ||
    String(d.category || '').toLowerCase().includes(q)
  )
})
const docSections = computed(() => groupDocumentsBySection(filteredDocs.value))
const openSections = ref({})
watch([hub, docSections], ([currentHub, sections]) => {
  if (!currentHub) return
  const next = { ...openSections.value }
  for (const s of sections) {
    const key = currentHub.slug + ':' + s.key
    if (!(key in next)) next[key] = s.defaultOpen
  }
  openSections.value = next
}, { immediate: true })
function isSectionOpen(sec) {
  if (docQuery.value.trim()) return true
  if (!hub.value) return sec.defaultOpen
  return openSections.value[hub.value.slug + ':' + sec.key] ?? sec.defaultOpen
}
function toggleSection(sec) {
  if (!hub.value) return
  const key = hub.value.slug + ':' + sec.key
  openSections.value = { ...openSections.value, [key]: !isSectionOpen(sec) }
}

const starters = computed(() =>
  (hub.value?.starters || []).map(item => ({ ...item, url: pathLink(item.path) })).filter(item => item.url)
)
const relatedBD = computed(() =>
  (hub.value?.relatedBangDream || []).map(item => ({ ...item, url: pathLink(item.path) })).filter(item => item.url)
)

/* People */
const portraits = shallowRef(null)
const portraitLoading = ref(false)
const peopleQuery = ref('')
const workPeople = computed(() => {
  const h = hub.value
  if (!h) return []
  if (h.world) return people.value.filter(p => p.id.startsWith(h.world + '-'))
  return people.value
})
const mainBandPeople = computed(() => {
  const h = hub.value
  if (!h?.bandGroup) return []
  return workPeople.value
    .filter(p => p.group === h.bandGroup)
    .slice()
    .sort((a, b) => a.id.localeCompare(b.id))
})
const otherPeopleGroups = computed(() => {
  const h = hub.value
  if (!h) return []
  const q = peopleQuery.value.trim()
  const mainIds = new Set(mainBandPeople.value.map(p => p.id))
  const rest = workPeople.value.filter(p => !mainIds.has(p.id) && personMatch(q, p))
  const map = new Map()
  for (const person of rest) {
    const g = person.group || '其他人物'
    if (!map.has(g)) map.set(g, [])
    map.get(g).push(person)
  }
  return [...map.entries()]
    .sort((a, b) => b[1].length - a[1].length || order(a[0], b[0]))
    .map(([group, members]) => ({ group, members: members.slice().sort((a, b) => a.id.localeCompare(b.id)) }))
})
const filteredMainBand = computed(() => {
  const q = peopleQuery.value.trim()
  return mainBandPeople.value.filter(p => personMatch(q, p))
})
function portraitOf(person) {
  return portraits.value?.get(person.id)?.images?.find(item => localPortrait(item.src)) || null
}
function charStyle(person) {
  const t = getCharTheme(person)
  return { '--char-accent-light': t.accent, '--char-accent-dark': t.accentDark }
}
function framing(person) {
  const pic = portraitOf(person)
  if (!pic) return ''
  if (pic.kind === '立绘' && /^(BD|GBC)-/.test(person.id) && /\.(png|webp)$/i.test(pic.file)) return 'portrait-art'
  if (pic.kind === '头像') return 'portrait-face'
  if (pic.kind === '剧照') return 'portrait-still'
  return ''
}
function personHref(id) {
  const back = hub.value?.world ? `#/people?world=${hub.value.world}` : '#/people'
  return `#/person/${id}?from=${encodeURIComponent(back)}`
}

/* Music */
const allTracks = shallowRef(null)
const musicLoading = ref(false)
const musicKind = ref('original') // 'original' | 'cover' | 'all'
const musicQuery = ref('')
const musicPage = ref(1)
const musicPageSize = 18

const workTracks = computed(() => {
  const h = hub.value
  if (!h?.musicFilter || !allTracks.value) return []
  return allTracks.value.filter(t => trackMatchesWork(t, h))
})
const featuredTracks = computed(() => {
  const base = workTracks.value.filter(t => t.category !== '翻唱' && t.rank < 6)
  const withPreview = base.filter(t => t.access?.['试听']?.length)
  const pool = withPreview.length >= 4 ? withPreview : base
  return pool
    .slice()
    .sort((a, b) => a.rank - b.rank || (b.date || '').localeCompare(a.date || '') || a.id.localeCompare(b.id))
    .slice(0, 6)
})
const filteredMusic = computed(() => {
  const words = musicWords(musicQuery.value)
  return workTracks.value.filter(t => {
    if (musicKind.value === 'original' && t.category === '翻唱') return false
    if (musicKind.value === 'cover' && t.category !== '翻唱') return false
    return words.every(w => t.fields.some(f => f.includes(w)))
  }).sort((a, b) =>
    titleRank(a, words) - titleRank(b, words) ||
    a.rank - b.rank ||
    (a.category === '翻唱') - (b.category === '翻唱') ||
    Number(!Object.keys(a.access).length) - Number(!Object.keys(b.access).length) ||
    (b.date || '').localeCompare(a.date || '') || a.id.localeCompare(b.id)
  )
})
const musicPages = computed(() => Math.max(1, Math.ceil(filteredMusic.value.length / musicPageSize)))
const visibleMusic = computed(() => filteredMusic.value.slice((musicPage.value - 1) * musicPageSize, musicPage.value * musicPageSize))
watch([musicKind, musicQuery, hub], () => { musicPage.value = 1 })

const hasMusicTab = computed(() => Boolean(hub.value?.musicFilter))
const timelineHref = computed(() => hub.value?.world ? routeTo('timeline', { world: hub.value.world }) : '#/timeline')
const contextHref = computed(() => {
  const map = { KON: 'KON-TV', BTR: 'BTR-TV', GBC: 'GBC-TV', BD: 'BD-TV' }
  return map[hub.value?.world] ? routeTo('context', { track: map[hub.value.world] }) : '#/context'
})
const graphHref = computed(() => {
  const first = mainBandPeople.value[0]
  return first ? routeTo('graph', { person: first.id }) : '#/graph'
})
const sourcesHref = computed(() => hub.value ? routeTo('sources', { folder: hub.value.folder }) : '#/sources')

async function loadMedia() {
  if (!portraits.value && !portraitLoading.value) {
    portraitLoading.value = true
    try {
      portraits.value = new Map((await mediaData('portraits')).map(r => [r.id, r]))
    } catch {} finally { portraitLoading.value = false }
  }
  if (hasMusicTab.value && !allTracks.value && !musicLoading.value) {
    musicLoading.value = true
    try {
      allTracks.value = (await mediaData('music')).map(indexTrack)
    } catch {} finally { musicLoading.value = false }
  }
}

onMounted(loadMedia)
watch(hub, loadMedia)
</script>

<template>
  <div v-if="!hub" class="empty">
    没有找到这个作品。
    <a class="link" href="#/home">返回首页</a>
  </div>
  <div v-else class="workhub" :class="'work-' + hub.workKey" :style="{ '--hub-accent': accentVar }">
    <div class="hub-breadcrumb">
      <a class="more" href="#/home"><ArrowLeft :size="15" aria-hidden="true" />全部作品</a>
    </div>

    <header class="hub-hero">
      <div class="hub-hero-copy">
        <span class="hub-eyebrow">{{ hub.subtitle }}</span>
        <h1>{{ hub.title }}</h1>
        <p class="hub-tagline">{{ hub.tagline }}</p>
        <div class="hub-stats" aria-label="资料统计">
          <span><b>{{ workDocs.length }}</b> 篇资料</span>
          <span v-if="hub.world"><b>{{ workPeople.length }}</b> 位人物</span>
          <span v-if="hasMusicTab && allTracks"><b>{{ workTracks.length }}</b> 条曲目版本</span>
        </div>
      </div>
      <div v-if="cover" class="hub-hero-art" aria-hidden="true">
        <img :src="cover.image" alt="" width="480" height="320" :style="{ objectPosition: cover.focus }" />
      </div>
    </header>

    <div class="hub-tabs" role="tablist" aria-label="作品浏览切签">
      <button type="button" role="tab" :aria-selected="tab === 'overview'" :class="{ 'is-active': tab === 'overview' }" @click="switchTab('overview')">
        <BookOpen :size="15" aria-hidden="true" />概览导读
      </button>
      <button v-if="hub.world" type="button" role="tab" :aria-selected="tab === 'people'" :class="{ 'is-active': tab === 'people' }" @click="switchTab('people')">
        <UsersRound :size="15" aria-hidden="true" />人物 <small>{{ mainBandPeople.length || workPeople.length }}</small>
      </button>
      <button v-if="hasMusicTab" type="button" role="tab" :aria-selected="tab === 'music'" :class="{ 'is-active': tab === 'music' }" @click="switchTab('music')">
        <Disc3 :size="15" aria-hidden="true" />曲库 <small v-if="allTracks">{{ workTracks.length }}</small>
      </button>
      <button type="button" role="tab" :aria-selected="tab === 'docs'" :class="{ 'is-active': tab === 'docs' }" @click="switchTab('docs')">
        <Route :size="15" aria-hidden="true" />剧情与专题 <small>{{ workDocs.length }}</small>
      </button>
    </div>

    <!-- Tab 1: 概览导读 -->
    <div v-if="tab === 'overview'" class="hub-panel" role="tabpanel">
      <section v-if="starters.length" class="hub-block" aria-labelledby="hub-starters-title">
        <div class="section-head">
          <h2 id="hub-starters-title">从这里开始读</h2>
          <button type="button" class="more" @click="switchTab('docs')">浏览全部 {{ workDocs.length }} 篇 <ArrowRight :size="14" aria-hidden="true" /></button>
        </div>
        <div class="starter-grid">
          <a v-for="s in starters" :key="s.path" class="starter-card" :href="s.url">
            <div class="starter-card-top">
              <strong>{{ s.title }}</strong>
              <ArrowUpRight :size="16" aria-hidden="true" />
            </div>
            <p>{{ s.desc }}</p>
          </a>
        </div>
      </section>

      <section v-if="mainBandPeople.length" class="hub-block" aria-labelledby="hub-band-title">
        <div class="section-head">
          <h2 id="hub-band-title">{{ hub.bandName }} 成员</h2>
          <button type="button" class="more" @click="switchTab('people')">查看全部 {{ workPeople.length }} 位人物 <ArrowRight :size="14" aria-hidden="true" /></button>
        </div>
        <div class="hub-member-grid">
          <a
            v-for="person in mainBandPeople"
            :key="person.id"
            class="hub-member-card char-themed"
            :style="charStyle(person)"
            :href="personHref(person.id)"
          >
            <div class="hub-member-thumb" :class="framing(person)">
              <span class="portrait-accent-bar" aria-hidden="true"></span>
              <PortraitImage v-if="portraits" :image="portraitOf(person)" alt="" defer-gif />
              <ImageIcon v-else :size="20" class="portrait-pending" aria-hidden="true" />
            </div>
            <div class="hub-member-text">
              <strong><span class="portrait-dot" aria-hidden="true"></span>{{ person.name }}</strong>
              <small>{{ getCharTheme(person)?.stageName || getCharTheme(person)?.role || person.group }}</small>
            </div>
          </a>
        </div>
      </section>

      <section v-if="featuredTracks.length" class="hub-block" aria-labelledby="hub-music-title">
        <div class="section-head">
          <h2 id="hub-music-title">代表曲目</h2>
          <button type="button" class="more" @click="switchTab('music')">全部 {{ workTracks.length }} 条曲目 <ArrowRight :size="14" aria-hidden="true" /></button>
        </div>
        <div class="hub-track-grid">
          <article v-for="song in featuredTracks" :key="song.id" class="hub-track-card">
            <div class="hub-track-sleeve" aria-hidden="true">
              <img v-if="sleeveIds[song.id]" :src="'./assets/sleeves/' + sleeveIds[song.id] + '.jpg'" alt="" loading="lazy" width="56" height="56" />
              <Disc3 v-else :size="20" />
            </div>
            <div class="hub-track-info">
              <strong>{{ song.title }}</strong>
              <small>{{ [song.artist, song.version].filter(Boolean).join(' · ') }}</small>
            </div>
            <button
              v-if="song.access?.['试听']?.[0]?.inline"
              type="button"
              class="hub-play-btn"
              :class="{ 'is-playing': isTrackActive(song, song.access['试听'][0]) }"
              :aria-label="(isTrackActive(song, song.access['试听'][0]) ? '暂停试听 ' : '试听 ') + songDisplayName(song)"
              @click="toggleTrack(song, song.access['试听'][0])"
            >
              <CirclePause v-if="isTrackActive(song, song.access['试听'][0])" :size="16" aria-hidden="true" />
              <Headphones v-else :size="16" aria-hidden="true" />
              <span>{{ isTrackActive(song, song.access['试听'][0]) ? '暂停' : '试听' }}</span>
            </button>
          </article>
        </div>
      </section>

      <section v-if="relatedBD.length" class="hub-block" aria-labelledby="hub-related-bd">
        <div class="section-head">
          <h2 id="hub-related-bd">邦多利统一延伸档案</h2>
          <a href="#/work/bangdream" class="more">进入邦多利统一库 <ArrowRight :size="14" aria-hidden="true" /></a>
        </div>
        <div class="starter-grid">
          <a v-for="item in relatedBD" :key="item.path" class="starter-card is-subtle" :href="item.url">
            <div class="starter-card-top">
              <strong>{{ item.title }}</strong>
              <ArrowUpRight :size="15" aria-hidden="true" />
            </div>
            <p>{{ item.desc }}</p>
          </a>
        </div>
      </section>

      <aside class="hub-studio-strip" aria-label="研究台快捷工具">
        <span class="hub-studio-label"><FlaskConical :size="15" aria-hidden="true" />需要深入查证？</span>
        <div class="hub-studio-links">
          <a :href="timelineHref">剧情时间线</a>
          <a :href="graphHref">人物关系图</a>
          <a :href="contextHref">防剧透创作检索</a>
          <a :href="sourcesHref">资料来源</a>
        </div>
      </aside>
    </div>

    <!-- Tab 2: 人物 -->
    <div v-else-if="tab === 'people'" class="hub-panel" role="tabpanel">
      <div class="hub-inline-bar">
        <label class="field">
          <Search :size="16" aria-hidden="true" />
          <input v-model="peopleQuery" type="search" placeholder="筛选本作人物或分组…" aria-label="筛选本作人物" />
        </label>
        <button v-if="peopleQuery" type="button" class="reset" @click="peopleQuery = ''"><X :size="14" />清除</button>
      </div>

      <section v-if="filteredMainBand.length" class="hub-block">
        <div class="section-head">
          <h2>{{ hub.bandName }}</h2>
          <span class="count">{{ filteredMainBand.length }} 位</span>
        </div>
        <div class="person-list portrait-list">
          <a
            v-for="v in filteredMainBand"
            :key="v.id"
            :href="personHref(v.id)"
            :class="[v.id.split('-')[0], 'char-themed']"
            :style="charStyle(v)"
            :aria-label="v.name + (v.group ? ' · ' + v.group : '')"
          >
            <div class="portrait-tile" :class="framing(v)">
              <span class="portrait-accent-bar" aria-hidden="true"></span>
              <PortraitImage v-if="portraits" :image="portraitOf(v)" alt="" defer-gif />
              <ImageIcon v-else :size="22" class="portrait-pending" aria-hidden="true" />
            </div>
            <div class="portrait-tile-text">
              <strong><span class="portrait-dot" aria-hidden="true"></span>{{ v.name }}</strong>
              <small>{{ getCharTheme(v)?.stageName || v.group }}</small>
              <ArrowUpRight :size="15" aria-hidden="true" />
            </div>
          </a>
        </div>
      </section>

      <section v-for="grp in otherPeopleGroups" :key="grp.group" class="hub-block">
        <div class="section-head">
          <h2>{{ grp.group }}</h2>
          <span class="count">{{ grp.members.length }} 位</span>
        </div>
        <div class="person-list portrait-list">
          <a
            v-for="v in grp.members"
            :key="v.id"
            :href="personHref(v.id)"
            :class="[v.id.split('-')[0], 'char-themed']"
            :style="charStyle(v)"
          >
            <div class="portrait-tile" :class="framing(v)">
              <span class="portrait-accent-bar" aria-hidden="true"></span>
              <PortraitImage v-if="portraits" :image="portraitOf(v)" alt="" defer-gif />
              <ImageIcon v-else :size="22" class="portrait-pending" aria-hidden="true" />
            </div>
            <div class="portrait-tile-text">
              <strong><span class="portrait-dot" aria-hidden="true"></span>{{ v.name }}</strong>
              <small>{{ v.group || hub.title }}</small>
              <ArrowUpRight :size="15" aria-hidden="true" />
            </div>
          </a>
        </div>
      </section>
      <p v-if="!filteredMainBand.length && !otherPeopleGroups.length" class="empty">没有匹配的人物。</p>
    </div>

    <!-- Tab 3: 曲库 -->
    <div v-else-if="tab === 'music'" class="hub-panel" role="tabpanel">
      <div class="hub-inline-bar hub-music-bar">
        <label class="field">
          <Search :size="16" aria-hidden="true" />
          <input v-model="musicQuery" type="search" placeholder="筛选歌名、专辑或制作人员…" aria-label="筛选本作曲目" />
        </label>
        <div class="hub-pill-switch" role="group" aria-label="曲目类型筛选">
          <button type="button" :class="{ 'is-active': musicKind === 'original' }" @click="musicKind = 'original'">代表原曲</button>
          <button type="button" :class="{ 'is-active': musicKind === 'cover' }" @click="musicKind = 'cover'">翻唱</button>
          <button type="button" :class="{ 'is-active': musicKind === 'all' }" @click="musicKind = 'all'">全部</button>
        </div>
      </div>

      <p v-if="musicLoading" class="empty" role="status">正在读取曲目列表…</p>
      <p v-else-if="!visibleMusic.length" class="empty">没有匹配的曲目。</p>
      <template v-else>
        <div class="hub-music-list">
          <article v-for="song in visibleMusic" :key="song.id" class="hub-music-row">
            <div class="hub-track-sleeve" aria-hidden="true">
              <img v-if="sleeveIds[song.id]" :src="'./assets/sleeves/' + sleeveIds[song.id] + '.jpg'" alt="" loading="lazy" width="48" height="48" />
              <Disc3 v-else :size="18" />
            </div>
            <div class="hub-track-info">
              <strong>{{ song.title }}</strong>
              <small>{{ [song.artist, song.version, song.release].filter(Boolean).join(' · ') }}</small>
            </div>
            <div class="hub-music-actions">
              <button
                v-if="song.access?.['试听']?.[0]?.inline"
                type="button"
                class="hub-play-btn"
                :class="{ 'is-playing': isTrackActive(song, song.access['试听'][0]) }"
                :aria-label="(isTrackActive(song, song.access['试听'][0]) ? '暂停试听 ' : '试听 ') + songDisplayName(song)"
                @click="toggleTrack(song, song.access['试听'][0])"
              >
                <CirclePause v-if="isTrackActive(song, song.access['试听'][0])" :size="15" aria-hidden="true" />
                <Headphones v-else :size="15" aria-hidden="true" />
                <span>{{ isTrackActive(song, song.access['试听'][0]) ? '暂停' : '试听' }}</span>
              </button>
              <a class="more" :href="routeTo('music', { q: song.title })">详情</a>
            </div>
          </article>
        </div>
        <MediaPager :page="musicPage" :pages="musicPages" label="本作曲目分页" @page="p => (musicPage = p)" />
      </template>
    </div>

    <!-- Tab 4: 剧情与专题（按语义分区折叠，告别 200 篇平铺列表） -->
    <div v-else class="hub-panel" role="tabpanel">
      <div class="hub-inline-bar">
        <label class="field">
          <Search :size="16" aria-hidden="true" />
          <input v-model="docQuery" type="search" placeholder="筛选本作文章标题或路径…" aria-label="筛选本作文章" />
        </label>
        <button v-if="docQuery" type="button" class="reset" @click="docQuery = ''"><X :size="14" />清除</button>
        <span class="count">{{ filteredDocs.length }} 篇</span>
      </div>

      <p v-if="!docSections.length" class="empty">没有匹配的文档。</p>
      <div v-else class="hub-doc-sections">
        <section v-for="sec in docSections" :key="sec.key" class="hub-doc-section" :class="{ 'is-open': isSectionOpen(sec) }">
          <button
            type="button"
            class="hub-doc-section-head"
            :aria-expanded="isSectionOpen(sec)"
            @click="toggleSection(sec)"
          >
            <strong>{{ sec.label }}</strong>
            <span class="hub-doc-section-meta">{{ sec.docs.length }} 篇 <ChevronDown :size="16" aria-hidden="true" /></span>
          </button>
          <div v-show="isSectionOpen(sec)" class="hub-doc-list">
            <a v-for="doc in sec.docs" :key="doc.id" class="hub-doc-item" :href="docLink(doc.id)">
              <span class="ellipsis">{{ doc.title }}</span>
              <ArrowUpRight :size="14" aria-hidden="true" />
            </a>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
