<script setup>
import { computed } from 'vue'
import { ArrowLeft, BookOpen, CircleAlert, GitFork, Route as RouteIcon, Search, TextSearch } from 'lucide-vue-next'
import { route } from './library'
import Writing from './Writing.vue'
import Timeline from './Timeline.vue'
import Graph from './Graph.vue'
import Evidence from './Evidence.vue'
import Catalog from './Catalog.vue'

const TOOLS = [
  { id: 'context', label: '创作检索', href: '#/context', icon: TextSearch, comp: Writing },
  { id: 'timeline', label: '剧情时间线', href: '#/timeline', icon: RouteIcon, comp: Timeline },
  { id: 'graph', label: '人物关系图', href: '#/graph', icon: GitFork, comp: Graph },
  { id: 'sources', label: '资料来源', href: '#/sources', icon: BookOpen, comp: Evidence },
  { id: 'issues', label: '疑点清单', href: '#/issues', icon: CircleAlert, comp: Evidence },
  { id: 'docs', label: '全库文档检索', href: '#/search', icon: Search, comp: Catalog },
]

const TOOL_MAP = new Map(TOOLS.map(t => [t.id, t]))

const activeTool = computed(() => {
  const name = route.value.name
  if (name === 'studio') {
    const requested = route.value.id || 'context'
    return TOOL_MAP.has(requested) ? requested : 'context'
  }
  if (name === 'search' || name === 'works') return 'docs'
  return TOOL_MAP.has(name) ? name : 'context'
})

const current = computed(() => TOOL_MAP.get(activeTool.value) || TOOLS[0])
const componentKey = computed(() => {
  const r = route.value
  const paramsKey = r.name === 'search' || r.name === 'works'
    ? (r.params.q || '') + '|' + (r.params.folder || '') + '|' + (r.params.category || '')
    : (r.params.event || '') + '|' + (r.params.songs || '') + '|' + (r.params.person || '') + '|' + (r.params.work || '') + '|' + (r.params.folder || '')
  return `${activeTool.value}:${r.name}:${r.id || ''}:${paramsKey}`
})
</script>

<template>
  <div class="studio-shell">
    <section class="studio-banner" aria-label="研究台">
      <div class="studio-banner-top">
        <div class="studio-title-group">
          <span class="studio-eyebrow">ARCHIVE STUDIO</span>
          <strong>研究台</strong>
          <small>考据、时间线、关系网络、防剧透创作检索与全库文档</small>
        </div>
        <a class="studio-back" href="#/home">
          <ArrowLeft :size="15" aria-hidden="true" />返回前台
        </a>
      </div>
      <nav class="studio-tabs" aria-label="研究台工具切换">
        <a
          v-for="tool in TOOLS"
          :key="tool.id"
          :href="tool.href"
          class="studio-tab"
          :class="{ 'is-active': activeTool === tool.id }"
          :aria-current="activeTool === tool.id ? 'page' : undefined"
        >
          <component :is="tool.icon" :size="15" aria-hidden="true" />
          <span>{{ tool.label }}</span>
        </a>
      </nav>
    </section>

    <div class="studio-body">
      <component :is="current.comp" :key="componentKey" />
    </div>
  </div>
</template>
