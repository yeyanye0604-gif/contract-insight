<template>
  <div class="page-shell contracts-page">
    <PageHeader
      eyebrow="Document library"
      title="合同文件"
      description="集中管理已上传的合同原件与审查版本。同一份合同可以发起多次独立审查，每次结果都会单独留存。"
    >
      <template #actions>
        <router-link to="/reviews/new">
          <el-button type="primary">
            <el-icon><Plus /></el-icon>
            上传合同
          </el-button>
        </router-link>
      </template>
    </PageHeader>

    <section class="library-toolbar fade-up">
      <div class="library-stat">
        <span class="library-stat__label">Files in library</span>
        <strong>{{ total }}</strong>
        <span class="library-stat__unit">份合同</span>
      </div>
      <div class="library-toolbar__divider" />
      <p>
        PDF / Word 原件按账户隔离保存。删除合同会同时移除关联审查记录与报告文件。
      </p>
      <div class="library-search">
        <el-input
          v-model="keyword"
          clearable
          placeholder="搜索合同名称或文件名"
          :prefix-icon="Search"
          @keyup.enter="applyFilters"
          @clear="applyFilters"
        />
        <button type="button" class="library-search__btn" @click="applyFilters">
          <el-icon><Search /></el-icon>
        </button>
      </div>
    </section>

    <section class="library-panel paper-card fade-up fade-up-delay-1">
      <div class="library-head">
        <span>合同文件</span>
        <span>文件信息</span>
        <span>最近审查</span>
        <span>状态</span>
        <span class="library-head__action">操作</span>
      </div>

      <div v-if="loading" class="library-loading">
        <div v-for="item in 3" :key="item" class="library-skeleton">
          <el-skeleton animated :rows="2" />
        </div>
      </div>

      <div v-else-if="contracts.length" class="file-list">
        <article v-for="contract in contracts" :key="contract.id" class="file-row">
          <div class="file-main">
            <FileGlyph :type="contract.file_type" />
            <div class="file-main__copy">
              <h3>{{ contract.title }}</h3>
              <p>{{ contract.original_filename }}</p>
              <span class="file-main__hash">SHA · {{ contract.sha256.slice(0, 10) }}</span>
            </div>
          </div>

          <div class="file-meta">
            <div><span>格式</span><strong>{{ contract.file_type.toUpperCase() }}</strong></div>
            <div><span>大小</span><strong>{{ formatFileSize(contract.file_size) }}</strong></div>
            <div><span>页数</span><strong>{{ contract.page_count || '—' }}</strong></div>
            <div><span>字数</span><strong>{{ formatNumber(contract.char_count) }}</strong></div>
          </div>

          <div class="file-review">
            <template v-if="contract.latest_review">
              <div class="file-review__line">
                <RiskBadge
                  v-if="contract.latest_review.status === 'completed'"
                  :level="contract.latest_review.overall_risk_level"
                />
                <StatusPill
                  v-else
                  :status="contract.latest_review.status"
                  :stage="contract.latest_review.stage"
                />
                <span class="file-review__count">{{ contract.review_count }} 次</span>
              </div>
              <span class="file-review__date">
                {{ formatDateTime(contract.latest_review.finished_at || contract.latest_review.created_at) }}
              </span>
            </template>
            <span v-else class="file-review__none">尚未审查</span>
          </div>

          <div class="file-status">
            <template v-if="contract.latest_review">
              <span v-if="contract.latest_review.status === 'completed'" class="file-status__risk">
                风险指数 <strong>{{ contract.latest_review.risk_score }}</strong>
              </span>
              <span v-else class="file-status__waiting">
                {{ contract.latest_review.status === 'failed' ? '可重新发起' : '处理中' }}
              </span>
            </template>
            <span v-else class="file-status__waiting">待审查</span>
          </div>

          <div class="file-actions">
            <button
              v-if="contract.latest_review"
              type="button"
              class="file-primary"
              @click="openLatest(contract)"
            >
              {{
                contract.latest_review.status === 'completed'
                  ? '查看结果'
                  : contract.latest_review.status === 'failed'
                    ? '查看详情'
                    : '查看进度'
              }}
            </button>
            <button
              v-else
              type="button"
              class="file-primary"
              @click="reviewAgain(contract)"
            >
              开始审查
            </button>
            <el-dropdown trigger="click" @command="(command) => handleCommand(command, contract)">
              <button type="button" class="file-more" aria-label="更多合同操作">
                <el-icon><MoreFilled /></el-icon>
              </button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="review" :disabled="isActive(contract)">
                    <el-icon><Refresh /></el-icon>重新审查
                  </el-dropdown-item>
                  <el-dropdown-item command="delete" divided :disabled="isActive(contract)">
                    <el-icon><Delete /></el-icon>删除合同
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </article>
      </div>

      <EmptyState
        v-else
        :title="keyword ? '没有找到匹配的合同' : '合同库还是空的'"
        :description="
          keyword
            ? '换一个关键词试试，或清空搜索条件。'
            : '上传 PDF 或 Word 合同，系统会保存原件，并自动开始第一次智能审查。'
        "
      >
        <el-button v-if="keyword" plain @click="resetSearch">清空搜索</el-button>
        <router-link v-else to="/reviews/new">
          <el-button type="primary">上传第一份合同</el-button>
        </router-link>
      </EmptyState>

      <div v-if="total > pageSize" class="library-foot">
        <span>第 {{ page }} 页，共 {{ total }} 份合同</span>
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="total"
          background
          layout="prev, pager, next"
          @current-change="loadContracts"
        />
      </div>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, MoreFilled, Plus, Refresh, Search } from '@element-plus/icons-vue'

import { contractApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import EmptyState from '@/components/EmptyState.vue'
import FileGlyph from '@/components/FileGlyph.vue'
import PageHeader from '@/components/PageHeader.vue'
import RiskBadge from '@/components/RiskBadge.vue'
import StatusPill from '@/components/StatusPill.vue'
import { formatDateTime, formatFileSize, formatNumber } from '@/utils/format'

const router = useRouter()
const contracts = ref([])
const loading = ref(true)
const keyword = ref('')
const page = ref(1)
const pageSize = 8
const total = ref(0)
const busyId = ref(null)

function isActive(contract) {
  return ['queued', 'running'].includes(contract.latest_review?.status)
}

function openLatest(contract) {
  if (!contract.latest_review) return
  router.push({ name: 'review-detail', params: { id: contract.latest_review.id } })
}

async function reviewAgain(contract) {
  if (busyId.value || isActive(contract)) return
  busyId.value = contract.id
  try {
    const { data } = await contractApi.createReview(contract.id)
    ElMessage.success('已创建新的审查任务')
    await router.push({ name: 'review-detail', params: { id: data.review_id } })
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '发起审查失败'))
  } finally {
    busyId.value = null
  }
}

async function deleteContract(contract) {
  try {
    await ElMessageBox.confirm(
      `确定删除《${contract.title}》吗？关联的 ${contract.review_count} 条审查记录与报告将一并删除，且无法恢复。`,
      '删除合同',
      {
        confirmButtonText: '确认删除',
        cancelButtonText: '取消',
        type: 'warning',
        confirmButtonClass: 'el-button--danger',
      },
    )
  } catch {
    return
  }
  try {
    await contractApi.remove(contract.id)
    ElMessage.success('合同已删除')
    if (contracts.value.length === 1 && page.value > 1) page.value -= 1
    await loadContracts()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '删除失败'))
  }
}

function handleCommand(command, contract) {
  if (command === 'review') reviewAgain(contract)
  if (command === 'delete') deleteContract(contract)
}

async function loadContracts() {
  loading.value = true
  try {
    const { data } = await contractApi.list({
      page: page.value,
      page_size: pageSize,
      keyword: keyword.value.trim() || undefined,
    })
    contracts.value = data.items
    total.value = data.total
    if (page.value > 1 && data.items.length === 0 && total.value > 0) {
      page.value = 1
      await loadContracts()
    }
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '合同列表加载失败'))
  } finally {
    loading.value = false
  }
}

