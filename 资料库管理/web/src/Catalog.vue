<script setup>
import {ref,computed,watch} from 'vue'
import { Search, ArrowUpRight, ChevronRight, ChevronLeft, ArrowRight, X, FileText } from 'lucide-vue-next'
import {api,query,by,route,routeTo,updateRoute,collections,lib,people,personMatch,folderName,groups,docLink,pathLink,btrFolder} from './library'
import { covers } from './covers'
import { WORK_THEMES, getWorkThemeByFolder } from './charThemes'
import hitori from './covers/hitori.jpg'

const WORK_COLOR_VARS = {
  KON: 'var(--work-kon)',
  MyGO: 'var(--work-mygo)',
  AveMujica: 'var(--work-avemujica)',
  GBC: 'var(--work-gbc)',
  BTR: 'var(--work-btr)',
  BD: 'var(--work-bd)'
}
const knownFolders = new Set(Object.values(WORK_THEMES).map(t => t.folder))
const workKey = f => getWorkThemeByFolder(f).key
const workVar = f => WORK_COLOR_VARS[workKey(f)] || 'var(--accent)'
const docCount = f => lib.value.documents.filter(d => d.folder === f).length

const keywords=ref()
const init=route.value.params
const search=route.value.name==='search'
const q=ref(init.q||''), folder=ref(init.folder||''), category=ref(init.category||''), loading=ref(false), error=ref('')
const page=ref(Number(init.page)||1), total=ref(0), rows=ref([]), size=24
const categories=computed(()=>groups(lib.value.documents.filter(d=>!folder.value||d.folder===folder.value),'category'))
const matches=computed(()=>q.value.trim()?people.value.filter(p=>personMatch(q.value,p)&&(!folder.value||[p.main,...p.seasons||[]].some(n=>by(n)?.folder===folder.value))).slice(0,8):[])
const topics=computed(()=>lib.value.documents.filter(d=>d.folder===folder.value&&(d.path.endsWith('00_剧情导航.md')||d.path.endsWith('00_作品概览.md')||d.path.endsWith('00_索引.md')||d.path.endsWith('00_邦多利统一资料库入口.md'))))
const btrIndex=computed(()=>pathLink(btrFolder+'/00_索引.md'))
const btrGuide=computed(()=>!search&&folder.value===btrFolder&&!q.value&&!category.value&&btrIndex.value)
const activeWork=computed(()=>(!search&&folder.value)?getWorkThemeByFolder(folder.value):null)
const activeEyebrow=computed(()=>activeWork.value?(knownFolders.has(folder.value)?activeWork.value.key+' · ARCHIVE':'COLLECTION'):'')
const activeVar=computed(()=>activeWork.value?workVar(folder.value):'')
const activeCount=computed(()=>folder.value?docCount(folder.value):lib.value.documents.length)
const btrTopics=computed(()=>[
  ['电视第一季','04_剧情详解/00_剧情导航.md'],
  ['剧场总集篇','03_其他资料/影像与制作/00_影像索引.md'],
  ['漫画与外传','05_漫画与外传/00_漫画索引.md'],
  ['音乐与演出','03_其他资料/音乐与演出/00_音乐索引.md'],
  ['乐队写作资料','06_乐队写作资料/00_纽带乐队与同行.md']
].map(([title,path])=>({title,link:pathLink(btrFolder+'/'+path)})).filter(d=>d.link))
function move(n){page.value=n;window.scrollTo(0,0)}
function mark(text){
  if(!text||!q.value.trim())return [text]
  const expr=q.value.trim().split(/\s+/).map(s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|')
  return text.split(new RegExp('('+expr+')','igu'))
}
watch(folder,()=>category.value='')
watch([folder,category,q],()=>page.value=1)
watch([q,folder,category,page], (args,prev,cleanup)=>{
  const abort=new AbortController()
  loading.value=true
  error.value=''
  const params={q:q.value,folder:folder.value,category:category.value}
  updateRoute(search?'search':'works',{...params,page:page.value>1?page.value:''})
  const timer=setTimeout(async()=>{
    try{
      const data=await api('search?'+query({...params,offset:(page.value-1)*size,limit:size}),abort.signal)
      rows.value=data.items;total.value=data.total
    }catch(err){if(!abort.signal.aborted)error.value=err.message}
    finally{if(!abort.signal.aborted)loading.value=false}
  },prev?.length?160:0)
  cleanup(()=>{abort.abort();clearTimeout(timer)})
},{immediate:true})
</script>
<template>
<template v-if="btrGuide">
  <section class="feature feature-starry collection-feature">
    <img class="feature-photo" :src="hitori" width="1280" height="720" alt="后藤一里和她的吉他">
    <div class="copy">
      <h1>孤独摇滚！</h1>
      <p>按已看的话数、卷数或剧场版本阅读。人物档、完整时间线与来源可能提及后续剧情。</p>
      <div class="feature-actions"><a :href="btrIndex" class="btn">打开作品索引 <ArrowRight :size="17"/></a></div>
    </div>
  </section>
  <div class="chips collection-links work-BTR" role="navigation" aria-label="孤独摇滚阅读路径">
    <a v-for="d in btrTopics" :key="d.title" :href="d.link">{{d.title}}<ArrowUpRight :size="14"/></a>
  </div>
  <div class="chips collection-links work-BTR" role="navigation" aria-label="孤独摇滚检索工具">
    <a :href="routeTo('people',{world:'BTR'})">人物</a>
    <a :href="routeTo('timeline',{world:'BTR'})">时间线</a>
    <a :href="routeTo('graph',{person:'BTR-CHAR-0001',work:'BTR-WORK-0001'})">关系图</a>
    <a :href="routeTo('sources',{folder:btrFolder})">来源</a>
    <a :href="routeTo('context',{track:'BTR-TV'})">按进度创作检索</a>
  </div>
</template>
<div v-else
  class="heading"
  :class="activeWork ? ['has-work-theme', 'bg-gridlines', 'work-' + activeWork.key] : ''"
  :style="activeWork ? {'--catalog-accent': activeVar} : null">
  <div class="catalog-heading-copy">
    <span v-if="activeWork" class="catalog-eyebrow">{{activeEyebrow}}</span>
    <h1>{{search?'全库搜索':folder?folderName(folder):'作品与资料'}}</h1>
  </div>
  <span v-if="activeWork" class="catalog-total count">{{activeCount}} 篇资料</span>
</div>
<div v-if="!search&&!folder&&!q&&!category" class="cardgrid catalog-covers">
  <a v-for="c in collections.filter(c=>covers[c.folder])"
    class="tape"
    :class="['work-'+workKey(c.folder), {'reference-tile':c.reference}]"
    :style="{'--tape-accent': workVar(c.folder)}"
    :href="routeTo('works',{folder:c.folder})"
    :key="c.folder">
    <div :class="['jacket',covers[c.folder].slug]"><img :src="covers[c.folder].image" width="480" height="300" alt="" :style="{objectPosition:covers[c.folder].focus}"></div>
    <div class="spine"><strong>{{c.title}}</strong><span>{{docCount(c.folder)}} 篇</span></div>
  </a>
</div>
<div class="controls catalog-filters" :style="activeWork ? {'--catalog-accent': activeVar} : null">
  <label class="field"><Search :size="18"/><input type="search" name="keywords" ref="keywords" autocomplete="off" spellcheck="false" aria-label="检索正文" placeholder="搜索人名、曲名或正文…" v-model="q" maxlength="256"></label>
  <select v-model="folder" aria-label="作品目录"><option value="">全部目录</option><option v-for="c in collections" :value="c.folder" :key="c.folder">{{c.title}}</option></select>
  <select v-model="category" aria-label="资料类型"><option value="">全部类型</option><option v-for="c in categories" :key="c">{{c}}</option></select>
  <button v-if="folder||category||q" class="reset" @click="folder=category=q='';keywords?.focus()"><X :size="15"/>重置</button>
</div>
<div v-if="!btrGuide&&topics.length&&!q" class="chips" :class="activeWork ? 'work-'+activeWork.key : ''"><a v-for="d in topics" :key="d.id" :href="docLink(d.id)">{{d.path.split('/').pop().slice(3,-3)}}<ArrowUpRight :size="14"/></a></div>
<template v-if="matches.length">
  <div class="title-row"><h2>相关人物</h2><a href="#/people" class="more">人物索引 <ChevronRight :size="14"/></a></div>
  <div class="chips"><a v-for="p in matches" :href="'#/person/'+p.id" :key="p.id">{{p.name}} <small>{{p.group}}</small></a></div>
</template>
<div class="title-row"><h2>文档</h2><span class="count" role="status">{{loading?'检索中…':error?'':total+' 篇'}}</span></div>
<p v-if="error" role="alert" class="empty">{{error}}</p>
<p v-else-if="!loading&&!rows.length" class="empty">没有找到相关文档。试试换个关键词或减少筛选条件。</p>
<div v-else class="results" :aria-busy="loading">
  <a v-for="item in rows" :key="item.id" :href="item.link||docLink(item.id)" :style="{'--item-accent': workVar(item.folder)}">
    <small><FileText :size="14"/> {{folderName(item.folder)}}　/　{{item.category}}</small>
    <strong><template v-for="(s,i) in mark(item.title)" :key="i"><mark v-if="i%2">{{s}}</mark><template v-else>{{s}}</template></template></strong>
    <p><template v-for="(s,i) in mark(item.excerpt)" :key="i"><mark v-if="i%2">{{s}}</mark><template v-else>{{s}}</template></template></p>
    <ArrowUpRight :size="18"/>
  </a>
</div>
<div class="pages" v-if="!error&&total>size"><button @click="move(page-1)" :disabled="page<=1"><ChevronLeft :size="15"/> 上一页</button><span>{{page}} / {{Math.ceil(total/size)}}</span><button @click="move(page+1)" :disabled="page*size>=total">下一页 <ChevronRight :size="15"/></button></div>
</template>

<style scoped>
.heading.has-work-theme {
  position: relative;
  padding: 20px 24px 18px;
  border: 1px solid var(--line);
  border-left: 4px solid var(--catalog-accent, var(--accent));
  border-bottom: 2px solid color-mix(in srgb, var(--catalog-accent, var(--accent)) 55%, var(--line));
  border-radius: 6px;
  background-color: color-mix(in srgb, var(--art, var(--soft)) 68%, var(--surface));
  box-shadow: var(--shadow-sm);
  align-items: flex-end;
  flex-wrap: wrap;
}
.catalog-heading-copy {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}
.catalog-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font: 700 .74rem/1.2 var(--mono);
  letter-spacing: .14em;
  text-transform: uppercase;
  color: var(--series-ink, var(--accent));
}
.catalog-eyebrow::before {
  content: "";
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--catalog-accent, var(--accent));
  flex-shrink: 0;
}
.heading.has-work-theme h1 {
  color: var(--series-ink, var(--accent));
}
.catalog-total {
  padding: 5px 10px;
  border-radius: 4px;
  background: var(--surface);
  border: 1px solid color-mix(in srgb, var(--catalog-accent, var(--accent)) 35%, var(--line));
  color: var(--ink-body);
  font: 600 .82rem/1.2 var(--mono);
}

