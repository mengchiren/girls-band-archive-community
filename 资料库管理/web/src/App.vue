<script setup>
import { ref, computed, watch, onMounted, nextTick, onUnmounted } from 'vue'
import { Search, Menu, X, ArrowUp, ArrowUpRight, RefreshCw, Headphones, ChevronRight } from 'lucide-vue-next'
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

const navigation = [['home','总览'],['works','作品'],['music','曲库'],['people','人物'],['timeline','剧情'],['graph','关系图'],['sources','来源'],['issues','疑点'],['context','创作检索']]
const components = {home:Home,works:Catalog,music:Music,people:People,person:People,timeline:Timeline,graph:Graph,sources:Evidence,issues:Evidence,context:Writing,doc:Reader,search:Catalog}
const page=computed(()=>components[route.value.name])
const credits = ref(), burger=ref(), nav=ref(), main=ref()
function closeMenu(restore=true){
  if(!menu.value)return
  menu.value=false
  if(restore) burger.value?.focus()
}
async function toggleMenu(){
  if(menu.value)return closeMenu()
  menu.value=true
  await nextTick()
  const target=nav.value?.querySelector('[aria-current="page"]') ?? nav.value?.querySelector('a')
  target?.focus()
}
function leaveHeader(e){
  if(menu.value && e.relatedTarget && !e.currentTarget.contains(e.relatedTarget))closeMenu(false)
}
function skip(){
  main.value.focus({preventScroll:true})
  window.scrollTo(0,0)
}
const imageSources = [
  ['MyGO!!!!! 舞台插画与高松灯特写', 'Craft Egg · 少女乐团派对！', 'https://prtimes.jp/main/html/rd/p/000000067.000091141.html'],
  ['MyGO!!!!! 与 Ave Mujica 乐队合照', 'BanG Dream! Our Notes', 'https://bang-dream-on.bushimo.jp/'],
  ['轻音少女', 'TBS · 第二季第 11、22 话', 'https://www.tbs.co.jp/tbs-ch/item/a0086/'],
  ['哭泣少女乐队', '东映动画 · 第 4、11 话', 'https://girls-band-cry.com/story/'],
  ['孤独摇滚！专题', '《ギターと孤独と蒼い惑星》影像封面', 'https://www.youtube.com/watch?v=B7BxrAAXl94'],
  ['孤独摇滚！作品索引', '纽带乐队 · LIVE at STARRY', 'https://www.youtube.com/watch?v=p010N38zFrA'],
]
const key=ref(0)
const navId=computed(()=>({person:'people',doc:'works'}[route.value.name]||route.value.name))
const menu=ref(false), scrolled=ref(false), error=ref(''), q=ref(''), search=ref()
watch(route, (to)=>{
  q.value = to.name==='search'?to.params.q||'':''
  const title=to.name==='works'&&to.params.folder?folderName(to.params.folder):navigation.find(([name])=>name===navId.value)?.[1]||'搜索'
  document.title = to.name==='doc'?brand:[title,brand].join(' · ')
},{immediate:true})
function go(){
  if (!q.value.trim() && window.matchMedia('(max-width:360px)').matches && document.activeElement!==search.value) {
    search.value?.focus()
    return
  }
  const hash = routeTo('search',{q:q.value.trim()})
  if(location.hash===hash)skip()
  else {
    search.value.blur()
    location.hash=hash
  }
}
async function boot(){
  error.value=''
  try { lib.value=await api('library') }
  catch(e){error.value=e.message}
}
function change(){
  const to=readRoute()
  const isDoc=to.name==='doc'&&route.value.id===to.id
  if (!isDoc)key.value++
  route.value=to
  menu.value=false
  if (!isDoc){
    window.scrollTo(0,0)
    nextTick(()=>main.value?.focus({preventScroll:true}))
  }
}
function shortcut(e){
  if ((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k' && !document.querySelector('dialog[open], [aria-modal=true]')){
    e.preventDefault(); menu.value=false;search.value?.focus();search.value?.select()
  }
  if(menu.value && e.key==='Tab'){
    const items=nav.value.querySelectorAll('a')
    const edge=e.shiftKey ? items[0] : items[items.length-1]
    if(document.activeElement===edge){
      e.preventDefault()
      closeMenu()
    }
  }
  if(e.key==='Escape'){
    if(menu.value)closeMenu()
    else if(document.activeElement===search.value && !q.value)search.value.blur()
  }
}
function repeat(e){
  const a=e.target.closest('a')
  if(!a?.hash || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey)return
  const fromMenu=menu.value
  menu.value=false
  if(a.hash===location.hash&&a.origin===location.origin){
    if(fromMenu)nextTick(skip)
    else if(!route.value.anchor||!toAnchor(route.value.anchor))window.scrollTo(0,0)
  }
}
const onScroll=()=>{scrolled.value=window.scrollY>420}
const wide=window.matchMedia('(min-width:956px)')
const closeWide=()=>closeMenu(false)
onMounted(()=>{
  window.addEventListener('hashchange',change)
  window.addEventListener('keydown',shortcut)
  window.addEventListener('scroll',onScroll,{passive:true})
  wide.addEventListener('change',closeWide)
  boot()
})
onUnmounted(()=>{
  window.removeEventListener('scroll',onScroll)
  window.removeEventListener('hashchange',change)
  window.removeEventListener('keydown',shortcut)
  wide.removeEventListener('change',closeWide)
})
function top(){ skip() }
</script>

<template>
<div @click="repeat">
  <button class="skip-link" @click="skip">跳至正文</button>
  <header class="top" @focusout="leaveHeader">
    <div class="wrap bar">
      <a class="brand" href="#/home" aria-label="少女乐队资料库">
        <RecordMark/>
        <span>少女乐队资料库<small aria-hidden="true">GIRLS BAND ARCHIVE</small></span>
      </a>
      <nav ref="nav" id="main-navigation" :class="{open:menu}" aria-label="主菜单">
        <a v-for="[name,title] in navigation" :key="name" :href="'#/'+name" :aria-current="navId===name?'page':undefined">{{title}}<ChevronRight class="small-only" :size="16" /></a>
      </nav>
      <form class="quick" @submit.prevent="go" role="search">
        <button aria-label="搜索全库" class="icon"><Search :size="18" /></button>
        <input v-model="q" ref="search" type="search" name="q" autocomplete="off" aria-keyshortcuts="Control+k Meta+k" spellcheck="false" aria-label="搜索全库" placeholder="搜索全库…" />
        <kbd v-if="!q" aria-hidden="true">Ctrl K</kbd>
      </form>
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
