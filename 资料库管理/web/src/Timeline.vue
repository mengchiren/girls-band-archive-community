<script setup>
import {ref,computed,watch} from 'vue'
import { Search, X, ChevronDown, ArrowRight, ArrowLeft, Network, ExternalLink } from 'lucide-vue-next'
import { lib,by,peopleInEvents,workName,unitName,entityName,query,route,routeTo,updateRoute,label,contains,units,workOrder,storyOrder,watchOrder } from './library'
import EvidenceLinks from './EvidenceLinks.vue'
import { getWorkThemeById } from './charThemes'
const init=route.value.params
const q=ref(init.q||''), world=ref(init.world||''), work=ref(init.work||''), unit=ref(init.unit||''), person=ref(init.person||''), role=ref(init.role||''), order=ref(init.order||'watch')
const songs=ref((init.songs||'').split(',').filter(id=>id.includes('-SONG-')&&by(id)))
const event=init.event, expanded=ref([event])
const inWorld=id=>!world.value||id.startsWith(world.value+'-')
const availablePeople=computed(()=>peopleInEvents.value.filter(p=>inWorld(p.id)))
const worksWithUnits=computed(()=>new Set(units.value.map(u=>u.work)))
const availableWorks=computed(()=>lib.value.works.filter(w=>inWorld(w.id)).sort(workOrder))
const works=computed(()=>availableWorks.value.filter(w=>worksWithUnits.value.has(w.id)))
const registeredOnly=computed(()=>availableWorks.value.filter(w=>!worksWithUnits.value.has(w.id)))
const options=computed(()=>units.value.filter(u=>inWorld(u.work)&&(!work.value||u.work===work.value)))
const claimsByEvent=computed(()=>Object.groupBy(lib.value.claims,c=>c.event))
const knowledgeByEvent=computed(()=>Object.groupBy(lib.value.knowledge,k=>k.at))
const list=computed(()=>lib.value.events.filter(e=>{
  if(event)return e.id===event
  if(songs.value.length && !e.songs?.some(id=>songs.value.includes(id)))return false
  if(!(role.value||person.value)||e.participants.some(p=>(!person.value||person.value===p.person)&&(!role.value||role.value===p.role))){
    const ids = [e.unit,...(e.also_in||[])]
    if(!ids.some(id=>inWorld(by(id).work)) || unit.value&&!ids.includes(unit.value) || work.value&&!ids.some(id=>by(id)?.work===work.value))return false
    return contains(q.value,e.name,entityName(e.place),...(e.songs||[]).map(entityName),...(e.bands||[]).map(entityName))
  }
  return false
}).sort(order.value==='story'?storyOrder:watchOrder))
function reset(){q.value=world.value=work.value=unit.value=person.value=role.value='';songs.value=[]}
watch(world,()=>{
  if(!inWorld(work.value))work.value=''
  if(!inWorld(person.value))person.value=''
  if(unit.value&&!inWorld(by(unit.value)?.work||''))unit.value=''
})
watch(work,()=>unit.value='')
watch([q,world,work,unit,person,role,order,songs],()=>updateRoute('timeline',{q:q.value,world:world.value,work:work.value,unit:unit.value,person:person.value,role:role.value,order:order.value,songs:songs.value.join(',')}))
function toggle(id){expanded.value=expanded.value.includes(id)?expanded.value.filter(k=>k!==id):[...expanded.value,id]}
function eventWorkClass(e){
  const workId=by(e.unit)?.work||e.unit
  const title=by(workId)?.title||''
  if(/mygo/i.test(title))return 'work-MyGO'
  if(/ave\s*mujica/i.test(title))return 'work-AveMujica'
  return 'work-'+getWorkThemeById(workId).key
}
</script>

<template>
<div class="heading"><div><h1>剧情时间线</h1></div><span class="count">{{list.length}} 个场景</span></div>
<div v-if="!event" class="controls flow">
  <label class="field"><Search :size="18"/><input v-model="q" type="search" name="scene" autocomplete="off" spellcheck="false" placeholder="场景、歌曲、乐队或地点…" aria-label="检索剧情"></label>
  <select aria-label="世界" v-model="world"><option value="">全部世界</option><option v-for="w in lib.worlds" :value="w.id" :key="w.id">{{w.name}}</option></select>
  <select aria-label="作品" v-model="work">
    <option value="">全部作品</option>
    <optgroup label="有剧情单元"><option v-for="w in works" :value="w.id" :key="w.id">{{workName(w.id)}}</option></optgroup>
    <optgroup v-if="registeredOnly.length" label="仅有资料登记"><option v-for="w in registeredOnly" :value="w.id" :key="w.id" disabled>{{workName(w.id)}}</option></optgroup>
  </select>
  <select aria-label="分集" v-model="unit"><option value="">全部单元</option><option v-for="u in options" :value="u.id" :key="u.id">{{work?u.label:unitName(u.id)}}</option></select>
  <select aria-label="人物" v-model="person"><option value="">全部人物</option><option v-for="p in availablePeople" :value="p.id" :key="p.id">{{p.name}}</option></select>
  <select aria-label="场景身份" v-model="role"><option value="">全部身份</option><option v-for="r in ['performer','audience','present','caller','receiver']" :key="r" :value="r">{{label(r)}}</option></select>
  <button class="reset" v-if="q||world||work||unit||person||role||songs.length" @click="reset"><X :size="15"/>重置</button>
