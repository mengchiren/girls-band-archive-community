<script setup>
import { computed, onUnmounted, ref, watch } from 'vue'
import { by, docLink, folderName, people, routeTo } from './library'
import { localPortrait } from './media'
import PortraitGallery from './PortraitGallery.vue'
import PortraitImage from './PortraitImage.vue'
import { cleanSkinAliases, cropStyleVars, resolveBandSkin, textOn } from './bandSkins'
import { AVE_IMAGE_CROPS, AVE_SKIN_DATA, BTR_SKIN_DATA, GBC_SKIN_DATA, KON_SKIN_DATA, MYGO_SKIN_DATA } from './bandSkinData'

const props = defineProps({
  p: { type: Object, required: true },
  record: { type: Object, default: null },
  portraits: { type: Object, default: null },
  theme: { type: Object, default: null },
  isCore: { type: Boolean, default: false },
  portraitCount: { type: Number, default: null },
  rolesCount: { type: Number, default: 0 },
  issuesCount: { type: Number, default: 0 },
  worldName: { type: String, default: '' },
  siblings: { type: Array, default: () => [] },
  prevPerson: { type: Object, default: null },
  nextPerson: { type: Object, default: null },
  linkFor: { type: Function, required: true },
  framingClass: { type: String, default: '' },
})

const skin = computed(() => resolveBandSkin(props.p))
const tier = computed(() => skin.value.tier)
const isTier1 = computed(() => tier.value === 1)

const localImages = computed(() => (props.record?.images || []).filter(im => localPortrait(im.src)))

function imagesOf(person) {
  if (!person) return []
  const rec = props.portraits?.get?.(person.id)
  return (rec?.images || []).filter(im => localPortrait(im.src))
}
function firstImageOf(person) {
  return imagesOf(person)[0] || null
}
function secondImageOf(person) {
  const list = imagesOf(person)
  return list[1] || list[0] || null
}

function swatchVars(crop) {
  return crop ? cropStyleVars(crop) : {}
}

// --- BTR ---
const btrInfo = computed(() => BTR_SKIN_DATA[props.p.id] || null)
const btrAcc = computed(() => isTier1.value && btrInfo.value ? btrInfo.value.accent : (props.theme?.accentDark || props.theme?.accent || '#ff2291'))
const btrAccInk = computed(() => textOn(btrAcc.value, '#000000', '#000000'))
const btrGhostText = computed(() => {
  if (btrInfo.value) return btrInfo.value.ghost
  const r = String(props.theme?.role || '').split('/')[0].trim().toUpperCase()
  if (r.includes('DR')) return 'Dr.'
  if (r.includes('BA')) return 'Ba.'
  if (r.includes('VO')) return 'Vo.'
  return 'Gt.'
})
const btrMembers = computed(() => props.siblings.length >= 2 ? props.siblings : [props.p])
const btrJpShort = computed(() => (props.p.aliases || []).find(a => /[ぁ-ん]/.test(a) && a.length <= 6) || '')
const btrRomanMarquee = computed(() => btrInfo.value ? btrInfo.value.romanFull : (props.theme?.role ? props.p.name : props.p.name))
const btrQuoteCols = computed(() => btrInfo.value ? btrInfo.value.vq : [props.p.name, props.p.group || props.worldName])
const btrMarqueeUnit = computed(() => Array(6).fill(btrInfo.value ? btrInfo.value.romanFull : (props.p.group || 'BAND')))

const btrHollow = ref(Array(10).fill(false))
let btrTimer = null
function stopBtrTimer() {
  if (btrTimer) { clearInterval(btrTimer); btrTimer = null }
}
function playBtrFlicker() {
  stopBtrTimer()
  btrHollow.value = Array(10).fill(false)
  if (skin.value.key !== 'btr' || !isTier1.value) return
  if (typeof window === 'undefined' || window.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches) return
  let tick = 0
  btrTimer = setInterval(() => {
    btrHollow.value = btrHollow.value.map((_, i) => i < 9 ? Math.random() < 0.4 : false)
    tick++
    if (tick >= 8) stopBtrTimer()
  }, 200)
}
watch(() => [props.p.id, skin.value.key, tier.value], playBtrFlicker, { immediate: true })
onUnmounted(stopBtrTimer)

// --- GBC ---
const gbcInfo = computed(() => GBC_SKIN_DATA[props.p.id] || null)
const gbcProfileTags = computed(() => isTier1.value && gbcInfo.value
  ? gbcInfo.value.profileTags
  : [props.theme?.role || props.p.group || props.worldName, `场景 ${props.rolesCount} 个`, `编号 ${props.p.id.slice(-4)}`].filter(Boolean))
