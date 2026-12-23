<script setup lang="ts">
import type { Category } from '../api'

const colors: Record<Category, string> = { น้ำจืด: '#4f8a5b', ทะเล: '#2f7fa8', สวยงาม: '#e06a3b' }
defineProps<{ category: Category }>()
</script>

<template>
  <svg viewBox="0 0 200 120" role="img" :aria-label="`ภาพปลา${category}`">
    <path d="M30 60Q70 12 130 40L175 20Q160 60 175 100L130 80Q70 108 30 60Z" :fill="colors[category]" />
    <path d="M85 34Q105 8 122 37M80 86Q95 108 115 85" :fill="colors[category]" />
    <circle cx="60" cy="52" r="7" fill="#fff" />
    <circle cx="58" cy="52" r="3.5" fill="#07324a" />
    <path d="M82 45Q94 60 82 76" fill="none" stroke="#fff" stroke-width="3" />
  </svg>
</template>