async function applyFilters() {
  page.value = 1
  await loadContracts()
}

async function resetSearch() {
  keyword.value = ''
  page.value = 1
  await loadContracts()
}

onMounted(loadContracts)
</script>

<style scoped>
.contracts-page {
  max-width: 1380px;
}

.library-toolbar {
  display: flex;
  align-items: center;
  gap: 17px;
  margin-bottom: 17px;
  padding: 15px 18px;
  border: 1px solid var(--line);
  border-radius: 13px;
  background: rgba(255, 253, 248, 0.68);
}

.library-stat {
  display: flex;
  align-items: baseline;
  gap: 5px;
  flex: 0 0 auto;
}

.library-stat__label {
  display: none;
}

.library-stat strong {
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 25px;
  font-weight: 600;
  line-height: 1;
}

.library-stat__unit {
  color: var(--ink-muted);
  font-size: 9px;
}

.library-toolbar__divider {
  width: 1px;
  height: 22px;
  background: var(--line);
}

.library-toolbar > p {
  flex: 1;
  color: #969c96;
  font-size: 8.5px;
  line-height: 1.6;
}

.library-search {
  display: flex;
  width: 280px;
  flex: 0 0 280px;
  gap: 6px;
}

.library-search :deep(.el-input__wrapper) {
  min-height: 35px;
  border-radius: 8px;
  background: var(--surface);
}

.library-search__btn {
  display: grid;
  width: 35px;
  height: 35px;
  flex: 0 0 35px;
  place-items: center;
  border: 1px solid var(--forest);
  border-radius: 8px;
  background: var(--forest);
  color: #faf6ec;
  cursor: pointer;
  font-size: 13px;
}

.library-panel {
  overflow: hidden;
}

.library-panel:has(.empty-state) {
  min-height: 380px;
}

.library-head {
  display: grid;
  grid-template-columns: minmax(290px, 2.5fr) minmax(170px, 1.1fr) minmax(150px, 1.1fr) 0.8fr minmax(130px, 0.8fr);
  gap: 14px;
  padding: 14px 23px;
  border-bottom: 1px solid var(--line);
  background: #f7f3ea;
  color: #7f8881;
  font-size: 8.5px;
  font-weight: 600;
  letter-spacing: 0.07em;
}

.library-head__action {
  text-align: right;
}

.file-row {
  display: grid;
  grid-template-columns: minmax(290px, 2.5fr) minmax(170px, 1.1fr) minmax(150px, 1.1fr) 0.8fr minmax(130px, 0.8fr);
  align-items: center;
  gap: 14px;
  padding: 17px 23px;
  border-bottom: 1px solid #f0ebe1;
  transition: background 0.17s ease;
}

.file-row:hover {
  background: #fbf8f1;
}

.file-main {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 13px;
}

.file-main :deep(.file-glyph) {
  width: 41px;
  height: 48px;
  flex-basis: 41px;
}

.file-main :deep(.file-glyph svg) {
  width: 23px;
  height: 28px;
}

.file-main :deep(.file-glyph span) {
  font-size: 5.8px;
}

.file-main__copy {
  min-width: 0;
}