const gbcFoodTags = computed(() => isTier1.value && gbcInfo.value ? gbcInfo.value.foodTags : cleanSkinAliases(props.p, 3))
const gbcHobbyTags = computed(() => isTier1.value && gbcInfo.value ? gbcInfo.value.hobbyTags : (props.p.aliases || []).filter(a => a.length <= 12).slice(0, 2).map(a => '#' + a))
const gbcBioText = computed(() => isTier1.value && gbcInfo.value ? gbcInfo.value.bioCn : (props.p.note || '暂无更多简介。'))
const gbcBandLabel = computed(() => isTier1.value && gbcInfo.value ? gbcInfo.value.bandFrom : (props.p.group || props.worldName))
const gbcOptX = computed(() => isTier1.value && gbcInfo.value?.optX ? gbcInfo.value.optX : '0%')
const gbcPassNo = computed(() => isTier1.value && gbcInfo.value?.passNo ? gbcInfo.value.passNo : props.p.id.slice(-2))
const gbcWatermark = computed(() => isTier1.value && gbcInfo.value ? gbcInfo.value.shortRoman : (props.p.group || props.worldName).slice(0, 8))

// --- Ave ---
const aveInfo = computed(() => AVE_SKIN_DATA[props.p.id] || null)
const avePersona = ref(1)
const aveCasualIdx = computed(() => {
  const target = aveInfo.value?.casualIdx ?? 1
  return localImages.value.length > 1 ? Math.min(target, localImages.value.length - 1) : 0
})
const aveStageIdx = computed(() => Math.min(aveInfo.value?.stageIdx ?? 0, Math.max(0, localImages.value.length - 1)))
const galleryStageIndex = computed(() => {
  if (skin.value.key === 'avemujica' && isTier1.value) return avePersona.value === 2 ? aveStageIdx.value : aveCasualIdx.value
  return null
})
const aveCurrentImg = computed(() => {
  const list = localImages.value
  const idx = galleryStageIndex.value
  if (typeof idx === 'number' && idx >= 0 && idx < list.length) return list[idx]
  return list[0] || null
})
const aveGalleryStyle = computed(() => {
  const im = aveCurrentImg.value
  const c = im && AVE_IMAGE_CROPS[im.file]
  if (skin.value.key !== 'avemujica' || !c) return {}
  return { '--ar': String(c.ar), '--mw': c.mw + '%', '--mh': c.mh + '%', '--ml': c.ml + '%', '--mt': c.mt + '%' }
})
function instLabel(roleStr) {
  const s = String(roleStr || '').toLowerCase()
  const out = []
  if (s.includes('key')) out.push('键盘')
  if (s.includes('dr')) out.push('鼓')
  if (s.includes('ba')) out.push('贝斯')
  if (s.includes('gt')) out.push('吉他')
  if (s.includes('vo')) out.push('主唱')
  return out.length ? out.join(' & ') : '成员'
}
watch(() => props.p.id, () => { avePersona.value = 1 })
const mygoMembers = computed(() => people.value.filter(v => v.group === 'MyGO!!!!!').slice().sort((a, b) => a.id.localeCompare(b.id)))
const aveRomanPair = computed(() => {
  if (!aveInfo.value) return [props.p.name, props.theme?.stageName || props.p.name]
  const pair = [aveInfo.value.romanReal, aveInfo.value.romanStage]
  return avePersona.value === 2 ? [pair[1], pair[0]] : pair
})

// --- MyGO ---
const mygoInfo = computed(() => MYGO_SKIN_DATA[props.p.id] || null)
const mygoCvColor = computed(() => isTier1.value && mygoInfo.value ? mygoInfo.value.cvColor : (props.theme?.accent || '#3388bb'))
const mygoColorFor = person => MYGO_SKIN_DATA[person.id]?.cvColor || props.theme?.accent || '#7bd'
const mygoSignFor = person => MYGO_SKIN_DATA[person.id]?.sign || person.name.slice(0, 4)
const mygoGivenFor = person => MYGO_SKIN_DATA[person.id]?.given || person.name.slice(-2)
const mygoPartFor = person => MYGO_SKIN_DATA[person.id]?.part || (person.theme?.role || '')

// --- K-ON ---
const konInfo = computed(() => KON_SKIN_DATA[props.p.id] || null)
const konColor = computed(() => konInfo.value?.kc || props.theme?.accent || '#c9362b')
const konTabColor = person => KON_SKIN_DATA[person.id] || { nc: props.theme?.accent || '#b53a31', ntx: '#333', nbg: '#fff', rot: '-1deg' }
const konCrayonDash = '34 .6 18 1 55 .7 11 .8 70 1 26 .6 40 1'

const bannerSkinStyle = computed(() => ({ '--char-accent': props.theme?.accent || '', '--char-accent-dark': props.theme?.accentDark || '' }))
</script>

