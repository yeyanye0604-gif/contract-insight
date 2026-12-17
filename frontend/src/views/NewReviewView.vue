<template>
  <div class="page-shell new-review">
    <PageHeader
      eyebrow="New review"
      title="发起一次合同审查"
      description="上传合同文件，我们会解析正文与表格，先由规则引擎初筛，再由大模型做条款级研判，最后汇总成一份可下载的审查报告。"
    >
      <template #actions>
        <el-button plain @click="$router.push('/reviews')">
          <el-icon><Files /></el-icon>
          审查记录
        </el-button>
      </template>
    </PageHeader>

    <div class="review-layout">
      <section class="upload-stage paper-card fade-up">
        <div class="stage-head">
          <div>
            <span class="stage-label"><i>01</i> Upload document</span>
            <h2>选择合同文件</h2>
          </div>
          <span class="stage-hint">单次一份 · PDF / Word</span>
        </div>

        <input
          ref="fileInput"
          class="visually-hidden"
          type="file"
          accept=".pdf,.docx"
          @change="onFileChange"
        />

        <div
          v-if="!selectedFile"
          class="dropzone"
          :class="{ 'is-dragging': dragging }"
          role="button"
          tabindex="0"
          aria-label="选择或拖入合同文件"
          @click="openPicker"
          @keydown.enter.prevent="openPicker"
          @keydown.space.prevent="openPicker"
          @dragenter.prevent="onDragEnter"
          @dragover.prevent
          @dragleave.prevent="onDragLeave"
          @drop.prevent="onDrop"
        >
          <div class="dropzone__rings" aria-hidden="true">
            <span />
            <span />
          </div>
          <div class="dropzone__icon" aria-hidden="true">
            <svg viewBox="0 0 48 48" fill="none">
              <path
                d="M9 8h20l10 10v22a3 3 0 0 1-3 3H12a3 3 0 0 1-3-3V11a3 3 0 0 1 3-3Z"
                stroke="currentColor"
                stroke-width="1.5"
              />
              <path d="M28 8v11h11" stroke="currentColor" stroke-width="1.5" />
              <path
                d="M24 31v-9m0 0-4.5 4.5M24 22l4.5 4.5"
                stroke="var(--gold-deep)"
                stroke-width="1.7"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </div>
          <h3>把合同拖到这里</h3>
          <p>或点击浏览本地文件，支持 PDF 与 Word（.docx）</p>
          <span class="dropzone__button">
            <el-icon><FolderOpened /></el-icon>
            选择合同文件
          </span>
          <div class="dropzone__limits">
            <span>PDF</span>
            <i />
            <span>DOCX</span>
            <i />
            <span>文件不超过 {{ maxSizeMb }} MB</span>
          </div>
        </div>

        <div v-else class="file-selected">
          <div class="file-selected__head">
            <FileGlyph :type="selectedFile.ext" />
            <div class="file-selected__meta">
              <span class="file-selected__kicker">Ready to review</span>
              <h3>{{ selectedFile.name }}</h3>
              <p>{{ selectedFile.ext.toUpperCase() }} · {{ formatFileSize(selectedFile.size) }}</p>
            </div>
            <button
              type="button"
              class="file-remove"
              aria-label="移除文件"
              :disabled="uploading"
              @click="clearFile"
            >
              <el-icon><Close /></el-icon>
            </button>
          </div>
          <div class="file-selected__detail">
            <span><el-icon><DocumentChecked /></el-icon>文件已就绪</span>
            <span>解析将在提交后自动进行</span>
          </div>
        </div>

        <div class="title-field">
          <label for="contract-title">合同名称 <span>选填</span></label>
          <el-input
            id="contract-title"
            v-model="title"
            maxlength="120"
            show-word-limit
            placeholder="例如：智慧园区平台技术开发合同（留空则使用文件名）"
            :disabled="uploading"
          />
        </div>

        <div class="type-field">
          <label>合同类型 <span>用于匹配专项审查规则与提示词；不确定时选自动识别</span></label>
          <div class="type-options">
            <button
              v-for="option in contractTypeOptions"
              :key="option.value"
              type="button"
              class="type-option"
              :class="{ active: contractType === option.value }"
              :disabled="uploading"
              @click="contractType = option.value"
            >
              <strong>{{ option.label }}</strong>
              <small>{{ option.description }}</small>
            </button>
          </div>
        </div>

        <div v-if="uploading" class="upload-progress">
          <div class="upload-progress__head">
            <span>{{ parsing ? '正在解析与创建审查任务…' : '正在上传合同…' }}</span>
            <strong>{{ progress }}%</strong>
          </div>
          <div class="upload-progress__track">
            <span :style="{ width: `${progress}%` }" />
          </div>
          <p>{{ parsing ? '文件已上传，正在提取合同文本和条款结构，请稍候。' : '请保持页面打开，上传完成后将自动进入审查。' }}</p>
        </div>

        <div class="submit-row">
          <div class="submit-note">
            <el-icon><Lock /></el-icon>
            <span>合同仅保存在你的账户空间，审查结果仅本人可见。</span>
          </div>
          <button
            type="button"
            class="review-submit"
            :disabled="!selectedFile || uploading"
            @click="submit"
          >
            <span v-if="uploading" class="review-submit__spinner" />
            <el-icon v-else><MagicStick /></el-icon>
            {{ uploading ? '处理中…' : '开始智能审查' }}
            <el-icon v-if="!uploading"><Right /></el-icon>
          </button>
        </div>
      </section>

      <aside class="review-aside fade-up fade-up-delay-1">
        <div class="workflow-card">
          <span class="eyebrow">How it works</span>
          <h2>一份合同，四步看清</h2>
          <p class="workflow-intro">
            自动审查不会替代你的判断，它负责把散落在长篇条款里的风险集中呈现。
          </p>
          <ol class="workflow-list">
            <li v-for="(step, index) in workflow" :key="step.title">
              <span class="workflow-list__number">{{ String(index + 1).padStart(2, '0') }}</span>
              <div>
                <strong>{{ step.title }}</strong>
                <p>{{ step.description }}</p>
              </div>
              <span v-if="index < workflow.length - 1" class="workflow-list__line" />
            </li>
          </ol>
        </div>

        <div class="support-card">
          <div class="support-card__icon"><el-icon><Reading /></el-icon></div>
          <div>
            <strong>文件格式说明</strong>
            <p>
              支持原生文字型 PDF 与 Word（.docx）。扫描版 PDF 需先进行 OCR；
              旧版 .doc 请另存为 .docx。
            </p>
          </div>
        </div>

        <div class="privacy-card">
          <span class="privacy-card__stamp">PRIVATE</span>
          <div class="privacy-card__head">
            <el-icon><Lock /></el-icon>
            <span>合同数据保护</span>
          </div>
          <ul>
            <li>文件与审查结果按账户隔离</li>
            <li>报告下载需通过登录鉴权</li>
            <li>本项目不训练或微调模型</li>
          </ul>
          <p>外部模型数据处理以服务商条款为准；审查结果仅供辅助，重大交易请由执业律师复核。</p>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Close,
  DocumentChecked,
  Files,
  FolderOpened,
  Lock,
  MagicStick,
  Reading,
  Right,
} from '@element-plus/icons-vue'

