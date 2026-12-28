<script setup>
import {computed,ref,watch} from 'vue'
import {lib,route,label,unitName,contains,updateRoute,routeTo} from './library'
const q=ref(route.value.params.q||''),only=ref(route.value.params.web==='1'||(!q.value&&route.value.params.web!=='0')),limit=ref(40)
const result=computed(()=>lib.value.sources.filter(s=>(!only.value||s.url)&&contains(q.value,s.id,s.locator,s.url,label(s.kind),...s.related.map(unitName))))
watch([only,q],()=>{limit.value=40;updateRoute('sources',{q:q.value,web:only.value?'1':'0'})})
</script>
<template>
<div class="heading"><h1>资料来源</h1><a href="https://github.com/mengchiren/girls-band-archive-community/issues/new/choose" class="more" target="_blank" rel="noreferrer">反馈与纠错 ↗</a></div>
<div class="controls"><label class="field"><input aria-label="检索出处" v-model="q" placeholder="来源编号、话数或网站"></label><label><input type="checkbox" v-model="only"> 只看外部链接</label><span>{{result.length}} 条</span></div>
<p class="guide">可通过原作卷话和场景编号复查。部分条目只保留定位，欢迎补充官方出处。</p>
<section class="statement" v-for="s in result.slice(0,limit)" :key="s.id">
<small>{{s.id}} · {{s.kind==='internal'?'场景整理':label(s.kind)}}</small>
<p v-if="s.url"><a :href="s.url" target="_blank" rel="noreferrer" class="more">{{s.locator||s.url}} ↗</a></p>
<div class="chips"><a v-for="uid in s.related" :href="routeTo('timeline',{unit:uid})">{{unitName(uid)}}</a></div>
</section>
<button class="btn" v-if="result.length>limit" @click="limit+=40">继续查看</button>
</template>
