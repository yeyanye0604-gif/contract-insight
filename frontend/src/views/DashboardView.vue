<template>
  <div class="page-shell dashboard">
    <div v-if="loading" class="dashboard-skeleton">
      <el-skeleton animated :rows="3" />
      <div class="skeleton-grid">
        <el-skeleton animated :rows="4" />
        <el-skeleton animated :rows="4" />
      </div>
    </div>

    <template v-else>
      <section class="hero fade-up">
        <div class="hero__copy">
          <div class="hero__kicker">
            <span class="hero__dot" />
            {{ dateLabel }}
          </div>
          <h1>{{ greetingText }}，{{ auth.displayName }}。</h1>
          <p>
            把复杂的条款交给双引擎，把判断留给你自己。<br class="hero__br" />
            今天也来看清每一处风险。
          </p>
          <div class="hero__actions">
            <router-link to="/reviews/new" class="hero-cta">
              开始一次合同审查
              <el-icon><ArrowRight /></el-icon>
            </router-link>
            <router-link to="/reviews" class="hero-link">
              查看审查记录
              <span>→</span>
            </router-link>
          </div>
        </div>

        <div class="hero__visual" aria-hidden="true">
          <div class="hero-orbit hero-orbit--outer" />
          <div class="hero-orbit hero-orbit--inner" />
          <div class="hero-orbit hero-orbit--ticks" />
          <div class="hero-score">
            <span class="hero-score__label">RISKS FOUND</span>
            <strong>{{ totalRiskItems }}</strong>
            <span class="hero-score__caption">已识别风险项</span>
          </div>
          <div class="hero-chip hero-chip--top">
            <span class="hero-chip__label">高风险</span>
            <strong>{{ dashboard?.risk_distribution?.[0]?.value || 0 }}</strong>
          </div>
          <div class="hero-chip hero-chip--bottom">
            <span class="hero-chip__label">待处理</span>
            <strong>{{ dashboard?.stats?.pending_reviews || 0 }}</strong>
          </div>
          <span class="hero-coordinate hero-coordinate--a">34° 12' N</span>
          <span class="hero-coordinate hero-coordinate--b">CI / 2026</span>
        </div>
      </section>

      <div v-if="dashboard?.demo_mode" class="demo-notice fade-up">
        <span class="demo-notice__icon"><el-icon><InfoFilled /></el-icon></span>
        <p>
          当前大模型为<strong>离线演示模式</strong>，无需 API 密钥即可体验完整流程。部署时配置
          <code>LLM_PROVIDER=openai</code> 与模型密钥即可启用真实语义审查。
        </p>
        <span class="demo-notice__tag">DEMO</span>
      </div>

      <section class="stats-grid">
        <article
          v-for="(stat, index) in statCards"
          :key="stat.label"
          class="stat-card fade-up"
          :class="[`fade-up-delay-${Math.min(index, 3)}`, { 'stat-card--alert': stat.alert }]"
        >
          <div class="stat-card__top">
            <span class="stat-card__index">{{ String(index + 1).padStart(2, '0') }}</span>
            <span class="stat-card__icon"><el-icon><component :is="stat.icon" /></el-icon></span>
          </div>
          <div class="stat-card__value">
            {{ formatNumber(stat.value) }}<small v-if="stat.suffix">{{ stat.suffix }}</small>
          </div>
          <div class="stat-card__label">{{ stat.label }}</div>
          <div class="stat-card__foot">
            <span>{{ stat.note }}</span>
            <span v-if="stat.trend" class="stat-card__trend">{{ stat.trend }}</span>
          </div>
        </article>
      </section>

      <section class="dashboard-grid">
        <div class="recent-panel paper-card fade-up fade-up-delay-1">
          <div class="panel-head">
            <div>
              <span class="eyebrow">Recent reviews</span>
              <h2>最近审查</h2>
            </div>
            <router-link to="/reviews" class="panel-link">
              全部记录 <el-icon><ArrowRight /></el-icon>
            </router-link>
          </div>

          <div v-if="recentReviews.length" class="recent-list">
            <router-link
              v-for="review in recentReviews"
              :key="review.id"
              :to="`/reviews/${review.id}`"
              class="recent-row"
            >
              <FileGlyph :type="review.contract.file_type" class="recent-row__glyph" />
              <div class="recent-row__main">
                <div class="recent-row__title-line">
                  <h3>{{ review.contract.title }}</h3>
                  <RiskBadge v-if="review.status === 'completed'" :level="review.overall_risk_level" />
                  <StatusPill v-else :status="review.status" :stage="review.stage" />
                </div>
                <div class="recent-row__meta">
                  <span>{{ review.contract.original_filename }}</span>
                  <i />
                  <span>{{ relativeTime(review.created_at) }}</span>
                  <template v-if="review.status === 'completed'">
                    <i />
                    <span>{{ review.risk_count }} 项风险</span>
                  </template>
                </div>
              </div>
              <div class="recent-row__side">
                <span class="recent-row__score" :class="riskClass(review.overall_risk_level)">
                  {{ review.status === 'completed' ? review.risk_score : '·' }}
                </span>
                <el-icon class="recent-row__arrow"><ArrowRight /></el-icon>
              </div>
            </router-link>
          </div>

          <EmptyState
            v-else
            title="还没有审查记录"
            description="上传第一份合同，规则引擎与大模型会一起帮你把风险找出来。"
          >
            <router-link to="/reviews/new">
              <el-button type="primary">上传合同</el-button>
            </router-link>
          </EmptyState>

          <div v-if="recentReviews.length && recentReviews.length < 4" class="recent-insight">
            <div class="recent-insight__quote">
              <span class="eyebrow">Review perspective</span>
              <p>“合同审查的价值，不只是找出问题，<br />而是让双方在签署前理解同一件事。”</p>
              <span class="recent-insight__source">合同慧眼 · 审查手记</span>
            </div>
            <div class="recent-insight__dimensions">
              <span><i>01</i>责任边界</span>
              <span><i>02</i>付款交付</span>
              <span><i>03</i>争议解决</span>
            </div>
          </div>
        </div>

        <div class="dashboard-side">
          <div class="risk-panel paper-card fade-up fade-up-delay-2">
            <div class="panel-head panel-head--compact">
              <div>
                <span class="eyebrow">Risk profile</span>
                <h2>风险分布</h2>
              </div>
              <span class="risk-panel__total">{{ totalRiskItems }} 项</span>
            </div>
            <div class="risk-chart-wrap">
              <EChart :option="donutOption" height="156px" />
              <div class="risk-chart-center" aria-hidden="true">
                <strong>{{ totalRiskItems }}</strong>
                <span>风险项</span>
              </div>
            </div>
            <div class="risk-legend">
              <div v-for="item in riskLegend" :key="item.name" class="risk-legend__row">
                <span class="risk-legend__dot" :class="item.class" />
                <span>{{ item.name }}</span>
                <strong>{{ item.value }}</strong>
              </div>
            </div>
          </div>

          <div class="engine-panel fade-up fade-up-delay-3">
            <div class="engine-panel__head">
              <span class="eyebrow">Engine status</span>
              <span class="engine-panel__live"><i /> LIVE</span>
            </div>
            <h3>双引擎，交叉验证</h3>
            <p>规则负责稳定初筛，大模型负责语义复核，结果统一整合。</p>
            <div class="engine-panel__rows">
              <div>
                <span>规则引擎</span>
                <strong>{{ dashboard?.engine?.rule || '已启用' }}</strong>
              </div>
              <div>
                <span>大模型</span>
                <strong>{{ dashboard?.engine?.llm || '离线演示' }}</strong>
              </div>
              <div>
                <span>审查数据</span>
                <strong>{{ dashboard?.engine?.database || 'SQLite' }}</strong>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="analytics-grid">
        <div class="analytics-card paper-card fade-up">
          <div class="panel-head">
            <div>
              <span class="eyebrow">Review rhythm</span>
              <h2>近七日审查趋势</h2>
            </div>
            <div class="chart-meta">
              <span>平均风险指数</span>
              <strong>{{ dashboard?.stats?.average_risk_score ?? 0 }}</strong>
            </div>
          </div>
          <EChart :option="trendOption" height="228px" />
        </div>

        <div class="analytics-card paper-card fade-up fade-up-delay-1">
          <div class="panel-head">
            <div>
              <span class="eyebrow">Risk categories</span>
              <h2>风险类型分布</h2>
            </div>
            <span class="panel-caption">TOP {{ categoryItems.length || 0 }}</span>
          </div>
          <div v-if="categoryItems.length" class="category-list">
            <div v-for="item in categoryItems" :key="item.name" class="category-row">
              <div class="category-row__top">
                <span>{{ item.name }}</span>
                <strong>{{ item.value }}</strong>
              </div>
              <div class="category-row__track">
                <span :style="{ width: `${item.percent}%` }" />
              </div>
            </div>
          </div>
          <div v-else class="mini-empty">
            <span class="mini-empty__line" />
            <p>完成审查后，这里会展示最需要关注的风险类型。</p>
          </div>
          <div class="analytics-footnote">
            <el-icon><Lock /></el-icon>
            仅统计当前账户的已完成审查
          </div>
        </div>
      </section>

      <footer class="dashboard-footer">
        <span>合同慧眼 · CONTRACT INSIGHT</span>
        <span>自动审查仅作辅助，重大合同请由专业律师复核。</span>
      </footer>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ArrowRight,
  CircleCheck,
  Document,
  Files,
  InfoFilled,
  Lock,
  Warning,
} from '@element-plus/icons-vue'

import { dashboardApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import EChart from '@/components/EChart.vue'
import EmptyState from '@/components/EmptyState.vue'
import FileGlyph from '@/components/FileGlyph.vue'
import RiskBadge from '@/components/RiskBadge.vue'
import StatusPill from '@/components/StatusPill.vue'
import { useAuthStore } from '@/stores/auth'
import {
  formatNumber,
  greeting,
  relativeTime,
  riskClass,
  todayLabel,
} from '@/utils/format'

const auth = useAuthStore()
const dashboard = ref(null)
const loading = ref(true)

const greetingText = computed(() => greeting())
const dateLabel = computed(() => todayLabel())
const totalRiskItems = computed(
  () =>
    dashboard.value?.risk_distribution?.reduce((sum, item) => sum + (item.value || 0), 0) || 0,
)
const recentReviews = computed(() => dashboard.value?.recent_reviews || [])
const riskLegend = computed(() =>
  (dashboard.value?.risk_distribution || []).map((item) => ({
    ...item,
    class: riskClass(item.name),
  })),
)
const categoryItems = computed(() => {
  const list = dashboard.value?.category_distribution || []
  const max = Math.max(...list.map((item) => item.value), 1)
  return list.map((item) => ({
    ...item,
    percent: Math.max(8, Math.round((item.value / max) * 100)),
  }))
})

const statCards = computed(() => {
  const stats = dashboard.value?.stats || {}
  return [
    {
      label: '合同总数',
      value: stats.contracts || 0,
      note: '已上传并完成解析',
      icon: Files,
    },
    {
      label: '审查次数',
      value: stats.reviews || 0,
      note: '累计发起的审查任务',
      icon: CircleCheck,
    },
    {
      label: '高风险审查',
      value: stats.high_risk_reviews || 0,
      note: '建议优先人工复核',
      icon: Warning,
      alert: (stats.high_risk_reviews || 0) > 0,
    },
    {
      label: '审查报告',
      value: stats.reports || 0,
      note: '可随时下载 Word 报告',
      icon: Document,
    },
  ]
})

const donutOption = computed(() => {
  const data = dashboard.value?.risk_distribution || []
  const total = data.reduce((sum, item) => sum + item.value, 0)
  const colors = {
    高风险: '#b23b34',
    中风险: '#c08a45',
    低风险: '#4c8569',
  }
  return {
    color: data.map((item) => colors[item.name] || '#d4cbb9'),
    tooltip: {
      trigger: 'item',
      confine: true,
      backgroundColor: '#172823',
      borderWidth: 0,
      textStyle: { color: '#f8f3e8', fontSize: 11 },
      formatter: '{b}：{c} 项',
    },
    series: [
      {
        type: 'pie',
        radius: ['67%', '88%'],
        center: ['50%', '50%'],
        avoidLabelOverlap: true,
        padAngle: 2,
        itemStyle: {
          borderRadius: 5,
          borderColor: '#fffdf8',
          borderWidth: 2,
        },
        label: { show: false },
        labelLine: { show: false },
        emphasis: { scale: true, scaleSize: 3 },
        data:
          total > 0
            ? data.map((item) => ({ name: item.name, value: item.value }))
            : [{ name: '暂无风险', value: 1, itemStyle: { color: '#ede7db' }, emphasis: { disabled: true } }],
      },
    ],
  }
})

const trendOption = computed(() => {
  const trend = dashboard.value?.trend || []
  return {
    grid: { left: 4, right: 12, top: 28, bottom: 2, containLabel: true },
    tooltip: {
      trigger: 'axis',
      confine: true,
      backgroundColor: '#172823',
      borderWidth: 0,
      textStyle: { color: '#f8f3e8', fontSize: 11 },
      axisPointer: { type: 'line', lineStyle: { color: '#cfc3ad', type: 'dashed' } },
    },
    legend: {
      top: 0,
      right: 0,
      itemWidth: 8,
      itemHeight: 8,
      itemGap: 16,
      icon: 'circle',
      textStyle: { color: '#7b8882', fontSize: 10 },
      data: ['审查次数', '高风险'],
    },
    xAxis: {
      type: 'category',
      data: trend.map((item) => item.label),
      boundaryGap: true,
      axisLine: { lineStyle: { color: '#e5ddce' } },
      axisTick: { show: false },
      axisLabel: { color: '#8a948e', fontSize: 9, fontFamily: 'monospace' },
    },
    yAxis: {
      type: 'value',
      minInterval: 1,
      splitLine: { lineStyle: { color: '#eee8dc', type: 'dashed' } },
      axisLabel: { color: '#9aa39e', fontSize: 9 },
    },
    series: [
      {
        name: '审查次数',
        type: 'bar',
        barWidth: 18,
        data: trend.map((item) => item.reviews),
        itemStyle: { color: '#183f35', borderRadius: [4, 4, 0, 0] },
      },
      {
        name: '高风险',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 5,
        data: trend.map((item) => item.high_risk),
        lineStyle: { color: '#bd7355', width: 1.6 },
        itemStyle: { color: '#bd7355', borderColor: '#fffdf8', borderWidth: 2 },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(189, 115, 85, 0.16)' },
              { offset: 1, color: 'rgba(189, 115, 85, 0)' },
            ],
          },
        },
      },
    ],
  }
})

