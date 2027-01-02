import { shallowRef, ref, computed } from 'vue'
import { createStaticApi } from './staticQuery'

let staticApi = null

export const lib = shallowRef(null)
export const brand = '少女乐队资料库'
export const labels = {
  main:'统一主档', season:'分季档案', episode:'分集稿', topic:'专题', index:'索引', reference:'参考', other:'资料',
  tv:'电视动画', film:'电影', ova:'OVA', short:'短篇', game:'游戏', manga:'漫画', novel:'小说', real:'现实企划',
  performer:'演奏者', audience:'观众', present:'在场', caller:'拨打电话', receiver:'接听电话',
  fact:'剧情事实', interpretation:'解读', hypothesis:'假设', pending:'待核实', disputed:'有分歧', primary_checked:'已核对一手资料', text_checked:'已对照文字',
  seen:'目击', heard:'听见', told:'转述', stated:'本人明说', inferred:'推断', unknown:'未证实', unaware:'尚不知情', knows:'已知', believes:'相信',
  open:'待处理', deferred:'暂缓', resolved:'已解决', internal:'库内文字', original:'原作', official:'官方', interview:'访谈', secondary:'二手整理', recollection:'观众回忆',
  admires:'崇拜', advocates_for:'为对方争取机会', apologizes_to:'道歉', approves:'批准演出',
  asks_for_lessons:'请教吉他', auditions:'安排试演', borrows_from:'借钱', calls:'致电',
  cheers_for:'加油', commits_to:'作出承诺', confides_in:'吐露心事', confirms_identity_to:'向对方确认身份',
  covers_for:'临场补位', designs_for:'为对方设计', doubts:'存疑', encourages:'鼓励',
  finds:'帮忙找人', founds_for:'为对方创办场地', funds:'提供购琴资金', gives_nickname:'起昵称',
  helps:'帮忙', hosts:'接待', invites:'邀请', joins:'加入', junior_of:'是对方的后辈',
  leads:'带领演奏', leaves:'离开', lyricist_for:'填词', mentors:'指导', older_sister_of:'是对方的姐姐',
  practices_with:'一起练习', reassures:'安慰', receives_microphone_from:'接过对方的话筒', recognizes:'认出身份',
  saves_for:'代存收入', speaks_for:'代为转达', styles:'帮忙打扮', submits_for:'代交申请',
  supports:'支持', tells_about:'说起相关情况', thanks:'道谢', uses_given_name_for:'改称名字',
  visits:'拜访', wishes_to_support:'希望支持'
}
export const label = value => labels[value] || value
export const btrFolder = '05_孤独摇滚_BTR'
export const writingPaths = {
  guide:'00_跨作品关联/乐队写作资料/00_乐队写作总导航.md',
  examples:'00_跨作品关联/乐队写作资料/03_按时点查人物视角.md'
}
const namedCollections = [
  {folder:'01_轻音少女', title:'轻音少女'},
  {folder:'02_MyGO!!!!!', title:'MyGO!!!!!'},
  {folder:'03_AveMujica', title:'Ave Mujica'},
  {folder:'04_哭泣少女乐队_GBC', title:'哭泣少女乐队'},
  {folder:btrFolder, title:'孤独摇滚！'},
  {folder:'BanG Dream!', title:'邦多利统一库', reference:true},
  {folder:'00_跨作品关联', title:'跨作品关联', reference:true}
]
export const collections = computed(()=>{
  const known = new Set(namedCollections.map(c=>c.folder))
  const extra = groups(lib.value?.documents||[],'folder').filter(folder=>!known.has(folder))
  return [...namedCollections,...extra.map(folder=>({
    folder,title:folder.replace(/^\d+_/,'').replaceAll('_',' ')
  }))]
})
export const folderName = folder => collections.value.find(f => f.folder===folder)?.title || folder
export const normal = text => String(text || '').normalize('NFKC').replace(/[ \u3000]/g,'').toLowerCase()
export const contains = (q, ...fields) => !q || q.trim().split(/\s+/).every(word => fields.some(f => normal(f).includes(normal(word))))
export const personMatch = (q,p) => contains(q, p.name, p.id, ...(p.aliases||[]), p.group)
export const order = (a,b) => a.localeCompare(b,'zh-CN',{numeric:true})
export const groups = (rows,field) => [...new Set(rows.map(x=>x[field]).filter(Boolean))].sort(order)
export const idx = computed(()=>Object.fromEntries(['documents','worlds','works','entities','units','events','claims','sources','issues']
    .flatMap(k=>lib.value[k].map(o=>[o.id,o]))))
export const by = id => idx.value[id]
export const entityName = id => by(id)?.name || id
export const pathLink = (path,anchor) => docLink(lib.value.documents.find(d=>d.path===path)?.id,anchor)
export const docLink = (id,anchor) => id?'#/doc/'+id+(anchor?'/'+encodeURIComponent(anchor):''):''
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
export async function api(path,signal){
  if (globalThis.__STATIC_ARCHIVE__) {
    if (!staticApi) staticApi = createStaticApi(globalThis.__STATIC_ARCHIVE__)
    return staticApi(path, signal)
  }
  let response
  try{response=await fetch('/api/'+path,{signal})}
  catch(error){
    if (error.name==='AbortError') throw error
    throw Error('无法连接本地资料库。请检查本地服务是否运行。')
  }
  const data=await response.json().catch(()=>null)
  if (!response.ok||data===null) {
    const info=data?.detail||data?.error
    throw Error(typeof info==='string'?info:'查询失败（'+response.status+'），请稍后重试。')
  }
  return data
}

export function preference(name,defaultValue){
  try {return JSON.parse(localStorage.getItem('band-archive:'+name)) ?? defaultValue}
  catch {return defaultValue}
}
export function save(name,value){
  try {localStorage.setItem('band-archive:'+name,JSON.stringify(value))}catch{}
}
export const auditMode=ref(preference('audit-mode',false))
export function toggleAuditMode(){
  auditMode.value=!auditMode.value
  save('audit-mode',auditMode.value)
}
export const recent=ref(preference('reading',[]))
export function remember(id,anchor) {
  recent.value=[{id,anchor},...recent.value.filter(d=>d.id!==id)].slice(0,7)
  save('reading',recent.value)
}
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
