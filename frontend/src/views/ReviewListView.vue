<template>
  <div class="page-shell reviews-page">
    <PageHeader
      eyebrow="Review archive"
      title="审查记录"
      description="每一次审查都有迹可循。按合同名称、风险等级或审查状态筛选历史记录，随时回到条款级风险明细。"
    >
      <template #actions>
        <router-link to="/reviews/new">
          <el-button type="primary">
            <el-icon><Plus /></el-icon>
            新建审查
          </el-button>
        </router-link>
      </template>
    </PageHeader>

    <section class="filter-bar fade-up">
      <div class="filter-search">
        <el-input
          v-model="filters.keyword"
          clearable
          placeholder="搜索合同名称或文件名"
          :prefix-icon="Search"
          @keyup.enter="applyFilters"
          @clear="applyFilters"
        />
      </div>
      <el-select v-model="filters.status" placeholder="全部状态" clearable class="filter-select" @change="applyFilters">
        <el-option label="全部状态" value="" />
        <el-option label="已完成" value="completed" />
        <el-option label="审查中" value="running,queued" />
        <el-option label="审查失败" value="failed" />
      </el-select>
      <el-select v-model="filters.risk_level" placeholder="全部风险" clearable class="filter-select" @change="applyFilters">
        <el-option label="全部风险" value="" />
        <el-option label="高风险" value="高风险" />
        <el-option label="中风险" value="中风险" />
        <el-option label="低风险" value="低风险" />
      </el-select>
      <button type="button" class="filter-search-btn" @click="applyFilters">
        <el-icon><Search /></el-icon>
        查询
      </button>
      <button
        v-if="hasFilters"
        type="button"
        class="filter-reset"
        @click="resetFilters"
      >
        清空
      </button>
      <span class="filter-count">
        共 <strong>{{ total }}</strong> 条记录
      </span>
    </section>

    <section class="records-panel paper-card fade-up fade-up-delay-1">
      <div v-if="loading" class="records-loading">
        <div v-for="item in 4" :key="item" class="record-skeleton">
          <el-skeleton animated :rows="1" />
        </div>
      </div>

      <template v-else-if="reviews.length">
        <div class="records-head">
          <span>合同文件</span>
          <span>审查时间</span>
          <span>综合风险</span>
          <span>风险项</span>
          <span class="records-head__actions">状态 / 操作</span>
        </div>

        <div class="record-list">
          <article
            v-for="review in reviews"
            :key="review.id"
            class="record-row"
            role="link"
            tabindex="0"
            @click="openReview(review)"
            @keydown.enter="openReview(review)"
          >
            <div class="record-contract">
              <FileGlyph :type="review.contract.file_type" />
              <div class="record-contract__copy">
                <h3>{{ review.contract.title }}</h3>
                <p>
                  {{ review.contract.original_filename }}
                  <i />
                  {{ review.contract.page_count }} 页
                  <i />
                  {{ formatNumber(review.contract.char_count) }} 字
                </p>
              </div>
            </div>

            <div class="record-date">
              <strong>{{ formatDate(review.created_at) }}</strong>
              <span>{{ relativeTime(review.created_at) }}</span>
            </div>

            <div class="record-risk">
              <template v-if="review.status === 'completed'">
                <RiskBadge :level="review.overall_risk_level" />
                <span class="record-score">{{ review.risk_score }}<small>/100</small></span>
              </template>
              <span v-else class="record-placeholder">待评估</span>
            </div>

            <div class="record-counts">
              <template v-if="review.status === 'completed'">
                <strong>{{ review.risk_count }}</strong>
                <span class="record-counts__detail">
                  <i class="high">{{ review.high_count }}</i>
                  <i class="medium">{{ review.medium_count }}</i>
                  <i class="low">{{ review.low_count }}</i>
                </span>
              </template>
              <span v-else class="record-placeholder">—</span>
            </div>

            <div class="record-action">
              <StatusPill :status="review.status" :stage="review.stage" />
              <button
                v-if="review.status === 'completed' && review.has_report"
                type="button"
                class="row-download"
                :class="{ 'is-loading': downloadingId === review.id }"
                title="下载 Word 审查报告"
                aria-label="下载 Word 审查报告"
                @click.stop="downloadReport(review)"
              >
                <el-icon v-if="downloadingId !== review.id"><Download /></el-icon>
                <span v-else class="mini-spinner" />
              </button>
              <span class="row-arrow"><el-icon><ArrowRight /></el-icon></span>
            </div>
          </article>
        </div>

        <div class="records-foot">
          <span class="records-foot__hint">
            显示 {{ (page - 1) * pageSize + 1 }}–{{ Math.min(page * pageSize, total) }}，共 {{ total }} 条
          </span>
          <el-pagination
            v-model:current-page="page"
            :page-size="pageSize"
            :total="total"
            background
            layout="prev, pager, next"
            @current-change="loadReviews"
          />
        </div>
      </template>

      <EmptyState
        v-else
        :title="hasFilters ? '没有找到匹配的审查记录' : '还没有审查记录'"
        :description="
          hasFilters
            ? '试试更换关键词，或清空筛选条件后重新查询。'
            : '上传一份 PDF 或 Word 合同，几分钟内获得条款级风险分析与审查报告。'
        "
      >
        <el-button v-if="hasFilters" plain @click="resetFilters">清空筛选</el-button>
        <router-link v-else to="/reviews/new">
          <el-button type="primary">发起第一次审查</el-button>
        </router-link>
      </EmptyState>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowRight, Download, Plus, Search } from '@element-plus/icons-vue'

import { reviewApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import EmptyState from '@/components/EmptyState.vue'
import FileGlyph from '@/components/FileGlyph.vue'
import PageHeader from '@/components/PageHeader.vue'
import RiskBadge from '@/components/RiskBadge.vue'
import StatusPill from '@/components/StatusPill.vue'
import { formatDate, formatNumber, relativeTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()

const filters = reactive({
  keyword: typeof route.query.keyword === 'string' ? route.query.keyword : '',
  status: typeof route.query.status === 'string' ? route.query.status : '',
  risk_level: typeof route.query.risk_level === 'string' ? route.query.risk_level : '',
})
const page = ref(Number(route.query.page) > 0 ? Number(route.query.page) : 1)
const pageSize = 8
const total = ref(0)
const reviews = ref([])
const loading = ref(true)
const downloadingId = ref(null)

const hasFilters = computed(
  () => Boolean(filters.keyword.trim() || filters.status || filters.risk_level),
)

function openReview(review) {
  router.push({ name: 'review-detail', params: { id: review.id } })
}

async function loadReviews() {
  loading.value = true
  try {
    const { data } = await reviewApi.list({
      page: page.value,
      page_size: pageSize,
      keyword: filters.keyword.trim() || undefined,
      status: filters.status || undefined,
      risk_level: filters.risk_level || undefined,
    })
    reviews.value = data.items
    total.value = data.total
    if (page.value > 1 && reviews.value.length === 0 && total.value > 0) {
      page.value = 1
      await loadReviews()
    }
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '审查记录加载失败'))
    reviews.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function syncQuery() {
  const query = {}
  if (filters.keyword.trim()) query.keyword = filters.keyword.trim()
  if (filters.status) query.status = filters.status
  if (filters.risk_level) query.risk_level = filters.risk_level
  if (page.value > 1) query.page = String(page.value)
  router.replace({ query })
}

async function applyFilters() {
  page.value = 1
  syncQuery()
  await loadReviews()
}

async function resetFilters() {
  filters.keyword = ''
  filters.status = ''
  filters.risk_level = ''
  page.value = 1
  syncQuery()
  await loadReviews()
}

async function downloadReport(review) {
  if (downloadingId.value) return
  downloadingId.value = review.id
  try {
    const filename = await reviewApi.downloadReport(
      review.id,
      `合同审查报告_${review.contract.title}.docx`,
    )
    ElMessage.success(`报告已开始下载：${filename}`)
  } catch (error) {
    ElMessage.error(error.message || '报告下载失败')
  } finally {
    downloadingId.value = null
  }
}

onMounted(async () => {
  await loadReviews()
  if (page.value > 1) syncQuery()
})
</script>

<style scoped>
.reviews-page {
  max-width: 1380px;
}

.filter-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 17px;
  padding: 13px 15px;
  border: 1px solid var(--line);
  border-radius: 13px;
  background: rgba(255, 253, 248, 0.68);
}

.filter-search {
  width: 280px;
  flex: 0 1 280px;
}

.filter-search :deep(.el-input__wrapper),
.filter-select :deep(.el-select__wrapper) {
  min-height: 36px;
  border-radius: 8px;
  background: var(--surface);
}

.filter-select {
  width: 132px;
  flex: 0 0 132px;
}

.filter-search-btn {
  display: inline-flex;
  min-height: 36px;
  align-items: center;
  gap: 5px;
  padding: 0 13px;
  border: 1px solid var(--forest);
  border-radius: 8px;
  background: var(--forest);
  color: #faf6ec;
  font-size: 10.5px;
  cursor: pointer;
  transition: background 0.18s ease;
}

.filter-search-btn:hover {
  background: var(--teal-dark);
}

.filter-reset {
  border: 0;
  background: transparent;
  color: var(--ink-muted);
  cursor: pointer;
  font-size: 9.5px;
  padding: 4px;
}

.filter-reset:hover {
  color: var(--teal);
}

.filter-count {
  margin-left: auto;
  color: #999f99;
  font-size: 9px;
}

.filter-count strong {
  color: var(--ink-soft);
  font-family: var(--font-mono);
  font-weight: 500;
}

.records-panel {
  overflow: hidden;
}

.records-panel:has(.empty-state) {
  min-height: 380px;
}

.records-head {
  display: grid;
  grid-template-columns: minmax(300px, 2.7fr) minmax(110px, 0.9fr) minmax(120px, 0.9fr) minmax(100px, 0.75fr) minmax(150px, 1fr);
  gap: 15px;
  padding: 14px 24px;
  border-bottom: 1px solid var(--line);
  background: #f7f3ea;
  color: #7f8881;
  font-size: 8.5px;
  font-weight: 600;
  letter-spacing: 0.07em;
}

.records-head__actions {
  text-align: right;
}

.record-list {
  display: flex;
  flex-direction: column;
}

.record-row {
  display: grid;
  grid-template-columns: minmax(300px, 2.7fr) minmax(110px, 0.9fr) minmax(120px, 0.9fr) minmax(100px, 0.75fr) minmax(150px, 1fr);
  align-items: center;
  gap: 15px;
  padding: 16px 24px;
  border-bottom: 1px solid #f0ebe1;
  cursor: pointer;
  transition: background 0.17s ease;
}

.record-row:last-child {
  border-bottom: 0;
}

.record-row:hover {
  background: #fbf8f1;
}

.record-row:focus-visible {
  outline-offset: -3px;
}

.record-contract {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 12px;
}

.record-contract :deep(.file-glyph) {
  width: 38px;
  height: 45px;
  flex-basis: 38px;
}

.record-contract :deep(.file-glyph svg) {
  width: 21px;
  height: 26px;
}

.record-contract :deep(.file-glyph span) {
  font-size: 5.5px;
}

.record-contract__copy {
  min-width: 0;
}

.record-contract__copy h3 {
  overflow: hidden;
  color: var(--ink);
  font-size: 11.8px;
  font-weight: 550;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.record-contract__copy p {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 3px;
  overflow: hidden;
  color: #9a9f98;
  font-size: 8.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.record-contract__copy p i {
  width: 2px;
  height: 2px;
  flex: 0 0 2px;
  border-radius: 50%;
  background: #c4bdb0;
}

.record-date {
  display: flex;
  flex-direction: column;
}

.record-date strong {
  color: var(--ink-soft);
  font-family: var(--font-mono);
  font-size: 9.5px;
  font-weight: 400;
  letter-spacing: -0.01em;
}

.record-date span {
  margin-top: 2px;
  color: #a4a8a1;
  font-size: 8px;
}

.record-risk {
  display: flex;
  align-items: center;
  gap: 7px;
}

.record-score {
  color: var(--ink-soft);
  font-family: var(--font-serif);
  font-size: 15px;
  line-height: 1;
}

.record-score small {
  margin-left: 1px;
  color: #a8ada6;
  font-family: var(--font-sans);
  font-size: 7px;
}

.record-placeholder {
  color: #b1b4ae;
  font-size: 9px;
}

.record-counts {
  display: flex;
  align-items: center;
  gap: 7px;
}

.record-counts > strong {
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 19px;
  font-weight: 500;
}

.record-counts__detail {
  display: flex;
  gap: 3px;
}

.record-counts__detail i {
  display: inline-grid;
  min-width: 16px;
  height: 16px;
  place-items: center;
  border-radius: 4px;
  font-family: var(--font-mono);
  font-size: 7px;
  font-style: normal;
}

.record-counts__detail i.high {
  background: var(--danger-bg);
  color: var(--danger);
}

.record-counts__detail i.medium {
  background: var(--amber-bg);
  color: var(--amber);
}

.record-counts__detail i.low {
  background: var(--success-bg);
  color: var(--success);
}

.record-action {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 7px;
}

.record-action :deep(.status-pill) {
  font-size: 9px;
  min-height: 21px;
}

.row-download {
  display: grid;
  width: 27px;
  height: 27px;
  place-items: center;
  border: 1px solid var(--line);
  border-radius: 7px;
  background: var(--surface);
  color: var(--ink-muted);
  cursor: pointer;
  font-size: 12px;
  transition: border-color 0.18s ease, color 0.18s ease, background 0.18s ease;
}

.row-download:hover {
  border-color: #d8e3dc;
  background: #f4f8f5;
  color: var(--teal);
}

.mini-spinner {
  width: 10px;
  height: 10px;
  border: 1.2px solid #c6d4cd;
  border-top-color: var(--teal);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.row-arrow {
  display: grid;
  width: 20px;
  place-items: center;
  color: #c1b9ab;
  font-size: 11px;
  transition: transform 0.17s ease, color 0.17s ease;
}

.record-row:hover .row-arrow {
  color: var(--teal);
  transform: translateX(2px);
}

.records-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 15px 24px;
  border-top: 1px solid var(--line);
  background: #fcf9f2;
}

.records-foot__hint {
  color: #9ca199;
  font-family: var(--font-mono);
  font-size: 7.5px;
  letter-spacing: 0.02em;
}

.records-loading {
  padding: 10px 24px;
}

.record-skeleton {
  padding: 20px 0;
  border-bottom: 1px solid #f0ebe1;
}

@media (max-width: 1180px) {
  .records-head,
  .record-row {
    grid-template-columns: minmax(260px, 2.4fr) minmax(100px, 0.8fr) minmax(112px, 0.8fr) 0.7fr minmax(130px, 0.9fr);
    padding-right: 18px;
    padding-left: 18px;
  }

  .record-score {
    display: none;
  }
}

@media (max-width: 960px) {
  .filter-search {
    flex: 1;
    width: auto;
  }

  .filter-count {
    display: none;
  }

  .records-head {
    display: none;
  }

  .record-row {
    grid-template-columns: minmax(0, 1.7fr) minmax(110px, 0.8fr) minmax(110px, 0.8fr);
    gap: 12px;
    padding: 17px 18px;
  }

  .record-counts {
    display: none;
  }

  .record-action {
    grid-column: span 2;
    justify-content: flex-end;
    margin-top: -5px;
  }
}

@media (max-width: 680px) {
  .filter-bar {
    flex-wrap: wrap;
    gap: 8px;
    padding: 11px;
  }

  .filter-search {
    width: 100%;
    flex-basis: 100%;
  }

  .filter-select {
    width: calc(50% - 4px);
    flex: 1 1 calc(50% - 4px);
  }

  .filter-search-btn {
    width: 100%;
    justify-content: center;
  }

  .filter-reset {
    margin-right: auto;
  }

  .record-row {
    grid-template-columns: 1fr auto;
    gap: 10px;
    padding: 15px 13px;
  }

  .record-contract {
    grid-column: span 2;
  }

  .record-date {
    flex-direction: row;
    gap: 7px;
    align-items: center;
  }

  .record-date span {
    margin: 0;
  }

  .record-risk {
    justify-content: flex-end;
  }

  .record-action {
    grid-column: span 2;
    margin-top: 1px;
    justify-content: space-between;
    padding-top: 9px;
    border-top: 1px dashed #eee7da;
  }

  .row-arrow {
    display: none;
  }

  .records-foot {
    align-items: flex-start;
    flex-direction: column;
    gap: 9px;
    padding: 13px;
  }
}
</style>