async function loadDashboard() {
  loading.value = true
  try {
    const { data } = await dashboardApi.get()
    dashboard.value = data
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '工作台数据加载失败'))
  } finally {
    loading.value = false
  }
}

onMounted(loadDashboard)
</script>

<style scoped>
.dashboard {
  padding-top: 4px;
}

.dashboard-skeleton {
  display: flex;
  flex-direction: column;
  gap: 22px;
  padding-top: 20px;
}

.skeleton-grid {
  display: grid;
  grid-template-columns: 1.6fr 1fr;
  gap: 20px;
}

.hero {
  position: relative;
  display: grid;
  min-height: 246px;
  grid-template-columns: minmax(0, 1.4fr) minmax(280px, 0.75fr);
  align-items: center;
  gap: 20px;
  margin-bottom: 20px;
  padding: 38px 44px;
  overflow: hidden;
  border: 1px solid #21493f;
  border-radius: var(--radius-xl);
  background:
    radial-gradient(circle at 80% 30%, rgba(204, 166, 103, 0.2), transparent 18rem),
    linear-gradient(122deg, #183f35 0%, #12362d 48%, #0b2a23 100%);
  color: #f6f1e5;
  box-shadow: 0 18px 40px rgba(19, 45, 37, 0.13);
}

.hero::before {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(244, 238, 225, 0.045) 1px, transparent 1px),
    linear-gradient(90deg, rgba(244, 238, 225, 0.045) 1px, transparent 1px);
  background-size: 46px 46px;
  content: "";
  mask-image: linear-gradient(90deg, black, transparent 68%);
  pointer-events: none;
}