import PageHeader from '@/components/PageHeader.vue'
import FileGlyph from '@/components/FileGlyph.vue'
import { contractApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import { formatFileSize } from '@/utils/format'

const router = useRouter()
const fileInput = ref(null)
const selectedFile = ref(null)
const dragging = ref(false)
const dragDepth = ref(0)
const title = ref('')
const contractType = ref('auto')
const uploading = ref(false)
const parsing = ref(false)
const progress = ref(0)
const maxSizeMb = 20
const maxSize = maxSizeMb * 1024 * 1024

const contractTypeOptions = [
  { value: 'auto', label: '自动识别', description: '根据文本判断类型' },
  { value: 'labor', label: '劳动合同', description: '试用期 / 社保 / 竞业' },
  { value: 'lease', label: '租赁合同', description: '租金 / 押金 / 维修' },
  { value: 'cooperation', label: '合作协议', description: '出资 / 分配 / 退出' },
  { value: 'general', label: '通用商事', description: '采购 / 开发 / 服务等' },
]

const workflow = [
  {
    title: '上传与解析',
    description: 'PyMuPDF / python-docx 提取正文、表格与条款结构。',
  },
  {
    title: '规则引擎初筛',
    description: '按内置规则识别关键词、异常表述和可能的风险项。',
  },
  {
    title: '大模型语义研判',
    description: '结合原文与初筛结果复核语义、定位证据并补充风险。',
  },
  {
    title: '报告整合与下载',
    description: '双引擎结果统一评分、分级，生成可下载的 Word 报告。',
  },
]

function openPicker() {
  if (uploading.value) return
  fileInput.value?.click()
}

function setFile(file) {
  if (!file) return
  const ext = (file.name.split('.').pop() || '').toLowerCase()
  if (ext === 'doc') {
    ElMessage.warning('暂不支持旧版 .doc，请在 Word 中另存为 .docx 后再上传。')
    return
  }
  if (!['pdf', 'docx'].includes(ext)) {
    ElMessage.warning('仅支持 PDF 与 Word（.docx）格式。')
    return
  }
  if (!file.size) {
    ElMessage.warning('文件为空，请重新选择。')
    return
  }
  if (file.size > maxSize) {
    ElMessage.warning(`文件超过 ${maxSizeMb} MB 限制，请压缩后重试。`)
    return
  }
  selectedFile.value = { file, name: file.name, ext, size: file.size }
  if (!title.value) title.value = file.name.replace(/\.[^.]+$/, '')
}

function onFileChange(event) {
  setFile(event.target.files?.[0])
  event.target.value = ''
}

function onDragEnter() {
  dragDepth.value += 1
  dragging.value = true
}

function onDragLeave() {
  dragDepth.value = Math.max(0, dragDepth.value - 1)
  if (dragDepth.value === 0) dragging.value = false
}

function onDrop(event) {
  dragDepth.value = 0
  dragging.value = false
  if (uploading.value) return
  const file = event.dataTransfer?.files?.[0]
  setFile(file)
}

function clearFile() {
  if (uploading.value) return
  selectedFile.value = null
  progress.value = 0
  if (fileInput.value) fileInput.value.value = ''
}

async function submit() {
  if (!selectedFile.value || uploading.value) return
  const formData = new FormData()
  formData.append('file', selectedFile.value.file)
  formData.append('contract_type', contractType.value)
  if (title.value.trim()) formData.append('title', title.value.trim())

  uploading.value = true
  parsing.value = false
  progress.value = 1

  try {
    const { data } = await contractApi.upload(formData, (event) => {
      if (event.total) {
        progress.value = Math.min(96, Math.round((event.loaded / event.total) * 100))
        if (progress.value >= 96) parsing.value = true
      }
    })
    progress.value = 100
    parsing.value = true
    ElMessage.success('合同已上传，审查任务已开始')
    await router.push({ name: 'review-detail', params: { id: data.review_id } })
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '合同上传失败，请稍后重试。'))
    uploading.value = false
    parsing.value = false
    progress.value = 0
  }
}
</script>

