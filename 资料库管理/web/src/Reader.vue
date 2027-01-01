<script setup>
import { ref, computed, onMounted, watch, nextTick, onUnmounted } from 'vue'
import { ArrowLeft, ArrowRight, ChevronRight, Link, List, Maximize2, Minimize2, Minus, Plus, X } from 'lucide-vue-next'
import { api,brand,lib,route,routeTo,by,docLink,order,preference,save,copyText,folderName,remember } from './library'
const id=route.value.id, doc=by(id)
const data=ref(null), article=ref(), headings=ref([]), active=ref(''), open=ref(false), error=ref('')
const size=ref(preference('font',17)), focusMode=ref(preference('focus',false)), copied=ref(''), missing=ref(false)
const AUDIT_BADGES={
  primary_checked:'audit-badge audit-primary',
  secondary_checked:'audit-badge audit-secondary',
  qa_reference_only:'audit-badge audit-text',
  text_checked:'audit-badge audit-text',
  '⚠️存疑':'audit-badge audit-warn',
}
const AUDIT_RE=/(⚠️存疑|\bprimary_checked\b|\bsecondary_checked\b|\bqa_reference_only\b|\btext_checked\b)/g
const siblings=computed(()=>{
  const folder=doc?.folder||data.value?.folder
  if(!folder||!lib.value?.documents)return []
  return lib.value.documents
    .filter(d=>d.folder===folder)
    .slice()
    .sort((a,b)=>order(a.path||a.id,b.path||b.id))
})
const currentIndex=computed(()=>siblings.value.findIndex(d=>d.id===id))
const prevDoc=computed(()=>currentIndex.value>0?siblings.value[currentIndex.value-1]:null)
const nextDoc=computed(()=>currentIndex.value>=0&&currentIndex.value<siblings.value.length-1?siblings.value[currentIndex.value+1]:null)
const abort=new AbortController()
const tocButton=ref(), tocPanel=ref(), progress=ref(0)
const mobile=window.matchMedia('(max-width:955px)')
function closeContents(restore=true){
  if(!open.value)return
  open.value=false
  if(restore)tocButton.value?.focus({preventScroll:true})
}
function openContents(){
  open.value=true
  nextTick(()=>tocPanel.value?.querySelector('button')?.focus())
}
function tocKeys(e){
  if(!open.value)return
  if(e.key==='Escape'){e.preventDefault(); closeContents()}
  if(e.key!=='Tab')return
  const items=tocPanel.value.querySelectorAll('a[href],button')
  if(e.shiftKey && document.activeElement===items[0]){
    e.preventDefault();items[items.length-1].focus()
  }else if(!e.shiftKey && document.activeElement===items[items.length-1]){
    e.preventDefault();items[0].focus()
  }
}
const resize=()=>{if(!mobile.matches)closeContents(false); queueScroll()}
let frame=0
function queueScroll(){
  if(frame===0)frame=requestAnimationFrame(()=>{frame=0;scroll()})
}
const fontChange=step=>{size.value+=step;save('font',size.value)}
function toggleFocus(){
  focusMode.value=!focusMode.value
  save('focus',focusMode.value)
  nextTick(queueScroll)
}
async function share(){
  copied.value=(await copyText(location.href))?'链接已复制':'请复制地址栏链接'
  setTimeout(()=>copied.value='',2500)
}
function scroll(){
  if(!article.value)return
  const available=document.documentElement.scrollHeight-window.innerHeight
  progress.value=available>0 ? Math.min(1,Math.max(0,window.scrollY/available)) : 0
  let current=''
  for(const item of headings.value){
    if(item.el.getBoundingClientRect().top>130)break
    current=item.id
  }
  if(current!==active.value){
    active.value=current
    nextTick(()=>{
      const side=tocPanel.value
      const toc=side?.querySelector('.active')
      if(toc && !side.contains(document.activeElement))side.scrollTop=Math.max(toc.offsetTop-side.clientHeight/2,0)
    })
  }
}
function followEntry(e){
  if(e.ctrlKey || e.metaKey || e.shiftKey || e.altKey)return
  const same=e.currentTarget.hash===location.hash
  closeContents(false)
  if(same){
    e.preventDefault()
    nextTick(point)
  }
}
function point(){
  if(!data.value||!article.value)return
  closeContents(false)
  const anchor=route.value.anchor
  const block=anchor&&document.getElementById(anchor)
  missing.value=!!anchor&&(!block||!article.value.contains(block))
  article.value.querySelector('.reading-here')?.classList.remove('reading-here')
  if(!anchor || missing.value){
    window.scrollTo(0,0)
    if(mobile.matches || !tocPanel.value?.contains(document.activeElement)){
      article.value.focus({preventScroll:true})
    }
  }
  else{
    let target=block
    while(target.matches('a:empty,span:empty') && (target.nextElementSibling||target.parentElement.nextElementSibling)){
      target=target.nextElementSibling||target.parentElement.nextElementSibling
    }
    target.classList.add('reading-here')
    if(!tocPanel.value?.contains(document.activeElement) || mobile.matches){
      target.setAttribute('tabindex','-1')
      target.focus({preventScroll:true})
    }
    target.scrollIntoView({block:'start'})
  }
  remember(id,missing.value?'':anchor)
  scroll()
}
function prepare(){
  const root=article.value
  for(const el of root.querySelectorAll('a[href]')){
    const href=el.getAttribute('href')
    if(/^https?:\/\//i.test(href)){el.target='_blank';el.rel='noreferrer noopener'}
    else if (href.startsWith('/legacy/')){
      if(globalThis.__STATIC_ARCHIVE__){
        const m=href.match(/^\/legacy\/([^#?]+)(.*)$/)
        if(m)el.setAttribute('href','./legacy/'+m[1]+'.html'+(m[2]||''))
      }
      el.target='_blank';el.rel='noreferrer noopener'
    }
    else if (href.startsWith('#')&&!href.startsWith('#/')){
      let anchor=href.slice(1)
      try{anchor=decodeURIComponent(anchor)}catch{}
      el.setAttribute('href',docLink(id,anchor))
    }
  }
  for(const table of root.querySelectorAll('table')){
    const wrap=document.createElement('div')
    wrap.className='table-wrap'
    wrap.tabIndex=0
    wrap.setAttribute('role','region')
    wrap.setAttribute('aria-label','资料表格，可横向滚动')
    table.before(wrap)
    wrap.append(table)
  }
  for(const code of root.querySelectorAll('code')){
    if(code.closest('pre'))continue
    const cls=AUDIT_BADGES[code.textContent.trim()]
    if(cls)code.classList.add(...cls.split(' '))
  }
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT)
  const textNodes=[]
  let node
  while((node=walker.nextNode())){
    if(!node.nodeValue||!node.parentElement)continue
    if(node.parentElement.closest('pre,code,a,script,style,.audit-badge'))continue
    AUDIT_RE.lastIndex=0
    if(AUDIT_RE.test(node.nodeValue))textNodes.push(node)
  }
  for(const target of textNodes){
    const text=target.nodeValue
    const frag=document.createDocumentFragment()
    let lastIndex=0, match
    AUDIT_RE.lastIndex=0
    while((match=AUDIT_RE.exec(text))!==null){
      if(match.index>lastIndex)frag.append(text.slice(lastIndex,match.index))
      const span=document.createElement('span')
      span.className=AUDIT_BADGES[match[0]]
      span.textContent=match[0]
      frag.append(span)
      lastIndex=match.index+match[0].length
    }
    if(lastIndex<text.length)frag.append(text.slice(lastIndex))
    target.replaceWith(frag)
  }
  for(const bq of root.querySelectorAll('blockquote')){
    const text=bq.textContent||''
    if(text.includes('核查日期')||text.includes('⚠️存疑')){
      bq.classList.add('blockquote-audit')
      if(text.includes('⚠️存疑'))bq.classList.add('blockquote-audit-warn')
    }
  }
  headings.value=[...root.querySelectorAll('h2,h3,h4')].map((el,i)=>{
    el.id=el.id||'section-'+i
    return {el,id:el.id,text:el.textContent,sub:el.tagName!=='H2'}
  })
}
onMounted(async()=>{
  try{
    data.value=await api('doc/'+encodeURIComponent(id),abort.signal)
    document.title=data.value.title+' · '+brand
    await nextTick()
    if(!article.value)return
    prepare()
    window.addEventListener('scroll',queueScroll,{passive:true})
    window.addEventListener('resize',resize)
    window.addEventListener('keydown',tocKeys)
    requestAnimationFrame(point)
  }catch(e){if(!abort.signal.aborted)error.value=e.message}
})
watch(()=>route.value.anchor,()=>nextTick(point))
watch(size, ()=>nextTick(queueScroll))
onUnmounted(()=>{
  abort.abort()
  cancelAnimationFrame(frame)
  window.removeEventListener('scroll',queueScroll)
  window.removeEventListener('resize',resize)
  window.removeEventListener('keydown',tocKeys)
})
function back(){if(history.length>1)history.back();else location.hash='#/works'}
</script>
<template>
<div v-if="error" role="alert" class="empty">{{error}} <a class="link" href="#/works">返回作品库</a></div>
<div v-else-if="!data" role="status" class="empty">正在打开原文…</div>
<template v-else>
  <div class="reading-progress" aria-hidden="true" :style="{transform:'scaleX('+progress+')'}"></div>
  <div class="crumbs">
    <button @click="back" class="more"><ArrowLeft :size="16"/>返回</button><ChevronRight :size="14"/>
    <a v-if="doc" :href="routeTo('works',{folder:doc.folder})">{{folderName(doc.folder)}}</a>
    <div class="readerTools">
      <button class="icon" @click="fontChange(-1)" aria-label="减小字号" :disabled="size<=14"><Minus :size="15"/></button><small>{{size}}</small>
      <button class="icon" @click="fontChange(1)" aria-label="增大字号" :disabled="size>=25"><Plus :size="15"/></button>
      <button class="icon" aria-label="复制本页链接" title="复制本页链接" @click="share"><Link :size="16"/></button>
      <button class="icon focus-toggle" :aria-pressed="focusMode" :title="focusMode ? '退出专注阅读' : '专注阅读'" :aria-label="focusMode ? '退出专注阅读' : '专注阅读'" @click="toggleFocus"><Minimize2 v-if="focusMode" :size="16"/><Maximize2 v-else :size="16"/></button>
      <button class="icon showtoc" ref="tocButton" :aria-expanded="open" aria-controls="contents" @click="openContents" aria-label="文章目录"><List :size="18"/></button>
    </div>
  </div>
  <div v-if="copied" class="message" role="status">{{copied}}</div>
  <div v-if="missing" role="alert" class="warning">段落标记已变化，请在当前原文中查找。</div>
  <div class="reading" :class="{'focus-mode':focusMode}">
    <article :inert="open" tabindex="-1" ref="article" class="markdown" :style="{'font-size':size+'px'}" v-html="data.html"></article>
    <button v-if="open" class="scrim" tabindex="-1" @click="closeContents()" aria-label="收起目录"></button>
    <aside id="contents" ref="tocPanel" class="docnav" :class="{open}" aria-label="文内目录" :role="open?'dialog':undefined" :aria-modal="open||undefined">
      <h3>文内目录 <button class="icon showtoc" aria-label="关闭目录" @click="closeContents()"><X :size="18"/></button></h3>
      <a :href="docLink(id)" @click="followEntry" :class="{active:!active}">{{data.title}}</a>
      <a v-for="h in headings" :href="docLink(id,h.id)" :class="{sub:h.sub,active:h.id===active}" :key="h.id" @click="followEntry">{{h.text}}</a>
      <h3 v-if="doc?.subjects?.length">相关人物</h3>
      <template v-for="subject in doc?.subjects" :key="subject"><a v-if="subject.includes('-CHAR-')" :href="'#/person/'+subject">{{by(subject)?.name}}</a></template>
      <h3 v-if="data.backlinks?.length">引用本文 · {{data.backlinks.length}}</h3>
      <a v-for="item in data.backlinks" :key="item.id" :href="docLink(item.id)">{{item.title}}</a>
    </aside>
  </div>
  <nav v-if="prevDoc || nextDoc" class="doc-pager" aria-label="同目录上下篇">
    <a v-if="prevDoc" class="doc-pager-card prev" :href="docLink(prevDoc.id)">
      <small><ArrowLeft :size="14" aria-hidden="true"/>上一篇</small>
      <strong>{{prevDoc.title}}</strong>
    </a>
    <span v-else class="doc-pager-spacer" aria-hidden="true"></span>
    <a v-if="nextDoc" class="doc-pager-card next" :href="docLink(nextDoc.id)">
      <small>下一篇<ArrowRight :size="14" aria-hidden="true"/></small>
      <strong>{{nextDoc.title}}</strong>
    </a>
  </nav>
  <p class="path">{{data.id}}　·　{{data.path}}</p>
</template>
</template>
<style>
.readerTools .focus-toggle[aria-pressed="true"]{
  background:var(--soft);
  border-color:var(--accent);
  color:var(--accent);
}
.reading .markdown .audit-badge{
  font-size:.78em;
  vertical-align:baseline;
}
.reading .markdown code.audit-badge{
  padding:1px 7px;
  border-radius:3px;
}
.reading .markdown blockquote.blockquote-audit{
  border-left:4px solid var(--accent);
  background:color-mix(in srgb,var(--soft) 55%,var(--paper));
  color:var(--ink-body);
  padding:.75em 1.15em;
  border-radius:0 6px 6px 0;
}
.reading .markdown blockquote.blockquote-audit-warn{
  border-left-color:var(--badge-warn-ink);
  background:var(--badge-warn-bg);
}
.reading .table-wrap{
  overflow-x:auto;
  max-width:100%;
  margin:1.25em 0;
  border:1px solid var(--line);
  border-radius:6px;
  background:var(--surface);
  box-shadow:var(--shadow-sm),inset -10px 0 10px -10px color-mix(in srgb,var(--control) 45%,transparent);
}
.reading .markdown table{
  border:0;
  margin:0;
}
.reading .markdown th,
.reading .markdown td{
  border-color:var(--line);
}
.reading .markdown th{
  background:var(--paper);
  color:var(--ink);
  font-weight:700;
  border-bottom:2px solid var(--control);
}
.reading .markdown tr:nth-child(even) td{
  background:color-mix(in srgb,var(--paper) 65%,transparent);
}
.reading .markdown tbody tr:hover td{
  background:color-mix(in srgb,var(--soft) 55%,transparent);
}
.reading .markdown th:first-child,
.reading .markdown td:first-child{border-left:0;min-width:9em}
.reading .markdown th:last-child,
.reading .markdown td:last-child{border-right:0}
.reading .markdown thead tr:first-child th{border-top:0}
.reading .markdown tbody tr:last-child td{border-bottom:0}
.reading .docnav a{
  border-left-width:3px;
}
.reading .docnav a.active{
  color:var(--accent);
  background:var(--soft);
  border-left:3px solid var(--accent);
  font-weight:650;
  border-radius:0 4px 4px 0;
}
@media(min-width:956px){
  .reading.focus-mode{
    grid-template-columns:minmax(0,1fr);
  }
  .reading.focus-mode .docnav{
    display:none;
  }
  .reading.focus-mode .markdown{
    max-width:48em;
    justify-self:center;
  }
}
@media(max-width:955px){
  .readerTools .focus-toggle{display:none}
}
.doc-pager{
  display:grid;
  grid-template-columns:repeat(2,minmax(0,1fr));
  gap:14px;
  margin:34px 0 18px;
  padding-top:22px;
  border-top:1px solid var(--line);
}
.doc-pager-card{
  display:flex;
  flex-direction:column;
  gap:6px;
  padding:14px 18px;
  background:var(--surface);
  border:1px solid var(--line);
  border-radius:6px;
  box-shadow:var(--shadow-sm);
  min-width:0;
}
.doc-pager-card small{
  display:inline-flex;
  align-items:center;
  gap:5px;
  font-size:.8rem;
  font-weight:600;
  color:var(--muted);
}
.doc-pager-card strong{
  font-size:.98rem;
  color:var(--ink);
  line-height:1.45;
  overflow-wrap:anywhere;
}
.doc-pager-card.next{
  text-align:right;
  align-items:flex-end;
}
.doc-pager-card:hover,
.doc-pager-card:focus-visible{
  border-color:var(--accent);
  background:var(--soft);
  color:var(--deep);
}
.doc-pager-card:hover strong,
.doc-pager-card:focus-visible strong{
  color:var(--deep);
}
@media(max-width:640px){
  .doc-pager{
    grid-template-columns:minmax(0,1fr);
    gap:10px;
  }
  .doc-pager-spacer{display:none}
  .doc-pager-card.next{
    text-align:left;
    align-items:flex-start;
  }
}
</style>
