<template>
  <article
    :id="`risk-${risk.id}`"
    class="risk-item"
    :class="[`risk-item--${levelClass}`, { 'is-open': expanded }]"
  >
    <button
      type="button"
      class="risk-item__head"
      :aria-expanded="expanded"
      :aria-controls="`risk-body-${risk.id}`"
      @click="$emit('toggle')"
    >
      <span class="risk-item__index">{{ String(index).padStart(2, '0') }}</span>
      <span class="risk-item__title-wrap">
        <span class="risk-item__title-line">
          <h3>{{ risk.title }}</h3>
          <RiskBadge :level="risk.severity" />
        </span>
        <span class="risk-item__meta">
          <span class="source-tag" :class="{ both: isBoth }">{{ risk.source }}</span>
          <span v-if="conflict" class="conflict-tag">双引擎判断不一致</span>
          <span>{{ risk.category }}</span>
          <i />
          <span>{{ risk.clause_title || '全文' }}</span>
        </span>
      </span>
      <span class="risk-item__chevron">
        <el-icon><ArrowDown /></el-icon>
      </span>
    </button>

    <div v-if="expanded" :id="`risk-body-${risk.id}`" class="risk-item__body">
      <div class="evidence-block">
        <div class="evidence-block__label">
          <span>原文依据</span>
          <span v-if="risk.rule_id" class="evidence-block__rule">{{ risk.rule_id }}</span>
        </div>
        <blockquote>“{{ risk.evidence }}”</blockquote>
      </div>

      <div v-if="conflict" class="conflict-block">
        <div class="conflict-block__head">
          <span class="conflict-block__title">规则引擎与大模型判断不一致</span>
          <span class="conflict-block__compare">
            规则引擎 <RiskBadge :level="conflict.rule_severity" />
            <span class="conflict-block__arrow">→</span>
            大模型 <RiskBadge :level="conflict.llm_severity" />
            <span class="conflict-block__arrow">→</span>
            最终 <RiskBadge :level="conflict.final_severity" />
          </span>
        </div>
        <p>{{ conflict.resolution }}</p>
      </div>

      <div class="risk-copy-grid">
        <div class="risk-copy">
          <span class="risk-copy__label"><i class="risk-copy__dot" />风险说明</span>
          <p>{{ risk.explanation }}</p>
        </div>
        <div class="risk-copy risk-copy--suggestion">
          <span class="risk-copy__label"><i class="risk-copy__dot" />修改建议</span>
          <p>{{ risk.suggestion }}</p>
        </div>
      </div>

      <div v-if="risk.legal_basis" class="legal-basis">
        <el-icon><Reading /></el-icon>
        <span>参考依据</span>
        <p>{{ risk.legal_basis }}</p>
      </div>

      <div class="risk-item__foot">
        <span class="confidence">
          <span>模型置信度</span>
          <span class="confidence__track">
            <span :style="{ width: `${Math.round(risk.confidence * 100)}%` }" />
          </span>
          <strong>{{ Math.round(risk.confidence * 100) }}%</strong>
        </span>
        <span class="risk-item__location">
          <el-icon><Position /></el-icon>
          {{ risk.clause_title || '合同全文' }}
        </span>
      </div>
    </div>
  </article>
</template>

<script setup>
import { computed } from 'vue'
import { ArrowDown, Position, Reading } from '@element-plus/icons-vue'

import RiskBadge from '@/components/RiskBadge.vue'

const props = defineProps({
  risk: {
    type: Object,
    required: true,
  },
  index: {
    type: Number,
    required: true,
  },
  expanded: {
    type: Boolean,
    default: false,
  },
  conflict: {
    type: Object,
    default: null,
  },
})

defineEmits(['toggle'])

const isBoth = computed(() => (props.risk.source || '').includes('+'))
const levelClass = computed(() => {
  if (props.risk.severity === '高风险') return 'high'
  if (props.risk.severity === '中风险') return 'medium'
  return 'low'
})
</script>

<style scoped>
.risk-item {
  position: relative;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
  transition: border-color 0.18s ease, box-shadow 0.18s ease;
}

.risk-item:hover {
  border-color: #d8cebb;
}

.risk-item.is-open {
  border-color: #d7cebc;
  box-shadow: 0 8px 24px rgba(31, 46, 39, 0.05);
}

.risk-item::before {
  position: absolute;
  top: 18px;
  bottom: 18px;
  left: 0;
  width: 2px;
  border-radius: 2px;
  content: "";
}

.risk-item--high::before {
  background: var(--danger);
}

.risk-item--medium::before {
  background: var(--amber);
}

.risk-item--low::before {
  background: var(--success);
}

.risk-item__head {
  display: flex;
  width: 100%;
  align-items: center;
  gap: 12px;
  padding: 15px 16px 15px 18px;
  border: 0;
  background: transparent;
  cursor: pointer;
  text-align: left;
}

.risk-item__index {
  align-self: flex-start;
  margin-top: 2px;
  color: #bbb4a6;
  font-family: var(--font-mono);
  font-size: 8.5px;
  letter-spacing: 0.05em;
}

.risk-item__title-wrap {
  min-width: 0;
  flex: 1;
}

