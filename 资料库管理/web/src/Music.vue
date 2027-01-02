<script setup>
import { computed, nextTick, onMounted, ref, shallowRef, watch } from 'vue'
import { ChevronDown, CirclePause, CirclePlay, Clapperboard, ExternalLink, Headphones, Link2, ListMusic, Radio, RefreshCw, Route, Search, X } from 'lucide-vue-next'
import { copyText, entityName, lib, route, routeTo, updateRoute } from './library'
import { formats, indexTrack, mediaData, musicWords, musicWorlds, titleRank } from './media'
import { currentTrack, isTrackActive, songDisplayName, toggleTrack } from './player'
import MediaPager from './MediaPager.vue'
import sleeveIds from './sleeves.json'

const BAND_QUICK = [
  { key: 'all', label: '全部', world: '', q: '' },
  { key: 'KON', label: '轻音少女', world: 'KON', q: '' },
  { key: 'MyGO', label: 'MyGO!!!!!', world: 'BD', q: 'MyGO' },
  { key: 'Ave', label: 'Ave Mujica', world: 'BD', q: 'Ave Mujica' },
  { key: 'GBC', label: '哭泣少女乐队', world: 'GBC', q: '' },
  { key: 'BTR', label: '孤独摇滚！', world: 'BTR', q: '' },
  { key: 'BD', label: 'BanG Dream! 全部', world: 'BD', q: '' },
]

const init = route.value.params
const pageSize = 18
const search = ref(init.q || ''), world = ref(Object.hasOwn(musicWorlds, init.world) ? init.world : '')
const category = ref(init.category || ''), format = ref(Object.hasOwn(formats, init.format) ? init.format : '')
const page = ref(Math.max(1, Number.parseInt(init.page, 10) || 1))
const tracks = shallowRef(null), loading = ref(true), error = ref(''), copyStatus = ref('')
const listing = ref(), searchInput = ref()
const samples = ['春日影', 'ふわふわ時間', '名もなき何もかも', 'ギターと孤独と蒼い惑星']
const icons = { '试听': Headphones, '播放': CirclePlay, 'MV': Clapperboard, '现场': Radio }
const sceneSongs = computed(() => new Set(lib.value.events.flatMap(event => event.songs || [])))
const categoryOptions = computed(() => [...new Set((tracks.value || []).map(song => song.category).filter(Boolean))])
const terms = computed(() => musicWords(search.value))
const matches = computed(() => {
  const words = terms.value
  return (tracks.value || []).filter(song => {
    if (world.value && song.world !== world.value) return false
    if (category.value && song.category !== category.value) return false
    if (format.value === '仅资料' && Object.keys(song.access).length) return false
    if (format.value && format.value !== '仅资料' && !song.access[format.value]?.length) return false
    return words.every(word => song.fields.some(field => field.includes(word)))
  }).sort((a, b) => titleRank(a, words) - titleRank(b, words) || a.rank - b.rank ||
    (a.category === '翻唱') - (b.category === '翻唱') ||
    Number(!Object.keys(a.access).length) - Number(!Object.keys(b.access).length) ||
    (words.length ? a.id.localeCompare(b.id) : (b.date || '').localeCompare(a.date || '') || a.id.localeCompare(b.id)))
})
const pages = computed(() => Math.max(1, Math.ceil(matches.value.length / pageSize)))
const rows = computed(() => matches.value.slice((page.value - 1) * pageSize, page.value * pageSize))

function archiveURL(song) {
  const ids = (song.songIds || []).filter(id => sceneSongs.value.has(id))
  return ids.length ? routeTo('timeline', { songs: ids.join(','), order: 'story' }) : ''
}
function archiveLabel(song) {
  return (song.songIds || []).filter(id => sceneSongs.value.has(id)).map(entityName).filter(Boolean).join('、')
}
function isQuickActive(item) {
  return world.value === item.world && search.value.trim() === item.q
}
function selectQuick(item) {
  world.value = item.world
  search.value = item.q
  category.value = ''
  page.value = 1
}
async function load() {
  error.value = ''
  loading.value = true
  try {
    tracks.value = (await mediaData('music')).map(indexTrack)
    if (page.value > pages.value) page.value = pages.value
  } catch (failure) {
    error.value = failure.message
  } finally {
    loading.value = false
  }
}
function sync() {
  copyStatus.value = ''
  updateRoute('music', {
    q: search.value || '', world: world.value, category: category.value, format: format.value,
    page: page.value > 1 ? page.value : '',
  })
}
async function reset() {
  search.value = world.value = category.value = format.value = ''
  await nextTick()
  searchInput.value?.focus()
}
watch([search, world, category, format], () => {
  page.value = 1
  sync()
})
watch(page, sync)
async function paginate(value) {
  page.value = value
  await nextTick()
  listing.value?.focus({ preventScroll: true })
  listing.value?.scrollIntoView({ block: 'start' })
}
async function share() {
  copyStatus.value = await copyText(location.href) ? '已复制当前曲库链接。' : '可以从浏览器地址栏复制当前曲库链接。'
}
onMounted(load)
</script>