<template>
<!-- ================= BTR skin ================= -->
<section v-if="skin.key === 'btr'" class="skin-body btr-skin" :style="{ ...bannerSkinStyle, '--acc': btrAcc, '--acc-ink': btrAccInk }">
  <svg class="btr-staff" viewBox="0 0 900 160" preserveAspectRatio="none" aria-hidden="true">
    <path d="M-20,40 C200,10 420,90 920,30"/><path d="M-20,56 C200,26 420,106 920,46"/>
    <path d="M-20,72 C200,42 420,122 920,62"/><path d="M-20,88 C200,58 420,138 920,78"/><path d="M-20,104 C200,74 420,154 920,94"/>
  </svg>
  <div class="btr-bg-notes" aria-hidden="true">
    <i style="left:6%;top:7%;font-size:44px;color:#ff2291">♪</i>
    <i style="left:11%;top:12%;font-size:26px;color:#d6d600;animation-delay:.4s">♫</i>
    <i style="left:3%;top:26%;font-size:32px;color:#02d1e0;animation-delay:1.1s;filter:blur(2.5px)">♪</i>
    <i style="left:86%;top:6%;font-size:38px;color:#9b2fae;animation-delay:.7s;filter:blur(2.5px)">♫</i>
    <i style="left:91%;top:13%;font-size:24px;color:#ff2291;animation-delay:.2s">♪</i>
    <i style="left:88%;top:46%;font-size:56px;color:#9b2fae;animation-delay:1.4s;filter:blur(2.5px)">♫</i>
    <i style="left:93%;top:58%;font-size:24px;color:#d6d600;animation-delay:.9s">♪</i>
  </div>

  <div class="btr-inner">
    <div class="btr-top">
      <div>
        <div class="btr-kicker">KESSOKU BAND // CHARACTER</div>
        <h2 class="btr-bigtitle" aria-label="CHARACTER">
          <span v-for="(ch, i) in 'CHARACTER/'" :key="i" :class="{ hollow: btrHollow[i] }" :style="{ animationDelay: (i * 0.05) + 's' }">{{ ch }}</span>
        </h2>
        <div class="btr-substrip">BOCCHI THE ROCK! — MEMBER STAGE</div>
      </div>
      <ul class="btr-tabs">
        <li v-for="m in btrMembers" :key="m.id">
          <a :href="linkFor(m.id)" :class="{ active: m.id === p.id }">{{ BTR_SKIN_DATA[m.id]?.tabLabel || m.name }}</a>
        </li>
      </ul>
    </div>

    <div class="btr-hero">
      <div class="btr-band" aria-hidden="true"></div>
      <div class="btr-halftone-word" aria-hidden="true">{{ btrGhostText }}</div>
      <div class="btr-ghost-word" aria-hidden="true">{{ btrGhostText }}</div>
      <div class="btr-hero-grid">
        <div class="btr-poster-slot">
          <div class="btr-poster-offset" aria-hidden="true"></div>
          <PortraitGallery class="band-gallery" :person="p" :record="record || { images: [], note: '' }" :theme="theme"
            :framing-class="framingClass" :prev-person="prevPerson" :next-person="nextPerson" :link-for="linkFor"
            :stage-index="galleryStageIndex" />
          <div v-if="btrInfo && firstImageOf(p)" class="btr-face-sticker" aria-hidden="true">
            <span class="btr-circle"></span>
            <span class="crop-frame is-cropped" :style="swatchVars(btrInfo.faceCrop)"><PortraitImage :image="firstImageOf(p)" alt="" defer-gif /></span>
          </div>
        </div>

        <div class="btr-mid">
          <blockquote class="btr-mid-quote">
            「{{ (btrInfo?.quoteCn || p.note || '').replace(/^「|」$/g, '') }}」
            <small v-if="btrInfo">{{ btrInfo.quoteJp }}</small>
          </blockquote>
          <div class="btr-ticket">
            <div class="btr-ticket-main">
              <div class="btr-ticket-venue">{{ p.group || '結束バンド' }}</div>
              <div class="btr-ticket-title">{{ btrInfo?.instEn || theme?.role || 'MEMBER' }}</div>
              <div class="btr-ticket-meta">
                <span>NAME</span><b>{{ p.name }}</b>
                <span>PART</span><b>{{ isTier1 && btrInfo ? btrInfo.instCn : instLabel(theme?.role) }}</b>
              </div>
            </div>
            <div class="btr-ticket-stub">
              <div class="btr-barcode" aria-hidden="true"></div>
              <div class="btr-ticket-no">NO.{{ p.id.slice(-4) }}</div>
            </div>
          </div>
        </div>

        <div class="btr-vertical-catch">
          <div v-if="btrInfo" class="btr-hollow-name" aria-hidden="true">{{ btrInfo.short }}</div>
          <div class="btr-vq-cols"><span v-for="(line, idx) in btrQuoteCols" :key="idx">{{ line }}</span></div>
        </div>
      </div>
    </div>

    <div class="btr-marquee" aria-hidden="true">
      <div class="btr-mq-track loop"><span v-for="(w, idx) in [...btrMarqueeUnit, ...btrMarqueeUnit]" :key="idx">{{ w }}</span></div>
    </div>
    <div class="btr-namebar">
      <div class="btr-namebar-left">
        <a v-if="prevPerson" class="btr-nb-btn prev" :href="linkFor(prevPerson.id)" aria-label="上一位成员">‹</a>
        <h1>{{ p.name }}</h1>
        <span v-if="btrJpShort" class="btr-nb-jp">{{ btrJpShort }}</span>
      </div>
      <a v-if="nextPerson" class="btr-nb-btn next" :href="linkFor(nextPerson.id)" aria-label="下一位成员">›</a>
    </div>

    <div class="btr-bottom">
      <div>
        <div class="btr-cv-row">
          <template v-if="btrInfo && isTier1">
            <span class="btr-cv-badge">CV</span><strong class="btr-cv-name">{{ btrInfo.cv }}</strong>
            <span class="btr-role-bracket">【&nbsp;{{ btrInfo.instEn }}&nbsp;】</span>
          </template>
          <template v-else>
            <span class="btr-cv-badge">{{ theme?.role || '担当' }}</span><strong class="btr-cv-name">{{ p.group || worldName }}</strong>
          </template>
        </div>
        <div class="btr-cv-sub">{{ btrInfo?.romanFull || p.name }}<template v-if="btrInfo && isTier1"> / CV {{ btrInfo.cv }}</template></div>
        <p class="btr-bio">{{ btrInfo && isTier1 ? btrInfo.bio : (p.note || '') }}</p>
        <p v-if="p.note" class="btr-bio-sub">{{ p.note }}</p>
        <div class="btr-alias-row"><span v-for="a in cleanSkinAliases(p, 4)" :key="a">{{ a }}</span></div>
        <div class="band-doclinks">
          <a v-if="p.main" class="band-link primary" :href="docLink(p.main)">阅读主档</a>
          <a v-for="id in p.seasons" :key="id" class="band-link" :href="docLink(id)">{{ folderName(by(id)?.folder) }} 分季档</a>
          <a class="band-link ghost" :href="routeTo('search', { q: p.name })">检索资料</a>
        </div>
      </div>
      <div>
        <div class="btr-stats">
          <div class="btr-stat"><span>所属乐队</span><b>{{ p.group || '結束バンド' }}</b></div>
          <div class="btr-stat"><span>担当乐器</span><b>{{ isTier1 && btrInfo ? btrInfo.instCn : instLabel(theme?.role) }}</b></div>
          <div class="btr-stat"><span>相关场景</span><b>{{ rolesCount }} 个</b></div>
          <div class="btr-stat"><span>深读档案</span><b>{{ isCore ? '已收录深读' : '普通档案' }}</b></div>
        </div>
      </div>
    </div>
  </div>