.chips a {
  border-radius: 6px;
  box-shadow: var(--shadow-sm);
}
.chips a:hover,
.chips a:focus-visible {
  border-color: var(--work-accent, var(--accent));
  background: var(--soft);
  color: var(--series-ink, var(--accent));
}

.results {
  display: flex;
  flex-direction: column;
  gap: 10px;
  border-top: 0;
}
.results > a {
  padding: 18px 52px 18px 20px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-left: 3px solid color-mix(in srgb, var(--item-accent, var(--accent)) 42%, transparent);
  border-radius: 6px;
  box-shadow: var(--shadow-sm);
}
.results > a + a {
  border-top: 1px solid var(--line);
}
.results > a:hover,
.results > a:focus-visible {
  background: var(--soft);
  border-color: color-mix(in srgb, var(--item-accent, var(--accent)) 45%, var(--line));
  border-left-color: var(--item-accent, var(--accent));
  color: var(--ink);
  box-shadow: var(--shadow-card);
}
.results > a:hover strong,
.results > a:focus-visible strong {
  color: var(--deep);
}
.results > a:hover > svg,
.results > a:focus-visible > svg {
  color: var(--item-accent, var(--accent));
}
.results small {
  color: var(--muted);
}
.results small svg {
  color: var(--item-accent, var(--accent));
}
.results strong {
  margin: 6px 0;
  color: var(--ink);
}
.results > a > svg {
  top: 20px;
  right: 18px;
  color: var(--muted);
}
.results :deep(mark) {
  background: var(--highlight);
  color: var(--ink);
  padding: 0 2px;
  border-radius: 2px;
  font-weight: 600;
}
.pages button:hover:not(:disabled) {
  background: var(--soft);
  border-color: var(--accent);
  color: var(--accent);
}
.catalog-filters .field:focus-within {
  border-color: var(--catalog-accent, var(--accent));
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--catalog-accent, var(--accent)) 16%, transparent);
}
@media (prefers-reduced-motion: no-preference) {
  .results > a {
    transition: transform 180ms var(--ease), box-shadow 180ms var(--ease), background-color 180ms var(--ease), border-color 180ms var(--ease);
  }
  .results > a:hover {
    transform: translateY(-1px);
  }
}
@media (max-width: 570px) {
  .heading.has-work-theme {
    padding: 16px 16px 14px;
  }
  .results > a {
    padding: 15px 38px 15px 14px;
  }
  .results > a > svg {
    top: 16px;
    right: 12px;
  }
  .results > a:hover {
    background: var(--soft);
  }
}
</style>
