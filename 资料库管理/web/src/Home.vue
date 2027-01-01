<script setup>
import { ref, computed, nextTick } from 'vue'
import { ArrowUpRight, ArrowRight, ArrowLeft, Headphones, Disc3, UsersRound, PencilLine, X, Network, BookOpen, TextSearch, Route, Undo2, CircleAlert } from 'lucide-vue-next'
import { lib, by, people, collections, btrFolder, routeTo, pathLink, docLink, recent, save, folderName, writingPaths } from './library'
import { covers } from './covers'
import { getWorkThemeByFolder } from './charThemes'
import tomori from './covers/tomori.jpg'
import azusa from './covers/azusa.jpg'
import nina from './covers/nina.jpg'
import hitori from './covers/hitori.jpg'

const WORK_COLOR_VARS = {
  KON: 'var(--work-kon)',
  MyGO: 'var(--work-mygo)',
  AveMujica: 'var(--work-avemujica)',
  GBC: 'var(--work-gbc)',
  BTR: 'var(--work-btr)',
  BD: 'var(--work-bd)'
}
const workKey = folder => getWorkThemeByFolder(folder).key
const workAccent = folder => WORK_COLOR_VARS[workKey(folder)] || 'var(--accent)'

const selected = ref(0)
const spots = computed(() => [
  {
    id: 'spring', image: tomori, alt: '高松灯与 MyGO!!!!! 在舞台上演出',
    title: '三次奏响《春日影》', tag: 'MyGO!!!!! × Ave Mujica',
    intro: '同一段前奏响起，祥子却站在了观众席。\n从 CRYCHIC 初演，读到五个人在 RiNG 重聚。',
    btn: '查看演出时间线', url: routeTo('timeline', { songs: 'BD-SONG-0001', person: 'BD-CHAR-0001', order: 'story' }), song: '春日影'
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
const deepTopics = computed(() => [
  {
    stage: 'P10', label: '人物', tone: 'primary',
    title: '24 位核心人物深读',
    stat: '4 作品 24 位主角的关键选择与相处',
    colorVar: 'var(--work-mygo)',
    url: pathLink('00_跨作品关联/乐队写作资料/00_乐队写作总导航.md', 'character-studies')
  },
  {
    stage: 'P11', label: '关系', tone: 'secondary',
    title: '54 组核心双人关系',
    stat: '团内 46 组与跨团 8 组关系演变',
    colorVar: 'var(--work-avemujica)',
    url: pathLink('00_跨作品关联/乐队写作资料/00_乐队写作总导航.md', 'pair-studies')
  },
  {
    stage: 'P12', label: '考据', tone: 'secondary',
    title: '两季动画深度考据',
    stat: '26 话 24 条伏笔回收与信息差台账',
    colorVar: 'var(--work-bd)',
    url: pathLink('BanG Dream!/08_伏笔与剧情考据/01_伏笔回收台账.md', 'p12-foreshadow-ledger')
  },
  {
    stage: 'P13', label: '漫画', tone: 'warn',
    title: '原作漫画与官方外传',
    stat: '独立漫画轨与外传资料边界整理',
    colorVar: 'var(--work-btr)',
    url: pathLink('00_跨作品关联/乐队写作资料/00_乐队写作总导航.md', 'manga-studies')
  },
  {
    stage: 'P14', label: '器乐', tone: 'secondary',
    title: '25 件代表乐器与曲目',
    stat: '编制设备、演奏分析与制作访谈',
    colorVar: 'var(--work-kon)',
    url: pathLink('00_跨作品关联/乐队写作资料/00_乐队写作总导航.md', 'music-studies')
  },
  {
    stage: 'P15', label: '实景', tone: 'primary',
    title: '日本现实参考资料',
    stat: '33 条一手与 49 条二手现实制度/场馆',
    colorVar: 'var(--work-gbc)',
    url: pathLink('00_跨作品关联/乐队写作资料/00_乐队写作总导航.md', 'realworld-studies')
  }
].filter(t => t.url))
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
    <a v-for="c in dirs.filter(c=>!c.reference||c.cover)"
      class="tape"
      :class="['work-'+workKey(c.folder), {'reference-tile':c.reference}]"
      :style="{'--tape-accent': workAccent(c.folder)}"
      :href="routeTo('works',{folder:c.folder})"
      :key="c.folder">
      <div v-if="c.cover" :class="['jacket',c.cover.slug]"><img :src="c.cover.image" alt="" width="480" height="300" :style="{objectPosition:c.cover.focus}"/></div>
      <div class="spine"><strong>{{c.title}}</strong><span>{{c.n}} 篇</span></div>
    </a>
  </div>
</section>

<section v-if="deepTopics.length" class="topics-section" aria-labelledby="topics-title">
  <div class="topics-head">
    <div class="topics-title-group">
      <h2 id="topics-title">深度专题</h2>
      <span class="topics-eyebrow">P10–P15</span>
    </div>
    <a v-if="writingGuide" :href="writingGuide" class="more">写作总导航 <ArrowRight :size="15" aria-hidden="true"/></a>
  </div>
  <div class="topics-grid">
    <a v-for="t in deepTopics" :key="t.stage" class="topic-card" :href="t.url" :style="{'--topic-accent': t.colorVar}">
      <div class="topic-card-top">
        <span class="topic-stage" :class="'is-'+t.tone">{{t.stage}} · {{t.label}}</span>
        <ArrowUpRight class="topic-arrow" :size="16" aria-hidden="true"/>
      </div>
      <strong>{{t.title}}</strong>
      <p>{{t.stat}}</p>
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
      <a href="#/issues"><CircleAlert/><span>疑点清单</span><small>待核分歧与边界</small><ArrowRight :size="16"/></a>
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