</section>

<!-- ================= GBC skin (Street Rock Zine + Physical Backstage Pass) ================= -->
<section v-else-if="skin.key === 'gbc'" class="skin-body gbc-skin">
  <div class="gbc3-slash" aria-hidden="true"></div>
  <div class="gbc3-dots" aria-hidden="true"></div>
  <div class="gbc3-grain" aria-hidden="true"></div>
  <div class="gbc3-inner">
    <header class="gbc3-head">
      <div class="gbc3-head-left">
        <span class="gbc3-badge">GIRLS BAND CRY</span>
        <span class="gbc3-kicker">{{ isTier1 ? 'TOGENASHI TOGEARI // OFFICIAL PROFILE' : (p.group || worldName) }}</span>
        <h2 class="gbc3-bigttl">CHARACTER</h2>
      </div>
      <div class="gbc3-head-right">
        <span class="gbc3-pass-code">BACK STAGE PASS // NO.{{ gbcPassNo }}</span>
        <a class="gbc3-back" :href="routeTo('people', { group: p.group || '无刺有刺' })">← 返回列表</a>
      </div>
    </header>

    <div class="gbc3-grid">
      <div class="gbc3-visual">
        <div class="gbc3-spot" aria-hidden="true"></div>
        <div class="gbc3-watermark" aria-hidden="true">{{ gbcWatermark }}</div>
        <div class="gbc3-ribbon" aria-hidden="true"></div>
        <PortraitGallery
          class="band-gallery"
          :style="{ '--gbc-opt-x': gbcOptX }"
          :person="p"
          :record="record || { images: [], note: '' }"
          :theme="theme"
          :framing-class="framingClass"
          :prev-person="prevPerson"
          :next-person="nextPerson"
          :link-for="linkFor"
        />
        <a v-if="prevPerson" class="gbc3-arr prev" :href="linkFor(prevPerson.id)" aria-label="上一位成员">
          <svg viewBox="0 0 24 36" aria-hidden="true"><path d="M19,4 L5,18 L19,32"/></svg>
        </a>
        <a v-if="nextPerson" class="gbc3-arr next" :href="linkFor(nextPerson.id)" aria-label="下一位成员">
          <svg viewBox="0 0 24 36" aria-hidden="true"><path d="M5,4 L19,18 L5,32"/></svg>
        </a>
      </div>

      <article class="gbc3-pass">
        <div class="gbc3-lanyard">
          <span class="gbc3-punch" aria-hidden="true"></span>
          <span class="gbc3-lanyard-txt">ACCESS ALL AREA</span>
          <span class="gbc3-lanyard-no">NO.{{ gbcPassNo }}</span>
        </div>
        <div class="gbc3-card-body">
          <div class="gbc3-nameplate">
            <span class="gbc3-part" aria-hidden="true">{{ gbcInfo?.partScript || theme?.role || 'Vo.' }}</span>
            <h1 class="gbc3-h1">{{ p.name }}</h1>
            <div class="gbc3-name-meta">
              <span v-if="gbcInfo && isTier1" class="gbc3-jp">{{ gbcInfo.artistJp }}</span>
              <span class="gbc3-roman">{{ gbcInfo && isTier1 ? gbcInfo.romanOff : (p.aliases?.find(a => /^[A-Za-z ]+$/.test(a)) || '') }}</span>
            </div>
          </div>

          <div class="gbc3-twocol">
            <div class="gbc3-cell">
              <span class="gbc3-lab">{{ isTier1 && gbcInfo ? 'CV' : 'PART' }}</span>
              <strong class="gbc3-val">{{ isTier1 && gbcInfo ? gbcInfo.cv : instLabel(theme?.role) }}</strong>
            </div>
            <div class="gbc3-cell">
              <span class="gbc3-lab">FROM</span>
              <strong class="gbc3-val">{{ gbcBandLabel }}</strong>
            </div>
          </div>

          <div class="gbc3-section">
            <span class="gbc3-lab">PROFILE</span>
            <div class="gbc3-tags">
              <span v-for="t in gbcProfileTags" :key="t" class="gbc3-tag">{{ t }}</span>
            </div>
          </div>

          <div class="gbc3-twocol">
            <div class="gbc3-section">
              <span class="gbc3-lab">{{ isTier1 && gbcInfo ? 'FAVORITE FOOD' : 'ALIASES' }}</span>
              <div class="gbc3-tags">
                <span v-for="t in gbcFoodTags" :key="t" class="gbc3-tag is-outline">{{ t }}</span>
              </div>
            </div>
            <div class="gbc3-section">
              <span class="gbc3-lab">{{ isTier1 && gbcInfo ? 'HOBBY' : 'TAGS' }}</span>
              <div class="gbc3-tags">
                <span v-for="t in gbcHobbyTags" :key="t" class="gbc3-tag is-red">{{ t }}</span>
              </div>
            </div>
          </div>

          <p class="gbc3-bio">{{ gbcBioText }}</p>

          <div class="gbc3-actions">
            <a v-if="p.main" class="band-link primary" :href="docLink(p.main)">阅读主档</a>
            <a v-for="id in p.seasons" :key="id" class="band-link" :href="docLink(id)">{{ folderName(by(id)?.folder) }} 分季档</a>
            <a class="band-link outline" :href="routeTo('search', { q: p.name })">检索资料</a>
          </div>

          <div class="gbc3-stamp-row">
            <span v-if="isTier1" class="gbc3-source-note">资料参考：GBC 官方角色页公开档案</span>
            <span class="gbc3-barcode" aria-hidden="true"></span>
          </div>
        </div>
      </article>
    </div>

    <div v-if="siblings.length >= 2" class="gbc3-dock" role="group" aria-label="切换乐队成员">
      <a
        v-for="m in siblings"
        :key="m.id"
        class="gbc3-thumb"
        :class="{ 'is-current': m.id === p.id }"
        :href="linkFor(m.id)"
        :title="m.name"
        :aria-label="'切换到 ' + m.name"
      >
        <span class="gbc3-thumb-img">
          <span class="crop-frame" :class="GBC_SKIN_DATA[m.id]?.bustCrop ? 'is-cropped' : 'is-fit'" :style="swatchVars(GBC_SKIN_DATA[m.id]?.bustCrop)">
            <PortraitImage v-if="firstImageOf(m)" :image="firstImageOf(m)" alt="" defer-gif />
          </span>
        </span>
        <span class="gbc3-thumb-meta">
          <small>{{ GBC_SKIN_DATA[m.id]?.partScript || '' }}</small>
          <strong>{{ m.name }}</strong>
        </span>
      </a>
    </div>
  </div>
