<script setup>
import { ref,computed,nextTick,onMounted,shallowRef,watch } from 'vue'
import { ArrowUpRight, ArrowLeft, ArrowRight, Search, Route, Network, PencilLine, Image, RefreshCw, X, Sparkles } from 'lucide-vue-next'
import { lib, by, people, query, route, routeTo, updateRoute, personMatch, groups, folderName, docLink, unitName, label, watchOrder } from './library'
import { localPortrait, mediaData } from './media'
import { getCharTheme, isCoreCharacter } from './charThemes'
import MediaPager from './MediaPager.vue'
import PortraitImage from './PortraitImage.vue'
import PortraitGallery from './PortraitGallery.vue'
import BandStrip from './BandStrip.vue'
import BandStage from './BandStage.vue'
import { resolveBandSkin } from './bandSkins'

const BAND_TABS = [
  { key: 'all', label: '全部', world: '', group: '', workKey: 'BD' },
  { key: 'KON', label: '轻音少女', world: 'KON', group: '放课后茶时', workKey: 'KON' },
  { key: 'MyGO', label: 'MyGO!!!!!', world: 'BD', group: 'MyGO!!!!!', workKey: 'MyGO' },
  { key: 'AveMujica', label: 'Ave Mujica', world: 'BD', group: 'Ave Mujica', workKey: 'AveMujica' },
  { key: 'GBC', label: '哭泣少女乐队', world: 'GBC', group: '无刺有刺', workKey: 'GBC' },
  { key: 'BTR', label: '孤独摇滚！', world: 'BTR', group: '結束バンド', workKey: 'BTR' },
]

const p=by(route.value.id), params=route.value.params
const world=ref(params.world||''), q=ref(params.q||''), group=ref(params.group||'')
const photo = ref(['has','missing'].includes(params.photo) ? params.photo : '')
const page = ref(Math.max(1, Number.parseInt(params.page, 10) || 1)), pageSize = 24
const portraits = shallowRef(null), loading = ref(true), error = ref(''), listing = ref(), searchInput = ref()
let skipGroupReset = false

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
const isCore = computed(() => Boolean(p && isCoreCharacter(p.id)))
const worldName = computed(() => p ? (by(p.id.split('-')[0])?.name || p.id.split('-')[0]) : '')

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

const available=computed(()=>people.value.filter(v=>!world.value||v.id.startsWith(world.value+'-')))
const bands=computed(()=>groups(available.value,'group'))
const list=computed(()=>available.value.filter(v=>(!group.value||group.value===v.group)&&personMatch(q.value,v) &&
  (!photo.value || !portraits.value || Boolean(image(v)) === (photo.value === 'has'))))
