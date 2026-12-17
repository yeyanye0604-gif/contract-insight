<template>
  <div class="brand-mark" :class="[`is-${variant}`, { 'is-compact': compact }]">
    <div class="brand-mark__seal" aria-hidden="true">
      <svg viewBox="0 0 48 48" fill="none">
        <path
          d="M13 7.5h16.2L38 16.3v22.2a2.8 2.8 0 0 1-2.8 2.8H13a2.8 2.8 0 0 1-2.8-2.8V10.3A2.8 2.8 0 0 1 13 7.5Z"
          stroke="currentColor"
          stroke-width="1.7"
        />
        <path d="M29 7.8v9.3h9.2" stroke="currentColor" stroke-width="1.7" />
        <circle cx="24" cy="27.2" r="6.4" stroke="var(--brand-accent, #c49555)" stroke-width="1.6" />
        <path
          d="m28.7 32 4.2 4.2"
          stroke="var(--brand-accent, #c49555)"
          stroke-width="1.8"
          stroke-linecap="round"
        />
        <path d="M18.5 20.2h7.4M18.5 37h7.4" stroke="currentColor" stroke-width="1.1" opacity=".45" />
      </svg>
    </div>
    <div v-if="!compact" class="brand-mark__copy">
      <span class="brand-mark__name">合同慧眼</span>
      <span class="brand-mark__en">CONTRACT INSIGHT</span>
    </div>
  </div>
</template>

<script setup>
defineProps({
  variant: {
    type: String,
    default: 'dark',
  },
  compact: {
    type: Boolean,
    default: false,
  },
})
</script>

<style scoped>
.brand-mark {
  --brand-fg: var(--ink);
  --brand-accent: var(--gold);
  display: inline-flex;
  align-items: center;
  gap: 12px;
  color: var(--brand-fg);
}

.brand-mark.is-light {
  --brand-fg: #f5f0e4;
  --brand-accent: #d2ab6d;
}

.brand-mark__seal {
  display: grid;
  width: 42px;
  height: 42px;
  flex: 0 0 42px;
  place-items: center;
  border: 1px solid rgba(196, 149, 85, 0.45);
  border-radius: 12px;
  background: rgba(196, 149, 85, 0.08);
}

.brand-mark.is-light .brand-mark__seal {
  border-color: rgba(210, 171, 109, 0.34);
  background: rgba(255, 255, 255, 0.045);
}

.brand-mark__seal svg {
  width: 30px;
  height: 30px;
}

.brand-mark__copy {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.brand-mark__name {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  letter-spacing: 0.08em;
  line-height: 1.25;
}

.brand-mark__en {
  color: var(--brand-accent);
  font-size: 8px;
  font-weight: 700;
  letter-spacing: 0.23em;
  line-height: 1.4;
}

.is-compact .brand-mark__seal {
  width: 38px;
  height: 38px;
  flex-basis: 38px;
}
</style>
