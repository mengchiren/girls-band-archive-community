<script setup>
import {computed,ref,shallowRef,watch} from 'vue'
import {ArrowUpRight, Copy, BookOpen, ShieldCheck} from 'lucide-vue-next'
import {api,query,lib,by,entityName,label,peopleInEvents,route,updateRoute,unitName,units,watchOrder,unitOrder,workName,copyText,pathLink,writingPaths,safeExternal} from './library'
const init=route.value.params
const initialUnit=units.value.find(u=>u.id===init.unit)
const trackOf = u=>by(u.work).track
const unitsByTrack=computed(()=>Object.groupBy(units.value,trackOf))
const tracks=computed(()=>Object.keys(unitsByTrack.value))
const peopleByTrack=computed(()=>{
  const result=new Map()
  function add(unit,...ids){
    const track=trackOf(by(unit))
    if(!result.has(track))result.set(track,new Set())
    for(const id of ids)if(id)result.get(track).add(id)
  }
  for(const e of lib.value.events)add(e.unit,...e.participants.map(p=>p.person))
  for(const k of lib.value.knowledge)add(k.revealed_in,k.person)
  for(const c of lib.value.claims)add(c.revealed_in,c.subject,c.relation?.target)
  return result
})
const matchingTracks=tracks.value.filter(t=>peopleByTrack.value.get(t)?.has(init.person))
const preferredTrack=matchingTracks.find(t=>by(unitsByTrack.value[t][0].work).medium==='tv')||matchingTracks[0]
const track=ref(initialUnit?trackOf(initialUnit):tracks.value.includes(init.track)?init.track:preferredTrack||tracks.value[0])
const list=computed(()=>unitsByTrack.value[track.value]||[])
const unit=ref(initialUnit?.id||list.value[0]?.id)
const medium=computed(()=>by(by(unit.value)?.work)?.medium)
const at=ref(init.at||'')
const people=computed(()=>peopleInEvents.value.filter(p=>peopleByTrack.value.get(track.value)?.has(p.id)))
const person=ref(people.value.some(p=>p.id===init.person)?init.person:people.value[0]?.id)
function isHidden(id){
  const current=by(unit.value)
  return id==='BD-CHAR-0101' && !(current?.work==='BD-WORK-0002' && current.seq>=11)
}
const visiblePeople=computed(()=>people.value.filter(p=>!isHidden(p.id)))
const displayName=computed(()=>isHidden(person.value)?'身份暂未揭示':entityName(person.value))
const mode=ref(init.mode==='reader'?'reader':'perspective')
const kind=ref(mode.value==='perspective'?'fact':init.kind||'fact'),review=ref(init.review||''),evidence=ref(init.evidence||'')
const sceneScope=shallowRef(null)
const scenes=computed(()=>{
  const cutoff=by(unit.value)
  if(!cutoff)return []
  if(sceneScope.value?.unit===cutoff.id)return sceneScope.value.ids.map(by).sort(watchOrder)
  return lib.value.events.filter(e=>{
    if(track.value==='BD-NOTES')return e.unit===cutoff.id
    const u=by(e.unit)
    return trackOf(u)===track.value&&by(u.work).medium===medium.value&&unitOrder(u,cutoff)<=0
  }).sort(watchOrder)
})
const offersAt=computed(()=>scenes.value.some(s=>s.id===at.value))
const result=shallowRef(null),error=ref(''),message=ref('')
const args=computed(()=>({person:person.value,unit:unit.value,mode:mode.value,kind:kind.value,review:review.value,medium:medium.value,at:at.value,evidence:evidence.value}))
const examples=computed(()=>pathLink(writingPaths.examples))
const trackNames={
  'BD-TV':'邦多利电视系列',
  'BD-FILM':'MyGO!!!!! 与 Ave Mujica 的剧场版',
  'BD-EOR':'Episode of Roselia · 电影',
  'KON-TV':'轻音少女 · 电视两季',
  'GBC-RECAP':'哭泣少女乐队 · 剧场总集篇',
  'BTR-TV':'孤独摇滚！ · 电视动画',
  'BTR-MANGA':'孤独摇滚！ · 原作漫画',
  'BTR-SPIN':'深酒日记 · 漫画外传',
  'BTR-FILM':'孤独摇滚！ · 剧场总集篇'
}
function trackName(t){
  const w=by(unitsByTrack.value[t][0].work)
  return trackNames[t]||workName(w.id)+' · '+label(w.medium)
}
const trackGroups=computed(()=>lib.value.worlds.map(world=>({
  world,tracks:tracks.value.filter(t=>unitsByTrack.value[t][0].work.startsWith(world.id+'-'))
})).filter(group=>group.tracks.length))
const multipleWorks=computed(()=>new Set(list.value.map(u=>u.work)).size>1)
function progressName(u){
  if(track.value==='BD-NOTES'){
    const [branch,chapter]=u.label.split(' · ')
    if(!chapter)return '单元 '+u.seq
    return branch==='活动'?chapter:chapter+' · '+branch
  }
  if(track.value==='BTR-FILM')return u.label.split(' · ')[0]
  if(track.value==='GBC-RECAP'||track.value==='GBC-CINEMA')return u.label
  const position=u.label.match(/^(?:(?:原作|深酒日记)\s*)?第\s*\d+\s*[话段卷](?:特别篇)?|^活动\s*\d+|^(?:单行本后|深酒日记)连载/)?.[0]
  const name=workName(u.work)
  if(!position&&list.value.filter(item=>item.work===u.work).length===1)return name
  const short=position||'单元 '+u.seq
  if(!multipleWorks.value)return short
  return name.replace(/^(?:孤独摇滚！(?:电视动画)?|轻音少女\s+)/,'')+' · '+short
}
watch(track,()=>{
  unit.value=list.value[0]?.id
  person.value=people.value.find(p=>p.id===person.value)?.id||people.value[0]?.id
  at.value=''
})
watch(unit,()=>at.value='')
watch(mode,()=>kind.value='fact')
watch(args,async(filters,_,cleanup)=>{
  const abort=new AbortController()
  cleanup(()=>abort.abort())
  result.value=null;error.value='';message.value=''
  if(!filters.unit||!filters.person){error.value='该版本尚无可用的知情记录。';return}
  updateRoute('context',filters)
  try{
    const data=await api('context?'+query(filters),abort.signal)
    if(!abort.signal.aborted){
      if(Array.isArray(data.scene_ids))sceneScope.value={unit:data.unit,ids:data.scene_ids}
      result.value=data
    }
  }
  catch(e){if(!abort.signal.aborted)error.value=e.message}
},{immediate:true})
function absolute(link){return link?new URL(link,location.href).toString():''}
async function copy(){
  const rows=[displayName.value+' · '+unitName(unit.value)+' · '+(mode.value==='reader'?'读者视角':'人物所知')+(at.value?' · '+at.value:'')]
  for(const r of result.value.items)rows.push('- ['+label(r.kind)+' · '+label(r.review)+(r.via?' · '+label(r.via):'')+'] '+r.text+' （'+unitName(r.unit)+'） '+absolute(r.link))
  message.value=(await copyText(rows.join('\n')))?'结果已复制':'浏览器不允许复制，请手动选择'
}
</script>
<template>
<div class="heading"><div><h1>创作检索</h1></div>
  <div class="writing-help">
    <span class="hint"><ShieldCheck :size="16"/>按所选进度筛选，原文可能含后续剧情</span>
    <a v-if="examples" :href="examples" class="more">按时点查询示例 <ArrowUpRight :size="15"/></a>
  </div>