.risk-item__title-line {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.risk-item__title-line h3 {
  overflow: hidden;
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 600;
  letter-spacing: -0.01em;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.risk-item__meta {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-top: 5px;
  overflow: hidden;
  color: #9ca19a;
  font-size: 8.5px;
  white-space: nowrap;
}

.risk-item__meta i {
  width: 2px;
  height: 2px;
  border-radius: 50%;
  background: #c4bdb0;
}

.risk-item__meta .source-tag {
  font-size: 8px;
  min-height: 18px;
  padding: 0 5px;
}

.conflict-tag {
  display: inline-flex;
  align-items: center;
  min-height: 18px;
  padding: 0 5px;
  border: 1px solid #ecd4b9;
  border-radius: 5px;
  background: #fcf4e8;
  color: #a06a2c;
  font-size: 8px;
  font-weight: 550;
}

.conflict-block {
  margin-bottom: 12px;
  padding: 11px 13px;
  border: 1px solid #ecd7be;
  border-radius: 8px;
  background: #fdf8ef;
}

.conflict-block__head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
}

.conflict-block__title {
  color: #8c5c25;
  font-size: 8.5px;
  font-weight: 600;
  letter-spacing: 0.03em;
}

.conflict-block__compare {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
  color: #95866f;
  font-size: 8px;
}

.conflict-block__compare :deep(.risk-badge) {
  min-height: 18px;
  padding: 1px 6px;
  font-size: 8px;
}

.conflict-block__arrow {
  color: #b7a486;
}

.conflict-block p {
  margin-top: 7px;
  color: #7d6d58;
  font-size: 8.5px;
  line-height: 1.75;
}

.risk-item__chevron {
  display: grid;
  width: 25px;
  height: 25px;
  flex: 0 0 25px;
  place-items: center;
  border: 1px solid var(--line);
  border-radius: 50%;
  background: var(--surface-soft);
  color: #9a9d96;
  font-size: 10px;
  transition: transform 0.2s ease, background 0.2s ease;
}

.is-open .risk-item__chevron {
  background: #f2eee4;
  transform: rotate(180deg);
}

.risk-item__body {
  padding: 0 18px 16px 41px;
  animation: reveal-body 0.24s ease both;
}

@keyframes reveal-body {
  from {
    opacity: 0;
    transform: translateY(-3px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.evidence-block {
  margin-bottom: 14px;
  padding: 13px 15px;
  border: 1px solid #ebe2d2;
  border-radius: 8px;
  background:
    linear-gradient(90deg, rgba(196, 149, 85, 0.06), transparent 40%),
    #fbf8f1;
}

.evidence-block__label {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 5px;
  color: var(--gold-deep);
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 0.08em;
}

.evidence-block__rule {
  color: #b3a993;
  font-family: var(--font-mono);
  font-size: 7px;
  font-weight: 400;
}

.evidence-block blockquote {
  margin: 0;
  color: #52605a;
  font-family: var(--font-serif);
  font-size: 11.5px;
  line-height: 1.85;
}

.risk-copy-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 13px;
}

.risk-copy {
  padding: 11px 13px;
  border: 1px solid #f0ebe1;
  border-radius: 8px;
  background: #fdfbf6;
}

.risk-copy--suggestion {
  border-color: #e0ebe4;
  background: #f6faf7;
}

.risk-copy__label {
  display: flex;
  align-items: center;
  gap: 5px;
  color: #7f8982;
  font-size: 8.5px;
  font-weight: 600;
  letter-spacing: 0.03em;
}

.risk-copy__dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #b4aa97;
}

.risk-copy--suggestion .risk-copy__dot {
  background: #5d9173;
}

.risk-copy p {
  margin-top: 5px;
  color: #59665f;
  font-size: 9.5px;
  line-height: 1.8;
  white-space: pre-line;
}

.legal-basis {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin-top: 10px;
  color: #989f98;
  font-size: 8.5px;
  line-height: 1.65;
}

.legal-basis :deep(.el-icon) {
  flex: 0 0 auto;
  margin-top: 1px;
  color: #b3a78f;
}

.legal-basis > span {
  flex: 0 0 auto;
  color: #aaa99f;
}

.legal-basis p {
  color: #8d968f;
}

.risk-item__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px dashed #eee8dc;
}

.confidence {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #a4a69f;
  font-size: 7.5px;
}

.confidence__track {
  width: 52px;
  height: 3px;
  overflow: hidden;
  border-radius: 99px;
  background: #eee8dd;
}

.confidence__track span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: #a9a18f;
}

.confidence strong {
  color: #8d958e;
  font-family: var(--font-mono);
  font-size: 7.5px;
  font-weight: 400;
}

.risk-item__location {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #a4a69f;
  font-size: 7.5px;
}

@media (max-width: 680px) {
  .risk-item__head {
    align-items: flex-start;
    gap: 7px;
    padding: 13px 11px 13px 13px;
  }

  .risk-item__index {
    display: none;
  }

  .risk-item__title-line {
    align-items: flex-start;
    flex-direction: column;
    gap: 4px;
  }

  .risk-item__title-line h3 {
    white-space: normal;
  }

  .risk-item__meta {
    flex-wrap: wrap;
    gap: 5px;
    white-space: normal;
  }

  .risk-item__chevron {
    margin-top: 1px;
  }

  .risk-item__body {
    padding: 0 12px 13px;
  }

  .risk-copy-grid {
    grid-template-columns: 1fr;
  }

  .evidence-block {
    padding: 11px 12px;
  }

  .evidence-block blockquote {
    font-size: 10.5px;
  }

  .risk-item__foot {
    align-items: flex-start;
    flex-direction: column;
    gap: 7px;
  }
}
</style>
