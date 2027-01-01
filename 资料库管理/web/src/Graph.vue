<script setup>
import {ref,computed,watch} from 'vue'
import {ArrowRight,ArrowLeftRight,ChevronRight,Network} from 'lucide-vue-next'
import {lib,by,personMatch,peopleInEvents,entityName,unitName,route,routeTo,updateRoute,label,units,workName,watchOrder} from './library'
import EvidenceLinks from './EvidenceLinks.vue'
import { getCharTheme, getWorkThemeById } from './charThemes'
const init=route.value.params
const person=ref(init.person||'BD-CHAR-0001'),pair=ref(init.pair||''), work=ref(init.work||''),page=ref(0)
const size=8
const works=computed(()=>lib.value.works.filter(w=>w.id.startsWith(person.value.split('-')[0]+'-')&&units.value.some(u=>u.work===w.id)))
const neighbors=computed(()=>{
  const result=new Map()
  function entry(id){
    if(!result.has(id))result.set(id,{id,events:[],claims:[]})
    return result.get(id)
  }
  const inside=e=>!work.value||[e.unit,...(e.also_in||[])].some(id=>by(id).work===work.value)
  for(const e of lib.value.events.slice().sort(watchOrder)){
    if(!inside(e)||!e.participants.some(p=>p.person===person.value))continue
    for(const p of e.participants)if(p.person!==person.value)entry(p.person).events.push(e)
  }
  for(const c of lib.value.claims.slice().sort((a,b)=>watchOrder(by(a.event),by(b.event)))){
    if(!c.relation||!inside(by(c.event)))continue
    const target=c.relation.target
    if(target===person.value&&c.subject.includes('-CHAR-'))entry(c.subject).claims.push(c)
    if(c.subject===person.value&&target.includes('-CHAR-'))entry(target).claims.push(c)
  }
  return [...result.values()].sort((a,b)=>b.claims.length-a.claims.length||b.events.length-a.events.length)
})
const visible=computed(()=>neighbors.value.slice(page.value*size,page.value*size+size))
const current=computed(()=>visible.value.find(n=>n.id===pair.value)||visible.value[0])
const nodes=computed(()=>visible.value.map((n,i)=>{
  const count=visible.value.length
  const angle=Math.PI*2*i/count-Math.PI/2
  const radius=count>=7?141:130
  return {...n,x:210+radius*Math.sin(angle),y:171+128*Math.cos(angle)}
}))
function nodeSize(id, available) {
  const name = entityName(id)
  const chars = Array.from(name).reduce((n, char)=>n+(/[\u0000-\u007f]/.test(char) ? 0.62 : 1),0)
  return Math.min(15,available/Math.max(1,chars))
}
function center(id,prev){
  person.value=id
  if(work.value&&!works.value.some(w=>w.id===work.value))work.value=''
  pair.value=prev||''
  page.value=Math.max(0,Math.floor(neighbors.value.findIndex(n=>n.id===prev)/size))
}
watch([person,pair,work],()=>updateRoute('graph',{person:person.value,pair:pair.value,work:work.value}))
watch(work,()=>{page.value=0;pair.value=''})
function selectPerson(e){center(e.target.value)}
function personWorkClass(id){
  const info=getCharTheme(by(id))
  return 'work-'+(info?.workKey||getWorkThemeById(id).key)
}
</script>

<template>
<div class="heading"><div><h1>人物关系图</h1></div>
  <a :href="'#/person/'+person" class="more">{{entityName(person)}}的人物档案 <ArrowRight :size="16"/></a>
</div>
<div class="controls">
  <select aria-label="中心人物" :value="person" @change="selectPerson"><option v-for="p in peopleInEvents" :key="p.id" :value="p.id">{{p.name}}</option></select>
  <select aria-label="作品" v-model="work"><option value="">全部作品</option><option v-for="w in works" :key="w.id" :value="w.id">{{workName(w.id)}}</option></select>
  <span class="hint">查看两人的互动、在场记录与出处。按观看进度核对人物所知可打开<a class="link" :href="routeTo('context',{person,track:by(work)?.track})">创作检索</a>。</span>
</div>
<div class="graph-grid" v-if="current">
  <div class="panel map" :class="personWorkClass(person)">
    <svg viewBox="0 0 420 342" role="group" aria-label="人物关系网络">
      <circle cx="210" cy="171" r="137" class="map-orbit" aria-hidden="true"/>
      <line v-for="n in nodes" :key="n.id" class="edge" :class="{selected:current.id===n.id}" aria-hidden="true" x1="210" y1="171" :x2="n.x" :y2="n.y" :stroke-dasharray="n.claims.length?'':'3 3'"/>
      <g v-for="n in nodes" :key="n.id" :class="[personWorkClass(n.id),{'selected':current.id===n.id}]" class="node"
          role="button" tabindex="0" :aria-label="'查看与'+entityName(n.id)+'的关系'" :aria-pressed="current.id===n.id" aria-controls="graph-relation" @click="pair=n.id" @keydown.enter="pair=n.id" @keydown.space.prevent="pair=n.id">
        <rect :x="n.x-43" :y="n.y-20" width="86" height="40" rx="3"/>
        <text :x="n.x" :y="n.y+5" :font-size="nodeSize(n.id,78)">{{entityName(n.id)}}</text>
      </g>
      <rect class="center-rect" x="157" y="148" width="106" height="46" rx="4" fill="var(--ink)"/>
      <text class="center-text" x="210" y="177" :font-size="nodeSize(person,96)" fill="var(--ink-inverse)">{{entityName(person)}}</text>
    </svg>
    <div class="map-footer">
      <div class="legend"><span>互动记录</span><span>共同场景</span></div>
      <div v-if="neighbors.length>size" class="pages"><button @click="page--" :disabled="!page">上一组</button><span>{{page+1}} / {{Math.ceil(neighbors.length/size)}}</span><button @click="page++" :disabled="(page+1)*size>=neighbors.length">下一组</button></div>
      <p class="map-hint">点选节点切换关联记录</p>
    </div>
  </div>
  <div class="relation" id="graph-relation">
    <div class="title-row"><h2 aria-live="polite">{{entityName(person)}} <ArrowLeftRight :size="18" aria-hidden="true"/> {{entityName(current.id)}}</h2></div>
    <button class="more" @click="center(current.id,person)">以{{entityName(current.id)}}为中心 <Network :size="16"/></button>
    <section v-for="c in current.claims" :key="c.id" class="statement">
      <small>{{unitName(by(c.event).unit)}}　·　{{label(c.kind)}}</small>
      <div class="direction">{{entityName(c.subject)}} <span>{{label(c.relation.type)}} →</span> {{entityName(c.relation.target)}}</div>
      <p>{{c.text}} <EvidenceLinks :ids="c.sources"/></p>
      <p class="hint" v-if="c.revealed_in!==by(c.event).unit">披露于 {{unitName(c.revealed_in)}}</p>
      <a :href="routeTo('timeline',{event:c.event})" class="more">回到场景 <ArrowRight :size="14"/></a>
    </section>
    <div class="title-row"><h3>共同参与 · {{current.events.length}}</h3></div>
    <div class="lines"><a v-for="e in current.events" :href="routeTo('timeline',{event:e.id})" :key="e.id"><span>{{e.name}}<small class="block">{{unitName(e.unit)}}</small></span><ChevronRight :size="16"/></a></div>
  </div>
</div>
<p v-else class="empty">该范围内暂无关联记录，请尝试切换作品或人物。</p>
</template>