<style scoped>
.new-review {
  max-width: 1320px;
}

.visually-hidden {
  position: absolute !important;
  width: 1px;
  height: 1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.review-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.55fr) minmax(300px, 0.65fr);
  align-items: start;
  gap: 20px;
}

.upload-stage {
  padding: 30px 32px 24px;
}

.stage-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 22px;
}

.stage-label {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: var(--ink-muted);
  font-family: var(--font-mono);
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.stage-label i {
  display: inline-grid;
  width: 19px;
  height: 19px;
  place-items: center;
  border: 1px solid var(--line-strong);
  border-radius: 50%;
  color: var(--gold-deep);
  font-size: 7px;
  font-style: normal;
}

.stage-head h2 {
  margin-top: 8px;
  font-family: var(--font-serif);
  font-size: 23px;
  font-weight: 600;
  letter-spacing: -0.025em;
}

.stage-hint {
  margin-top: 4px;
  color: #a1a59d;
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.05em;
}

.dropzone {
  position: relative;
  display: flex;
  min-height: 326px;
  align-items: center;
  flex-direction: column;
  justify-content: center;
  padding: 34px 26px;
  overflow: hidden;
  border: 1px dashed #cfc4b0;
  border-radius: 16px;
  background:
    radial-gradient(circle at 50% 0%, rgba(203, 170, 113, 0.09), transparent 15rem),
    #fbf8f1;
  cursor: pointer;
  text-align: center;
  transition: border-color 0.2s ease, background 0.2s ease, transform 0.2s ease;
}

.dropzone:hover,
.dropzone.is-dragging {
  border-color: var(--teal);
  background:
    radial-gradient(circle at 50% 0%, rgba(27, 103, 88, 0.08), transparent 15rem),
    #f8faf6;
}

.dropzone.is-dragging {
  transform: scale(0.996);
}

.dropzone__rings {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 300px;
  height: 300px;
  pointer-events: none;
  transform: translate(-50%, -50%);
}

.dropzone__rings span {
  position: absolute;
  border: 1px solid rgba(27, 80, 68, 0.07);
  border-radius: 50%;
}

.dropzone__rings span:first-child {
  inset: 0;
}

.dropzone__rings span:last-child {
  inset: 55px;
  border-style: dashed;
}

.dropzone__icon {
  position: relative;
  z-index: 1;
  display: grid;
  width: 72px;
  height: 72px;
  place-items: center;
  border: 1px solid #ded2c0;
  border-radius: 18px;
  background: var(--surface);
  color: var(--forest);
  box-shadow: 0 12px 26px rgba(28, 51, 42, 0.08);
}

.dropzone__icon svg {
  width: 38px;
  height: 38px;
}

.dropzone h3 {
  position: relative;
  z-index: 1;
  margin-top: 18px;
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 21px;
  font-weight: 600;
}

.dropzone > p {
  position: relative;
  z-index: 1;
  margin-top: 5px;
  color: var(--ink-muted);
  font-size: 10.5px;
}

.dropzone__button {
  position: relative;
  z-index: 1;
  display: inline-flex;
  min-height: 36px;
  align-items: center;
  gap: 7px;
  margin-top: 18px;
  padding: 0 15px;
  border: 1px solid var(--forest);
  border-radius: 7px;
  background: var(--forest);
  color: #f8f4e9;
  font-size: 10.5px;
  font-weight: 550;
  transition: background 0.18s ease;
}

.dropzone:hover .dropzone__button {
  background: var(--teal-dark);
}

.dropzone__limits {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 22px;
  color: #9aa099;
  font-family: var(--font-mono);
  font-size: 7.5px;
  letter-spacing: 0.04em;
}

.dropzone__limits i {
  width: 2px;
  height: 2px;
  border-radius: 50%;
  background: #bfb8aa;
}

.file-selected {
  overflow: hidden;
  border: 1px solid #dcd4c5;
  border-radius: 15px;
  background: #fbf8f1;
}

.file-selected__head {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 22px 22px 19px;
}

.file-selected__meta {
  min-width: 0;
  flex: 1;
}

.file-selected__kicker {
  color: var(--success);
  font-family: var(--font-mono);
  font-size: 7.5px;
  font-weight: 600;
  letter-spacing: 0.11em;
  text-transform: uppercase;
}

.file-selected__meta h3 {
  overflow: hidden;
  margin-top: 3px;
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-selected__meta p {
  margin-top: 2px;
  color: var(--ink-muted);
  font-family: var(--font-mono);
  font-size: 8.5px;
  letter-spacing: 0.03em;
}

.file-remove {
  display: grid;
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  place-items: center;
  border: 1px solid var(--line);
  border-radius: 50%;
  background: var(--surface);
  color: var(--ink-muted);
  cursor: pointer;
  font-size: 13px;
  transition: border-color 0.18s ease, color 0.18s ease;
}

.file-remove:hover:not(:disabled) {
  border-color: #e3c1bc;
  color: var(--danger);
}

.file-selected__detail {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 22px;
  border-top: 1px solid var(--line);
  background: #f6f2e8;
  color: #8d958e;
  font-size: 8.5px;
}

.file-selected__detail span:first-child {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--success);
}

.title-field {
  margin-top: 22px;
}

.title-field label {
  display: block;
  margin-bottom: 7px;
  color: var(--ink-soft);
  font-size: 11px;
  font-weight: 550;
}

.title-field label span {
  margin-left: 4px;
  color: #a6aaa3;
  font-size: 9px;
  font-weight: 400;
}

.title-field :deep(.el-input__wrapper) {
  min-height: 41px;
  padding: 0 13px;
}

.type-field {
  margin-top: 17px;
}

.type-field > label {
  display: block;
  margin-bottom: 8px;
  color: var(--ink-soft);
  font-size: 11px;
  font-weight: 550;
}

.type-field > label span {
  margin-left: 4px;
  color: #a6aaa3;
  font-size: 9px;
  font-weight: 400;
}

.type-options {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.type-option {
  display: flex;
  min-width: 118px;
  flex: 1 1 118px;
  flex-direction: column;
  gap: 2px;
  padding: 9px 11px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: #fbf8f1;
  cursor: pointer;
  text-align: left;
  transition: border-color 0.18s ease, background 0.18s ease, box-shadow 0.18s ease;
}

.type-option:hover:not(:disabled) {
  border-color: #cdbfa6;
}

.type-option.active {
  border-color: #9dbcb1;
  background: #f1f7f4;
  box-shadow: 0 0 0 2px rgba(23, 104, 90, 0.07);
}

.type-option strong {
  color: var(--ink);
  font-size: 10.5px;
  font-weight: 550;
}

.type-option small {
  color: #929991;
  font-size: 8px;
  line-height: 1.5;
}

.type-option:disabled {
  cursor: wait;
  opacity: 0.65;
}

.upload-progress {
  margin-top: 19px;
  padding: 13px 15px;
  border: 1px solid #ded6c8;
  border-radius: 10px;
  background: #faf6ed;
}

.upload-progress__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--ink-soft);
  font-size: 10px;
}