.hero::after {
  position: absolute;
  top: -200px;
  right: -140px;
  width: 490px;
  height: 490px;
  border: 1px solid rgba(211, 173, 112, 0.12);
  border-radius: 50%;
  content: "";
  pointer-events: none;
}

.hero__copy {
  position: relative;
  z-index: 2;
}

.hero__kicker {
  display: flex;
  align-items: center;
  gap: 8px;
  color: rgba(244, 238, 225, 0.46);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.07em;
}

.hero__dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #d0aa6c;
  box-shadow: 0 0 0 3px rgba(208, 170, 108, 0.1);
}

.hero h1 {
  max-width: 610px;
  margin-top: 17px;
  font-family: var(--font-serif);
  font-size: clamp(30px, 3.4vw, 47px);
  font-weight: 500;
  letter-spacing: -0.04em;
  line-height: 1.28;
}

.hero p {
  margin-top: 13px;
  color: rgba(246, 241, 229, 0.5);
  font-size: 11.5px;
  line-height: 1.8;
}

.hero__actions {
  display: flex;
  align-items: center;
  gap: 22px;
  margin-top: 25px;
}

.hero-cta {
  display: inline-flex;
  min-height: 41px;
  align-items: center;
  gap: 9px;
  padding: 0 18px;
  border: 1px solid #d3b27b;
  border-radius: 8px;
  background: #f1e6d1;
  color: #173a30;
  font-size: 11.5px;
  font-weight: 600;
  transition: background 0.18s ease, transform 0.18s ease;
}

.hero-cta:hover {
  background: #f8efdf;
  transform: translateY(-1px);
}

.hero-link {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  color: rgba(246, 241, 229, 0.6);
  font-size: 11px;
  transition: color 0.18s ease;
}

