<template>
  <div class="file-glyph" :class="`is-${normalizedType}`" aria-hidden="true">
    <svg viewBox="0 0 34 40" fill="none">
      <path
        d="M4 4.8A3.8 3.8 0 0 1 7.8 1h13.8L31 10.6v24.6A3.8 3.8 0 0 1 27.2 39H7.8A3.8 3.8 0 0 1 4 35.2V4.8Z"
        fill="currentColor"
        opacity=".12"
      />
      <path
        d="M4 4.8A3.8 3.8 0 0 1 7.8 1h13.8L31 10.6v24.6A3.8 3.8 0 0 1 27.2 39H7.8A3.8 3.8 0 0 1 4 35.2V4.8Z"
        stroke="currentColor"
        stroke-width="1.5"
      />
      <path d="M21.4 1.4v9h9" stroke="currentColor" stroke-width="1.5" />
      <path d="M10 17h14M10 22h10" stroke="currentColor" stroke-width="1.2" opacity=".5" />
    </svg>
    <span>{{ normalizedType.toUpperCase() }}</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  type: {
    type: String,
    default: 'docx',
  },
})

const normalizedType = computed(() => {
  const value = (props.type || '').toLowerCase().replace('.', '')
  return value === 'pdf' ? 'pdf' : 'docx'
})
</script>

<style scoped>
.file-glyph {
  display: flex;
  width: 48px;
  height: 56px;
  flex: 0 0 48px;
  align-items: center;
  flex-direction: column;
  justify-content: center;
  border: 1px solid currentColor;
  border-radius: 9px;
  background: var(--surface);
}

.file-glyph svg {
  width: 26px;
  height: 31px;
}

.file-glyph span {
  margin-top: 3px;
  font-family: var(--font-mono);
  font-size: 7px;
  font-weight: 700;
  letter-spacing: 0.08em;
}

.file-glyph.is-pdf {
  border-color: #e7c8c3;
  color: #a94b42;
  background: #fcf5f3;
}

.file-glyph.is-docx {
  border-color: #c8d8de;
  color: #3f6e83;
  background: #f5f9fb;
}
</style>
