<script setup>
import { ref, computed, nextTick } from 'vue'
import { ArrowRight, ArrowUpRight, BookOpen, Undo2, X } from 'lucide-vue-next'
import { lib, by, docLink, recent, save, folderName } from './library'
import { covers } from './covers'
import { PRIMARY_WORKS, EXTENSION_WORKS, buildCuratedTopics, workRoute } from './workCatalog'

const WORK_COLOR_VARS = {
  KON: 'var(--work-kon)',
  MyGO: 'var(--work-mygo)',
  AveMujica: 'var(--work-avemujica)',
  GBC: 'var(--work-gbc)',
  BTR: 'var(--work-btr)',
  BD: 'var(--work-bd)',
}

const workAccent = key => WORK_COLOR_VARS[key] || 'var(--accent)'

const primaryWorks = computed(() =>
  PRIMARY_WORKS.map(w => ({
    ...w,
    count: lib.value.documents.filter(d => d.folder === w.folder).length,
    cover: covers[w.folder],
    href: workRoute(w.slug),
  })).filter(w => w.count > 0)
)

const extensionWorks = computed(() =>
  EXTENSION_WORKS.map(w => ({
    ...w,
    count: lib.value.documents.filter(d => d.folder === w.folder).length,
    href: workRoute(w.slug),
  })).filter(w => w.count > 0)
)

const curatedTopics = computed(() => buildCuratedTopics())
const history = computed(() => recent.value.filter(r => by(r.id)))

const cleared = ref([]), clearButton = ref(), undoButton = ref()
function clear() {
  cleared.value = recent.value
  recent.value = []
  save('reading', [])
  nextTick(() => undoButton.value?.focus())
}
function undo() {
  recent.value = cleared.value
  cleared.value = []
  save('reading', recent.value)
  nextTick(() => clearButton.value?.focus())
}
</script>

<template>
  <!-- 区块 1：五部作品展柜 -->
  <section class="home-showcase" aria-labelledby="home-showcase-title">
    <header class="home-masthead">
      <p class="home-eyebrow">GIRLS BAND ARCHIVE · 少女乐队画册与资料库</p>
      <h1 id="home-showcase-title">选择一支乐队，开始逛展</h1>
      <p class="home-lead">顺着作品走进成员、代表曲与分集故事；考据、时间线与创作检索收纳在右上角「研究台」。</p>
    </header>

    <div class="showcase-grid" role="list">
      <a
        v-for="w in primaryWorks"
        :key="w.slug"
        role="listitem"
        class="showcase-card"
        :class="'work-' + w.workKey"
        :style="{ '--work-accent-bar': workAccent(w.workKey) }"
        :href="w.href"
      >
        <div class="showcase-cover">
          <img
            v-if="w.cover"
            :src="w.cover.image"
            :alt="w.title"
            width="480"
            height="340"
            :style="{ objectPosition: w.cover.focus }"
          />
          <span class="showcase-bar" aria-hidden="true"></span>
        </div>
        <div class="showcase-copy">
          <div class="showcase-head">
            <strong>{{ w.title }}</strong>
            <ArrowUpRight :size="16" class="showcase-arrow" aria-hidden="true" />
          </div>
          <span class="showcase-band">{{ w.bandName }}</span>
          <small class="showcase-count">{{ w.count }} 篇资料</small>
        </div>
      </a>
    </div>

    <div v-if="extensionWorks.length" class="extension-strip" aria-label="延伸档案库">
      <span class="extension-label">延伸档案</span>
      <a
        v-for="w in extensionWorks"
        :key="w.slug"
        class="extension-link"
        :href="w.href"
      >
        <BookOpen :size="14" aria-hidden="true" />
        <strong>{{ w.title }}</strong>
        <small>{{ w.count }} 篇</small>
        <ArrowRight :size="13" aria-hidden="true" />
      </a>
    </div>
  </section>

  <!-- 区块 2：精选专题（人话策展，无内部阶段代号） -->
  <section v-if="curatedTopics.length" class="home-topics" aria-labelledby="home-topics-title">
    <div class="section-head">
      <h2 id="home-topics-title">精选专题</h2>
      <a :href="workRoute('cross')" class="more">全部跨作品导航 <ArrowRight :size="14" aria-hidden="true" /></a>
    </div>
    <div class="curated-grid">
      <a
        v-for="t in curatedTopics"
        :key="t.id"
        class="curated-card"
        :href="t.url"
        :style="{ '--topic-accent': t.colorVar }"
      >
        <div class="curated-card-top">
          <span class="curated-kicker" :class="'is-' + t.tone">{{ t.kicker }}</span>
          <ArrowUpRight :size="15" class="curated-arrow" aria-hidden="true" />
        </div>
        <strong>{{ t.title }}</strong>
        <p>{{ t.desc }}</p>
      </a>
    </div>
  </section>

  <!-- 区块 3：继续阅读（仅在有记录时出现） -->
  <section v-if="history.length || cleared.length" class="home-continue" aria-labelledby="home-continue-title">
    <div class="section-head">
      <h2 id="home-continue-title">继续阅读</h2>
      <button v-if="history.length" ref="clearButton" type="button" class="more" @click="clear">
        清空记录 <X :size="14" aria-hidden="true" />
      </button>
    </div>
    <div v-if="cleared.length" class="undo-row" role="status">
      阅读记录已清空
      <button ref="undoButton" type="button" class="more" @click="undo">
        <Undo2 :size="15" aria-hidden="true" />撤销
      </button>
    </div>
    <div v-else class="continue-list">
      <a
        v-for="r in history.slice(0, 4)"
        :key="r.id"
        class="continue-item"
        :href="docLink(r.id, r.anchor)"
      >
        <span class="ellipsis">{{ by(r.id).title }}</span>
        <small>{{ folderName(by(r.id).folder) }}</small>
        <ArrowRight :size="14" aria-hidden="true" />
      </a>
    </div>
  </section>
</template>
