import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/AuthView.vue'),
    meta: { title: '登录', guest: true },
  },
  {
    path: '/',
    component: () => import('@/layouts/AppLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        redirect: '/dashboard',
      },
      {
        path: 'dashboard',
        name: 'dashboard',
        component: () => import('@/views/DashboardView.vue'),
        meta: { title: '工作台', eyebrow: 'Overview' },
      },
      {
        path: 'reviews/new',
        name: 'new-review',
        component: () => import('@/views/NewReviewView.vue'),
        meta: { title: '新建审查', eyebrow: 'New review' },
      },
      {
        path: 'reviews',
        name: 'reviews',
        component: () => import('@/views/ReviewListView.vue'),
        meta: { title: '审查记录', eyebrow: 'Reviews' },
      },
      {
        path: 'reviews/:id',
        name: 'review-detail',
        component: () => import('@/views/ReviewDetailView.vue'),
        meta: { title: '审查详情', eyebrow: 'Review detail' },
      },
      {
        path: 'contracts',
        name: 'contracts',
        component: () => import('@/views/ContractsView.vue'),
        meta: { title: '合同文件', eyebrow: 'Contracts' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: '页面不存在' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0, behavior: 'smooth' }
  },
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  document.title = to.meta.title ? `${to.meta.title} · 合同慧眼` : '合同慧眼'

  if (to.meta.requiresAuth) {
    if (!auth.token) {
      return { name: 'login', query: { redirect: to.fullPath } }
    }
    if (!auth.user) {
      try {
        await auth.fetchMe()
      } catch {
        auth.logout()
        return { name: 'login', query: { redirect: to.fullPath } }
      }
    }
  }

  if (to.meta.guest && auth.token) {
    return { name: 'dashboard' }
  }
  return true
})

export default router