const pages = computed(() => Math.max(1, Math.ceil(list.value.length / pageSize)))
const visible = computed(() => list.value.slice((page.value - 1) * pageSize, page.value * pageSize))
const roles=computed(()=>p&&lib.value.events.filter(e=>e.participants.some(x=>x.person===p.id)).sort(watchOrder))
const linked=computed(()=>p&&lib.value.issues.filter(i=>i.target===p.id))
const fields = () => ({ world: world.value, q: q.value, group: group.value, photo: photo.value, page: page.value > 1 ? page.value : '' })
const indexURL = /^#\/people(?:\?|$)/.test(params.from || '') ? params.from : '#/people'
function personURL(id) {
  const filters = query(fields())
  return '#/person/'+id+(filters?'?'+query({from:'#/people?'+filters}):'')
}
function siblingURL(id) {
  return '#/person/' + id + (params.from ? '?' + query({ from: params.from }) : '')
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
watch([world,q,group,photo],()=>{
  page.value = 1
  sync()
})
watch(page,sync)
onMounted(load)
</script>
<template>
<template v-if="route.name==='people'">
  <div class="heading portrait-heading"><div><h1>人物档案</h1></div><span class="count" aria-live="polite">{{list.length}} 位人物</span></div>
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
      <span>{{tab.label}}</span>
    </button>
  </div>
  <div class="controls portrait-filters">
    <label class="field"><Search :size="18" aria-hidden="true"/><input ref="searchInput" type="search" name="person" autocomplete="off" spellcheck="false" v-model="q" aria-label="搜索人物" placeholder="中文名、日文名、舞台名或乐队…"/></label>
    <select v-model="world" aria-label="世界"><option value="">全部世界</option><option v-for="w in lib.worlds" :value="w.id" :key="w.id">{{w.name}}</option></select>
    <select v-model="group" aria-label="乐队或分类"><option value="">全部分组</option><option v-for="b in bands" :key="b">{{b}}</option></select>
    <select v-model="photo" :disabled="!portraits" aria-label="图片情况"><option value="">全部图片状态</option><option value="has">已收录图片</option><option value="missing">暂无图片</option></select>
    <button v-if="world||group||q||photo" @click="reset" class="reset" type="button"><X :size="15"/>重置</button>
  </div>
  <p v-if="loading" class="media-portrait-status hint" role="status">正在加载本地人物图鉴…</p>
  <p v-else-if="error" class="media-portrait-status hint">{{error}} <button class="more" @click="load"><RefreshCw :size="14"/>重新加载图片</button></p>
  <div ref="listing" class="person-list portrait-list" role="region" tabindex="-1" aria-label="人物查询结果">
    <a v-for="v in visible" :key="v.id" :href="personURL(v.id)" :class="[v.id.split('-')[0], 'char-themed']" :style="charStyle(v)" :aria-label="v.name+(v.group?' · '+v.group:'')">
      <div class="portrait-tile" :class="framing(v)">
        <span class="portrait-accent-bar" aria-hidden="true"></span>
        <PortraitImage v-if="portraits" :image="image(v)" alt="" defer-gif/>
        <Image v-else :size="23" class="portrait-pending" aria-hidden="true"/>
      </div>
      <div class="portrait-tile-text"><strong><span class="portrait-dot" aria-hidden="true"></span>{{v.name}}</strong><small>{{v.group||by(v.id.split('-')[0])?.name}}</small><ArrowUpRight :size="15" aria-hidden="true"/></div>
    </a>
  </div>
  <p v-if="!list.length" class="empty">没有匹配的人物。可试试其他名字或分组。</p>
  <MediaPager :page="page" :pages="pages" label="人物分页" @page="paginate"/>
</template>
<div v-else-if="!p" class="empty">未找到该人物。<a href="#/people" class="link">查看全部</a></div>
<template v-else>
  <div class="portrait-subbar">
    <div class="crumbs portrait-crumbs"><a class="more" :href="indexURL"><ArrowLeft :size="15"/>人物档案</a></div>
    <BandStrip
      v-if="siblings.length >= 2"
      :members="siblings"
      :current-id="p.id"
      :portraits="portraits"
      :link-for="siblingURL"
      :band-label="p.group"
    />
  </div>
  <div class="profile portrait-profile char-themed" :class="[p.id.split('-')[0], { 'band-stage': bandSkin.tier < 3 }]"
    :data-skin="bandSkin.tier < 3 ? bandSkin.key : undefined" :data-tier="bandSkin.tier < 3 ? bandSkin.tier : undefined" :style="charStyle(p)">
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
          <span>{{personTheme.role}}</span>
          <template v-if="personTheme.stageName"><span class="eyebrow-sep" aria-hidden="true">·</span><span>{{personTheme.stageName}}</span></template>
          <span class="eyebrow-sep" aria-hidden="true">·</span><span>{{p.group || worldName}}</span>
        </template>
        <template v-else>
          <span>{{worldName}}</span>
          <template v-if="p.group"><span class="eyebrow-sep" aria-hidden="true">/</span><span>{{p.group}}</span></template>
        </template>
      </div>
      <h1>{{p.name}}</h1>
      <div class="thin-rule" aria-hidden="true"></div>
      <p class="alias-list" v-if="p.aliases?.length"><span v-for="name in p.aliases" :key="name">{{name}}</span></p>
      <p v-if="p.note" class="note quote-brackets">{{p.note}}</p>
      <dl class="attr-table">
        <div class="attr-cell"><dt>所属世界</dt><dd>{{worldName}}</dd></div>
        <div class="attr-cell"><dt>所属乐队</dt><dd>{{p.group || '未分组'}}</dd></div>
        <div class="attr-cell"><dt>相关场景</dt><dd>{{roles.length}} 个</dd></div>
        <div class="attr-cell"><dt>待核差异</dt><dd>{{linked.length}} 条</dd></div>
        <div class="attr-cell"><dt>收录图片</dt><dd>{{portraitCount === null ? '读取中' : portraitCount + ' 张'}}</dd></div>
        <div v-if="isCore" class="attr-cell"><dt>深读档案</dt><dd class="attr-p10">已收录 P10</dd></div>
      </dl>
      <div class="chips">
        <a class="primary" v-if="p.main" :href="docLink(p.main)">阅读主档 <ArrowUpRight :size="15"/></a>
        <a v-for="id in p.seasons" :href="docLink(id)" :key="id">{{folderName(by(id)?.folder)}} 分季档 <ArrowUpRight :size="15"/></a>
        <a :href="routeTo('search',{q:p.name})">检索相关资料 <Search :size="14"/></a>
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
      <p class="media-portrait-status hint">{{error}} <button class="more" @click="load"><RefreshCw :size="14"/>重新加载图片</button></p>
    </div>
    </template>
  </div>
  <div v-if="(isCore && p.main) || roles.length" class="chips portrait-actions-bar">
    <a v-if="isCore && p.main" class="primary p10-study-link" :href="docLink(p.main, 'character-study')"><Sparkles :size="15" aria-hidden="true"/>P10 人物深读</a>
    <template v-if="roles.length">
      <a :href="routeTo('timeline',{person:p.id})"><Route :size="16"/>剧情时间线</a>
      <a :href="routeTo('graph',{person:p.id})"><Network :size="16"/>人物关系</a>
      <a :href="routeTo('context',{person:p.id})"><PencilLine :size="16"/>创作检索</a>
    </template>
  </div>
  <div v-if="roles.length" class="title-row"><h2>相关场景</h2><span class="count">{{roles.length}} 个场景</span></div>
  <div v-if="roles.length" class="lines linked-events">
    <a v-for="e in roles" :key="e.id" :href="routeTo('timeline',{event:e.id})">
      <span>{{e.name}}</span><small>{{unitName(e.unit)}}　·　{{label(e.participants.find(x=>x.person===p.id)?.role)}}</small><ArrowRight :size="16"/>
    </a>
  </div>
  <div v-if="linked.length" class="title-row"><h2>待核差异</h2></div>
  <div v-for="i in linked" :key="i.id" class="warning portrait-warning">{{i.note}} <a v-if="i.link" class="link" :href="i.link">原文</a></div>
</template>
</template>