</section>

<!-- ================= Ave Mujica skin ================= -->
<section v-else-if="skin.key === 'avemujica'" class="skin-body ave-skin" :class="avePersona === 2 ? 'persona-2' : 'persona-1'">
  <div class="ave2-head">
    <svg class="ave2-star-svg" viewBox="0 0 1200 104" preserveAspectRatio="none" aria-hidden="true">
      <path d="M0,84 Q300,10 600,82 T1200,76" fill="none" stroke="#bb9955" stroke-opacity=".45" stroke-width="1" stroke-dasharray="2 5"/>
      <path d="M120,104 Q420,26 840,96" fill="none" stroke="#bb9955" stroke-opacity=".3" stroke-width="1" stroke-dasharray="2 5"/>
      <g stroke="#bb9955" stroke-opacity=".5" stroke-width="1">
        <line x1="150" y1="0" x2="150" y2="28"/><line x1="960" y1="0" x2="960" y2="34"/><line x1="1050" y1="0" x2="1050" y2="60"/>
      </g>
      <path d="M150,22 a9,9 0 1,0 7,13 a7,7 0 1,1 -7,-13" fill="#bb9955" opacity=".85"/>
      <polygon points="960,30 966,38 960,46 954,38" fill="none" stroke="#bb9955" opacity=".8"/>
      <polygon points="1050,58 1054,63 1050,68 1046,63" fill="#bb9955" opacity=".7"/>
      <g fill="#bb9955" opacity=".75">
        <path d="M260,28 l1.5,4 4,1.5 -4,1.5 -1.5,4 -1.5,-4 -4,-1.5 4,-1.5z"/>
        <path d="M740,22 l1.5,4 4,1.5 -4,1.5 -1.5,4 -1.5,-4 -4,-1.5 4,-1.5z"/>
      </g>
      <g transform="translate(1148,18)" fill="none" stroke="#bb9955" opacity=".55">
        <circle r="38" stroke-width="9" stroke-dasharray="7 5"/><circle r="30"/><circle r="19"/>
      </g>
    </svg>
    <div class="ave2-brand-tl">Ave Mujica</div>
    <div class="ave2-head-ttl"><h2>CHARACTER</h2><p>キャラクター</p></div>
  </div>

  <div class="ave2-stagebody">
    <div class="ave2-wineband" aria-hidden="true"></div>
    <div class="ave2-main">
      <div class="ave2-visual">
        <div class="ave2-halo" aria-hidden="true"></div>
        <PortraitGallery class="band-gallery" :person="p" :record="record || { images: [], note: '' }" :theme="theme"
          :framing-class="framingClass" :prev-person="prevPerson" :next-person="nextPerson" :link-for="linkFor"
          :stage-index="galleryStageIndex" :style="aveGalleryStyle" />
        <div class="ave2-visual-cap">VISUAL 0{{ avePersona }} — {{ avePersona === 2 ? 'STAGE PERSONA' : 'REAL NAME' }}</div>
      </div>

      <div class="ave2-info">
        <div class="ave2-diamonds" role="group" aria-label="切换日常身份与舞台人格">
          <span class="ave2-vislabel">VISUAL</span>
          <span class="ave2-vline"></span>
          <button type="button" class="ave2-dia" :class="{ active: avePersona === 1 }" aria-label="Visual 1 日常本名" :aria-pressed="avePersona === 1" @click="avePersona = 1"><span>1</span></button>
          <button type="button" class="ave2-dia" :class="{ active: avePersona === 2 }" aria-label="Visual 2 舞台假名" :aria-pressed="avePersona === 2" @click="avePersona = 2"><span>2</span></button>
        </div>

        <div class="ave2-bandrow">
          <span class="ave2-logotext">Ave Mujica</span>
          <span class="ave2-part">{{ aveInfo?.role || theme?.role || 'Key.' }}</span>
        </div>
        <div class="ave2-names">
          <h1 class="ave2-name-main">{{ p.name }}</h1>
          <span class="ave2-nsep" aria-hidden="true"><svg width="12" height="20" viewBox="0 0 12 20"><path d="M2,1.5 L10,10 L2,18.5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg></span>
          <span class="ave2-name-sub">{{ aveInfo?.stageKana || theme?.stageName || p.name }}</span>
        </div>
        <div class="ave2-roman"><span>{{ aveRomanPair[0] }}</span><i>/</i><span>{{ aveRomanPair[1] }}</span></div>
        <div v-if="aveInfo" class="ave2-cv">{{ aveInfo.cv }}</div>
        <div class="ave2-bodycopy">
          <template v-if="avePersona === 1">
            <p class="ave2-bio">{{ aveInfo?.bioCn || p.note }}</p>
          </template>
          <template v-else>
            <div class="ave2-motto-jp">{{ aveInfo?.mottoJp }}</div>
            <div class="ave2-motto-cn">「{{ aveInfo?.mottoCn }}」</div>
          </template>
        </div>
        <div class="band-doclinks">
          <a v-if="p.main" class="band-link primary" :href="docLink(p.main)">阅读主档</a>
          <a v-for="id in p.seasons" :key="id" class="band-link" :href="docLink(id)">{{ folderName(by(id)?.folder) }} 分季档</a>
          <a class="band-link ghost" :href="routeTo('search', { q: p.name })">检索资料</a>
        </div>

        <div class="ave2-thumbs">
          <div v-if="siblings.length >= 2" class="ave2-t1" role="group" aria-label="Ave Mujica 成员切换">
            <a v-for="m in siblings" :key="m.id" :class="{ active: m.id === p.id }" :href="linkFor(m.id)" :title="m.name" :aria-label="'切换到 ' + m.name">
              <span class="crop-frame" :class="AVE_SKIN_DATA[m.id]?.faceCrop ? 'is-cropped' : 'is-fit'" :style="swatchVars(AVE_SKIN_DATA[m.id]?.faceCrop)">
                <PortraitImage v-if="firstImageOf(m)" :image="firstImageOf(m)" alt="" defer-gif />
              </span>
            </a>
          </div>
          <div class="ave2-subrow-wrap">
            <div>
              <div class="ave2-sub-lab">MyGO!!!!!（跨团跳转）</div>
              <div class="ave2-t2" role="group" aria-label="前往 MyGO 成员">
                <a v-for="m in mygoMembers" :key="m.id" :href="linkFor(m.id)" :title="'前往 MyGO · ' + m.name" :aria-label="'前往 MyGO ' + m.name">
                  <span class="crop-frame" :class="MYGO_SKIN_DATA[m.id]?.faceCrop ? 'is-cropped' : 'is-fit'" :style="swatchVars(MYGO_SKIN_DATA[m.id]?.faceCrop)">
                    <PortraitImage v-if="firstImageOf(m)" :image="firstImageOf(m)" alt="" defer-gif />
                  </span>
                </a>
              </div>
            </div>
            <a class="ave2-back" :href="routeTo('people', { group: 'Ave Mujica' })">BACK TO LIST</a>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>