.hero-link:hover {
  color: #f4ead8;
}

.hero-link span {
  font-family: var(--font-mono);
  font-size: 13px;
}

.hero__visual {
  position: relative;
  z-index: 2;
  display: grid;
  height: 100%;
  min-height: 190px;
  place-items: center;
}

.hero-orbit {
  position: absolute;
  top: 50%;
  left: 50%;
  border: 1px solid rgba(208, 171, 109, 0.2);
  border-radius: 50%;
  transform: translate(-50%, -50%);
}

.hero-orbit--outer {
  width: 250px;
  height: 250px;
}

.hero-orbit--inner {
  width: 174px;
  height: 174px;
  border-color: rgba(208, 171, 109, 0.11);
}

.hero-orbit--ticks {
  width: 214px;
  height: 214px;
  border-style: dashed;
  border-color: rgba(244, 238, 225, 0.1);
  animation: orbit-rotate 38s linear infinite;
}

@keyframes orbit-rotate {
  to {
    transform: translate(-50%, -50%) rotate(360deg);
  }
}

.hero-score {
  position: relative;
  z-index: 2;
  display: flex;
  width: 140px;
  height: 140px;
  align-items: center;
  flex-direction: column;
  justify-content: center;
  border: 1px solid rgba(208, 171, 109, 0.28);
  border-radius: 50%;
  background: rgba(9, 34, 27, 0.34);
  box-shadow: inset 0 0 40px rgba(211, 175, 114, 0.055);
  backdrop-filter: blur(3px);
}

.hero-score__label {
  color: rgba(211, 175, 114, 0.62);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.17em;
}

.hero-score strong {
  margin: 3px 0 0;
  color: #f0dfc2;
  font-family: var(--font-serif);
  font-size: 49px;
  font-weight: 500;
  letter-spacing: -0.05em;
  line-height: 1.05;
}

.hero-score__caption {
  color: rgba(246, 241, 229, 0.35);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.hero-chip {
  position: absolute;
  z-index: 3;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 7px 11px;
  border: 1px solid rgba(208, 171, 109, 0.18);
  border-radius: 6px;
  background: rgba(16, 49, 40, 0.78);
  box-shadow: 0 8px 22px rgba(0, 0, 0, 0.12);
  backdrop-filter: blur(8px);
}

.hero-chip--top {
  top: 6px;
  right: 13%;
}

.hero-chip--bottom {
  bottom: 12px;
  left: 5%;
}

.hero-chip__label {
  color: rgba(246, 241, 229, 0.38);
  font-size: 8px;
}

.hero-chip strong {
  color: #e8cfaa;
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 500;
}

.hero-coordinate {
  position: absolute;
  color: rgba(246, 241, 229, 0.17);
  font-family: var(--font-mono);
  font-size: 6.5px;
  letter-spacing: 0.1em;
}

.hero-coordinate--a {
  right: 8%;
  bottom: 2px;
}

.hero-coordinate--b {
  top: 0;
  left: 6%;
}

.demo-notice {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
  padding: 10px 14px;
  border: 1px solid #e3d4b8;
  border-radius: 10px;
  background: rgba(251, 244, 230, 0.73);
  color: #7d683f;
}

.demo-notice__icon {
  display: grid;
  width: 22px;
  height: 22px;
  flex: 0 0 22px;
  place-items: center;
  border-radius: 50%;
  background: #f0e1c5;
  color: var(--gold-deep);
  font-size: 12px;
}

.demo-notice p {
  flex: 1;
  font-size: 10.5px;
  line-height: 1.65;
}

.demo-notice strong {
  color: #6b542d;
  font-weight: 600;
}

.demo-notice code {
  margin: 0 2px;
  padding: 1px 4px;
  border-radius: 3px;
  background: rgba(124, 99, 55, 0.08);
  font-family: var(--font-mono);
  font-size: 9px;
}

.demo-notice__tag {
  padding: 2px 6px;
  border: 1px solid #e0cba6;
  border-radius: 4px;
  color: #a4854e;
  font-family: var(--font-mono);
  font-size: 7px;
  font-weight: 600;
  letter-spacing: 0.1em;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-bottom: 20px;
}

.stat-card {
  position: relative;
  min-height: 155px;
  padding: 18px 20px 15px;
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface);
  box-shadow: var(--shadow-xs);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.stat-card:hover {
  box-shadow: var(--shadow-sm);
  transform: translateY(-2px);
}

.stat-card::after {
  position: absolute;
  right: -28px;
  bottom: -40px;
  width: 110px;
  height: 110px;
  border: 1px solid rgba(196, 149, 85, 0.12);
  border-radius: 50%;
  content: "";
}

.stat-card--alert {
  border-color: #ead5d1;
  background:
    radial-gradient(circle at 100% 0, rgba(178, 59, 52, 0.07), transparent 11rem),
    var(--surface);
}

.stat-card--alert::after {
  border-color: rgba(178, 59, 52, 0.11);
}

.stat-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.stat-card__index {
  color: #bcb3a3;
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.stat-card__icon {
  display: grid;
  width: 27px;
  height: 27px;
  place-items: center;
  border-radius: 7px;
  background: var(--surface-soft);
  color: #888f87;
  font-size: 13px;
}

.stat-card--alert .stat-card__icon {
  background: var(--danger-bg);
  color: var(--danger);
}

.stat-card__value {
  margin-top: 15px;
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 38px;
  font-weight: 600;
  letter-spacing: -0.045em;
  line-height: 1;
}

.stat-card__value small {
  margin-left: 3px;
  color: var(--ink-muted);
  font-family: var(--font-sans);
  font-size: 11px;
  font-weight: 400;
}

.stat-card__label {
  margin-top: 6px;
  color: var(--ink);
  font-size: 11.5px;
  font-weight: 550;
}

.stat-card__foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 8px;
  color: #9a9f99;
  font-size: 9px;
}

.stat-card__trend {
  color: var(--success);
  font-family: var(--font-mono);
  font-size: 8px;
}

.dashboard-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.62fr) minmax(278px, 0.72fr);
  gap: 20px;
  margin-bottom: 20px;
}

