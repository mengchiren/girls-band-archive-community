<script setup>
import {ref,computed,watch} from 'vue'
import {lib,route,routeTo,updateRoute,people,personMatch,contains,label,unitName,units,by} from './library'
import {songs} from './store'
import {indexTrack,musicWords} from './media'
const search=route.value.name==='search'
const q=ref(route.value.params.q||''),world=ref(route.value.params.world||'')
const works=computed(()=>lib.value.works.filter(w=>(!world.value||w.id.startsWith(world.value+'-'))&&contains(q.value,w.title,w.id)))
const matches=computed(()=>people.value.filter(p=>personMatch(q.value,p)))
const songsFound=computed(()=>songs.map(indexTrack).filter(s=>musicWords(q.value).every(w=>s.fields.some(f=>f.includes(w)))))
const events=computed(()=>lib.value.events.filter(e=>contains(q.value,e.name,e.id,unitName(e.unit),...e.participants.map(x=>by(x.person)?.name),...lib.value.claims.filter(c=>c.event===e.id).map(c=>c.text))))
const max=ref(20)
watch([q,world],()=>{max.value=20;updateRoute(route.value.name,{q:q.value,world:world.value})})
</script>
<template>
<section v-if="route.params.guide" class="guide">
<h1>按剧情进度查人物</h1>
<p>在剧情时间线里找一场演出，展开后选「按此时点检索」。先确定作品版本和观看进度，再选择人物。故事时点会把范围缩小到这场以及有先后依据的早期事件。</p>
<h2>同一晚，两个人</h2>
<p><a href="#/context?person=BD-CHAR-0005&unit=BD-UNIT-0001&at=BD-EVT-0001">从爽世看台下</a>　·　<a href="#/context?person=BD-CHAR-0008&unit=BD-UNIT-0001&at=BD-EVT-0002">从初华接电话看这件事</a></p>
<p>「人物所知」要求有知情渠道。「读者视角」可查询已披露的相关事件。未命中可能只是资料不足。普通搜索、人物和时间线会包含后续剧情。</p>
</section>
<template v-else>
<div class="heading"><h1>{{search?'全库搜索':'作品与版本'}}</h1><a class="more" href="#/works?guide=1">按进度查询示例 ↗</a></div>
<div class="controls"><label class="field"><input type="search" v-model="q" aria-label="筛选" :placeholder="search?'人物、歌曲或剧情':'作品、版本'"></label>
<select v-if="!search" v-model="world" aria-label="系列"><option value="">全部系列</option><option v-for="w in lib.worlds" :value="w.id">{{w.name}}</option></select></div>
<template v-if="search&&q.trim()">
<div class="title-row"><h2>人物 · {{matches.length}}</h2></div>
<div class="chips"><a v-for="p in matches.slice(0,max)" :href="'#/person/'+p.id">{{p.name}}</a></div>
<div class="title-row"><h2>歌曲 · {{songsFound.length}}</h2><a class="more" :href="routeTo('music',{q})">查看曲库 →</a></div>
<div class="lines"><a v-for="s in songsFound.slice(0,4)" :href="routeTo('music',{q:s.title,world:s.world})">{{s.title}} · {{s.artist}} {{s.version}}</a></div>
<div class="title-row"><h2>场景 · {{events.length}}</h2></div>
<div class="lines"><a v-for="e in events.slice(0,max)" :href="routeTo('timeline',{event:e.id})"><span>{{e.name}}</span><small>{{unitName(e.unit)}}</small></a></div>
<button v-if="Math.max(events.length,matches.length)>max" @click="max+=30" class="btn">继续展开</button>
</template>
<p v-else-if="search" class="guide">试试搜索「春日影」或「虹夏」。</p>
<div class="title-row"><h2>作品 · {{works.length}}</h2></div>
<details v-for="w in works" :key="w.id" class="statement">
<summary>{{w.title}}　<small>{{label(w.medium)}} · {{units.filter(u=>u.work===w.id).length}} 个进度单元</small></summary>
<div v-if="units.some(u=>u.work===w.id)" class="chips"><a :href="routeTo('timeline',{work:w.id})">浏览全部场景</a><a v-for="u in units.filter(u=>u.work===w.id)" :href="routeTo('timeline',{work:w.id,unit:u.id})">{{u.label}}</a></div>
<p v-else class="hint">仅登记版本，暂未收录剧情。</p>
</details>
</template>
</template>
