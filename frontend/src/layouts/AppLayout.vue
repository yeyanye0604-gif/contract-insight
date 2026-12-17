<template>
  <div class="app-shell">
    <aside class="sidebar">
      <router-link to="/dashboard" class="sidebar__brand">
        <BrandMark variant="light" />
      </router-link>

      <div class="sidebar__section-label">Workspace</div>
      <nav class="side-nav" aria-label="主导航">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="side-nav__item"
          :class="{ 'is-active': isActive(item) }"
        >
          <el-icon :size="17"><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
          <span v-if="item.to === '/reviews' && pendingCount" class="side-nav__badge">
            {{ pendingCount }}
          </span>
        </router-link>
      </nav>

      <div class="sidebar__spacer" />

      <div class="engine-card">
        <div class="engine-card__head">
          <span class="engine-card__label">Review Engine</span>
          <span class="engine-card__dot" :class="{ offline: engine.llm === '未启用' }" />
        </div>
        <div class="engine-card__title">双引擎合同审查</div>
        <div class="engine-card__row">
          <span>规则引擎</span>
          <strong>已启用</strong>
        </div>
        <div class="engine-card__row">
          <span>大模型</span>
          <strong>{{ engine.llm }}</strong>
        </div>
        <p>规则初筛 → 模型研判 → 风险整合</p>
      </div>

      <div class="sidebar__user">
        <el-dropdown trigger="click" placement="top-start" @command="handleUserCommand">
          <button type="button" class="user-trigger">
            <span class="user-avatar">{{ avatarLetter }}</span>
            <span class="user-meta">
              <strong>{{ auth.displayName }}</strong>
              <small>@{{ auth.user?.username }}</small>
            </span>
            <el-icon class="user-more"><MoreFilled /></el-icon>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="account">
                <el-icon><User /></el-icon>账户信息
              </el-dropdown-item>
              <el-dropdown-item divided command="logout">
                <el-icon><SwitchButton /></el-icon>退出登录
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <p class="sidebar__legal">辅助审查 · 不替代执业律师意见</p>
      </div>
    </aside>

    <div class="main-column">
      <header class="topbar">
        <div class="topbar__left">
          <button
            type="button"
            class="icon-button mobile-menu"
            aria-label="打开导航菜单"
            @click="drawerOpen = true"
          >
            <el-icon><Menu /></el-icon>
          </button>
          <div class="topbar__heading">
            <span>{{ route.meta.eyebrow || 'Contract insight' }}</span>
            <h2>{{ route.meta.title || '合同慧眼' }}</h2>
          </div>
        </div>
        <div class="topbar__right">
          <span class="topbar__date">{{ today }}</span>
          <router-link to="/reviews/new" class="quick-create">
            <el-icon><Plus /></el-icon>
            <span>新建审查</span>
          </router-link>
        </div>
      </header>

      <main class="main-content">
        <router-view v-slot="{ Component }">
          <transition name="page-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>

    <el-drawer
      v-model="drawerOpen"
      direction="ltr"
      size="278px"
      :with-header="false"
      class="mobile-drawer"
    >
      <div class="drawer-inner">
        <div class="drawer-brand">
          <BrandMark variant="light" />
          <button type="button" class="icon-button drawer-close" @click="drawerOpen = false">
            <el-icon><Close /></el-icon>
          </button>
        </div>
        <div class="sidebar__section-label">Workspace</div>
        <nav class="side-nav" aria-label="移动端导航">
          <router-link
            v-for="item in navItems"
            :key="item.to"
            :to="item.to"
            class="side-nav__item"
            :class="{ 'is-active': isActive(item) }"
            @click="drawerOpen = false"
          >
            <el-icon :size="17"><component :is="item.icon" /></el-icon>
            <span>{{ item.label }}</span>
          </router-link>
        </nav>
        <div class="drawer-user">
          <span class="user-avatar">{{ avatarLetter }}</span>
          <div>
            <strong>{{ auth.displayName }}</strong>
            <small>@{{ auth.user?.username }}</small>
          </div>
          <button type="button" class="drawer-logout" @click="logout">退出</button>
        </div>
      </div>
    </el-drawer>

    <el-dialog v-model="accountOpen" title="账户信息" width="420px">
      <div class="account-panel">
        <div class="account-panel__avatar">{{ avatarLetter }}</div>
        <div class="account-panel__name">{{ auth.displayName }}</div>
        <div class="account-panel__row">
          <span>用户名</span>
          <strong>@{{ auth.user?.username }}</strong>
        </div>
        <div class="account-panel__row">
          <span>邮箱</span>
          <strong>{{ auth.user?.email || '未绑定' }}</strong>
        </div>
        <div class="account-panel__row">
          <span>账户状态</span>
          <strong class="text-success">正常</strong>
        </div>
      </div>
      <template #footer>
        <el-button @click="accountOpen = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Close,
  DataBoard,
  DocumentAdd,
  Files,
  FolderOpened,
  Menu,
  MoreFilled,
  Plus,
  SwitchButton,
  User,
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'

