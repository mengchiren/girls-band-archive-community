<script setup>
import {by,label} from './library'
defineProps({ids:Array})
</script>
<template><span class="proof proof-refs">
  <a v-for="(id,i) in ids" :href="by(id)?.link" :key="id" :title="by(id)?.cue||by(id)?.locator" :aria-label="'出处 '+(i+1)+' '+(by(id)?.cue||id)">[{{i+1}}]</a>
</span></template>
