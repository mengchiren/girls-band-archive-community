import { shallowRef, ref, computed } from 'vue'

export const lib = shallowRef(null)
export const brand = '少女乐队资料库 · 社区版'
export const labels = {
  main:'统一主档', season:'分季档案', episode:'分集稿', topic:'专题', index:'索引', reference:'参考', other:'资料',
  tv:'电视动画', film:'电影', ova:'OVA', short:'短篇', game:'游戏', manga:'漫画', novel:'小说', real:'现实企划',
  performer:'演奏者', audience:'观众', present:'在场', caller:'拨打电话', receiver:'接听电话',
  fact:'剧情事实', interpretation:'解读', hypothesis:'假设', pending:'待核实', disputed:'有分歧', primary_checked:'已核对一手资料', text_checked:'已对照文字',
  seen:'目击', heard:'听见', told:'转述', inferred:'推断', unknown:'未证实', unaware:'尚不知情', knows:'已知', believes:'相信',
  open:'待处理', deferred:'暂缓', resolved:'已解决', calls:'致电', internal:'库内文字', original:'原作', official:'官方', interview:'访谈', secondary:'二手整理', recollection:'观众回忆'
}
export const label = value => labels[value] || value
export const normal = text => String(text || '').normalize('NFKC').replace(/[ \u3000]/g,'').toLowerCase()
export const contains = (q, ...fields) => !q || q.trim().split(/\s+/).every(word => fields.some(f => normal(f).includes(normal(word))))
export const personMatch = (q,p) => contains(q, p.name, p.id, ...(p.aliases||[]), p.group)
export const order = (a,b) => a.localeCompare(b,'zh-CN',{numeric:true})
export const groups = (rows,field) => [...new Set(rows.map(x=>x[field]).filter(Boolean))].sort(order)
export const idx = computed(()=>Object.fromEntries(['documents','worlds','works','entities','units','events','claims','sources','issues']
    .flatMap(k=>lib.value[k].map(o=>[o.id,o]))))
export const by = id => Object.hasOwn(idx.value,id) ? idx.value[id] : undefined
export const entityName = id => by(id)?.name || id
export const people = computed(()=>lib.value.entities.filter(p=>p.id.includes('-CHAR-')))
export const peopleInEvents = computed(()=> {
  const names=new Set([...lib.value.knowledge.map(k=>k.person),...lib.value.events.flatMap(e=>e.participants.map(p=>p.person)),...lib.value.claims.flatMap(c=>[c.subject,c.relation?.target])])
  return people.value.filter(p=>names.has(p.id))
})
export const workName = id => by(id)?.title.replace(/^BanG Dream!\s+(It's\s+)?/,'') || id
const trackOrder = (a,b) => Number(b==='BD-TV')-Number(a==='BD-TV')||a.localeCompare(b)
export const workOrder = (a,b) => trackOrder(a.track,b.track)||a.track_order-b.track_order
export const unitOrder = (a,b) => workOrder(by(a.work),by(b.work))||a.seq-b.seq
export const unitName = id => by(id)?workName(by(id).work)+' · '+by(id).label:id
export const unitLink = id => by(by(id)?.source)?.link
export const storyOrder = (a,b) => trackOrder(by(by(a.unit).work).track,by(by(b.unit).work).track)||(a.story_order??0)-(b.story_order??0)
export const watchOrder = (a,b) => unitOrder(by(a.unit),by(b.unit))||storyOrder(a,b)
export const units = computed(()=>lib.value.units.slice().sort(unitOrder))
export const evidenceLink = ids => by(ids?.[0])?.link
export const safeExternal = url=>/^https?:\/\//i.test(url||'')?url:''
export const query = fields => new URLSearchParams(Object.entries(fields).filter(([,v])=>v != null && v!=='')).toString()
export const routeTo = (name,fields={}) => '#/'+name+(query(fields)?'?'+query(fields):'')
export function readRoute() {
  const [path, ...rest]=location.hash.slice(1).split('?')
  const [name,id,...parts]=path.replace(/^\//,'').split('/')
  let anchor = parts.join('/')
  try {anchor = decodeURIComponent(anchor)} catch {}
  return {name:name||'home',id,anchor,params:Object.fromEntries(new URLSearchParams(rest.join('?')))}
}
export const route = shallowRef(readRoute())
export function updateRoute(name, fields) {
  const hash = routeTo(name, fields)
  if (hash!==location.hash) {
    history.replaceState(history.state,'',hash)
    route.value=readRoute()
  }
}
export { api } from './store'
export function toAnchor(id) {
  const target=document.getElementById(id)
  if(!target)return false
  target.scrollIntoView({block:'start'})
  return true
}
export async function copyText(text){
  try { await navigator.clipboard.writeText(text); return true }
  catch {return false}
}