.upload-progress__head strong {
  color: var(--teal);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 500;
}

.upload-progress__track {
  height: 4px;
  margin-top: 8px;
  overflow: hidden;
  border-radius: 99px;
  background: #e9e1d3;
}

.upload-progress__track span {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #225e4e, #c5a268);
  transition: width 0.3s ease;
}

.upload-progress p {
  margin-top: 7px;
  color: #9a9f98;
  font-size: 8.5px;
}

.submit-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 17px;
  margin-top: 22px;
  padding-top: 19px;
  border-top: 1px solid var(--line);
}

.submit-note {
  display: flex;
  max-width: 360px;
  align-items: flex-start;
  gap: 6px;
  color: #959c95;
  font-size: 8.5px;
  line-height: 1.6;
}

.submit-note :deep(.el-icon) {
  flex: 0 0 auto;
  margin-top: 2px;
  color: #b2a68f;
}

.review-submit {
  display: inline-flex;
  min-height: 43px;
  flex: 0 0 auto;
  align-items: center;
  gap: 7px;
  padding: 0 19px;
  border: 1px solid var(--forest);
  border-radius: 8px;
  background: var(--forest);
  color: #fbf6ea;
  cursor: pointer;
  font-size: 11.5px;
  font-weight: 550;
  box-shadow: 0 7px 16px rgba(18, 59, 50, 0.14);
  transition: background 0.18s ease, transform 0.18s ease, opacity 0.18s ease;
}