.recent-panel {
  display: flex;
  min-height: 370px;
  flex-direction: column;
  padding: 25px 25px 10px;
}

.panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 13px;
}

.panel-head h2 {
  margin-top: 5px;
  font-family: var(--font-serif);
  font-size: 19px;
  font-weight: 600;
  letter-spacing: -0.02em;
}

.panel-head .eyebrow {
  font-size: 8px;
}

.panel-head .eyebrow::before {
  width: 13px;
}

.panel-header__sub {
  color: var(--ink-muted);
  font-size: 10px;
}

.panel-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 10px;
  color: var(--ink-muted);
  font-size: 9.5px;
  transition: color 0.18s ease, gap 0.18s ease;
}

.panel-link:hover {
  gap: 7px;
  color: var(--teal);
}

.recent-list {
  display: flex;
  flex-direction: column;
}

.recent-insight {
  display: flex;
  min-height: 172px;
  flex: 1;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  margin: 9px -25px -10px;
  padding: 24px 25px;
  border-top: 1px solid #f0ebe1;
  background:
    radial-gradient(circle at 100% 100%, rgba(196, 149, 85, 0.11), transparent 12rem),
    #faf7ef;
}

.recent-insight__quote .eyebrow {
  color: #a39a89;
  font-size: 7px;
}

.recent-insight__quote .eyebrow::before {
  width: 12px;
  background: #c1a372;
}

.recent-insight__quote > p {
  margin-top: 12px;
  color: #4e5b54;
  font-family: var(--font-serif);
  font-size: 15px;
  line-height: 1.85;
}

.recent-insight__source {
  display: block;
  margin-top: 8px;
  color: #aaa395;
  font-family: var(--font-mono);
  font-size: 6.5px;
  letter-spacing: 0.05em;
}

.recent-insight__dimensions {
  display: flex;
  flex: 0 0 auto;
  flex-direction: column;
  gap: 8px;
  padding-left: 20px;
  border-left: 1px solid #eae3d5;
}

.recent-insight__dimensions span {
  display: flex;
  align-items: center;
  gap: 7px;
  color: #8b928b;
  font-size: 8px;
}

.recent-insight__dimensions i {
  color: #bba98d;
  font-family: var(--font-mono);
  font-size: 6.5px;
  font-style: normal;
}

.recent-row {
  display: flex;
  align-items: center;
  gap: 13px;
  padding: 12px 7px;
  border-bottom: 1px solid #f0ebe1;
  border-radius: 7px;
  transition: background 0.18s ease, transform 0.18s ease;
}

.recent-row:last-child {
  border-bottom: 0;
}

.recent-row:hover {
  background: #fbf8f1;
  transform: translateX(2px);
}

.recent-row__glyph {
  width: 35px;
  height: 42px;
  flex-basis: 35px;
  border-radius: 7px;
}

.recent-row__glyph :deep(svg) {
  width: 20px;
  height: 24px;
}

.recent-row__glyph :deep(span) {
  font-size: 5.5px;
}

