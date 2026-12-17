import axios from 'axios'

export const TOKEN_KEY = 'ci_token'
export const USER_KEY = 'ci_user'

const http = axios.create({
  baseURL: '/api',
  timeout: 180_000,
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const url = error.config?.url || ''
    const isAuthRequest = url.includes('/auth/login') || url.includes('/auth/register')
    if (status === 401 && !isAuthRequest) {
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_KEY)
      if (!window.location.pathname.startsWith('/login')) {
        const redirect = encodeURIComponent(
          `${window.location.pathname}${window.location.search}`,
        )
        window.location.assign(`/login?redirect=${redirect}`)
      }
    }
    return Promise.reject(error)
  },
)

export function getErrorMessage(error, fallback = '操作失败，请稍后重试。') {
  if (!error) return fallback
  if (typeof error === 'string') return error
  const detail = error.response?.data?.detail
  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail)) {
    const message = detail
      .map((item) => item?.msg || item?.message)
      .filter(Boolean)
      .join('；')
    if (message) return message
  }
  if (error.code === 'ECONNABORTED') return '请求超时，请检查网络后重试。'
  if (!error.response) return '无法连接服务器，请确认后端服务已启动。'
  return error.message || fallback
}

async function blobErrorMessage(error, fallback) {
  const data = error?.response?.data
  if (data instanceof Blob) {
    try {
      const text = await data.text()
      const parsed = JSON.parse(text)
      if (parsed.detail) return parsed.detail
    } catch {
      // ignore
    }
  }
  return getErrorMessage(error, fallback)
}

function parseContentDisposition(header, fallback) {
  if (!header) return fallback
  const utf8Match = header.match(/filename\*=UTF-8''([^;]+)/i)
  if (utf8Match?.[1]) {
    try {
      return decodeURIComponent(utf8Match[1])
    } catch {
      return fallback
    }
  }
  const plainMatch = header.match(/filename="?([^";]+)"?/i)
  return plainMatch?.[1] || fallback
}

export async function downloadReviewReport(reviewId, fallbackName = '合同审查报告.docx') {
  try {
    const response = await http.get(`/reviews/${reviewId}/report/download`, {
      responseType: 'blob',
      timeout: 120_000,
    })
    const filename = parseContentDisposition(
      response.headers['content-disposition'],
      fallbackName,
    )
    const url = URL.createObjectURL(
      new Blob([response.data], {
        type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      }),
    )
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = filename
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 2000)
    return filename
  } catch (error) {
    throw new Error(await blobErrorMessage(error, '报告下载失败，请稍后重试。'))
  }
}

export default http