</div>
<div v-if="!event&&songs.length" class="chips"><a v-for="id in songs" :key="id" :href="routeTo('music',{q:entityName(id),world:id.split('-')[0]})">曲库 · {{entityName(id)}} <ArrowRight :size="15"/></a></div>
<div class="subbar" v-if="!event">
  <div class="switch" role="group" aria-label="场景排序"><button :class="{active:order==='watch'}" :aria-pressed="order==='watch'" @click="order='watch'">观看顺序</button><button :class="{active:order==='story'}" :aria-pressed="order==='story'" @click="order='story'">故事顺序</button></div>
  <span class="hint">{{order==='watch'?'按首次呈现排序，展开含后续补叙。':'按有依据的先后排列，未明确的顺序仅供导航。'}}<a class="link" :href="routeTo('context',{person,unit,track:by(work)?.track})">按进度检索</a></span>
</div>
<div v-else class="crumbs"><a class="more" href="#/timeline"><ArrowLeft :size="15"/>全部场景</a></div>
<div class="empty" v-if="!list.length">未找到匹配的场景。可减少条件，或在全库搜索更多资料。</div>
<div class="timeline">
  <section class="event" :class="[eventWorkClass(e),{'is-expanded':expanded.includes(e.id)}]" v-for="e in list" :key="e.id">
    <div class="event-tag"><span>{{unitName(e.unit)}}</span><span v-if="e.place" class="event-place">{{entityName(e.place)}}</span><small>#{{e.id.split('-').pop()}}</small></div>
    <div class="panel">
      <button class="event-title" @click="toggle(e.id)" :aria-expanded="expanded.includes(e.id)" :aria-controls="'details-'+e.id">
        <strong>{{e.name}}</strong><ChevronDown :size="18" aria-hidden="true"/>
      </button>
      <div class="roles"><a v-for="p in e.participants" :key="p.person" :href="'#/person/'+p.person">{{entityName(p.person)}} <small>{{label(p.role)}}</small></a></div>
      <div :id="'details-'+e.id" :hidden="!expanded.includes(e.id)" :class="{'event-body':expanded.includes(e.id)}">
        <template v-if="expanded.includes(e.id)">
        <p v-if="e.also_in?.length" class="hint">回看与补叙　{{e.also_in.map(unitName).join('、')}}</p>
        <p v-if="e.songs?.length" class="hint">演出曲目　<a v-for="id in e.songs" :key="id" class="link event-song" :href="routeTo('music',{q:entityName(id),world:id.split('-')[0]})">{{entityName(id)}}</a></p>
        <h3 v-if="claimsByEvent[e.id]?.length">经过与解读</h3>
        <p v-for="c in claimsByEvent[e.id]" :key="c.id">
          <span class="tag" :class="{warn:c.kind!=='fact'}">{{label(c.kind)}}</span>
          {{c.text}} <EvidenceLinks :ids="c.sources"/>
          <small v-if="e.unit!==c.revealed_in">　见 {{unitName(c.revealed_in)}}</small>
        </p>
        <h3 v-if="knowledgeByEvent[e.id]?.length">人物所知</h3>
        <p v-for="k in knowledgeByEvent[e.id]" :key="k.person+k.claim">
          <b>{{entityName(k.person)}}</b>　<span class="tag" :class="{warn:k.state!=='knows'}">{{label(k.state)}}{{k.via!=='unknown'?' · '+label(k.via):''}}</span>
          {{by(k.claim)?.text}} <EvidenceLinks :ids="k.sources"/>
        </p>
        <div class="subbar">
          <span class="hint">{{label(e.review)}} · 场景出处 <EvidenceLinks :ids="e.sources"/></span>
          <a class="more" :href="routeTo('context',{person:person||e.participants[0]?.person,unit:e.unit,at:e.id})">按此时点检索 <ArrowRight :size="15"/></a>
        </div>
        </template>
      </div>
    </div>
  </section>
</div>
</template>
