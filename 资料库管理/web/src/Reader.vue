<script setup>
import { ref, onMounted, watch, nextTick, onUnmounted } from 'vue'
import { ArrowLeft, ChevronRight, Link, List, Minus, Plus, ExternalLink, X } from 'lucide-vue-next'
import { api,brand,route,routeTo,by,docLink,preference,save,copyText,folderName,remember } from './library'
const id=route.value.id, doc=by(id)
const data=ref(null), article=ref(), headings=ref([]), active=ref(''), open=ref(false), error=ref('')
const size=ref(preference('font',17)),copied=ref(''),missing=ref(false)
const abort=new AbortController()
const fontChange=step=>{size.value+=step;save('font',size.value)}
async function share(){
  copied.value=(await copyText(location.href))?'链接已复制':'请复制地址栏链接'
  setTimeout(()=>copied.value='',2500)
}
function scroll(){
  if(!article.value)return
  let current=''
  for(const item of headings.value){
    if(item.el.getBoundingClientRect().top>130)break
    current=item.id
  }
  if(current!==active.value){
    active.value=current
    const toc=document.querySelector('.docnav .active')
    const side=document.querySelector('.docnav')
    if(toc&&side)side.scrollTop=Math.max(toc.offsetTop-side.clientHeight/2,0)
  }
}
function point(){
  if(!data.value||!article.value)return
  open.value=false
  const anchor=route.value.anchor
  const block=anchor&&document.getElementById(anchor)
  missing.value=!!anchor&&(!block||!article.value.contains(block))
  article.value.querySelector('.reading-here')?.classList.remove('reading-here')
  if(!anchor||missing.value)window.scrollTo(0,0)
  else{
    let target=block
    while(target.matches('a:empty,span:empty') && (target.nextElementSibling||target.parentElement.nextElementSibling)){
      target=target.nextElementSibling||target.parentElement.nextElementSibling
    }
    target.classList.add('reading-here')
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
    table.before(wrap)
    wrap.append(table)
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
    window.addEventListener('scroll',scroll,{passive:true})
    requestAnimationFrame(point)
  }catch(e){if(!abort.signal.aborted)error.value=e.message}
})
watch(()=>route.value.anchor,()=>nextTick(point))
onUnmounted(()=>{abort.abort();window.removeEventListener('scroll',scroll)})
function back(){if(history.length>1)history.back();else location.hash='#/works'}
</script>
<template>
<div v-if="error" class="empty">{{error}} <a class="link" href="#/works">返回作品库</a></div>
<div v-else-if="!data" class="empty">正在打开原文…</div>
<template v-else>
  <div class="crumbs">
    <button @click="back" class="more"><ArrowLeft :size="16"/>返回</button><ChevronRight :size="14"/>
    <a v-if="doc" :href="routeTo('works',{folder:doc.folder})">{{folderName(doc.folder)}}</a>
    <div class="readerTools">
      <button class="icon" @click="fontChange(-1)" aria-label="减小字号" :disabled="size<=14"><Minus :size="15"/></button><small>{{size}}</small>
      <button class="icon" @click="fontChange(1)" aria-label="增大字号" :disabled="size>=25"><Plus :size="15"/></button>
      <button class="icon" aria-label="复制本页链接" title="复制本页链接" @click="share"><Link :size="16"/></button>
      <button class="icon showtoc" @click="open=!open" aria-label="文章目录"><List :size="18"/></button>
    </div>
  </div>
  <div v-if="copied" class="message" role="status">{{copied}}</div>
  <div v-if="missing" class="warning">段落标记已变化，请在当前原文中查找。</div>
  <div class="reading">
    <article ref="article" class="markdown" :style="{'font-size':size+'px'}" v-html="data.html"></article>
    <button v-if="open" class="scrim" @click="open=false" aria-label="收起目录"></button>
    <aside class="docnav" :class="{open}">
      <h3>文内目录 <button class="icon showtoc" aria-label="关闭目录" @click="open=false"><X :size="18"/></button></h3>
      <a :href="docLink(id)" @click="open=false" :class="{active:!active}">{{data.title}}</a>
      <a v-for="h in headings" :href="docLink(id,h.id)" :class="{sub:h.sub,active:h.id===active}" :key="h.id" @click="open=false">{{h.text}}</a>
      <h3 v-if="doc?.subjects?.length">相关人物</h3>
      <template v-for="subject in doc?.subjects" :key="subject"><a v-if="subject.includes('-CHAR-')" :href="'#/person/'+subject">{{by(subject)?.name}}</a></template>
      <h3 v-if="data.backlinks?.length">引用本文 · {{data.backlinks.length}}</h3>
      <a v-for="item in data.backlinks" :key="item.id" :href="docLink(item.id)">{{item.title}}</a>
    </aside>
  </div>
  <p class="path">{{data.id}}　·　{{data.path}}</p>
</template>
</template>
