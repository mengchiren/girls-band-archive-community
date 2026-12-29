<script setup>
import { ref, computed, nextTick } from 'vue'
import { ArrowUpRight, ArrowRight, ArrowLeft, Headphones, Disc3, UsersRound, PencilLine, X, Network, BookOpen, TextSearch, Route, Undo2 } from 'lucide-vue-next'
import { lib, by, people, collections, btrFolder, routeTo, pathLink, docLink, recent, save, folderName, writingPaths } from './library'
import { covers } from './covers'
import tomori from './covers/tomori.jpg'
import azusa from './covers/azusa.jpg'
import nina from './covers/nina.jpg'
import hitori from './covers/hitori.jpg'

const selected = ref(0)
const spots = computed(() => [
  {
    id: 'spring', image: tomori, alt: '高松灯与 MyGO!!!!! 在舞台上演出',
    title: '三次奏响《春日影》', tag: 'MyGO!!!!! × Ave Mujica',
    intro: '同一段前奏响起，祥子却站在了观众席。\n从 CRYCHIC 初演，读到五个人在 RiNG 重聚。',
    btn: '查看演出时间线', url: routeTo('timeline', { q: '春日影', order: 'story' }), song: '春日影'
  },
  {
    id: 'letter', image: azusa, alt: '冬天的中野梓抱着礼物',
    title: '四个人的秘密', tag: '电影《轻音少女》',
    intro: '毕业前，唯她们想给梓留下一份礼物。从伦敦的出租车到樱丘的部室，这首歌是怎么写成的？',
    btn: '阅读电影剧情', url: pathLink('01_轻音少女/04_剧情详解/04_电影.md'), song: '天使にふれたよ'
  },
  {
    id: 'choice', image: nina, alt: '井芹仁菜在乐器店里',
    title: '五个人，各自的选择', tag: '哭泣少女乐队',
    intro: '仁菜在川崎站前听到了熟悉的旋律。沿着十三话里的相遇和争吵，看五个人为什么留了下来。',
    btn: '阅读人物指南', url: pathLink('04_哭泣少女乐队_GBC/04_剧情详解/05_人物阅读指南.md'), song: '空の箱'
  },
  {
    id: 'starry', image: hitori, alt: '抱着吉他的后藤一里',
    title: '从房间到 STARRY', tag: '孤独摇滚！',
    intro: '在房间里练了三年吉他，一里第一次上台，却躲进了纸箱。那天，她认识了纽带乐队。',
    btn: '打开作品入口', url: pathLink(btrFolder+'/00_索引.md') && routeTo('works', {folder: btrFolder}), song: 'ギターと孤独と蒼い惑星'
  }
].filter(x=>x.url))
const spot = computed(() => spots.value[selected.value])
const dirs = computed(() => collections.value.map(c=>({...c, n:lib.value.documents.filter(d=>d.folder===c.folder).length, cover:covers[c.folder]})).filter(x=>x.n))
const picks = computed(()=>[
  ['从前辈乐队走进两团','BanG Dream!/00_总索引/02_全系列阅读地图.md','邦多利'],
  ['两季信息差与回收','BanG Dream!/08_伏笔与剧情考据/02_两季信息差与回收.md','MyGO!!!!! × Ave Mujica'],
  ['从毕业到电影，顺着时间读轻音','01_轻音少女/04_剧情详解/00_剧情导航.md','轻音少女'],
  ['无刺有刺的世界与人际关系','04_哭泣少女乐队_GBC/04_剧情详解/04_世界观与人物关系.md','哭泣少女乐队'],
  ['十个人的家庭、学校与排练','BanG Dream!/11_乐队写作资料/01_十人与旧团/00_十人与旧团.md','MyGO!!!!! × Ave Mujica'],
  ['纽带乐队和同行们','05_孤独摇滚_BTR/06_乐队写作资料/00_纽带乐队与同行.md','孤独摇滚！']
].map(([title,path,group])=>({title,path,group,url:pathLink(path)})).filter(item=>item.url))
const history = computed(()=>recent.value.filter(r=>by(r.id)))
const writingGuide = computed(()=>pathLink(writingPaths.guide))
const cleared=ref([]), clearButton=ref(), undoButton=ref()
function clear(){
  cleared.value = recent.value
  recent.value=[]
  save('reading',[])
  nextTick(()=>undoButton.value?.focus())
}
function undo(){
  recent.value=cleared.value
  cleared.value=[]
  save('reading',recent.value)
  nextTick(()=>clearButton.value?.focus())
}
const number = i => String(i).padStart(2,'0')
let start
function touchStart(e) {
  start = e.touches.length===1 ? e.touches[0] : null
}
function touchEnd(e) {
  if (!start) return
  const dx=e.changedTouches[0].clientX-start.clientX
  const dy=e.changedTouches[0].clientY-start.clientY
  start=null
  if (Math.abs(dx)>50 && Math.abs(dx)>Math.abs(dy)*2) turn(dx<0?1:-1)
}
function turn(step){ selected.value = (selected.value + spots.value.length + step) % spots.value.length }
</script>