<template>
  <div class="music-page" :class="{ 'with-preview': Boolean(currentTrack) }">
    <section class="music-hero" aria-labelledby="music-title">
      <div>
        <span class="editorial-eyebrow">DISCOGRAPHY &amp; PREVIEW</span>
        <h1 id="music-title">少女乐队曲库</h1>
      </div>
      <div class="music-hero-copy">
        <label class="field music-search">
          <Search :size="20" aria-hidden="true" />
          <input ref="searchInput" v-model="search" type="search" name="track" autocomplete="off" spellcheck="false" aria-label="搜索曲库" placeholder="歌名、乐队、专辑或制作人员…" />
        </label>
        <div class="music-samples" aria-label="曲目快捷搜索">
          <a v-for="song in samples" :key="song" :href="routeTo('music', { q: song })">{{ song }}</a>
        </div>
      </div>
    </section>

    <div class="band-tabs music-quick-tabs" role="group" aria-label="按作品或乐队快速筛选">
      <button
        v-for="item in BAND_QUICK"
        :key="item.key"
        type="button"
        class="band-tab"
        :class="{ 'is-active': isQuickActive(item) }"
        :aria-pressed="isQuickActive(item)"
        @click="selectQuick(item)"
      >
        <span>{{ item.label }}</span>
      </button>
    </div>

    <div class="controls music-filters music-filters-sticky">
      <select v-model="world" aria-label="曲库作品">
        <option value="">全部作品</option>
        <option v-for="(item, id) in musicWorlds" :key="id" :value="id">{{ item.name }}</option>
      </select>
      <select v-model="category" aria-label="曲目分类">
        <option value="">全部分类</option>
        <option v-for="item in categoryOptions" :key="item">{{ item }}</option>
      </select>
      <select v-model="format" aria-label="曲目入口">
        <option value="">全部入口</option>
        <option v-for="(name, id) in formats" :key="id" :value="id">{{ name }}</option>
      </select>
      <button v-if="search || world || category || format" type="button" class="reset" @click="reset"><X :size="15" />重置</button>
    </div>

    <div v-if="loading" class="empty" role="status"><ListMusic :size="21" />正在打开本地曲库…</div>
    <div v-else-if="error" class="empty"><p>{{ error }}</p><button class="btn" @click="load"><RefreshCw :size="16" />重试</button></div>
    <section v-else aria-labelledby="music-results">
      <div class="title-row music-results-header">
        <div id="music-results" ref="listing" class="music-result-title" tabindex="-1">
          <h2>曲目版本</h2>
          <span class="count" aria-live="polite">{{ matches.length.toLocaleString('zh-CN') }} 条<span v-if="pages > 1"> · 第 {{ page }} 页</span></span>
        </div>
        <button class="more" type="button" @click="share"><Link2 :size="16" />复制链接</button>
      </div>
      <p v-if="copyStatus" class="music-copy-status hint" role="status">{{ copyStatus }}</p>
      <p v-if="!rows.length" class="empty">没有匹配的曲目。可以缩短关键词或减少筛选条件。</p>
      <div v-else class="music-list">
        <article v-for="(song, i) in rows" :key="song.id" class="music-row panel" :class="song.world" :data-track="song.id">
          <div class="music-track">
            <div class="track-glyph" aria-hidden="true">
              <img v-if="sleeveIds[song.id]" :src="'./assets/sleeves/' + sleeveIds[song.id] + '.jpg'" alt="" loading="lazy" width="64" height="64">
              <span v-else>{{ String((page - 1) * pageSize + i + 1).padStart(2, '0') }}</span>
            </div>
            <div class="track-info">
              <h3>{{ song.title }}</h3>
              <p class="track-meta">
                <span v-if="song.artist">{{ song.artist }}</span>
                <span v-if="song.version" class="track-version">{{ song.version }}</span>
              </p>
            </div>
            <div class="track-edition">
              <p v-if="song.release" class="track-release">{{ song.release }}</p>
              <div class="track-tags">
                <span>{{ musicWorlds[song.world]?.name || song.world }}</span>
                <span v-if="song.category">{{ song.category }}</span>
                <time v-if="song.date" :datetime="song.date">{{ song.date }}</time>
              </div>
            </div>
            <div class="track-actions">
              <template v-for="(icon, kind) in icons" :key="kind">
                <template v-if="song.access[kind]?.[0]">
                  <button
                    v-if="song.access[kind][0].inline"
                    type="button"
                    class="track-action listen"
                    :class="{ playing: isTrackActive(song, song.access[kind][0]) }"
                    :aria-label="(isTrackActive(song, song.access[kind][0]) ? '暂停试听 ' : '试听 ') + songDisplayName(song)"
                    @click="toggleTrack(song, song.access[kind][0])"
                  >
                    <CirclePause v-if="isTrackActive(song, song.access[kind][0])" :size="17" /><Headphones v-else :size="17" />
                    {{ isTrackActive(song, song.access[kind][0]) ? '暂停' : '短试听' }}
                  </button>
                  <a v-else class="track-action" :href="song.access[kind][0].url" target="_blank" rel="noopener noreferrer" :title="song.access[kind][0].label" :aria-label="kind + ' ' + songDisplayName(song)">
                    <component :is="icon" :size="16" />
                    {{ kind === '播放' && song.access[kind][0].name ? song.access[kind][0].name : kind }}
                    <ExternalLink :size="12" />
                  </a>
                </template>
              </template>
              <span v-if="!Object.keys(song.access).length" class="track-reference-tag">仅资料</span>
            </div>
          </div>
          <details class="track-more">
            <summary :title="song.references.length ? '曲目详情与来源' : '曲目详情'"><span>详情</span><ChevronDown :size="16" /></summary>
            <div class="track-detail">
              <p v-if="song.aliases?.length" class="hint">别名　{{ song.aliases.join('、') }}</p>
              <p v-if="song.credits" class="hint">{{ song.credits }}</p>
              <p v-if="song.note">{{ song.note }}</p>
              <a v-if="archiveURL(song)" :href="archiveURL(song)" class="more track-story" :title="archiveLabel(song)"><Route :size="15" />查看这首歌的剧情场景（含剧透）</a>
              <div v-if="Object.keys(song.access).length" class="track-links">
                <template v-for="(icon, kind) in icons" :key="kind">
                  <div v-if="song.access[kind]?.length" class="track-link-group">
                    <h4><component :is="icon" :size="15" />{{ kind }}</h4>
                    <ul>
                      <li v-for="link in song.access[kind]" :key="link.url">
                        <button v-if="link.inline" class="more" type="button" @click="toggleTrack(song, link)">
                          {{ isTrackActive(song, link) ? '暂停 · ' : '' }}{{ link.label }}
                        </button>
                        <a v-else :href="link.url" target="_blank" rel="noopener noreferrer" class="more">{{ link.label }}<ExternalLink :size="13" /></a>
                        <small v-if="link.limited">地区或账号限制以平台为准</small>
                      </li>
                    </ul>
                  </div>
                </template>
              </div>
              <div v-if="song.references.length" class="track-links track-references">
                <div class="track-link-group">
                  <h4>资料来源</h4>
                  <ul>
                    <li v-for="link in song.references" :key="link.kind + link.url">
                      <a v-if="!link.inline" :href="link.url" target="_blank" rel="noopener noreferrer" class="more">
                        {{ link.label }}<ExternalLink :size="13" />
                      </a>
                      <small>{{ link.official ? '官方' : '参考' }} · {{ link.kind }}</small>
                    </li>
                  </ul>
                </div>
              </div>
            </div>
          </details>
        </article>
      </div>
      <MediaPager :page="page" :pages="pages" label="曲目分页" @page="paginate" />
    </section>
  </div>
</template>