</div>
<div class="desk">
  <div class="panel form">
    <div class="switch" role="group" aria-label="检索视角"><button :class="{active:mode==='perspective'}" :aria-pressed="mode==='perspective'" @click="mode='perspective'">人物所知</button><button :class="{active:mode==='reader'}" :aria-pressed="mode==='reader'" @click="mode='reader'">读者视角</button></div>
    <label class="media-choice">作品与媒介<select v-model="track" aria-label="作品与媒介"><optgroup v-for="{world,tracks: choices} in trackGroups" :label="world.name" :key="world.id"><option v-for="t in choices" :value="t" :key="t">{{trackName(t)}}</option></optgroup></select></label>
    <label>人物<select v-model="person" aria-label="人物"><option v-if="isHidden(person)" :value="person">身份暂未揭示</option><option v-for="p in visiblePeople" :value="p.id" :key="p.id">{{p.name}}</option></select></label>
    <label>观看进度<select v-model="unit" aria-label="观看进度"><option v-for="u in list" :value="u.id" :key="u.id">{{progressName(u)}}</option></select></label>
    <label>故事时点<select v-model="at" aria-label="故事时点"><option value="">不限，按观看进度</option><option v-if="at&&!offersAt" :value="at">指定场景 {{at.split('-').pop()}}</option><option v-for="s in scenes" :value="s.id" :key="s.id">{{s.id.split('-').pop()}} · {{progressName(by(s.unit))}}</option></select></label>
    <label v-if="mode==='reader'">内容类型<select v-model="kind"><option value="fact">仅剧情事实</option><option value="interpretation">仅解读</option><option value="hypothesis">仅假设</option><option value="all">全部类型</option></select></label>
    <label>核验状态<select v-model="review"><option value="">全部已核记录</option><option value="text_checked">已对照文字</option><option value="primary_checked">已核对一手资料</option></select></label>
    <label>证据类型<select v-model="evidence"><option value="">全部证据</option><option v-for="v in ['internal','original','official','interview','secondary','recollection']" :value="v" :key="v">{{label(v)}}</option></select></label>
    <p class="hint">按所选媒介的话数、卷数或篇章限制进度。故事时点用场景编号标记，也可从剧情页进入。</p>
  </div>
  <section class="output">
    <div class="title-row"><h2>{{displayName}} <span class="count" role="status">{{result?.items.length??0}} 条</span></h2><button v-if="result?.items.length" @click="copy" class="more"><Copy :size="15"/>{{message||'复制结果与链接'}}</button></div>
    <div class="spoiler-banner" role="note" aria-label="防剧透截止点">
      <ShieldCheck :size="18" aria-hidden="true"/>
      <div class="spoiler-banner-body">
        <strong>防剧透截止点：{{trackName(track)}}{{by(unit)?' · '+progressName(by(unit)):''}}</strong>
        <span>当前视角：<b>{{mode==='reader'?'读者视角':'人物所知'}}</b><template v-if="at"> · 故事时点：{{at.split('-').pop()}}</template> — {{mode==='reader'?'读者已看到的事件不代表人物本人知情，此进度之后的内容已隔离。':'只列有证据说明人物在此时已知的事，此进度之后的内容已隔离。'}}</span>
      </div>
    </div>
    <p v-if="error" class="warning" role="status">{{error}}</p>
    <p v-else-if="!result" class="empty" role="status">正在检索…</p>
    <div v-else-if="!result.items.length" class="empty context-empty">
      <p>这个进度下还没有符合条件的记录。</p>
      <p class="hint">资料不足时，无法断定人物是否知情。可以调整进度或切换视角。</p>
      <a v-if="examples" :href="examples" class="more">参考其他场景的查法 <ArrowUpRight :size="15"/></a>
    </div>
    <section v-else v-for="r in result.items" :key="r.id" class="statement">
      <small><span class="tag" :class="{warn:r.kind!=='fact'}">{{label(r.kind)}}</span> {{unitName(r.unit)}} · {{label(r.review)}} {{r.via?' · '+label(r.via):''}}</small>
      <p>{{r.text}}</p>
      <div class="proof">
        <a v-if="r.sources[0]?.kind==='internal'" :href="r.link"><BookOpen :size="14"/> 查看原文</a>
        <a v-else-if="safeExternal(r.link)" :href="r.link" target="_blank" rel="noopener noreferrer">{{label(r.sources[0]?.kind)}} <ArrowUpRight :size="14"/></a>
        <template v-if="r.knowledge_links?.length&&r.knowledge_links[0]!==r.link">
          <a v-if="r.knowledge_links[0].startsWith('#/doc/')" :href="r.knowledge_links[0]">知情依据 <ArrowUpRight :size="14"/></a>
          <a v-else-if="safeExternal(r.knowledge_links[0])" :href="r.knowledge_links[0]" target="_blank" rel="noopener noreferrer">知情依据 <ArrowUpRight :size="14"/></a>
        </template>
      </div>
    </section>
  </section>
</div>
</template>