<template>
<section v-if="spot" class="feature" :class="'feature-'+spot.id" aria-label="专题选读" aria-roledescription="轮播"
  @touchstart.passive="touchStart" @touchend.passive="touchEnd" @touchcancel="start=null"
  @keydown.left.prevent="turn(-1)" @keydown.right.prevent="turn(1)">
  <div class="feature-art">
    <img class="feature-photo" :key="spot.id" :src="spot.image" :alt="spot.alt" fetchpriority="high" width="1334" height="1002"/>
  </div>
  <div class="feature-print">
    <svg class="seam" aria-hidden="true" preserveAspectRatio="none" viewBox="0 0 100 500">
      <defs><path id="paper-cut" d="M-2 -1 L85.1 0 L86.0 3 L84.1 6 L85.6 9 L84.6 12 L82.5 15 L85.1 18 L83.9 21 L84.4 24 L83.6 27 L82.8 30 L82.5 33 L79.9 36 L81.1 39 L78.6 42 L78.1 45 L77.6 48 L77.5 51 L77.8 54 L73.5 57 L75.2 60 L76.7 63 L73.8 66 L77.3 69 L75.0 72 L70.7 75 L73.7 78 L75.5 81 L75.5 84 L70.1 87 L70.8 90 L74.9 93 L74.8 96 L72.1 99 L71.5 102 L72.5 105 L69.5 108 L73.2 111 L70.3 114 L69.5 117 L71.4 120 L64.8 123 L66.6 126 L67.0 129 L67.5 132 L64.0 135 L66.1 138 L63.8 141 L63.6 144 L62.1 147 L63.1 150 L61.8 153 L64.2 156 L61.8 159 L61.1 162 L60.2 165 L59.8 168 L58.5 171 L58.7 174 L62.1 177 L60.3 180 L60.8 183 L57.2 186 L58.3 189 L57.1 192 L55.5 195 L56.0 198 L55.1 201 L58.6 204 L54.0 207 L56.2 210 L54.7 213 L52.5 216 L52.4 219 L50.7 222 L49.9 225 L50.9 228 L51.4 231 L52.5 234 L49.7 237 L47.7 240 L51.2 243 L52.0 246 L48.1 249 L50.5 252 L51.5 255 L45.6 258 L46.2 261 L44.7 264 L51.0 267 L47.8 270 L44.7 273 L43.0 276 L44.4 279 L45.9 282 L41.8 285 L41.1 288 L44.1 291 L41.3 294 L39.3 297 L41.8 300 L44.3 303 L43.0 306 L39.8 309 L41.7 312 L38.2 315 L40.3 318 L40.9 321 L39.9 324 L36.8 327 L38.0 330 L41.5 333 L39.4 336 L39.8 339 L38.0 342 L34.9 345 L34.1 348 L37.8 351 L34.4 354 L37.8 357 L35.4 360 L35.9 363 L33.3 366 L30.7 369 L34.3 372 L31.7 375 L30.6 378 L33.0 381 L29.1 384 L35.1 387 L31.8 390 L31.0 393 L31.2 396 L28.4 399 L29.6 402 L30.6 405 L26.8 408 L27.1 411 L25.0 414 L25.0 417 L29.0 420 L26.9 423 L28.1 426 L24.0 429 L27.7 432 L22.5 435 L24.8 438 L27.0 441 L26.7 444 L23.4 447 L23.3 450 L22.9 453 L18.2 456 L20.9 459 L21.4 462 L19.3 465 L17.4 468 L18.4 471 L15.2 474 L17.6 477 L16.0 480 L15.8 483 L14.0 486 L16.9 489 L13.3 492 L18.2 495 L15.6 498 L14.9 501 V502 H-2Z"/></defs>
      <use href="#paper-cut" fill="var(--paper-edge)"/>
      <use href="#paper-cut" fill="var(--stage)" transform="translate(-6 0)"/>
    </svg>
    <div class="copy" aria-live="polite" aria-atomic="true">
      <div class="feature-label">
        <span><svg viewBox="0 0 24 20" width="23" height="20" fill="none" stroke="currentColor" stroke-width="2.3" aria-hidden="true"><path d="M2 8v4m4-8v12m4-15v18m4-14v10m4-12v14m4-10v6"/></svg>专题选读</span>
        {{spot.tag}}
      </div>
      <h1 :key="spot.id"><template v-if="spot.id==='spring'">三次奏响<em>《春日影》<svg viewBox="0 0 245 14" preserveAspectRatio="none" aria-hidden="true"><path d="M2 11Q50 3 170 2Q219 2 243 7C174 4 80 8 32 13L51 9L3 14Z" fill="currentColor"/></svg></em></template><template v-else>{{spot.title}}</template></h1>
      <p>{{spot.intro}}</p>
      <div class="feature-actions">
        <a :href="spot.url" class="btn">{{spot.btn}}<ArrowRight :size="17" aria-hidden="true"/></a>
        <a class="listen-link" :href="routeTo('music',{q:spot.song})"><Headphones :size="18" aria-hidden="true"/>去曲库听歌</a>
      </div>
    </div>
    <div class="feature-switch" v-if="spots.length>1">
      <button aria-label="上一个专题" @click="turn(-1)"><ArrowLeft :size="17"/></button>
      <button aria-label="下一个专题" @click="turn(1)"><ArrowRight :size="17"/></button>
      <span class="track-no" aria-hidden="true">{{number(selected+1)}}</span>
      <div class="feature-marks">
        <button v-for="(s,i) in spots" :key="s.id" :aria-label="'切换至'+s.title" :aria-pressed="i===selected" @click="selected=i"></button>
      </div>
      <span class="track-no" aria-hidden="true">{{number(spots.length)}}</span>
    </div>
  </div>
