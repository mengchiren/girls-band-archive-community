<script setup>
import { computed, nextTick, ref } from 'vue'
import { ChevronLeft, ChevronRight, Expand, ExternalLink, X } from 'lucide-vue-next'
import { externalURL, localPortrait } from './media'
import PortraitImage from './PortraitImage.vue'

const props = defineProps({ person: Object, record: Object })
const selected = ref(0), dialog = ref(), open = ref(false), trigger = ref()
const images = computed(() => (props.record?.images || []).filter(img => localPortrait(img.src)))
const active = computed(() => images.value[selected.value])
const source = computed(() => externalURL(active.value?.source)?.href)
const info = computed(() => active.value ? [props.person.name, active.value.kind, '第 ' + (selected.value + 1) + ' 张'].filter(Boolean).join(' · ') : '')
async function view() {
  open.value = true
  await nextTick()
  dialog.value.showModal()
}
function closeViewer() {
  open.value = false
  trigger.value?.focus({ preventScroll: true })
}
function select(index) {
  selected.value = (images.value.length + index) % images.value.length
}
</script>

<template>
  <section v-if="images.length" class="portrait-gallery" aria-label="人物图片">
    <button ref="trigger" class="portrait-main" type="button" aria-haspopup="dialog" aria-label="打开人物图鉴" @click="view">
      <PortraitImage :image="active" :alt="info" defer-gif/>
      <span class="portrait-expand"><Expand :size="15" aria-hidden="true"/>打开图鉴</span>
    </button>
    <div v-if="images.length > 1" class="portrait-options" aria-label="选择其他图片" role="group">
      <button v-for="(image, index) in images" :key="image.src" type="button"
        :aria-label="'查看第 ' + (index + 1) + ' 张 · ' + image.kind"
        :aria-pressed="index === selected" @click="select(index)">
        <PortraitImage :image="image" alt="" defer-gif/>
      </button>
    </div>
    <div class="portrait-credit">
      <span v-if="active.official" class="portrait-mark">官方</span>
      <span>{{active.kind}}<template v-if="images.length > 1"> · {{selected + 1}} / {{images.length}}</template></span>
      <a v-if="source" :href="source" target="_blank" rel="noopener noreferrer" class="more">{{active.credit || '图片来源'}}<ExternalLink :size="13"/></a>
      <span v-else-if="active.credit">{{active.credit}}</span>
    </div>
    <p v-if="active.note" class="portrait-note">{{active.note}}</p>
    <p v-if="record.note" class="portrait-note">{{record.note}}</p>
    <dialog ref="dialog" class="portrait-dialog" aria-labelledby="portrait-dialog-title"
      @close="closeViewer" @keydown.left.prevent="select(selected - 1)" @keydown.right.prevent="select(selected + 1)">
      <div v-if="open" class="portrait-viewer">
        <div class="portrait-dialog-top">
          <div>
            <h2 id="portrait-dialog-title">{{person.name}} · 图片</h2>
            <small aria-live="polite">{{active.kind}}<template v-if="images.length > 1"> · {{selected + 1}} / {{images.length}}</template></small>
          </div>
          <button class="icon" type="button" autofocus aria-label="关闭图鉴" @click="dialog.close()"><X :size="22"/></button>
        </div>
        <div class="portrait-full"><PortraitImage :image="active" :alt="info" original/></div>
        <div class="portrait-caption">
          <p v-if="active.note">{{active.note}}</p>
          <div class="portrait-viewer-links">
            <div v-if="images.length > 1" class="portrait-arrows" role="group" aria-label="切换图片">
              <button class="icon" type="button" aria-label="上一张图片" @click="select(selected - 1)"><ChevronLeft :size="20"/></button>
              <button class="icon" type="button" aria-label="下一张图片" @click="select(selected + 1)"><ChevronRight :size="20"/></button>
            </div>
            <a class="more" :href="localPortrait(active.src)" target="_blank" rel="noopener noreferrer">打开原图 <ExternalLink :size="14"/></a>
            <a v-if="source" class="more" :href="source" target="_blank" rel="noopener noreferrer">{{active.official ? '官方来源' : '图片来源'}} <ExternalLink :size="14"/></a>
          </div>
        </div>
      </div>
    </dialog>
  </section>
  <section v-else-if="record" class="portrait-gallery portrait-missing" aria-label="图片缺失说明">
    <PortraitImage fallback="暂无可核对图片"/>
    <p v-if="record.note" class="portrait-note">{{record.note}}</p>
  </section>
</template>
