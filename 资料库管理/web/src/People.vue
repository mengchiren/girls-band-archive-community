<script setup>
import { ref, computed, nextTick, onMounted, shallowRef, watch } from 'vue'
import {
  ArrowUpRight, ArrowLeft, ArrowRight, Search, Route, Network,
  PencilLine, Image, RefreshCw, X, SlidersHorizontal, BookOpen,
  UsersRound, AlertCircle, FlaskConical, ChevronDown
} from 'lucide-vue-next'
import { lib, by, people, query, route, routeTo, updateRoute, personMatch, groups, folderName, docLink, unitName, label, watchOrder } from './library'
import { localPortrait, mediaData } from './media'
import { getCharTheme, isCoreCharacter } from './charThemes'
import { resolveBandSkin } from './bandSkins'
import { getWorkByWorld, workRoute } from './workCatalog'
import MediaPager from './MediaPager.vue'
import PortraitImage from './PortraitImage.vue'
import PortraitGallery from './PortraitGallery.vue'
import BandStrip from './BandStrip.vue'
import BandStage from './BandStage.vue'

const BAND_TABS = [
  { key: 'all', label: '全部', world: '', group: '', workKey: 'BD' },
  { key: 'KON', label: '轻音少女', world: 'KON', group: '放课后茶时', workKey: 'KON' },
  { key: 'MyGO', label: 'MyGO!!!!!', world: 'BD', group: 'MyGO!!!!!', workKey: 'MyGO' },
  { key: 'AveMujica', label: 'Ave Mujica', world: 'BD', group: 'Ave Mujica', workKey: 'AveMujica' },
  { key: 'GBC', label: '哭泣少女乐队', world: 'GBC', group: '无刺有刺', workKey: 'GBC' },
  { key: 'BTR', label: '孤独摇滚！', world: 'BTR', group: '結束バンド', workKey: 'BTR' },
]

const VALID_DETAIL_TABS = new Set(['dossier', 'scenes', 'relations', 'issues'])

const p = by(route.value.id), params = route.value.params
const world = ref(params.world || ''), q = ref(params.q || ''), group = ref(params.group || '')
const photo = ref(['has', 'missing'].includes(params.photo) ? params.photo : '')
const page = ref(Math.max(1, Number.parseInt(params.page, 10) || 1)), pageSize = 24
const portraits = shallowRef(null), loading = ref(true), error = ref(''), listing = ref(), searchInput = ref()
const filtersOpen = ref(Boolean(params.photo || (params.world && params.group && !BAND_TABS.some(t => t.world === params.world && t.group === params.group))))
const detailTab = ref(VALID_DETAIL_TABS.has(params.tab) ? params.tab : 'dossier')
const showAllScenes = ref(false)
const sceneWorkFilter = ref('')
let skipGroupReset = false

const activeFilterCount = computed(() => {
  let n = 0
  if (world.value) n++
  if (group.value) n++
  if (photo.value) n++
  return n
})

const portrait = person => portraits.value?.get(person.id)
const image = person => portrait(person)?.images.find(item => localPortrait(item.src))
const portraitCount = computed(() => {
  if (!p || !portraits.value) return null
  return (portrait(p)?.images || []).filter(item => localPortrait(item.src)).length
})
function framing(person) {
  const pic = image(person)
  if (!pic) return ''
  if (pic.kind === '立绘' && /^(BD|GBC)-/.test(person.id) && /\.(png|webp)$/i.test(pic.file)) return 'portrait-art'
  if (pic.kind === '头像') return 'portrait-face'
  if (pic.kind === '剧照') return 'portrait-still'
  return ''
}
function charStyle(person) {
  const t = getCharTheme(person)
  return {
    '--char-accent-light': t.accent,
    '--char-accent-dark': t.accentDark,
  }
}
const personTheme = computed(() => p ? getCharTheme(p) : null)
const bandSkin = computed(() => p ? resolveBandSkin(p) : { key: 'archive', tier: 3 })
const isTier1 = computed(() => bandSkin.value.tier === 1)
const isCore = computed(() => Boolean(p && isCoreCharacter(p.id)))
const worldCode = computed(() => p ? p.id.split('-')[0] : '')
const worldName = computed(() => p ? (by(worldCode.value)?.name || worldCode.value) : '')
const workHubForPerson = computed(() => {
  if (!p) return null
  if (p.group === 'MyGO!!!!!') return { slug: 'mygo', title: 'MyGO!!!!!' }
  if (p.group === 'Ave Mujica') return { slug: 'avemujica', title: 'Ave Mujica' }
  const hub = getWorkByWorld(worldCode.value)
  return hub ? { slug: hub.slug, title: hub.title } : null
})