.recent-row__main {
  min-width: 0;
  flex: 1;
}

.recent-row__title-line {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.recent-row__title-line h3 {
  overflow: hidden;
  color: var(--ink);
  font-size: 11.8px;
  font-weight: 550;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.recent-row__title-line .risk-badge,
.recent-row__title-line .status-pill {
  min-height: 20px;
  padding: 1px 7px;
  font-size: 9px;
}

.recent-row__meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 3px;
  color: #969c95;
  font-size: 9px;
  min-width: 0;
}

.recent-row__meta span:first-child {
  overflow: hidden;
  max-width: 240px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.recent-row__meta i {
  width: 2px;
  height: 2px;
  flex: 0 0 2px;
  border-radius: 50%;
  background: #c4bdb0;
}

.recent-row__side {
  display: flex;
  align-items: center;
  gap: 8px;
}

.recent-row__score {
  color: #a4aaa3;
  font-family: var(--font-serif);
  font-size: 18px;
  line-height: 1;
}

.recent-row__score.high {
  color: var(--danger);
}

.recent-row__score.medium {
  color: var(--amber);
}

.recent-row__score.low {
  color: var(--success);
}

.recent-row__arrow {
  color: #c0b8aa;
  font-size: 12px;
}

.dashboard-side {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.risk-panel {
  padding: 21px 21px 15px;
}

.panel-head--compact {
  margin-bottom: 0;
}

.risk-panel__total {
  margin-top: 9px;
  color: var(--ink-muted);
  font-family: var(--font-mono);
  font-size: 9px;
}

.risk-chart-wrap {
  position: relative;
  margin: 1px 0 -5px;
}

.risk-chart-center {
  position: absolute;
  top: 50%;
  left: 50%;
  display: flex;
  align-items: center;
  flex-direction: column;
  transform: translate(-50%, -50%);
  pointer-events: none;
}

.risk-chart-center strong {
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 26px;
  font-weight: 600;
  line-height: 1.05;
}

.risk-chart-center span {
  color: var(--ink-muted);
  font-size: 8px;
}

.risk-legend {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-top: 7px;
  border-top: 1px solid #f0ebe1;
}

.risk-legend__row {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 6px 2px;
  color: var(--ink-soft);
  font-size: 10px;
}

.risk-legend__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}

.risk-legend__dot.high {
  background: var(--danger);
}

.risk-legend__dot.medium {
  background: #c08a45;
}

.risk-legend__dot.low {
  background: var(--success);
}

.risk-legend__row strong {
  margin-left: auto;
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 500;
}

.engine-panel {
  position: relative;
  padding: 21px 22px;
  overflow: hidden;
  border-radius: var(--radius-md);
  background:
    radial-gradient(circle at 100% 0, rgba(201, 160, 96, 0.18), transparent 13rem),
    #12362d;
  color: #f3eee1;
}

.engine-panel::after {
  position: absolute;
  right: -45px;
  bottom: -70px;
  width: 160px;
  height: 160px;
  border: 1px solid rgba(210, 171, 109, 0.13);
  border-radius: 50%;
  content: "";
}

.engine-panel__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.engine-panel__head .eyebrow {
  color: rgba(243, 238, 225, 0.36);
  font-size: 7.5px;
}

.engine-panel__head .eyebrow::before {
  background: #c8a163;
}

.engine-panel__live {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: rgba(210, 171, 109, 0.54);
  font-family: var(--font-mono);
  font-size: 6.5px;
  letter-spacing: 0.11em;
}

.engine-panel__live i {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #83b89e;
  box-shadow: 0 0 0 3px rgba(131, 184, 158, 0.08);
}

.engine-panel h3 {
  margin-top: 13px;
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 500;
}

.engine-panel > p {
  margin-top: 4px;
  color: rgba(243, 238, 225, 0.38);
  font-size: 9px;
  line-height: 1.7;
}

.engine-panel__rows {
  margin-top: 14px;
  padding-top: 8px;
  border-top: 1px solid rgba(243, 238, 225, 0.09);
}

.engine-panel__rows div {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  padding: 4px 0;
}

.engine-panel__rows span {
  color: rgba(243, 238, 225, 0.33);
  font-size: 8.5px;
}

.engine-panel__rows strong {
  overflow: hidden;
  max-width: 73%;
  color: rgba(243, 238, 225, 0.69);
  font-size: 8.5px;
  font-weight: 400;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.analytics-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(300px, 0.85fr);
  gap: 20px;
}

.analytics-card {
  min-height: 300px;
  padding: 24px 25px 19px;
}

.chart-meta {
  display: flex;
  align-items: flex-end;
  flex-direction: column;
  gap: 1px;
}

.chart-meta span {
  color: var(--ink-muted);
  font-size: 8px;
}

.chart-meta strong {
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 23px;
  font-weight: 600;
  line-height: 1.2;
}

.panel-caption {
  margin-top: 7px;
  color: #a3a89f;
  font-family: var(--font-mono);
  font-size: 7.5px;
  letter-spacing: 0.1em;
}

.category-list {
  display: flex;
  flex-direction: column;
  gap: 13px;
  margin-top: 22px;
}

.category-row__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 5px;
  color: var(--ink-soft);
  font-size: 10px;
}

.category-row__top strong {
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 9px;
  font-weight: 500;
}

.category-row__track {
  height: 4px;
  overflow: hidden;
  border-radius: 99px;
  background: #f0eadf;
}

.category-row__track span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #22594b, #9c8660);
  transition: width 0.5s cubic-bezier(0.22, 1, 0.36, 1);
}