<!-- ================= MyGO!!!!! skin ================= -->
<section v-else-if="skin.key === 'mygo'" class="skin-body mygo-skin">
  <div class="mygo2-banner">
    <div class="mygo2-blogo">MyGO<b>!!!!!</b></div>
    <div class="mygo2-bscript" aria-hidden="true">Character</div>
    <div class="mygo2-bttl">キャラクター</div>
    <div class="mygo2-btag">IT'S MYGO!!!!! // CHARACTER</div>
  </div>
  <div class="mygo2-inner">
    <div class="mygo2-stagebody">
      <div class="mygo2-blueband" aria-hidden="true"></div>
      <div class="mygo2-bigscript" aria-hidden="true">MyGO!!!!!</div>

      <div class="mygo2-grid">
        <div class="mygo2-visual">
          <PortraitGallery class="band-gallery" :person="p" :record="record || { images: [], note: '' }" :theme="theme"
            :framing-class="framingClass" :prev-person="prevPerson" :next-person="nextPerson" :link-for="linkFor" />
        </div>
        <div class="mygo2-right">
          <div class="mygo2-card">
            <div class="mygo2-lockup"><span class="mygo2-logo-sm">MyGO!!!!!</span><span class="mygo2-part">{{ mygoInfo?.part || theme?.role || 'Vo.' }}</span></div>
            <h1 class="mygo2-h1">{{ p.name }}</h1>
            <div class="mygo2-roman">{{ mygoInfo?.roman || p.aliases?.find(a => /^[A-Za-zĀ-ſ]+ [A-Za-zĀ-ſ]+$/.test(a)) || '' }}</div>
            <div class="mygo2-cv" :style="{ background: mygoCvColor, color: textOn(mygoCvColor, '#0b2636', '#ffffff') }">{{ mygoInfo?.cv || theme?.role || p.group }}</div>
            <p class="mygo2-bio">{{ mygoInfo?.bioCn || p.note }}</p>
            <dl class="mygo2-dl">
              <div class="mygo2-cell"><dt>所属乐队</dt><dd>{{ p.group || 'MyGO!!!!!' }}</dd></div>
              <div class="mygo2-cell"><dt>担当乐器</dt><dd>{{ instLabel(theme?.role || mygoInfo?.part) }}</dd></div>
              <div class="mygo2-cell"><dt>所属世界</dt><dd>{{ worldName || 'BanG Dream!' }}</dd></div>
              <div class="mygo2-cell"><dt>收录造型</dt><dd>{{ localImages.length }} 套</dd></div>
            </dl>
            <div class="band-doclinks">
              <a v-if="p.main" class="band-link primary" :href="docLink(p.main)">阅读主档</a>
              <a v-for="id in p.seasons" :key="id" class="band-link" :href="docLink(id)">{{ folderName(by(id)?.folder) }} 分季档</a>
              <a class="band-link ghost" :href="routeTo('search', { q: p.name })">检索资料</a>
            </div>
          </div>

          <div class="mygo2-strip-label">MEMBER SELECT — 迷子の足並み</div>
          <div v-if="siblings.length >= 2" class="mygo2-strip" role="group" aria-label="切换 MyGO!!!!! 成员">
            <a v-for="m in siblings" :key="m.id" class="mygo2-mcard" :class="{ active: m.id === p.id }" :href="linkFor(m.id)" :title="m.name" :style="{ '--mc': mygoColorFor(m) }">
              <span class="crop-frame" :class="MYGO_SKIN_DATA[m.id]?.faceCrop ? 'is-cropped' : 'is-fit'" :style="swatchVars(MYGO_SKIN_DATA[m.id]?.faceCrop)">
                <PortraitImage v-if="firstImageOf(m)" :image="firstImageOf(m)" alt="" defer-gif />
              </span>
              <span class="mygo2-msign" aria-hidden="true">{{ mygoSignFor(m) }}</span>
              <span class="mygo2-mtag">{{ mygoGivenFor(m) }}</span>
            </a>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>

