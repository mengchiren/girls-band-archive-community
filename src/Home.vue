<script setup>
import {ref,computed} from 'vue'
import {ArrowRight,Headphones,ArrowLeft} from 'lucide-vue-next'
import Album from './Album.vue'
import {lib,routeTo,people} from './library'
import {songs} from './store'
const i=ref(0)
const picks=[
 ['haruhikage','MyGO!!!!! × Ave Mujica','三次奏响《春日影》','同一段前奏响起，祥子却站在了观众席。','春日影','#162a4e','#38e1da','#2659bb'],
 ['keion','放课后茶时','写给梓的歌','毕业前，四位前辈一起准备了一份礼物。','天使にふれたよ','#44291e','#ffe48e','#bc5a35'],
 ['gbc','哭泣少女乐队','川崎站前的相遇','仁菜听见《空の箱》时，桃香正站在街头。','空の箱','#48162a','#ffb79a','#b73953'],
 ['btr','孤独摇滚！','从房间到 STARRY','第一次正式演出，台风打乱了四个人的计划。','あのバンド','#442044','#ffda64','#d05089']
]
const a=computed(()=>picks[i.value])
const names={BD:'BanG Dream!',KON:'轻音少女',GBC:'哭泣少女乐队',BTR:'孤独摇滚！'}
</script>
<template>
<section class="feature vinyl" :style="{'--stage':a[5],'--dark':a[5],'--label':a[6],'--cover':a[7]}">
  <div class="copy"><div class="feature-label"><span>社区版</span>{{a[1]}}</div>
  <h1>{{a[2]}}</h1><p>{{a[3]}}</p>
  <div class="feature-actions"><a class="btn" :href="routeTo('timeline',{q:a[4],world:['BD','KON','GBC','BTR'][i],order:'story'})">查看演出时间线 <ArrowRight :size="16"/></a>
  <a class="listen-link" :href="routeTo('music',{q:a[4]})"><Headphones :size="16"/>查看曲目版本</a></div></div>
  <Album :art="a[0]" :position="i+1"/>
  <div class="feature-switch"><button aria-label="上一个专题" @click="i=(i+3)%4"><ArrowLeft :size="18"/></button>
  <div class="feature-marks"><button v-for="(p,n) in picks" :key="n" :aria-label="p[2]" :aria-pressed="i===n" @click="i=n"></button></div>
  <button aria-label="下一个专题" @click="i=(i+1)%4"><ArrowRight :size="18"/></button></div>
</section>
<div class="shelf-top shelf"><h2>作品索引</h2><a class="more" href="#/works?guide=1">怎么按进度查人物？ ↗</a></div>
<div class="worlds"><a v-for="(w,k) in names" :key="k" :href="routeTo('works',{world:k})">
<strong>{{w}} ↗</strong><small>{{people.filter(p=>p.id.startsWith(k+'-')).length}} 位人物　{{songs.filter(t=>t.world===k).length}} 个录音与演出版本</small></a></div>
<div class="home-bottom"><section><div class="title-row"><h2>从一个场景读起</h2><small>{{lib.events.length}} 个场景</small></div>
<div class="lines"><a href="#/context?person=BD-CHAR-0005&unit=BD-UNIT-0001&at=BD-EVT-0001">演奏《春日影》时，爽世看到了什么？</a>
<a href="#/context?person=BTR-CHAR-0002&unit=BTR-UNIT-0008&at=BTR-EVT-0042">第 8 话店外，虹夏知道了什么？</a>
<a href="#/graph?person=BD-CHAR-0001">谁和祥子有过直接互动？</a></div></section>
<section><div class="title-row"><h2>资料室</h2></div><div class="lines">
<a href="#/people"><span>人物索引</span>{{people.length}} 人</a><a href="#/music"><span>曲库</span>{{songs.length}} 个版本</a>
<a href="#/sources">核对出处与提交纠错 ↗</a></div></section></div>
</template>
