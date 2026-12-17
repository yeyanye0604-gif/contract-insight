<template>
  <div class="empty-state">
    <div class="empty-state__visual" aria-hidden="true">
      <svg viewBox="0 0 120 112" fill="none">
        <path
          d="M32 14h41l19 19v55a7 7 0 0 1-7 7H32a7 7 0 0 1-7-7V21a7 7 0 0 1 7-7Z"
          fill="#FBF8F0"
          stroke="#D9D0BF"
          stroke-width="1.6"
        />
        <path d="M73 14v20h19" fill="#F2EAD9" stroke="#D9D0BF" stroke-width="1.6" />
        <path d="M41 46h33M41 56h27M41 66h19" stroke="#C8BFAD" stroke-width="2" stroke-linecap="round" />
        <circle cx="78" cy="75" r="17" fill="#123B32" stroke="#F9F5EA" stroke-width="4" />
        <circle cx="78" cy="75" r="8" stroke="#D2AB6D" stroke-width="2" />
        <path d="m84 81 7 7" stroke="#D2AB6D" stroke-width="2.4" stroke-linecap="round" />
        <path d="M14 89c7 4 14 6 22 7" stroke="#DED5C4" stroke-width="1.4" stroke-linecap="round" />
        <path d="M101 28c5 3 8 7 10 12" stroke="#DED5C4" stroke-width="1.4" stroke-linecap="round" />
      </svg>
    </div>
    <h3>{{ title }}</h3>
    <p v-if="description">{{ description }}</p>
    <div v-if="$slots.default" class="empty-state__action">
      <slot />
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: {
    type: String,
    default: '这里还没有内容',
  },
  description: {
    type: String,
    default: '',
  },
})
</script>

<style scoped>
.empty-state {
  display: flex;
  align-items: center;
  flex-direction: column;
  justify-content: center;
  padding: 54px 24px;
  text-align: center;
}

.empty-state__visual {
  width: 106px;
  margin-bottom: 16px;
}

.empty-state__visual svg {
  width: 100%;
  height: auto;
}

h3 {
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 600;
}

p {
  max-width: 400px;
  margin-top: 7px;
  color: var(--ink-muted);
  font-size: 12.5px;
  line-height: 1.75;
}

.empty-state__action {
  margin-top: 18px;
}
</style>