<!-- ================= K-ON! skin ================= -->
<section v-else class="skin-body kon-skin" :style="{ '--kc': konColor }">
  <div class="kon2-wood" aria-hidden="true"></div>
  <div class="kon2-boardhead">
    <div>
      <div class="kon2-logo-line">けいおん!!</div>
      <div class="kon2-chalk">キャラクター紹介</div>
    </div>
    <div v-if="siblings.length >= 2" class="kon2-notes" role="group" aria-label="切换放课后茶时成员">
      <a v-for="m in siblings" :key="m.id" class="kon2-note-tab" :class="{ active: m.id === p.id }" :href="linkFor(m.id)"
        :style="{ '--nc': konTabColor(m).nc, '--ntx': konTabColor(m).ntx, '--nbg': konTabColor(m).nbg, '--rot': konTabColor(m).rot }"><i aria-hidden="true">♪</i>{{ m.name }}</a>
    </div>
  </div>

  <div class="kon2-paper-wrap">
    <span class="kon2-pin l" aria-hidden="true"></span>
    <span class="kon2-pin r" aria-hidden="true"></span>
    <div class="kon2-paper">
      <div class="kon2-ptitle">
        <div class="kon2-trow">
          <div class="kon2-namebox">
            <h1 class="kon2-h1">{{ p.name }}</h1>
            <span class="kon2-jpname">{{ konInfo?.jpName || p.group }}</span>
          </div>
          <span v-if="konInfo" class="kon2-cv">(CV : {{ konInfo.cv }})</span>
        </div>
        <svg class="kon2-crayon" viewBox="0 0 760 18" preserveAspectRatio="none" aria-hidden="true">
          <path d="M3,9 C120,6 260,11 390,8 C520,5 640,10 758,8" stroke="var(--kc)" stroke-width="5" opacity=".58" fill="none"/>
          <path d="M1,9 C100,6 210,11 320,8 C450,6 580,10 759,8" stroke="var(--kc)" stroke-width="4" opacity=".85" fill="none" :stroke-dasharray="konCrayonDash"/>
          <path d="M4,10 C120,8 260,12 410,9 C540,7 650,10 756,9" stroke="var(--kc)" stroke-width="1.8" opacity=".7" fill="none" stroke-dasharray="8 3 14 1 6 2 18 2"/>
        </svg>
      </div>

      <div class="kon2-pbody">
        <div class="kon2-pleft">
          <p class="kon2-bio">{{ konInfo?.bioCn || p.note }}</p>
          <div v-if="localImages.length > 1" class="kon2-img2wrap">
            <PortraitImage :image="secondImageOf(p)" :alt="p.name + ' 表情贴纸'" defer-gif />
          </div>
        </div>
        <div class="kon2-pright">
          <div class="kon2-img1wrap">
            <PortraitGallery class="band-gallery" :person="p" :record="record || { images: [], note: '' }" :theme="theme"
              :framing-class="framingClass" :prev-person="prevPerson" :next-person="nextPerson" :link-for="linkFor" />
          </div>
          <div class="kon2-penmeta">担当：{{ instLabel(theme?.role) }}　／　社团：{{ p.group || '放課後ティータイム' }}</div>
          <div class="band-doclinks">
            <a v-if="p.main" class="band-link" :href="docLink(p.main)">阅读主档</a>
            <a v-for="id in p.seasons" :key="id" class="band-link" :href="docLink(id)">{{ folderName(by(id)?.folder) }} 分季档</a>
            <a class="band-link" :href="routeTo('search', { q: p.name })">检索资料</a>
          </div>
          <a class="kon2-modoru" :href="routeTo('people', {})">← もどる</a>
        </div>
      </div>
    </div>
  </div>
</section>
</template>
