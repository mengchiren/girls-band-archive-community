<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { ChevronLeft, ChevronRight, Expand, ExternalLink, X } from 'lucide-vue-next'
import { externalURL, localPortrait } from './media'
import PortraitImage from './PortraitImage.vue'

const props = defineProps({
  person: Object,
  record: Object,
  theme: { type: Object, default: null },
  framingClass: { type: String, default: '' },
  prevPerson: { type: Object, default: null },
  nextPerson: { type: Object, default: null },
  linkFor: { type: Function, default: null },
  stageIndex: { type: Number, default: null },
})

const selected = ref(0), dialog = ref(), open = ref(false), trigger = ref()
const images = computed(() => (props.record?.images || []).filter(img => localPortrait(img.src)))
const active = computed(() => images.value[selected.value])
const stageActive = computed(() => {
  const i = props.stageIndex
  return typeof i === 'number' && i >= 0 && i < images.value.length ? images.value[i] : active.value
})
const source = computed(() => externalURL(active.value?.source)?.href)
const info = computed(() => stageActive.value ? [props.person.name, stageActive.value.kind, '第 ' + (images.value.indexOf(stageActive.value) + 1) + ' 张'].join(' · ') : '')

const activeFraming = computed(() => {
  const pic = stageActive.value
  if (!pic) return props.framingClass || ''
  if (pic.kind === '立绘' && /^(BD|GBC)-/.test(props.person?.id || '') && /\.(png|webp)$/i.test(pic.file || '')) return 'portrait-art'
  if (pic.kind === '头像') return 'portrait-face'
  if (pic.kind === '剧照') return 'portrait-still'
  return ''
})

const canStep = computed(() => Boolean(
  props.linkFor && props.prevPerson && props.nextPerson && props.prevPerson.id !== props.person?.id
))

const watermark = computed(() => {
  const role = props.theme?.role
  if (role) return role.split('/')[0].trim().toUpperCase()
  const group = String(props.person?.group || '').trim()
  if (/^[A-Za-z]/.test(group)) {
    const word = group.replace(/!+/g, '').split(/\s+/)[0]
    return word.slice(0, 6).toUpperCase()
  }
  return String(props.person?.id || '').split('-')[0].toUpperCase()
})

function pad2(n) {
  return String(n).padStart(2, '0')
}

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

watch(() => props.person?.id, () => {
  selected.value = 0
})
</script>

<template>
  <section v-if="images.length" class="portrait-gallery" aria-label="人物图片">
    <div class="portrait-stage bg-gridlines">
      <div class="portrait-stage-top">
        <span class="stage-id-pill">{{person.id}}</span>
        <span v-if="images.length > 1" class="stage-index-pill">{{pad2(selected + 1)}} / {{pad2(images.length)}}</span>
      </div>
      <div v-if="watermark" class="watermark-stroke stage-watermark" aria-hidden="true">{{watermark}}</div>
      <div class="portrait-stage-center">
        <a
          v-if="canStep"
          :href="linkFor(prevPerson.id)"
          class="stage-nav prev"
          :aria-label="'上一位成员：' + prevPerson.name"
          :title="'上一位：' + prevPerson.name"
        ><ChevronLeft :size="18" aria-hidden="true"/></a>
        <button ref="trigger" class="portrait-main" :class="activeFraming" type="button" aria-haspopup="dialog" aria-label="打开人物图鉴" @click="view">
          <span class="portrait-frame-box" :class="activeFraming">
            <PortraitImage :image="stageActive" :alt="info" defer-gif/>
          </span>
          <span class="portrait-expand"><Expand :size="14" aria-hidden="true"/>打开图鉴</span>
        </button>
        <a
          v-if="canStep"
          :href="linkFor(nextPerson.id)"
          class="stage-nav next"
          :aria-label="'下一位成员：' + nextPerson.name"
          :title="'下一位：' + nextPerson.name"
        ><ChevronRight :size="18" aria-hidden="true"/></a>
      </div>
    </div>
    <div v-if="images.length > 1" class="portrait-options" aria-label="选择其他图片" role="group">
      <button v-for="(image, index) in images" :key="image.src" type="button"
        class="visual-pill"
        :aria-label="'查看第 ' + (index + 1) + ' 张 · ' + image.kind"
        :aria-pressed="index === selected" @click="select(index)">
        <span class="visual-pill-thumb"><PortraitImage :image="image" alt="" defer-gif/></span>
        <span class="visual-pill-label">Visual {{pad2(index + 1)}}</span>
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
    <div class="portrait-stage portrait-stage-missing bg-gridlines">
      <div class="portrait-stage-top">
        <span class="stage-id-pill">{{person.id}}</span>
      </div>
      <div v-if="watermark" class="watermark-stroke stage-watermark" aria-hidden="true">{{watermark}}</div>
      <div class="portrait-stage-center">
        <a
          v-if="canStep"
          :href="linkFor(prevPerson.id)"
          class="stage-nav prev"
          :aria-label="'上一位成员：' + prevPerson.name"
          :title="'上一位：' + prevPerson.name"
        ><ChevronLeft :size="18" aria-hidden="true"/></a>
        <div class="portrait-missing-box">
          <PortraitImage fallback="暂无可核对图片"/>
        </div>
        <a
          v-if="canStep"
          :href="linkFor(nextPerson.id)"
          class="stage-nav next"
          :aria-label="'下一位成员：' + nextPerson.name"
          :title="'下一位：' + nextPerson.name"
        ><ChevronRight :size="18" aria-hidden="true"/></a>
      </div>
    </div>
    <p v-if="record.note" class="portrait-note">{{record.note}}</p>
  </section>
</template>
