<script setup>
import { ref,shallowRef,computed,watch } from 'vue'
import { Search, ExternalLink, ArrowUpRight, X } from 'lucide-vue-next'
import { api,by,lib,label,route,routeTo,updateRoute,safeExternal,contains,collections,folderName,docLink } from './library'
const issues=route.value.name==='issues', p=route.value.params
const q=ref(p.q||''), folder=ref(p.folder||''), status=ref(p.status||''), mode=ref(p.mode==='web'?'web':'local'), limit=ref(40)
const refs=shallowRef(null), error=ref('')
function docOf(item){
  return by(item.doc||item.link?.split('/')[2]||item.target)
}
function badgeClass(value){
  if(value==='open')return 'audit-badge audit-warn'
  if(value==='deferred')return 'audit-badge audit-secondary'
  if(value==='resolved')return 'audit-badge audit-primary'
  return 'audit-badge audit-text'
}
const records=computed(()=>issues?lib.value.issues:mode.value==='web'?refs.value||[]:lib.value.sources)
const matches=computed(()=>records.value.filter(item=>{
  if(issues&&status.value&&item.status!==status.value)return false
  const doc=docOf(item)
  if(folder.value&&doc?.folder!==folder.value)return false
  return contains(q.value,item.title,item.note,item.cue,item.id,item.url,item.locator,doc?.title,doc?.path,item.target,by(item.target)?.name)
}))
watch(mode,async()=>{
  if(!issues&&mode.value==='web'&&!refs.value){
    error.value=''
    try{refs.value=await api('references')}catch(e){error.value=e.message}
  }
},{immediate:true})
watch([q,folder,status,mode],()=>{
  limit.value=40
  updateRoute(route.value.name,{q:q.value,folder:folder.value,status:status.value,mode:mode.value==='web'?'web':''})
})
</script>
<template>
<div class="heading"><div><h1>{{issues?'疑点清单':'资料来源'}}</h1></div>
<a class="more" :href="routeTo(issues?'sources':'issues',{folder})">{{issues?'查看资料来源':'核对存疑项'}}<ArrowUpRight :size="16"/></a></div>
<div class="controls">
  <label class="field"><Search :size="18"/><input type="search" name="source" autocomplete="off" spellcheck="false" aria-label="关键词" v-model="q" :placeholder="issues?'检索疑点、人物或文档名…':'检索出处、引文或文档名…'"></label>
  <select v-model="folder" aria-label="作品目录"><option value="">全部目录</option><option v-for="c in collections" :key="c.folder" :value="c.folder">{{c.title}}</option></select>
  <select v-if="issues" v-model="status" aria-label="核对进度"><option value="">全部进度</option><option v-for="s in ['open','deferred','resolved']" :key="s" :value="s">{{label(s)}}</option></select>
  <button v-if="folder||q||status" class="reset" @click="folder=q=status=''"><X :size="15"/>重置</button>
</div>
<div class="subbar">
  <div class="switch" v-if="!issues" role="group" aria-label="资料来源类型"><button @click="mode='local'" :class="{active:mode==='local'}" :aria-pressed="mode==='local'">场景出处</button><button @click="mode='web'" :class="{active:mode==='web'}" :aria-pressed="mode==='web'">外部引用</button></div>
  <span class="hint">{{issues?'包含已登记问题和原文中的存疑标记。':mode==='local'?'短语用于定位原文，核验范围请以资料说明为准。':'点击外部地址才会联网，旧链接可能失效。'}}</span>
  <span class="count" role="status">{{matches.length}} 条</span>
</div>
<p v-if="!issues&&mode==='web'&&!refs" class="empty" role="status">{{error||'正在读取引用…'}}</p>
<div v-else-if="!matches.length" class="empty">未找到对应记录。</div>
<template v-else>
  <section class="statement evidence-record" v-for="(r,i) in matches.slice(0,limit)" :key="r.id||i">
    <small class="evidence-meta">
      <span v-if="r.status||r.kind" :class="badgeClass(r.status||r.kind)">{{label(r.status||r.kind)}}</span>
      <span class="evidence-id" v-if="r.id">{{r.id}}</span>
      <span class="evidence-doc" v-if="docOf(r)||by(r.target)?.name">{{folderName(docOf(r)?.folder)}}　{{docOf(r)?.title||by(r.target)?.name}}</span>
    </small>
    <div class="evidence-content">
      <p>{{r.note||r.cue||r.title||r.locator}}</p>
      <p class="hint" v-if="r.resolution">{{r.resolution}}</p>
      <a v-if="safeExternal(r.url)" class="ext" :href="r.url" target="_blank" rel="noreferrer noopener"><ExternalLink :size="14"/>{{r.url}}</a>
      <a class="more" v-if="r.link" :href="r.link">回到原文 <ArrowUpRight :size="14"/></a>
    </div>
  </section>
  <div class="pages" v-if="limit<matches.length"><button @click="limit+=40">继续查看（剩余 {{matches.length-limit}} 条）</button></div>
</template>
</template>
