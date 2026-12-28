<script setup>
import { computed, ref } from 'vue'
import { Image, ImageOff } from 'lucide-vue-next'
import { localPortrait } from './media'

const props = defineProps({
  image: Object, alt: String, fallback: String, original: Boolean, deferGif: Boolean,
})
const failures = ref([])
// TBS 的角色立绘采用单帧 GIF；多人动图仍只在打开图鉴后播放。
const staticStill = computed(() => props.image?.kind === '立绘' && props.image?.file?.startsWith('KON-'))
const src = computed(() => {
  if (!props.image) return ''
  const full = localPortrait(props.image.src)
  const thumb = localPortrait(props.image.thumb)
  const options = props.original ? [full] : [thumb, full]
  return options.find(url => url && !failures.value.includes(url) &&
    (!props.deferGif || staticStill.value || !/\.gif$/i.test(url))) || ''
})
const isDeferred = computed(() => props.deferGif && !src.value && /\.gif$/i.test(props.image?.src || ''))
function failed(event) {
  failures.value = [...failures.value, event.target.getAttribute('src')]
}
</script>

<template>
  <img v-if="src" :key="src" :src="src" :alt="alt" loading="lazy" decoding="async" @error="failed" />
  <span v-else class="portrait-fallback">
    <Image v-if="isDeferred" :size="22" aria-hidden="true"/>
    <ImageOff v-else :size="22" aria-hidden="true"/>
    {{isDeferred ? '打开图鉴查看动图' : image ? '图片暂不可用' : fallback || '暂无图片'}}
  </span>
</template>