</section>

<section class="shelf" aria-labelledby="shelf-title">
  <div class="shelf-top">
    <h2 id="shelf-title">作品索引</h2>
    <div class="collection-notes">
      <a v-if="writingGuide" class="writing-entry" :href="writingGuide" aria-label="少女乐队写作总导航"><PencilLine :size="14"/>写作总导航</a>
      <a v-for="c in dirs.filter(c=>c.reference)" :class="{'narrow-grid-link':c.cover}" :key="c.folder" :href="routeTo('works',{folder:c.folder})">{{c.title}}<ArrowUpRight :size="14"/></a>
    </div>
  </div>
  <div class="cardgrid">
    <a v-for="c in dirs.filter(c=>!c.reference||c.cover)" class="tape" :class="{'reference-tile':c.reference}" :href="routeTo('works',{folder:c.folder})" :key="c.folder">
      <div v-if="c.cover" :class="['jacket',c.cover.slug]"><img :src="c.cover.image" alt="" width="480" height="300" :style="{objectPosition:c.cover.focus}"/></div>
      <div class="spine"><strong>{{c.title}}</strong><span>{{c.n}} 篇</span></div>
    </a>
  </div>
</section>

<div class="home-bottom">
  <section class="home-reading">
    <div class="title-row"><h2>阅读专题</h2><a href="#/works" class="more">全部 {{lib.documents.length}} 篇资料 <ArrowRight :size="15"/></a></div>
    <div class="lines">
      <a v-for="(p,i) in picks" :href="p.url" :key="p.path"><b class="pick-index" aria-hidden="true">{{number(i+1)}}</b><span>{{p.title}}</span><small>{{p.group}}</small><ArrowUpRight :size="16"/></a>
    </div>
  </section>
  <section class="home-shortcuts">
    <div class="title-row"><h2>常用入口</h2></div>
    <div class="lines">
      <a class="media-entry" href="#/music" aria-label="曲库 官方试听、MV 与播放入口"><Disc3/><span>曲库</span><small>试听、MV 与现场</small><ArrowRight :size="16"/></a>
      <a class="media-entry" href="#/people" aria-label="人物图鉴 人物图片、造型与出处"><UsersRound/><span>人物图鉴</span><small>{{people.length}} 位人物</small><ArrowRight :size="16"/></a>
      <a href="#/timeline"><Route/><span>剧情时间线</span><small>场景与演出</small><ArrowRight :size="16"/></a>
      <a href="#/graph"><Network/><span>人物关系</span><small>互动与共同场景</small><ArrowRight :size="16"/></a>
      <a href="#/sources"><BookOpen/><span>资料来源</span><small>原文与引用</small><ArrowRight :size="16"/></a>
      <a href="#/context"><TextSearch/><span>创作检索</span><small>限定人物和剧情进度</small><ArrowRight :size="16"/></a>
    </div>
  </section>
  <section class="home-history" v-if="history.length || cleared.length">
    <div class="title-row"><h2>最近阅读</h2><button v-if="history.length" ref="clearButton" @click="clear" class="more">清空记录 <X :size="14"/></button></div>
    <div v-if="cleared.length" class="undo-row" role="status">阅读记录已清空<button class="more" ref="undoButton" @click="undo"><Undo2 :size="16"/>撤销</button></div>
    <div v-else class="lines"><a v-for="r in history.slice(0,4)" :href="docLink(r.id,r.anchor)" :key="r.id"><span class="ellipsis">{{by(r.id).title}}</span><small>{{folderName(by(r.id).folder)}}</small></a></div>
  </section>
</div>
</template>