const worldPrefix = p ? p.id.split('-')[0] + '-' : ''
const siblings = computed(() => {
  if (!p || !p.group) return []
  return people.value
    .filter(v => v.id.startsWith(worldPrefix) && v.group === p.group)
    .slice()
    .sort((a, b) => a.id.localeCompare(b.id))
})
const siblingIndex = computed(() => siblings.value.findIndex(v => v.id === p?.id))
const prevPerson = computed(() => {
  if (siblings.value.length < 2 || siblingIndex.value < 0) return null
  return siblings.value[(siblingIndex.value - 1 + siblings.value.length) % siblings.value.length]
})
const nextPerson = computed(() => {
  if (siblings.value.length < 2 || siblingIndex.value < 0) return null
  return siblings.value[(siblingIndex.value + 1) % siblings.value.length]
})

const available = computed(() => people.value.filter(v => !world.value || v.id.startsWith(world.value + '-')))
const bands = computed(() => groups(available.value, 'group'))
const list = computed(() => available.value.filter(v =>
  (!group.value || group.value === v.group) &&
  personMatch(q.value, v) &&
  (!photo.value || !portraits.value || Boolean(image(v)) === (photo.value === 'has'))
))
const pages = computed(() => Math.max(1, Math.ceil(list.value.length / pageSize)))
const visible = computed(() => list.value.slice((page.value - 1) * pageSize, page.value * pageSize))

/* Detail tabs data */
const roles = computed(() => p ? lib.value.events.filter(e => e.participants.some(x => x.person === p.id)).sort(watchOrder) : [])
const linked = computed(() => p ? lib.value.issues.filter(i => i.target === p.id) : [])

