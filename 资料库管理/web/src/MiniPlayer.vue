<script setup>
import { computed } from 'vue'
import { CirclePause, CirclePlay, Disc3, Headphones, Route, Square } from 'lucide-vue-next'
import { entityName, lib, routeTo } from './library'
import { currentTrack, duration, elapsed, playback, playerToggle, songDisplayName, stateLabel, stopTrack } from './player'
import sleeveIds from './sleeves.json'

const sceneSongs = computed(() => new Set((lib.value?.events || []).flatMap(event => event.songs || [])))

const song = computed(() => currentTrack.value?.song || null)
const sleeve = computed(() => song.value ? sleeveIds[song.value.id] : '')
const actionLabel = computed(() => ({
  loading: '暂停',
  playing: '暂停',
  error: '重试',
  ended: '重播',
}[playback.value] || '继续'))

const archiveURL = computed(() => {
  if (!song.value || !lib.value) return ''
  const ids = (song.value.songIds || []).filter(id => sceneSongs.value.has(id))
  return ids.length ? routeTo('timeline', { songs: ids.join(','), order: 'story' }) : ''
})
const archiveLabel = computed(() => {
  if (!song.value || !lib.value) return ''
  return (song.value.songIds || []).filter(id => sceneSongs.value.has(id)).map(entityName).filter(Boolean).join('、')
})
const musicURL = computed(() => song.value ? routeTo('music', { q: song.value.title }) : '#/music')
const formatTime = sec => {
  const s = Math.max(0, Math.floor(sec || 0))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}
</script>

<template>
  <aside v-if="currentTrack" class="preview-player mini-player" aria-label="官方短试听播放器">
    <div class="mini-player-inner wrap">
      <div class="preview-caption mini-player-caption">
        <div class="mini-player-sleeve" aria-hidden="true">
          <img v-if="sleeve" :src="'./assets/sleeves/' + sleeve + '.jpg'" alt="" width="44" height="44" />
          <Headphones v-else :size="18" />
        </div>
        <div class="mini-player-meta">
          <strong>{{ songDisplayName(song) }}</strong>
          <span role="status">
            <template v-if="song?.artist">{{ song.artist }} · </template>Apple Music 官方短试听 · {{ stateLabel }}
          </span>
        </div>
      </div>
      <div class="mini-player-progress">
        <progress v-if="duration > 0" :value="elapsed" :max="duration" aria-label="试听进度"></progress>
        <small v-if="duration > 0" class="mini-player-time" aria-hidden="true">{{ formatTime(elapsed) }} / {{ formatTime(duration) }}</small>
      </div>
      <div class="mini-player-extras">
        <a v-if="archiveURL" class="mini-player-link" :href="archiveURL" :title="archiveLabel ? '查看剧情场景：' + archiveLabel : '查看剧情场景'">
          <Route :size="14" aria-hidden="true" /><span>场景</span>
        </a>
        <a class="mini-player-link" :href="musicURL" title="在曲库查看这首歌">
          <Disc3 :size="14" aria-hidden="true" /><span>曲库</span>
        </a>
      </div>
      <div class="preview-controls">
        <button class="track-action" type="button" @click="playerToggle">
          <CirclePause v-if="playback === 'playing' || playback === 'loading'" :size="16" aria-hidden="true" />
          <CirclePlay v-else :size="16" aria-hidden="true" />
          {{ actionLabel }}
        </button>
        <button class="track-action" type="button" @click="stopTrack">
          <Square :size="14" aria-hidden="true" />停止
        </button>
      </div>
    </div>
  </aside>
</template>
