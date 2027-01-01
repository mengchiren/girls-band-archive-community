<script setup>
import { nextTick, onMounted, ref, watch } from 'vue'
import { Image } from 'lucide-vue-next'
import { localPortrait } from './media'
import { getCharTheme } from './charThemes'
import PortraitImage from './PortraitImage.vue'

const props = defineProps({
  members: { type: Array, required: true },
  currentId: { type: String, required: true },
  portraits: { type: Object, default: null },
  linkFor: { type: Function, required: true },
  bandLabel: { type: String, default: '' },
})

const track = ref()

function imageFor(member) {
  return props.portraits?.get(member.id)?.images?.find(item => localPortrait(item.src))
}

function framingFor(member) {
  const pic = imageFor(member)
  if (!pic) return ''
  if (pic.kind === '立绘' && /^(BD|GBC)-/.test(member.id) && /\.(png|webp)$/i.test(pic.file || '')) return 'portrait-art'
  if (pic.kind === '头像') return 'portrait-face'
  if (pic.kind === '剧照') return 'portrait-still'
  return ''
}

function charStyle(member) {
  const t = getCharTheme(member)
  return {
    '--char-accent-light': t.accent,
    '--char-accent-dark': t.accentDark,
  }
}

function shortRole(member) {
  const role = getCharTheme(member).role
  return role ? role.split('/')[0].trim() : ''
}

async function centerCurrent() {
  await nextTick()
  const container = track.value
  const active = container?.querySelector('[aria-current="page"]')
  if (container && active && container.scrollWidth > container.clientWidth) {
    container.scrollLeft = Math.max(0, active.offsetLeft - (container.clientWidth - active.offsetWidth) / 2)
  }
}

onMounted(centerCurrent)
watch(() => props.currentId, centerCurrent)
</script>

<template>
  <nav v-if="members.length >= 2" class="band-strip" :aria-label="(bandLabel ? bandLabel + ' ' : '') + '同团成员'">
    <span v-if="bandLabel" class="band-strip-label">
      <span>{{ bandLabel }}</span>
      <span class="band-strip-count">{{ members.length }}</span>
    </span>
    <div ref="track" class="band-strip-track">
      <a
        v-for="m in members"
        :key="m.id"
        :href="linkFor(m.id)"
        class="band-member char-themed"
        :class="{ 'is-current': m.id === currentId }"
        :style="charStyle(m)"
        :aria-current="m.id === currentId ? 'page' : undefined"
      >
        <span class="band-member-avatar" :class="framingFor(m)">
          <PortraitImage v-if="portraits" :image="imageFor(m)" alt="" defer-gif />
          <Image v-else :size="15" class="portrait-pending" aria-hidden="true" />
        </span>
        <span class="band-member-meta">
          <span v-if="shortRole(m)" class="band-member-role">{{ shortRole(m) }}</span>
          <span class="band-member-name">{{ m.name }}</span>
        </span>
      </a>
    </div>
  </nav>
</template>
