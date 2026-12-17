import dayjs from 'dayjs'

export function parseServerDate(value) {
  if (!value) return null
  let source = String(value)
  const hasTimezone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(source)
  if (!hasTimezone) source = `${source}Z`
  const parsed = dayjs(source)
  return parsed.isValid() ? parsed : null
}

export function formatDateTime(value, fallback = '—') {
  const date = parseServerDate(value)
  return date ? date.format('YYYY.MM.DD HH:mm') : fallback
}

export function formatDate(value, fallback = '—') {
  const date = parseServerDate(value)
  return date ? date.format('YYYY.MM.DD') : fallback
}

export function formatTime(value, fallback = '—') {
  const date = parseServerDate(value)
  return date ? date.format('HH:mm') : fallback
}

export function relativeTime(value) {
  const date = parseServerDate(value)
  if (!date) return '—'
  const diff = dayjs().diff(date, 'minute')
  if (diff < 1) return '刚刚'
  if (diff < 60) return `${diff} 分钟前`
  if (diff < 60 * 24) return `${Math.floor(diff / 60)} 小时前`
  if (diff < 60 * 24 * 7) return `${Math.floor(diff / (60 * 24))} 天前`
  return date.format('MM月DD日')
}

export function formatFileSize(bytes) {
  if (!bytes && bytes !== 0) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function formatNumber(value) {
  return Number(value || 0).toLocaleString('zh-CN')
}

export function formatDuration(ms) {
  if (!ms && ms !== 0) return '—'
  if (ms < 1000) return `${ms} 毫秒`
  if (ms < 60_000) return `${(ms / 1000).toFixed(1)} 秒`
  return `${Math.floor(ms / 60_000)} 分 ${Math.round((ms % 60_000) / 1000)} 秒`
}

export function greeting() {
  const hour = dayjs().hour()
  if (hour < 6) return '夜深了'
  if (hour < 11) return '早上好'
  if (hour < 14) return '中午好'
  if (hour < 18) return '下午好'
  return '晚上好'
}

export function todayLabel() {
  const date = dayjs()
  const weekday = ['日', '一', '二', '三', '四', '五', '六'][date.day()]
  return `${date.format('YYYY年M月D日')} · 星期${weekday}`
}

export function riskClass(level) {
  if (level === '高风险') return 'high'
  if (level === '中风险') return 'medium'
  if (level === '低风险') return 'low'
  return 'neutral'
}

export function riskShort(level) {
  if (level === '高风险') return '高'
  if (level === '中风险') return '中'
  if (level === '低风险') return '低'
  return '—'
}
