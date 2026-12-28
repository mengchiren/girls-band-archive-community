import worlds from '../data/worlds.json' with { type: 'json' }
import works from '../data/works.json' with { type: 'json' }
import units from '../data/units.json' with { type: 'json' }
import events from '../data/events.json' with { type: 'json' }
import claims from '../data/claims.json' with { type: 'json' }
import entities from '../data/entities.json' with { type: 'json' }
import knowledge from '../data/knowledge.json' with { type: 'json' }
import sources from '../data/sources.json' with { type: 'json' }
import music from '../data/music.json' with { type: 'json' }

const library={worlds,works,units,events,claims,entities,knowledge,sources,documents:[],issues:[]}
const ids=new Map(Object.values(library).flat().filter(x=>x.id).map(x=>[x.id,x]))
const get=id=>ids.get(id)
for(const s of sources)s.link='#/sources?q='+encodeURIComponent(s.id)
export const songs=music
// Our Notes 的活动顺序只用于检索，不串联平行故事。
function branch(n){
 if(n>=401) return [['y','m','f','f','f','a','a','y','m','m','g','f','f','f'][n-401],'event']
 if(n>=300)return [({30:'g',31:'a',32:'y'})[Math.floor(n/10)],'extra']
 return [n<200?'m':'f', n%100<=20?'main':'another']
}
function context(params){
 const {person,unit,at,review,kind,mode,evidence}=params
 const limit=get(unit), version=get(limit?.work)
 if(!version||!get(person))throw Error('请选择有效的人物与进度')
 const visible=new Set(units.filter(u=>{
   const w=get(u.work)
   if(w.track!==version.track||w.medium!==version.medium)return false
   if(w.id==='BD-WORK-0041'&&u.id!==unit){
     const [a,p]=branch(limit.seq),[b,q]=branch(u.seq)
     if(!a||a!==b||!(p===q||q==='main'&&['event','another'].includes(p)))return false
   }
   return w.track_order<version.track_order||w.id===version.id&&u.seq<=limit.seq
 }).map(u=>u.id))
 const all=events.filter(e=>visible.has(e.unit))
 const scene_ids=all.map(e=>e.id)
 if(at&&!scene_ids.includes(at))throw Error('故事时点超出当前进度')
 function earlier(id){
   const seen=new Set(), pending=[id]
   while(pending.length){
     const k=pending.pop()
     if(seen.has(k))continue
     seen.add(k)
     pending.push(...get(k).after||[])
   }
   return seen
 }
 const scope=at?earlier(at):new Set(scene_ids)
 const trusted=x=>['text_checked','primary_checked'].includes(x.review)
 const allowed=id=>scope.has(id)&&visible.has(get(id).unit)&&trusted(get(id))
 const refs=list=>list.map(get).filter(s=>s.units.some(uid=>visible.has(uid)))
 const learned=knowledge.filter(k=>k.person===person&&allowed(k.at)&&visible.has(k.revealed_in))
 const items=[]
 for(const c of claims){
   if(!trusted(c)||review&&review!==c.review||kind&&kind!=='all'&&c.kind!==kind||!allowed(c.event)||!visible.has(c.revealed_in))continue
   const e=get(c.event)
   let k
   if(mode!=='reader'){
     const states=learned.filter(x=>x.claim===c.id)
     const latest=states.filter(x=>!states.some(y=>x!==y&&earlier(y.at).has(x.at)))
     if(c.kind!=='fact'||!latest.length||latest.some(x=>x.state!=='knows'||!trusted(x)||['unknown','inferred'].includes(x.via)))continue
     k=latest[0]
     if(!refs(k.sources).length)continue
   }else if(![c.subject,c.relation?.target,...e.participants.map(p=>p.person)].includes(person))continue
   if(!refs(c.sources).some(s=>!evidence||s.kind===evidence))continue
   items.push({id:c.id,unit:c.revealed_in,text:c.text,kind:c.kind,review:c.review,via:k?.via,order:e.story_order,link:'#/timeline?event='+e.id,knowledge_links:k?['#/timeline?event='+k.at]:[]})
 }
 return {unit,scene_ids,items:items.sort((a,b)=>a.order-b.order)}
}
export async function api(path){
 if(path==='library')return library
 if(path==='music')return music
 if(path.startsWith('context?'))return context(Object.fromEntries(new URLSearchParams(path.split('?')[1])))
 throw Error('未找到资料')
}