.review-submit:hover:not(:disabled) {
  background: var(--teal-dark);
  transform: translateY(-1px);
}

.review-submit:disabled {
  cursor: not-allowed;
  opacity: 0.44;
  box-shadow: none;
}

.review-submit__spinner {
  width: 13px;
  height: 13px;
  border: 1.5px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.review-aside {
  position: sticky;
  top: 98px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.workflow-card {
  padding: 24px 23px 20px;
  border: 1px solid var(--line);
  border-radius: var(--radius-lg);
  background: var(--surface);
}

.workflow-card h2 {
  margin-top: 7px;
  font-family: var(--font-serif);
  font-size: 21px;
  font-weight: 600;
  letter-spacing: -0.025em;
}

.workflow-intro {
  margin-top: 7px;
  color: var(--ink-muted);
  font-size: 9.5px;
  line-height: 1.8;
}

.workflow-list {
  display: flex;
  flex-direction: column;
  margin-top: 17px;
}

.workflow-list li {
  position: relative;
  display: flex;
  gap: 11px;
  padding-bottom: 20px;
}

.workflow-list li:last-child {
  padding-bottom: 0;
}

.workflow-list__number {
  position: relative;
  z-index: 1;
  display: grid;
  width: 24px;
  height: 24px;
  flex: 0 0 24px;
  place-items: center;
  border: 1px solid #ded5c5;
  border-radius: 50%;
  background: var(--surface);
  color: var(--gold-deep);
  font-family: var(--font-mono);
  font-size: 7px;
}

.workflow-list li:first-child .workflow-list__number {
  border-color: #c5d8d1;
  background: #f1f7f4;
  color: var(--teal);
}

.workflow-list li > div {
  padding-top: 1px;
}

.workflow-list strong {
  color: var(--ink);
  font-size: 10.5px;
  font-weight: 550;
}

.workflow-list p {
  margin-top: 2px;
  color: #969d96;
  font-size: 8.5px;
  line-height: 1.7;
}

.workflow-list__line {
  position: absolute;
  top: 26px;
  bottom: 2px;
  left: 12px;
  width: 1px;
  background: #ebe4d7;
}

.support-card {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  padding: 16px 17px;
  border: 1px solid var(--line);
  border-radius: var(--radius-md);
  background: var(--surface-soft);
}

.support-card__icon {
  display: grid;
  width: 28px;
  height: 28px;
  flex: 0 0 28px;
  place-items: center;
  border-radius: 7px;
  background: #f2e9d8;
  color: var(--gold-deep);
  font-size: 14px;
}

.support-card strong {
  color: var(--ink);
  font-size: 10px;
  font-weight: 550;
}

.support-card p {
  margin-top: 3px;
  color: #919891;
  font-size: 8.5px;
  line-height: 1.75;
}

.privacy-card {
  position: relative;
  padding: 19px 19px 16px;
  overflow: hidden;
  border-radius: var(--radius-md);
  background:
    radial-gradient(circle at 100% 0, rgba(205, 167, 106, 0.14), transparent 10rem),
    var(--forest);
  color: #f4eee1;
}

.privacy-card__stamp {
  position: absolute;
  top: 14px;
  right: 14px;
  padding: 2px 5px;
  border: 1px solid rgba(208, 169, 108, 0.24);
  border-radius: 3px;
  color: rgba(208, 169, 108, 0.46);
  font-family: var(--font-mono);
  font-size: 6px;
  letter-spacing: 0.12em;
}

.privacy-card__head {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #e3cfa9;
  font-size: 10px;
  font-weight: 550;
}

.privacy-card ul {
  display: flex;
  flex-direction: column;
  gap: 5px;
  margin-top: 12px;
}

.privacy-card li {
  position: relative;
  padding-left: 10px;
  color: rgba(244, 238, 225, 0.47);
  font-size: 8.5px;
}

.privacy-card li::before {
  position: absolute;
  top: 50%;
  left: 0;
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: rgba(208, 169, 108, 0.5);
  content: "";
  transform: translateY(-50%);
}

.privacy-card > p {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid rgba(244, 238, 225, 0.08);
  color: rgba(244, 238, 225, 0.24);
  font-size: 7.5px;
  line-height: 1.6;
}

@media (max-width: 1120px) {
  .review-layout {
    grid-template-columns: minmax(0, 1.4fr) minmax(290px, 0.7fr);
  }

  .upload-stage {
    padding-right: 24px;
    padding-left: 24px;
  }
}

@media (max-width: 920px) {
  .review-layout {
    grid-template-columns: 1fr;
  }

  .review-aside {
    position: static;
    display: grid;
    grid-template-columns: 1fr 1fr;
  }

  .workflow-card {
    grid-row: span 2;
  }
}

@media (max-width: 680px) {
  .upload-stage {
    padding: 21px 16px 17px;
  }

  .stage-head {
    margin-bottom: 16px;
  }

  .stage-hint {
    display: none;
  }

  .dropzone {
    min-height: 273px;
    padding: 26px 15px;
  }

  .dropzone__rings {
    width: 240px;
    height: 240px;
  }

  .dropzone h3 {
    font-size: 19px;
  }

  .dropzone > p {
    max-width: 250px;
    font-size: 9.5px;
  }

  .file-selected__head {
    align-items: flex-start;
    padding: 17px 14px;
  }

  .file-selected__meta h3 {
    font-size: 15px;
    white-space: normal;
  }

  .file-selected__detail {
    padding: 9px 14px;
  }

  .submit-row {
    align-items: stretch;
    flex-direction: column;
  }

  .review-submit {
    width: 100%;
    justify-content: center;
  }

  .review-aside {
    display: flex;
  }

  .workflow-card {
    padding: 21px 18px;
  }
}
</style>
