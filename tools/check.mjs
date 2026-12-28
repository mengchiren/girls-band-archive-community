import assert from 'node:assert/strict'
import {api,songs} from '../src/store.js'
const d=await api('library')
const all=new Map()
for(const row of [...Object.values(d).flat(),...songs]){
  if(!row.id) continue
  assert(!all.has(row.id), '重复编号 '+row.id)
  all.set(row.id,row)
}
function refs(ids,group){
  const pool=new Set(group.map(row=>row.id))
  for(const id of ids)assert(pool.has(id),'引用不存在 '+id)
}
function link(url){
  const u=new URL(url)
  assert(u.protocol==='https:'&&!u.username&&!u.password&&!u.port)
  assert(!/localhost|127\.0\.0\.1|itunes-assets|\.(mp3|m4a|jpe?g|webp|gif|png|mp4|zip)($|\?)/i.test(url))
}
for(const row of songs){
  assert(row.title&&row.artist&&row.id.startsWith(row.world+'-MUSIC-'))
  refs(row.songIds,d.entities)
  for(const l of row.links)link(l.url)
}
for(const p of d.entities)for(const url of p.pages||[])link(url)
for(const u of d.units){refs([u.work],d.works);refs([u.source],d.sources)}
for(const s of d.sources){
  refs([...s.units,...s.related],d.units)
  if(s.url)link(s.url)
}
for(const e of d.events){
  refs([e.unit,...e.also_in||[]],d.units)
  refs(e.after||[],d.events)
  refs([...e.participants.map(p=>p.person),...e.songs||[],...e.bands||[]],d.entities)
  refs(e.sources,d.sources)
}
for(const c of d.claims){
  refs([c.event],d.events)
  refs([c.revealed_in],d.units)
  refs(c.sources,d.sources)
}
for(const k of d.knowledge){
  refs([k.person],d.entities)
  refs([k.at],d.events)
  refs([k.claim],d.claims)
  refs([k.revealed_in],d.units)
  refs(k.sources,d.sources)
}
const query=(person,unit,at='')=>api('context?'+new URLSearchParams({person,unit,at}))
const text=r=>r.items.map(i=>i.text).join(' ')
assert.match(text(await query('BD-CHAR-0005','BD-UNIT-0001','BD-EVT-0001')),/祥子/)
const call=text(await query('BD-CHAR-0008','BD-UNIT-0001','BD-EVT-0002'))
assert.match(call,/电话/)
assert.doesNotMatch(call,/乐奈先起奏/)
assert.doesNotMatch(text(await query('BTR-CHAR-0002','BTR-UNIT-0007')),/guitarhero/i)
assert.match(text(await query('BTR-CHAR-0002','BTR-UNIT-0008','BTR-EVT-0042')),/guitarhero/i)
await assert.rejects(query('BTR-CHAR-0002','BTR-UNIT-0007','BTR-EVT-0042'))
const family=await query('BD-CHAR-5006','BD-UNIT-5220')
assert(!family.scene_ids.includes('BD-EVT-5101'))
assert(family.scene_ids.includes('BD-EVT-5201'))
console.log('OK',d.events.length,'events,',songs.length,'tracks,',d.knowledge.length,'knowledge records')
