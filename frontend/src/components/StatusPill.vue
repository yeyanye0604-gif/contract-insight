<template>
  <span class="status-pill" :class="status">
    {{ statusText }}
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  status: {
    type: String,
    default: 'queued',
  },
  stage: {
    type: String,
    default: '',
  },
})

const statusText = computed(() => {
  if (props.status === 'queued') return '排队中'
  if (props.status === 'running') return props.stage || '审查中'
  if (props.status === 'completed') {
    return props.stage?.includes('报告生成失败') ? '已完成' : '已完成'
  }
  if (props.status === 'failed') return '审查失败'
  return '未知状态'
})
</script>
