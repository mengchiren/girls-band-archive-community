<script setup>
import {ref,computed,watch} from 'vue'
import {lib,by,people,route,routeTo,updateRoute,personMatch,groups,unitName,watchOrder} from './library'
const params=route.value.params, p=by(route.value.id)
const q=ref(params.q||''),world=ref(params.world||''),group=ref(params.group||'')
const pool=computed(()=>people.value.filter(x=>!world.value||x.id.startsWith(world.value+'-')))
const rows=computed(()=>pool.value.filter(x=>(!group.value||x.group===group.value)&&personMatch(q.value,x)))
const roles=computed(()=>lib.value.events.filter(e=>e.participants.some(x=>x.person===p?.id)).sort(watchOrder))
watch(world,()=>group.value='')
watch([q,world,group],()=>updateRoute('people',{q:q.value,world:world.value,group:group.value}))
</script>
<template>
<template v-if="route.name==='people'">
<div class="heading"><h1>人物索引</h1><span class="count">{{rows.length}} 位人物</span></div>
<div class="controls">
<label class="field"><input type="search" v-model="q" aria-label="搜索人物" placeholder="姓名、舞台名或乐队"></label>
<select v-model="world" aria-label="世界"><option value="">全部系列</option><option v-for="w in lib.worlds" :value="w.id">{{w.name}}</option></select>
<select v-model="group" aria-label="分组"><option value="">全部分组</option><option v-for="g in groups(pool,'group')">{{g}}</option></select>
<button v-if="q||world||group" @click="q=world=group=''">重置</button>
</div>
<div class="directory"><a v-for="v in rows" :href="'#/person/'+v.id" :key="v.id"><b>{{v.name.slice(0,1)}}</b><span><strong>{{v.name}}</strong><small>{{v.group}}</small></span></a></div>
<p class="empty" v-if="!rows.length">暂无结果，请换一个名字或分组。</p>
</template>
<template v-else-if="p?.id?.includes('-CHAR-')">
<a class="more" href="#/people">← 全部人物</a>
<div class="heading"><h1>{{p.name}}</h1><small>{{p.group}}</small></div>
<p class="guide">{{p.aliases?.join(' · ')}}</p>
<div class="chips">
<a v-for="(url,i) in p.pages" :href="url" target="_blank" rel="noreferrer">官方图片出处 {{i+1}} ↗</a>
<a v-if="roles.length" :href="routeTo('graph',{person:p.id})">人物关系</a>
<a v-if="roles.length" :href="routeTo('context',{person:p.id,unit:roles[0].unit})">按进度查证</a>
<a :href="routeTo('music',{q:p.group})">查相关曲目</a>
</div>
<div class="title-row"><h2>相关场景</h2><span>{{roles.length}} 场</span></div>
<div class="lines"><a v-for="e in roles" :key="e.id" :href="routeTo('timeline',{event:e.id})"><span>{{e.name}}</span><small>{{unitName(e.unit)}}</small></a></div>
<p v-if="!roles.length" class="hint">暂未整理这个人物的出场时点。</p>
</template><p v-else class="empty">人物不存在。</p>
</template>