.analytics-footnote {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 21px;
  padding-top: 12px;
  border-top: 1px solid #f0ebe1;
  color: #a6aaa3;
  font-size: 8px;
}

.mini-empty {
  display: flex;
  min-height: 170px;
  align-items: center;
  flex-direction: column;
  justify-content: center;
  color: #9ba29c;
  text-align: center;
}

.mini-empty__line {
  width: 48px;
  height: 1px;
  margin-bottom: 14px;
  background: linear-gradient(90deg, transparent, var(--line-strong), transparent);
}

.mini-empty p {
  max-width: 210px;
  font-size: 10px;
  line-height: 1.7;
}

.dashboard-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 26px;
  padding: 14px 2px 0;
  border-top: 1px solid rgba(223, 215, 202, 0.75);
  color: #a8a396;
  font-family: var(--font-mono);
  font-size: 7.5px;
  letter-spacing: 0.04em;
}

@media (max-width: 1240px) {
  .hero {
    padding: 32px 34px;
  }

  .hero-chip--top {
    right: 5%;
  }

  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .stat-card {
    min-height: 135px;
  }

  .dashboard-grid {
    grid-template-columns: minmax(0, 1.45fr) minmax(260px, 0.8fr);
  }

  .analytics-grid {
    grid-template-columns: minmax(0, 1.2fr) minmax(280px, 0.9fr);
  }
}

@media (max-width: 980px) {
  .hero {
    grid-template-columns: 1fr;
    min-height: auto;
    padding: 30px 29px;
  }

  .hero__visual {
    display: none;
  }

  .dashboard-grid {
    grid-template-columns: 1fr;
  }

  .dashboard-side {
    display: grid;
    grid-template-columns: 1fr 1fr;
  }

  .risk-panel,
  .engine-panel {
    min-height: 100%;
  }

  .analytics-grid {
    grid-template-columns: 1fr;
  }

  .skeleton-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .hero {
    padding: 26px 21px;
    border-radius: 22px;
  }

  .hero h1 {
    font-size: 31px;
  }

  .hero__br {
    display: none;
  }

  .hero__actions {
    align-items: flex-start;
    flex-direction: column;
    gap: 13px;
    margin-top: 21px;
  }

  .demo-notice {
    align-items: flex-start;
  }

  .demo-notice__tag {
    display: none;
  }

  .stats-grid {
    gap: 10px;
  }

  .stat-card {
    min-height: 130px;
    padding: 15px;
  }

  .stat-card__value {
    font-size: 32px;
  }

  .recent-panel {
    padding: 21px 15px 6px;
  }

  .recent-insight {
    align-items: flex-start;
    flex-direction: column;
    gap: 14px;
    margin: 9px -15px -6px;
    padding: 20px 15px;
  }

  .recent-insight__quote > p {
    font-size: 14px;
  }

  .recent-insight__dimensions {
    flex-direction: row;
    flex-wrap: wrap;
    gap: 7px 13px;
    padding: 0;
    border: 0;
  }

  .recent-row {
    gap: 9px;
    padding: 11px 3px;
  }

  .recent-row__glyph {
    display: none;
  }

  .recent-row__title-line {
    align-items: flex-start;
    flex-direction: column;
    gap: 4px;
  }

  .recent-row__meta span:first-child {
    max-width: 145px;
  }

  .recent-row__side {
    align-self: flex-start;
  }

  .dashboard-side {
    display: flex;
  }

  .analytics-card {
    padding: 20px 16px;
  }

  .dashboard-footer {
    align-items: flex-start;
    flex-direction: column;
    gap: 4px;
  }
}
</style>
