<script setup>
import { ref, computed, watch, onMounted } from 'vue'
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
const credits = ref()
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
  if(location.hash===hash)window.scrollTo(0,0)
  else location.hash=hash
  search.value.blur()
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
  if (!isDoc)window.scrollTo(0,0)
}
function shortcut(e){
  if ((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){
    e.preventDefault(); menu.value=false;search.value?.focus();search.value?.select()
  }
  if(e.key==='Escape'){menu.value=false;search.value?.blur()} 
}
function repeat(e){
  const a=e.target.closest('a')
  if(!a?.hash)return
  menu.value=false
  if(a.hash===location.hash&&a.origin===location.origin){
    if(!route.value.anchor||!toAnchor(route.value.anchor))window.scrollTo(0,0)
  }
}
onMounted(()=>{
  window.addEventListener('hashchange',change)
  window.addEventListener('keydown',shortcut)
  window.addEventListener('scroll',()=>scrolled.value=window.scrollY>420,{passive:true})
  boot()
})
function top(){window.scrollTo(0,0)}
</script>

<template>
<div @click="repeat">
  <header class="top">
    <div class="wrap bar">
      <a class="brand" href="#/home">
        <RecordMark/>
        <span>少女乐队资料库</span>
      </a>
      <nav :class="{open:menu}" aria-label="主菜单">
        <a v-for="[name,title] in navigation" :key="name" :href="'#/'+name" :aria-current="navId===name?'page':undefined">{{title}}<ChevronRight class="small-only" :size="16" /></a>
      </nav>
      <form class="quick" @submit.prevent="go" role="search">
        <button aria-label="搜索全库" class="icon"><Search :size="18" /></button>
        <input v-model="q" ref="search" type="search" aria-label="搜索全库" placeholder="搜索全库" />
        <kbd v-if="!q" aria-hidden="true">Ctrl K</kbd>
      </form>
      <button class="icon burger" @click="menu=!menu" :aria-expanded="menu" aria-label="导航菜单">
        <X v-if="menu"/><Menu v-else/>
      </button>
    </div>
  </header>
  <button v-if="menu" aria-label="关闭菜单" class="scrim small-only" @click="menu=false"></button>
  <main class="wrap" :class="'view-'+(page?route.name:'missing')">
    <div v-if="error" class="empty"><p>{{error}}</p><button class="btn" @click="boot"><RefreshCw :size="15"/>重新连接</button></div>
    <div v-else-if="!lib" class="empty" role="status"><Headphones/> 正在打开本地资料库…</div>
    <component v-else-if="page" :is="page" :key="key"/>
    <div v-else class="empty">没有找到这个页面。<a href="#/home" class="link">返回总览</a></div>
  </main>
  <footer class="wrap">
    <a class="footer-brand" href="#/home"><RecordMark/>少女乐队资料库</a>
    <span>本地资料与解读，含后续剧情<button @click="credits.showModal()" aria-haspopup="dialog">配图出处</button></span>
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