import { systemApi } from '@/api'
import BrandMark from '@/components/BrandMark.vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const drawerOpen = ref(false)
const accountOpen = ref(false)
const pendingCount = ref(0)
const engine = ref({ llm: '连接中' })

const navItems = [
  { label: '工作台', to: '/dashboard', icon: DataBoard },
  { label: '新建审查', to: '/reviews/new', icon: DocumentAdd },
  { label: '审查记录', to: '/reviews', icon: Files },
  { label: '合同文件', to: '/contracts', icon: FolderOpened },
]

const today = dayjs().format('YYYY.MM.DD')
const avatarLetter = computed(() => (auth.displayName || '用').trim().slice(0, 1))

function isActive(item) {
  if (item.to === '/reviews') {
    return route.path === '/reviews' || /^\/reviews\/\d+/.test(route.path)
  }
  return route.path === item.to
}

async function handleUserCommand(command) {
  if (command === 'account') {
    accountOpen.value = true
    return
  }
  if (command === 'logout') {
    try {
      await ElMessageBox.confirm('确定要退出当前账户吗？', '退出登录', {
        confirmButtonText: '退出',
        cancelButtonText: '取消',
        type: 'warning',
      })
      await logout()
    } catch {
      // 用户取消
    }
  }
}

async function logout() {
  auth.logout()
  drawerOpen.value = false
  ElMessage.success('已安全退出')
  await router.replace({ name: 'login' })
}

onMounted(async () => {
  try {
    const { data } = await systemApi.health()
    const mode = data.llm_provider
    engine.value.llm =
      mode === 'mock' ? '演示模式' : mode === 'disabled' ? '未启用' : data.llm_model || '已启用'
  } catch {
    engine.value.llm = '状态未知'
  }
})
</script>

<style scoped>
.app-shell {
  display: flex;
  min-height: 100vh;
  background:
    radial-gradient(circle at 92% 4%, rgba(196, 149, 85, 0.09), transparent 24rem),
    var(--paper);
}

.sidebar {
  position: fixed;
  z-index: 60;
  top: 0;
  left: 0;
  display: flex;
  width: 258px;
  height: 100vh;
  flex-direction: column;
  padding: 26px 17px 18px;
  overflow: hidden;
  background:
    radial-gradient(circle at 0 0, rgba(207, 170, 107, 0.16), transparent 19rem),
    linear-gradient(158deg, #153f35 0%, #0d2e27 52%, #09251f 100%);
  color: #f1ecdf;
}

.sidebar::before {
  position: absolute;
  top: 0;
  right: 0;
  width: 1px;
  height: 100%;
  background: linear-gradient(transparent, rgba(210, 171, 109, 0.35), transparent);
  content: "";
}

.sidebar::after {
  position: absolute;
  right: -105px;
  bottom: 128px;
  width: 220px;
  height: 220px;
  border: 1px solid rgba(210, 171, 109, 0.12);
  border-radius: 50%;
  content: "";
  pointer-events: none;
}

.sidebar__brand {
  display: block;
  width: fit-content;
  margin: 0 8px 42px;
}

.sidebar__section-label {
  margin: 0 12px 12px;
  color: rgba(241, 236, 223, 0.38);
  font-family: var(--font-mono);
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}

.side-nav {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.side-nav__item {
  position: relative;
  display: flex;
  min-height: 43px;
  align-items: center;
  gap: 11px;
  padding: 0 13px;
  border: 1px solid transparent;
  border-radius: 9px;
  color: rgba(243, 238, 226, 0.65);
  font-size: 13px;
  font-weight: 500;
  transition: color 0.18s ease, background 0.18s ease, transform 0.18s ease;
}

.side-nav__item:hover {
  background: rgba(255, 255, 255, 0.045);
  color: #f7f3e8;
}

.side-nav__item.is-active {
  border-color: rgba(210, 171, 109, 0.16);
  background: rgba(255, 255, 255, 0.085);
  color: #fffaf0;
  font-weight: 600;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04);
}

.side-nav__item.is-active::before {
  position: absolute;
  top: 50%;
  left: -2px;
  width: 2px;
  height: 17px;
  border-radius: 2px;
  background: #d2ab6d;
  content: "";
  transform: translateY(-50%);
}

.side-nav__item :deep(.el-icon) {
  color: rgba(241, 236, 223, 0.45);
}

.side-nav__item.is-active :deep(.el-icon) {
  color: #d2ab6d;
}

.side-nav__badge {
  min-width: 18px;
  margin-left: auto;
  padding: 1px 5px;
  border-radius: 99px;
  background: rgba(210, 171, 109, 0.17);
  color: #e7c996;
  font-family: var(--font-mono);
  font-size: 9px;
  text-align: center;
}

.sidebar__spacer {
  flex: 1;
  min-height: 22px;
}

.engine-card {
  position: relative;
  z-index: 1;
  padding: 15px 14px 13px;
  border: 1px solid rgba(210, 171, 109, 0.15);
  border-radius: 13px;
  background: rgba(255, 255, 255, 0.035);
}

.engine-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 5px;
}

