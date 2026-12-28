<script setup>
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
defineProps({ page: Number, pages: Number, label: String })
const emit = defineEmits(['page'])
</script>

<template>
  <div v-if="pages > 1" class="pages media-pages" :aria-label="label" role="group">
    <button :disabled="page === 1" @click="emit('page', page - 1)"><ChevronLeft :size="17"/>上一页</button>
    <span class="count">第 {{page}} / {{pages}} 页</span>
    <button :disabled="page === pages" @click="emit('page', page + 1)">下一页<ChevronRight :size="17"/></button>
  </div>
</template>