const sceneWorks = computed(() => {
  const seen = new Map()
  for (const e of roles.value) {
    const wId = by(e.unit)?.work
    if (wId && !seen.has(wId)) seen.set(wId, by(wId)?.title?.replace(/^BanG Dream!\s+(It's\s+)?/, '') || wId)
  }
  return [...seen.entries()].map(([id, title]) => ({ id, title }))
})

const filteredRoles = computed(() => {
  if (!sceneWorkFilter.value) return roles.value
  return roles.value.filter(e => by(e.unit)?.work === sceneWorkFilter.value)
})

const displayedRoles = computed(() => showAllScenes.value ? filteredRoles.value : filteredRoles.value.slice(0, 15))
const remainingRoles = computed(() => Math.max(0, filteredRoles.value.length - displayedRoles.value.length))

const topRelations = computed(() => {
  if (!p) return []
  const map = new Map()
  const ensure = id => {
    if (!map.has(id)) map.set(id, { id, events: 0, claims: 0, labels: new Set() })
    return map.get(id)
  }
  for (const e of roles.value) {
    for (const part of e.participants) {
      if (part.person && part.person !== p.id && part.person.includes('-CHAR-')) {
        ensure(part.person).events++
      }
    }
  }
  for (const c of lib.value.claims) {
    if (!c.relation) continue
    const target = c.relation.target
    if (target === p.id && c.subject?.includes('-CHAR-')) {
      const entry = ensure(c.subject)
      entry.claims++
      if (c.relation.type) entry.labels.add(label(c.relation.type))
    } else if (c.subject === p.id && target?.includes('-CHAR-')) {
      const entry = ensure(target)
      entry.claims++
      if (c.relation.type) entry.labels.add(label(c.relation.type))
    }
  }
  return [...map.values()]
    .sort((a, b) => b.claims - a.claims || b.events - a.events)
    .slice(0, 8)
    .map(item => ({
      ...item,
      person: by(item.id),
      tags: [...item.labels].slice(0, 2),
    }))
    .filter(item => item.person)
})

const fields = () => ({ world: world.value, q: q.value, group: group.value, photo: photo.value, page: page.value > 1 ? page.value : '' })
const indexURL = /^#\/(?:people|work\/)(?:\?|$|[\w-]+)/.test(params.from || '') ? params.from : '#/people'
function personURL(id) {
  const filters = query(fields())
  return '#/person/' + id + (filters ? '?' + query({ from: '#/people?' + filters }) : '')
}
function siblingURL(id) {
  return '#/person/' + id + (params.from ? '?' + query({ from: params.from }) : '')
}
function setDetailTab(next) {
  if (!VALID_DETAIL_TABS.has(next)) return
  detailTab.value = next
  const out = {}
  if (params.from) out.from = params.from
  if (next !== 'dossier') out.tab = next
  const hash = '#/person/' + p.id + (query(out) ? '?' + query(out) : '')
  if (hash !== location.hash) history.replaceState(history.state, '', hash)
}
function isTabActive(tab) {
  return world.value === tab.world && group.value === tab.group
}
function selectTab(tab) {
  skipGroupReset = world.value !== tab.world
  world.value = tab.world
  group.value = tab.group
  page.value = 1
  sync()
}
function sync() {
  if (route.value.name === 'people') updateRoute('people', fields())
}
async function reset() {
  world.value = group.value = q.value = photo.value = ''
  await nextTick()
  searchInput.value?.focus()
}
async function paginate(value) {
  page.value = value
  await nextTick()
  listing.value?.focus({ preventScroll: true })
  listing.value?.scrollIntoView({ block: 'start' })
}
async function load() {
  error.value = ''
  loading.value = true
  try {
    portraits.value = new Map((await mediaData('portraits')).map(record => [record.id, record]))
    if (page.value > pages.value) page.value = pages.value
  } catch (failure) {
    error.value = failure.message
  } finally {
    loading.value = false
  }
}
watch(world, () => {
  if (skipGroupReset) {
    skipGroupReset = false
    return
  }
  group.value = ''
})
watch([world, q, group, photo], () => {
  page.value = 1
  sync()
})
watch(page, sync)
watch(sceneWorkFilter, () => { showAllScenes.value = false })
onMounted(load)
</script>

<template>
<!-- ================= LIST VIEW ================= -->
<template v-if="route.name === 'people'">
  <div class="heading portrait-heading">
    <div>
      <span class="editorial-eyebrow">CHARACTER GALLERY</span>
      <h1>人物图鉴</h1>
    </div>
    <span class="count" aria-live="polite">{{ list.length }} 位人物</span>
  </div>

  <div class="people-toolbar">
    <div class="band-tabs" role="group" aria-label="快速切换作品或乐队">
      <button
        v-for="tab in BAND_TABS"
        :key="tab.key"
        type="button"
        class="band-tab"
        :class="['work-' + tab.workKey, { 'is-active': isTabActive(tab) }]"
        :aria-pressed="isTabActive(tab)"
        @click="selectTab(tab)"
      >
        <span class="band-tab-dot" aria-hidden="true"></span>
        <span>{{ tab.label }}</span>
      </button>
    </div>

    <div class="people-search-row">
      <label class="field">
        <Search :size="18" aria-hidden="true" />
        <input ref="searchInput" type="search" name="person" autocomplete="off" spellcheck="false" v-model="q" aria-label="搜索人物" placeholder="中文名、日文名、舞台名或乐队…" />
      </label>
      <button
        type="button"
        class="filter-toggle-btn"
        :aria-expanded="filtersOpen"
        aria-controls="people-more-filters"
        @click="filtersOpen = !filtersOpen"
      >
        <SlidersHorizontal :size="15" aria-hidden="true" />
        <span>筛选</span>
        <small v-if="activeFilterCount" class="filter-badge">{{ activeFilterCount }}</small>
      </button>
      <button v-if="world || group || q || photo" @click="reset" class="reset" type="button"><X :size="15" />重置</button>
    </div>

    <div v-show="filtersOpen" id="people-more-filters" class="controls portrait-filters">
      <select v-model="world" aria-label="世界">
        <option value="">全部世界</option>
        <option v-for="w in lib.worlds" :value="w.id" :key="w.id">{{ w.name }}</option>
      </select>
      <select v-model="group" aria-label="乐队或分类">
        <option value="">全部分组</option>
        <option v-for="b in bands" :key="b">{{ b }}</option>
      </select>
      <select v-model="photo" :disabled="!portraits" aria-label="图片情况">
        <option value="">全部图片状态</option>
        <option value="has">已收录图片</option>
        <option value="missing">暂无图片</option>
      </select>
    </div>
  </div>

  <p v-if="loading" class="media-portrait-status hint" role="status">正在加载本地人物图鉴…</p>
  <p v-else-if="error" class="media-portrait-status hint">{{ error }} <button class="more" @click="load"><RefreshCw :size="14" />重新加载图片</button></p>

  <div ref="listing" class="person-list portrait-list" role="region" tabindex="-1" aria-label="人物查询结果">
    <a v-for="v in visible" :key="v.id" :href="personURL(v.id)" :class="[v.id.split('-')[0], 'char-themed']" :style="charStyle(v)" :aria-label="v.name + (v.group ? ' · ' + v.group : '')">
      <div class="portrait-tile" :class="framing(v)">
        <span class="portrait-accent-bar" aria-hidden="true"></span>
        <PortraitImage v-if="portraits" :image="image(v)" alt="" defer-gif />
        <Image v-else :size="23" class="portrait-pending" aria-hidden="true" />
      </div>
      <div class="portrait-tile-text">
        <strong><span class="portrait-dot" aria-hidden="true"></span>{{ v.name }}</strong>
        <small>{{ v.group || by(v.id.split('-')[0])?.name }}</small>
        <ArrowUpRight :size="15" aria-hidden="true" />
      </div>
    </a>
  </div>
  <p v-if="!list.length" class="empty">没有匹配的人物。可试试其他名字或分组。</p>
  <MediaPager :page="page" :pages="pages" label="人物分页" @page="paginate" />
</template>

<!-- ================= NOT FOUND ================= -->
<div v-else-if="!p" class="empty">未找到该人物。<a href="#/people" class="link">查看全部</a></div>

<!-- ================= DETAIL VIEW ================= -->
<template v-else>
  <!-- Top crumb strip (NO duplicate BandStrip when Tier 1 five-band stage is active) -->
  <div class="portrait-subbar" :class="{ 'is-full-bleed-subbar wrap': isTier1 }">
    <div class="crumbs portrait-crumbs">
      <a v-if="workHubForPerson" class="more" :href="workRoute(workHubForPerson.slug)"><ArrowLeft :size="15" />{{ workHubForPerson.title }}</a>
      <span v-if="workHubForPerson" class="crumb-sep" aria-hidden="true">/</span>
      <a class="more" :href="indexURL">人物图鉴</a>
    </div>
    <BandStrip
      v-if="!isTier1 && siblings.length >= 2"
      :members="siblings"
      :current-id="p.id"
      :portraits="portraits"
      :link-for="siblingURL"
      :band-label="p.group"
    />
  </div>

  <!-- Stage / Archive card -->
  <div
    class="profile portrait-profile char-themed"
    :class="[p.id.split('-')[0], { 'band-stage': bandSkin.tier < 3, 'is-tier1-bleed': isTier1 }]"
    :data-skin="bandSkin.tier < 3 ? bandSkin.key : undefined"
    :data-tier="bandSkin.tier < 3 ? bandSkin.tier : undefined"
    :style="charStyle(p)"
  >
    <BandStage
      v-if="bandSkin.tier < 3"
      :p="p"
      :record="portrait(p)"
      :portraits="portraits"
      :theme="personTheme"
      :is-core="isCore"
      :portrait-count="portraitCount"
      :roles-count="roles.length"
      :issues-count="linked.length"
      :world-name="worldName"
      :siblings="siblings"
      :prev-person="prevPerson"
      :next-person="nextPerson"
      :link-for="siblingURL"
      :framing-class="framing(p)"
    />
    <template v-else>
      <div class="profile-copy">
        <div class="profile-eyebrow">
          <template v-if="personTheme?.role">
            <span>{{ personTheme.role }}</span>
            <template v-if="personTheme.stageName"><span class="eyebrow-sep" aria-hidden="true">·</span><span>{{ personTheme.stageName }}</span></template>
            <span class="eyebrow-sep" aria-hidden="true">·</span><span>{{ p.group || worldName }}</span>
          </template>
          <template v-else>
            <span>{{ worldName }}</span>
            <template v-if="p.group"><span class="eyebrow-sep" aria-hidden="true">/</span><span>{{ p.group }}</span></template>
          </template>
        </div>
        <h1>{{ p.name }}</h1>
        <div class="thin-rule" aria-hidden="true"></div>
        <p class="alias-list" v-if="p.aliases?.length"><span v-for="name in p.aliases" :key="name">{{ name }}</span></p>
        <p v-if="p.note" class="note quote-brackets">{{ p.note }}</p>
        <dl class="attr-table">
          <div class="attr-cell"><dt>所属世界</dt><dd>{{ worldName }}</dd></div>
          <div class="attr-cell"><dt>所属乐队</dt><dd>{{ p.group || '未分组' }}</dd></div>
          <div class="attr-cell"><dt>相关场景</dt><dd>{{ roles.length }} 个</dd></div>
          <div class="attr-cell"><dt>待核差异</dt><dd>{{ linked.length }} 条</dd></div>
          <div class="attr-cell"><dt>收录图片</dt><dd>{{ portraitCount === null ? '读取中' : portraitCount + ' 张' }}</dd></div>
          <div v-if="isCore" class="attr-cell"><dt>深读档案</dt><dd class="attr-study">已收录深读</dd></div>
        </dl>
        <div class="chips">
          <a class="primary" v-if="p.main" :href="docLink(p.main)">阅读主档 <ArrowUpRight :size="15" /></a>
          <a v-for="id in p.seasons" :href="docLink(id)" :key="id">{{ folderName(by(id)?.folder) }} 分季档 <ArrowUpRight :size="15" /></a>
          <a :href="routeTo('search', { q: p.name })">检索相关资料 <Search :size="14" /></a>
        </div>
      </div>
      <PortraitGallery
        v-if="portraits"
        :person="p"
        :record="portrait(p) || { images: [], note: '图鉴暂无此人的图片记录。' }"
        :theme="personTheme"
        :framing-class="framing(p)"
        :prev-person="prevPerson"
        :next-person="nextPerson"
        :link-for="siblingURL"
      />
      <div v-else-if="loading" class="portrait-stage-status bg-gridlines" role="status">
        <p class="media-portrait-status hint">正在加载本地图鉴…</p>
      </div>
      <div v-else-if="error" class="portrait-stage-status bg-gridlines">
        <p class="media-portrait-status hint">{{ error }} <button class="more" @click="load"><RefreshCw :size="14" />重新加载图片</button></p>
      </div>
    </template>
  </div>

  <!-- Lower tabbed section (replaces 97-line scene waterfall) -->
  <section class="person-lower" :class="{ wrap: isTier1 }" aria-label="人物延伸档案">
    <div class="person-tabs" role="tablist" aria-label="人物资料切签">
      <button type="button" role="tab" :aria-selected="detailTab === 'dossier'" :class="{ 'is-active': detailTab === 'dossier' }" @click="setDetailTab('dossier')">
        <BookOpen :size="15" aria-hidden="true" />人物档案
      </button>
      <button v-if="roles.length" type="button" role="tab" :aria-selected="detailTab === 'scenes'" :class="{ 'is-active': detailTab === 'scenes' }" @click="setDetailTab('scenes')">
        <Route :size="15" aria-hidden="true" />出场场景 <small>{{ roles.length }}</small>
      </button>
      <button v-if="topRelations.length" type="button" role="tab" :aria-selected="detailTab === 'relations'" :class="{ 'is-active': detailTab === 'relations' }" @click="setDetailTab('relations')">
        <UsersRound :size="15" aria-hidden="true" />人物关系 <small>{{ topRelations.length }}</small>
      </button>
      <button v-if="linked.length" type="button" role="tab" :aria-selected="detailTab === 'issues'" :class="{ 'is-active': detailTab === 'issues' }" @click="setDetailTab('issues')">
        <AlertCircle :size="15" aria-hidden="true" />待核差异 <small>{{ linked.length }}</small>
      </button>
      <a class="person-studio-link" :href="roles.length ? routeTo('context', { person: p.id }) : routeTo('search', { q: p.name })">
        <FlaskConical :size="14" aria-hidden="true" />研究台查证
      </a>
    </div>

    <!-- Tab: 人物档案 -->
    <div v-if="detailTab === 'dossier'" class="person-tabpanel" role="tabpanel">
      <div class="dossier-grid">
        <div class="dossier-card">
          <h3>档案简介与别名</h3>
          <p v-if="p.note" class="dossier-note">{{ p.note }}</p>
          <p v-else class="hint">暂无额外简介，可打开主档阅读完整资料。</p>
          <p v-if="p.aliases?.length" class="alias-list">
            <span v-for="name in p.aliases" :key="name">{{ name }}</span>
          </p>
        </div>
        <div class="dossier-card">
          <h3>阅读与研究入口</h3>
          <div class="chips dossier-actions">
            <a v-if="p.main" class="primary" :href="docLink(p.main)">阅读主档 <ArrowUpRight :size="15" /></a>
            <a v-if="isCore && p.main" class="study-link" :href="docLink(p.main, 'character-study')">人物深读 <ArrowUpRight :size="14" /></a>
            <a v-for="id in p.seasons" :key="id" :href="docLink(id)">{{ folderName(by(id)?.folder) }} 分季档 <ArrowUpRight :size="14" /></a>
            <a v-if="roles.length" :href="routeTo('timeline', { person: p.id })"><Route :size="15" />剧情时间线</a>
            <a v-if="roles.length" :href="routeTo('graph', { person: p.id })"><Network :size="15" />人物关系</a>
            <a v-if="roles.length" :href="routeTo('context', { person: p.id })"><PencilLine :size="15" />创作检索</a>
            <a :href="routeTo('search', { q: p.name })"><Search :size="14" />全库检索</a>
          </div>
        </div>
      </div>
    </div>

    <!-- Tab: 出场场景 (paginated/limited, filterable by work) -->
    <div v-else-if="detailTab === 'scenes'" class="person-tabpanel" role="tabpanel">
      <div class="scene-filter-bar">
        <div v-if="sceneWorks.length > 1" class="scene-work-pills" role="group" aria-label="按作品筛选场景">
          <button type="button" :class="{ 'is-active': !sceneWorkFilter }" @click="sceneWorkFilter = ''">全部作品 ({{ roles.length }})</button>
          <button v-for="w in sceneWorks" :key="w.id" type="button" :class="{ 'is-active': sceneWorkFilter === w.id }" @click="sceneWorkFilter = w.id">{{ w.title }}</button>
        </div>
        <a class="more" :href="routeTo('timeline', { person: p.id })">在研究台打开完整时间线 <ArrowRight :size="14" /></a>
      </div>

      <div class="lines linked-events">
        <a v-for="e in displayedRoles" :key="e.id" :href="routeTo('timeline', { event: e.id })">
          <span>{{ e.name }}</span>
          <small>{{ unitName(e.unit) }}　·　{{ label(e.participants.find(x => x.person === p.id)?.role) }}</small>
          <ArrowRight :size="16" aria-hidden="true" />
        </a>
      </div>
      <div v-if="remainingRoles > 0" class="scene-expand-row">
        <button type="button" class="btn-outline" @click="showAllScenes = true">
          <ChevronDown :size="16" aria-hidden="true" />展开剩余 {{ remainingRoles }} 个场景
        </button>
      </div>
    </div>

    <!-- Tab: 人物关系 -->
    <div v-else-if="detailTab === 'relations'" class="person-tabpanel" role="tabpanel">
      <div class="relation-cards">
        <a
          v-for="rel in topRelations"
          :key="rel.id"
          class="relation-card char-themed"
          :style="charStyle(rel.person)"
          :href="siblingURL(rel.id)"
        >
          <div class="relation-card-thumb" :class="framing(rel.person)">
            <PortraitImage v-if="portraits" :image="image(rel.person)" alt="" defer-gif />
            <Image v-else :size="18" class="portrait-pending" aria-hidden="true" />
          </div>
          <div class="relation-card-copy">
            <strong><span class="portrait-dot" aria-hidden="true"></span>{{ rel.person.name }}</strong>
            <small>共同场景 {{ rel.events }} 个<template v-if="rel.claims"> · 关系记录 {{ rel.claims }} 条</template></small>
            <div v-if="rel.tags.length" class="relation-tags">
              <span v-for="t in rel.tags" :key="t">{{ t }}</span>
            </div>
          </div>
          <ArrowUpRight :size="15" aria-hidden="true" />
        </a>
      </div>
      <div class="scene-expand-row">
        <a class="btn-outline" :href="routeTo('graph', { person: p.id })">
          <Network :size="15" aria-hidden="true" />在研究台查看完整关系图
        </a>
      </div>
    </div>

    <!-- Tab: 待核差异 -->
    <div v-else-if="detailTab === 'issues'" class="person-tabpanel" role="tabpanel">
      <div v-for="i in linked" :key="i.id" class="warning portrait-warning">
        {{ i.note }} <a v-if="i.link" class="link" :href="i.link">原文</a>
      </div>
    </div>
  </section>
</template>
</template>