.engine-card__label {
  color: rgba(210, 171, 109, 0.76);
  font-family: var(--font-mono);
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.engine-card__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #7eb89b;
  box-shadow: 0 0 0 3px rgba(126, 184, 155, 0.09);
}

.engine-card__dot.offline {
  background: #c28e51;
  box-shadow: 0 0 0 3px rgba(194, 142, 81, 0.09);
}

.engine-card__title {
  margin-bottom: 10px;
  color: #f7f3e8;
  font-family: var(--font-serif);
  font-size: 14px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.engine-card__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 4px 0;
  border-bottom: 1px dashed rgba(241, 236, 223, 0.08);
  color: rgba(241, 236, 223, 0.44);
  font-size: 10px;
}

.engine-card__row strong {
  color: rgba(241, 236, 223, 0.72);
  font-size: 10px;
  font-weight: 500;
}

.engine-card p {
  margin-top: 9px;
  color: rgba(241, 236, 223, 0.3);
  font-size: 8.5px;
  letter-spacing: 0.03em;
}

.sidebar__user {
  position: relative;
  z-index: 1;
  margin-top: 16px;
  padding: 14px 4px 0;
  border-top: 1px solid rgba(241, 236, 223, 0.09);
}

.user-trigger {
  display: flex;
  width: 100%;
  align-items: center;
  gap: 9px;
  padding: 4px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  cursor: pointer;
  text-align: left;
  transition: background 0.18s ease;
}

.user-trigger:hover {
  background: rgba(255, 255, 255, 0.045);
}

.user-avatar {
  display: grid;
  width: 32px;
  height: 32px;
  flex: 0 0 32px;
  place-items: center;
  border: 1px solid rgba(210, 171, 109, 0.42);
  border-radius: 50%;
  background: rgba(210, 171, 109, 0.12);
  color: #ecd5ac;
  font-family: var(--font-serif);
  font-size: 14px;
  font-weight: 600;
}

.user-meta {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
}

