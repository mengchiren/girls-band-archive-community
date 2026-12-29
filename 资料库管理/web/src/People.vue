<script setup>
import { ref,computed,nextTick,onMounted,shallowRef,watch } from 'vue'
import { ArrowUpRight, ArrowLeft, ArrowRight, Search, Route, Network, PencilLine, Image, RefreshCw, X } from 'lucide-vue-next'
import { lib, by, people, query, route, routeTo, updateRoute, personMatch, groups, folderName, docLink, unitName, label, watchOrder } from './library'
import { localPortrait, mediaData } from './media'
import MediaPager from './MediaPager.vue'
import PortraitImage from './PortraitImage.vue'
import PortraitGallery from './PortraitGallery.vue'

const p=by(route.value.id), params=route.value.params
const world=ref(params.world||''), q=ref(params.q||''), group=ref(params.group||'')
const photo = ref(['has','missing'].includes(params.photo) ? params.photo : '')
const page = ref(Math.max(1, Number.parseInt(params.page, 10) || 1)), pageSize = 24
const portraits = shallowRef(null), loading = ref(true), error = ref(''), listing = ref(), searchInput = ref()
const portrait = person => portraits.value?.get(person.id)
const image = person => portrait(person)?.images.find(item => localPortrait(item.src))
function framing(person) {
  const pic = image(person)
  if (!pic) return ''
  if (pic.kind === '立绘' && /^(BD|GBC)-/.test(person.id) && /\.(png|webp)$/i.test(pic.file)) return 'portrait-art'
  if (pic.kind === '头像') return 'portrait-face'
  if (pic.kind === '剧照') return 'portrait-still'
  return ''
}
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
watch(world,()=>group.value='')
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
    <a v-for="v in visible" :key="v.id" :href="personURL(v.id)" :class="v.id.split('-')[0]" :aria-label="v.name+(v.group?' · '+v.group:'')">
      <div class="portrait-tile" :class="framing(v)">
        <PortraitImage v-if="portraits" :image="image(v)" alt="" defer-gif/>
        <Image v-else :size="23" class="portrait-pending" aria-hidden="true"/>
      </div>
      <div class="portrait-tile-text"><strong>{{v.name}}</strong><small>{{v.group||by(v.id.split('-')[0])?.name}}</small><ArrowUpRight :size="15" aria-hidden="true"/></div>
    </a>
  </div>
  <p v-if="!list.length" class="empty">没有匹配的人物。可试试其他名字或分组。</p>
  <MediaPager :page="page" :pages="pages" label="人物分页" @page="paginate"/>
</template>
<div v-else-if="!p" class="empty">未找到该人物。<a href="#/people" class="link">查看全部</a></div>
<template v-else>
  <div class="crumbs"><a class="more" :href="indexURL"><ArrowLeft :size="15"/>人物档案</a></div>
  <div class="profile portrait-profile" :class="p.id.split('-')[0]">
    <div class="profile-copy">
      <small>{{by(p.id.split('-')[0])?.name}}<template v-if="p.group">　/　{{p.group}}</template></small>
      <h1>{{p.name}}</h1>
      <p class="alias-list" v-if="p.aliases?.length"><span v-for="name in p.aliases" :key="name">{{name}}</span></p>
      <p v-if="p.note" class="note">{{p.note}}</p>
      <div class="chips">
        <a class="primary" v-if="p.main" :href="docLink(p.main)">阅读主档 <ArrowUpRight :size="15"/></a>
        <a v-for="id in p.seasons" :href="docLink(id)" :key="id">{{folderName(by(id)?.folder)}} 分季档 <ArrowUpRight :size="15"/></a>
        <a :href="routeTo('search',{q:p.name})">检索相关资料 <Search :size="14"/></a>
      </div>
    </div>
    <PortraitGallery v-if="portraits" :person="p" :record="portrait(p) || { images: [], note: '图鉴暂无此人的图片记录。' }"/>
    <p v-else-if="loading" class="media-portrait-status hint" role="status">正在加载本地图鉴…</p>
    <p v-else-if="error" class="media-portrait-status hint">{{error}} <button class="more" @click="load"><RefreshCw :size="14"/>重新加载图片</button></p>
  </div>
  <div v-if="roles.length" class="chips">
    <a :href="routeTo('timeline',{person:p.id})"><Route :size="16"/>剧情时间线</a>
    <a :href="routeTo('graph',{person:p.id})"><Network :size="16"/>人物关系</a>
    <a :href="routeTo('context',{person:p.id})"><PencilLine :size="16"/>创作检索</a>
  </div>
  <div v-if="roles.length" class="title-row"><h2>相关场景</h2><span class="count">{{roles.length}} 个场景</span></div>
  <div class="lines linked-events">
    <a v-for="e in roles" :key="e.id" :href="routeTo('timeline',{event:e.id})">
      <span>{{e.name}}</span><small>{{unitName(e.unit)}}　·　{{label(e.participants.find(x=>x.person===p.id)?.role)}}</small><ArrowRight :size="16"/>
    </a>
  </div>
  <div v-if="linked.length" class="title-row"><h2>待核差异</h2></div>
  <div v-for="i in linked" :key="i.id" class="warning">{{i.note}} <a v-if="i.link" class="link" :href="i.link">原文</a></div>
</template>
</template>