.file-main__copy h3 {
  overflow: hidden;
  color: var(--ink);
  font-size: 11.5px;
  font-weight: 550;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-main__copy p {
  overflow: hidden;
  margin-top: 2px;
  color: #909892;
  font-size: 8.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-main__hash {
  color: #b5b3aa;
  font-family: var(--font-mono);
  font-size: 6.5px;
  letter-spacing: 0.03em;
}

.file-meta {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 3px 10px;
}

.file-meta div {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 8px;
  white-space: nowrap;
}

.file-meta span {
  color: #a3a79f;
}

.file-meta strong {
  color: var(--ink-soft);
  font-family: var(--font-mono);
  font-size: 8px;
  font-weight: 400;
}

.file-review {
  display: flex;
  align-items: flex-start;
  flex-direction: column;
  gap: 3px;
}

.file-review__line {
  display: flex;
  align-items: center;
  gap: 6px;
}

.file-review :deep(.risk-badge),
.file-review :deep(.status-pill) {
  min-height: 20px;
  padding: 1px 7px;
  font-size: 9px;
}

.file-review__count {
  color: #a4a89f;
  font-size: 8px;
}

.file-review__date {
  color: #a4a8a0;
  font-family: var(--font-mono);
  font-size: 7px;
}

.file-review__none {
  color: #abaea7;
  font-size: 8.5px;
}

.file-status__risk {
  color: #9da29b;
  font-size: 8px;
}

.file-status__risk strong {
  margin-left: 3px;
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 17px;
  font-weight: 500;
}

.file-status__waiting {
  color: #b0b2ac;
  font-size: 8.5px;
}

.file-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 6px;
}

.file-primary {
  min-height: 28px;
  padding: 0 10px;
  border: 1px solid #d7e4de;
  border-radius: 6px;
  background: #f3f8f5;
  color: var(--teal);
  cursor: pointer;
  font-size: 8.5px;
  white-space: nowrap;
  transition: background 0.18s ease, color 0.18s ease;
}

.file-primary:hover {
  background: var(--forest);
  color: #fff;
}

.file-more {
  display: grid;
  width: 28px;
  height: 28px;
  place-items: center;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--surface);
  color: var(--ink-muted);
  cursor: pointer;
  font-size: 13px;
}

.file-more:hover {
  background: var(--surface-soft);
}

.library-loading {
  padding: 10px 23px;
}

.library-skeleton {
  padding: 18px 0;
  border-bottom: 1px solid #f0ebe1;
}

.library-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 15px 23px;
  border-top: 1px solid var(--line);
  background: #fcf9f2;
}

.library-foot > span {
  color: #9ca199;
  font-family: var(--font-mono);
  font-size: 7.5px;
}

@media (max-width: 1200px) {
  .library-head,
  .file-row {
    grid-template-columns: minmax(255px, 2.2fr) minmax(150px, 1fr) minmax(135px, 1fr) 0.7fr minmax(120px, 0.8fr);
    gap: 11px;
    padding-right: 17px;
    padding-left: 17px;
  }

  .library-toolbar > p {
    display: none;
  }

  .library-toolbar__divider {
    display: none;
  }

  .library-search {
    margin-left: auto;
  }
}

@media (max-width: 960px) {
  .library-head {
    display: none;
  }

  .file-row {
    grid-template-columns: minmax(0, 1.4fr) minmax(130px, 0.8fr);
    gap: 13px;
    padding: 17px;
  }

  .file-main {
    min-width: 0;
  }

  .file-meta {
    display: none;
  }

  .file-review {
    align-items: flex-end;
  }

  .file-status {
    display: none;
  }

  .file-actions {
    justify-content: flex-end;
  }

  .library-toolbar {
    flex-wrap: wrap;
  }

  .library-search {
    width: 100%;
    flex: 1 1 100%;
  }
}

@media (max-width: 600px) {
  .library-toolbar {
    align-items: flex-start;
    flex-direction: column;
    gap: 11px;
    padding: 13px;
  }

  .library-stat__label {
    display: block;
    width: 100%;
    margin-bottom: 3px;
  }

  .file-row {
    grid-template-columns: 1fr auto;
    padding: 14px 13px;
  }

  .file-main {
    grid-column: span 2;
  }

  .file-review {
    align-items: flex-start;
  }

  .file-actions {
    grid-column: 2;
    grid-row: 2;
  }

  .file-review {
    grid-row: 2;
  }

  .file-actions {
    align-self: start;
  }

  .file-more {
    display: none;
  }

  .library-foot {
    align-items: flex-start;
    flex-direction: column;
    gap: 9px;
    padding: 13px;
  }
}
</style>