.user-meta strong {
  overflow: hidden;
  color: #f1ecdf;
  font-size: 11.5px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-meta small {
  color: rgba(241, 236, 223, 0.31);
  font-family: var(--font-mono);
  font-size: 8.5px;
}

.user-more {
  color: rgba(241, 236, 223, 0.3) !important;
}

.sidebar__legal {
  margin-top: 10px;
  color: rgba(241, 236, 223, 0.22);
  font-size: 8px;
  letter-spacing: 0.04em;
  text-align: center;
}

.main-column {
  display: flex;
  width: calc(100% - 258px);
  min-width: 0;
  min-height: 100vh;
  flex-direction: column;
  margin-left: 258px;
}

.topbar {
  position: sticky;
  z-index: 40;
  top: 0;
  display: flex;
  min-height: 76px;
  align-items: center;
  justify-content: space-between;
  gap: 22px;
  padding: 0 38px;
  border-bottom: 1px solid rgba(214, 205, 188, 0.66);
  background: rgba(244, 240, 230, 0.86);
  backdrop-filter: blur(16px);
}

.topbar__left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.topbar__heading {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.topbar__heading span {
  color: var(--ink-muted);
  font-size: 8.5px;
  font-weight: 650;
  letter-spacing: 0.16em;
  line-height: 1.2;
  text-transform: uppercase;
}

.topbar__heading h2 {
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 600;
  letter-spacing: -0.01em;
  line-height: 1.4;
}

.topbar__right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.topbar__date {
  color: var(--ink-muted);
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.04em;
}

.quick-create {
  display: inline-flex;
  min-height: 36px;
  align-items: center;
  gap: 6px;
  padding: 0 14px;
  border: 1px solid var(--forest);
  border-radius: 8px;
  background: var(--forest);
  color: #f9f5eb;
  font-size: 11.5px;
  font-weight: 550;
  box-shadow: 0 5px 14px rgba(18, 59, 50, 0.13);
  transition: background 0.18s ease, transform 0.18s ease;
}

.quick-create:hover {
  background: var(--teal-dark);
  transform: translateY(-1px);
}

.main-content {
  flex: 1;
  padding-top: 32px;
}

.icon-button {
  display: grid;
  width: 36px;
  height: 36px;
  place-items: center;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: rgba(255, 253, 248, 0.7);
  cursor: pointer;
  transition: background 0.18s ease;
}

.icon-button:hover {
  background: var(--surface);
}

.mobile-menu {
  display: none;
}

.account-panel {
  display: flex;
  align-items: center;
  flex-direction: column;
  padding: 8px 20px 12px;
}

.account-panel__avatar {
  display: grid;
  width: 64px;
  height: 64px;
  margin-bottom: 10px;
  place-items: center;
  border: 1px solid #d7c6a8;
  border-radius: 50%;
  background: var(--gold-soft);
  color: var(--forest);
  font-family: var(--font-serif);
  font-size: 26px;
  font-weight: 600;
}

.account-panel__name {
  margin-bottom: 22px;
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
}

.account-panel__row {
  display: flex;
  width: 100%;
  justify-content: space-between;
  padding: 12px 2px;
  border-bottom: 1px solid var(--line);
  color: var(--ink-muted);
  font-size: 12px;
}

.account-panel__row strong {
  color: var(--ink);
  font-weight: 550;
}

.drawer-inner {
  display: flex;
  height: 100%;
  flex-direction: column;
  padding: 24px 17px;
  background: linear-gradient(158deg, #153f35 0%, #0c2c25 100%);
  color: #f1ecdf;
}

.drawer-brand {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 34px;
  padding: 0 8px;
}

.drawer-close {
  border-color: rgba(255, 255, 255, 0.14);
  background: rgba(255, 255, 255, 0.05);
  color: #f1ecdf;
}

.drawer-inner .side-nav__item {
  min-height: 48px;
  font-size: 14px;
}

.drawer-user {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: auto;
  padding-top: 18px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.drawer-user > div {
  display: flex;
  min-width: 0;
  flex: 1;
  flex-direction: column;
}

.drawer-user strong {
  font-size: 12px;
  font-weight: 500;
}

.drawer-user small {
  color: rgba(241, 236, 223, 0.38);
  font-family: var(--font-mono);
  font-size: 9px;
}

.drawer-logout {
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 6px;
  background: transparent;
  color: rgba(241, 236, 223, 0.66);
  font-size: 10px;
  padding: 4px 8px;
  cursor: pointer;
}

:global(.mobile-drawer .el-drawer__body) {
  padding: 0;
}

@media (max-width: 1080px) {
  .sidebar {
    width: 226px;
  }

  .main-column {
    width: calc(100% - 226px);
    margin-left: 226px;
  }

  .topbar {
    padding: 0 26px;
  }

  .topbar__date {
    display: none;
  }
}

@media (max-width: 860px) {
  .sidebar {
    display: none;
  }

  .main-column {
    width: 100%;
    margin-left: 0;
  }

  .mobile-menu {
    display: grid;
  }

  .topbar {
    min-height: 67px;
    padding: 0 16px;
  }

  .topbar__heading span {
    display: none;
  }

  .topbar__heading h2 {
    font-size: 16px;
  }

  .main-content {
    padding-top: 22px;
  }

  .quick-create {
    min-height: 33px;
    padding: 0 11px;
    font-size: 10.5px;
  }

  .quick-create span {
    display: none;
  }
}
</style>
