import http, { downloadReviewReport } from './http'

export const systemApi = {
  health() {
    return http.get('/health')
  },
}

export const authApi = {
  login(payload) {
    return http.post('/auth/login', payload)
  },
  register(payload) {
    return http.post('/auth/register', payload)
  },
  me() {
    return http.get('/auth/me')
  },
}

export const dashboardApi = {
  get() {
    return http.get('/dashboard')
  },
}

export const contractApi = {
  list(params) {
    return http.get('/contracts', { params })
  },
  get(id) {
    return http.get(`/contracts/${id}`)
  },
  upload(formData, onUploadProgress) {
    return http.post('/contracts', formData, {
      onUploadProgress,
      timeout: 300_000,
    })
  },
  createReview(id) {
    return http.post(`/contracts/${id}/reviews`)
  },
  remove(id) {
    return http.delete(`/contracts/${id}`)
  },
}

export const reviewApi = {
  list(params) {
    return http.get('/reviews', { params })
  },
  detail(id) {
    return http.get(`/reviews/${id}`)
  },
  status(id) {
    return http.get(`/reviews/${id}/status`)
  },
  retry(id) {
    return http.post(`/reviews/${id}/retry`)
  },
  reportMeta(id) {
    return http.get(`/reviews/${id}/report/meta`)
  },
  downloadReport(id, filename) {
    return downloadReviewReport(id, filename)
  },
}

export { downloadReviewReport }
