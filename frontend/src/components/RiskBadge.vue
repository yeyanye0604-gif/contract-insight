<template>
  <span class="risk-badge" :class="riskClass(level)">
    {{ label || level || '待评估' }}
  </span>
</template>

<script setup>
import { riskClass } from '@/utils/format'

defineProps({
  level: {
    type: String,
    default: '',
  },
  label: {
    type: String,
    default: '',
  },
})
</script>
