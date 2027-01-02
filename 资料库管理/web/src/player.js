/* Global singleton preview audio player state machine.
   IMPORTANT: Never instantiates Audio() until the user explicitly clicks a preview button. */

import { computed, ref, shallowRef } from 'vue'

export const currentTrack = shallowRef(null)
export const playback = ref('')
export const elapsed = ref(0)
export const duration = ref(0)

let audio = null
let timeout = null
let retryTimer = null
let retryUsed = false
let started = false

export const songDisplayName = song => song ? [song.title, song.version].filter(Boolean).join(' · ') : ''

export const stateLabel = computed(() => ({
  loading: '正在连接官方短试听…',
  playing: '播放中',
  paused: '已暂停',
  ended: '试听已结束',
  error: '短试听暂不可用。可以重试或从播放入口打开。',
}[playback.value] || ''))

function clearPending() {
  clearTimeout(timeout)
  clearTimeout(retryTimer)
  timeout = null
  retryTimer = null
}

export function stopTrack() {
  clearPending()
  const previous = audio
  audio = null
  if (previous) {
    previous.pause()
    previous.removeAttribute('src')
    previous.load()
  }
  currentTrack.value = null
  playback.value = ''
  elapsed.value = 0
  duration.value = 0
}

function failed(track) {
  if (audio !== track || playback.value === 'error') return
  clearPending()
  playback.value = 'error'
  track.pause()
  track.removeAttribute('src')
  track.load()
}

function audioError(track) {
  if (audio !== track || retryTimer || playback.value === 'paused' || playback.value === 'ended') return
  const code = track.error?.code
  if (!started && !retryUsed && playback.value === 'loading' &&
      (code === 2 || (code === 4 && track.readyState === 0))) {
    retryUsed = true
    clearTimeout(timeout)
    timeout = null
    retryTimer = setTimeout(() => {
      retryTimer = null
      if (audio === track && playback.value === 'loading') start(track)
    }, 450)
  } else {
    failed(track)
  }
}

function start(track) {
  clearPending()
  playback.value = 'loading'
  if (track.error) track.load()
  timeout = setTimeout(() => failed(track), 14000)
  track.play().catch(error => {
    if (audio === track && playback.value === 'loading' && error.name !== 'AbortError') audioError(track)
  })
}

export function toggleTrack(song, link) {
  if (!song || !link?.url) return
  if (currentTrack.value?.id === song.id && currentTrack.value.link === link.url && audio && playback.value !== 'error') {
    if (playback.value === 'playing' || playback.value === 'loading') {
      clearPending()
      playback.value = 'paused'
      audio.pause()
    } else {
      start(audio)
    }
    return
  }
  stopTrack()
  currentTrack.value = { id: song.id, song, link: link.url }
  const track = new Audio()
  audio = track
  started = false
  retryUsed = false
  track.preload = 'none'
  track.addEventListener('playing', () => {
    if (audio !== track || playback.value !== 'loading') return
    clearPending()
    started = true
    playback.value = 'playing'
  })
  track.addEventListener('timeupdate', () => {
    if (audio === track) elapsed.value = track.currentTime
  })
  track.addEventListener('loadedmetadata', () => {
    if (audio === track && Number.isFinite(track.duration)) duration.value = track.duration
  })
  track.addEventListener('ended', () => {
    if (audio === track) playback.value = 'ended'
  })
  track.addEventListener('error', () => audioError(track))
  track.src = link.url
  start(track)
}

export function isTrackActive(song, link) {
  if (!song || !link?.url) return false
  return currentTrack.value?.id === song.id && currentTrack.value.link === link.url &&
    (playback.value === 'playing' || playback.value === 'loading')
}

export function playerToggle() {
  if (!currentTrack.value) return
  const { song, link } = currentTrack.value
  const source = song.access?.['试听']?.find(item => item.url === link)
  if (source) toggleTrack(song, source)
}
