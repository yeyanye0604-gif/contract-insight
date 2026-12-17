<template>
  <div class="auth-page">
    <section class="auth-stage">
      <div class="stage-grid" aria-hidden="true" />
      <div class="stage-glow" aria-hidden="true" />
      <header class="stage-brand">
        <BrandMark variant="light" />
        <span class="stage-brand__tag">Intelligent Legal Review</span>
      </header>

      <div class="stage-copy">
        <div class="stage-kicker">
          <span class="stage-kicker__dot" />
          规则引擎 × 大模型双引擎审查
        </div>
        <h1>让每一份合同，<br /><em>都经得起推敲。</em></h1>
        <p>
          读懂条款，识别风险，给出可执行的修改建议。<br />
          从一份 PDF 或 Word，到一份完整的审查报告。
        </p>
      </div>

      <div class="stage-visual" aria-hidden="true">
        <div class="document-stack">
          <div class="doc-sheet doc-sheet--back" />
          <div class="doc-sheet doc-sheet--mid" />
          <div class="doc-sheet doc-sheet--front">
            <div class="doc-head">
              <span class="doc-title">技术开发合同</span>
              <span class="doc-no">NO. CI-2026-016</span>
            </div>
            <div class="doc-rule" />
            <div class="doc-line doc-line--w72" />
            <div class="doc-line doc-line--w88" />
            <div class="doc-line doc-line--w62" />
            <div class="doc-clause">
              <span class="doc-clause__num">第六条</span>
              <p>
                甲方有权<span class="doc-mark">随时无条件解除</span>本合同，
                无需提前通知乙方。
              </p>
              <span class="doc-risk-tag"><i>!</i> 高风险</span>
            </div>
            <div class="doc-line doc-line--w80" />
            <div class="doc-line doc-line--w48" />
            <div class="doc-stamp">审</div>
          </div>
          <div class="scan-line" />
          <div class="floating-note floating-note--top">
            <span class="floating-note__icon"><el-icon><Select /></el-icon></span>
            <div>
              <strong>规则引擎初筛</strong>
              <span>关键词与条款定位</span>
            </div>
          </div>
          <div class="floating-note floating-note--bottom">
            <span class="floating-note__score">86</span>
            <div>
              <strong>风险指数</strong>
              <span>建议优先修订 3 项</span>
            </div>
          </div>
        </div>
      </div>

      <footer class="stage-footer">
        <div class="stage-feature">
          <span>01</span>
          <strong>合同解析</strong>
          <small>PDF / Word</small>
        </div>
        <div class="stage-feature">
          <span>02</span>
          <strong>双引擎审查</strong>
          <small>规则 + 大模型</small>
        </div>
        <div class="stage-feature">
          <span>03</span>
          <strong>审查报告</strong>
          <small>一键下载</small>
        </div>
      </footer>
    </section>

    <section class="auth-panel">
      <div class="mobile-brand">
        <BrandMark />
      </div>

      <div class="auth-card">
        <div class="auth-card__head">
          <span class="eyebrow">Secure workspace</span>
          <h2>{{ isRegister ? '创建你的审查空间' : '欢迎回来' }}</h2>
          <p>{{ isRegister ? '注册后即可上传合同并生成审查报告。' : '登录后继续你的合同审查工作。' }}</p>
        </div>

        <div class="mode-switch" role="tablist" aria-label="登录或注册">
          <button
            type="button"
            :class="{ active: !isRegister }"
            role="tab"
            :aria-selected="!isRegister"
            @click="setMode(false)"
          >
            登录
          </button>
          <button
            type="button"
            :class="{ active: isRegister }"
            role="tab"
            :aria-selected="isRegister"
            @click="setMode(true)"
          >
            注册
          </button>
          <span class="mode-switch__thumb" :class="{ 'is-register': isRegister }" />
        </div>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          :validate-on-rule-change="false"
          label-position="top"
          class="auth-form"
          @submit.prevent="submit"
        >
          <el-form-item label="用户名" prop="username">
            <el-input
              v-model="form.username"
              size="large"
              placeholder="请输入用户名"
              autocomplete="username"
              :prefix-icon="User"
            />
          </el-form-item>
          <el-form-item v-if="isRegister" label="显示名称" prop="display_name">
            <el-input
              v-model="form.display_name"
              size="large"
              placeholder="例如：林律师 / 法务小王"
              :prefix-icon="Postcard"
            />
          </el-form-item>
          <el-form-item v-if="isRegister" label="邮箱（选填）" prop="email">
            <el-input
              v-model="form.email"
              size="large"
              placeholder="用于账户通知"
              autocomplete="email"
              :prefix-icon="Message"
            />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              size="large"
              type="password"
              show-password
              placeholder="请输入密码"
              :autocomplete="isRegister ? 'new-password' : 'current-password'"
              :prefix-icon="Lock"
              @keyup.enter="submit"
            />
          </el-form-item>
          <el-form-item v-if="isRegister" label="确认密码" prop="confirm_password">
            <el-input
              v-model="form.confirm_password"
              size="large"
              type="password"
              show-password
              placeholder="请再次输入密码"
              autocomplete="new-password"
              :prefix-icon="Lock"
              @keyup.enter="submit"
            />
          </el-form-item>

          <button type="submit" class="auth-submit" :disabled="auth.loading">
            <span v-if="auth.loading" class="auth-submit__spinner" />
            <span>{{ auth.loading ? '正在进入…' : isRegister ? '创建账户' : '进入工作台' }}</span>
            <el-icon v-if="!auth.loading"><Right /></el-icon>
          </button>
        </el-form>

        <template v-if="demoEnabled">
          <div class="demo-separator"><span>快速体验</span></div>
          <button type="button" class="demo-login" :disabled="auth.loading" @click="demoLogin">
            <span class="demo-login__icon"><el-icon><MagicStick /></el-icon></span>
            <span>
              <strong>使用演示账号</strong>
              <small>demo / Demo@123456</small>
            </span>
            <el-icon class="demo-login__arrow"><Right /></el-icon>
          </button>
        </template>

        <p class="auth-terms">
          继续即表示你同意仅将本系统用于合法的合同审阅目的。
          自动审查结果不构成正式法律意见。
        </p>
      </div>

      <footer class="auth-copyright">
        <span>© 2026 合同慧眼</span>
        <span>合同数据加密存储 · 仅本人可见</span>
      </footer>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, MagicStick, Message, Postcard, Right, Select, User } from '@element-plus/icons-vue'

import BrandMark from '@/components/BrandMark.vue'
import { systemApi } from '@/api'
import { getErrorMessage } from '@/api/http'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const isRegister = ref(false)
const demoEnabled = ref(false)
const formRef = ref(null)
const form = reactive({
  username: '',
  display_name: '',
  email: '',
  password: '',
  confirm_password: '',
})

const rules = computed(() => ({
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    {
      pattern: /^[A-Za-z0-9_]{3,32}$/,
      message: '用户名为 3-32 位英文、数字或下划线',
      trigger: 'blur',
    },
  ],
  display_name: isRegister.value
    ? [{ required: true, message: '请输入显示名称', trigger: 'blur' }]
    : [],
  email: isRegister.value
    ? [{ type: 'email', message: '请输入有效的邮箱地址', trigger: 'blur' }]
    : [],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    ...(isRegister.value
      ? [
          { min: 8, max: 64, message: '密码长度为 8-64 位', trigger: 'blur' },
          {
            pattern: /^(?=.*[A-Za-z])(?=.*\d).+$/,
            message: '密码需同时包含字母和数字',
            trigger: 'blur',
          },
        ]
      : []),
  ],
  confirm_password: isRegister.value
    ? [
        { required: true, message: '请再次输入密码', trigger: 'blur' },
        {
          validator: (_rule, value, callback) => {
            if (value !== form.password) callback(new Error('两次输入的密码不一致'))
            else callback()
          },
          trigger: 'blur',
        },
      ]
    : [],
}))

async function setMode(registerMode) {
  if (isRegister.value === registerMode) return
  isRegister.value = registerMode
  await nextTick()
  formRef.value?.clearValidate()
}

function safeRedirect() {
  const target = typeof route.query.redirect === 'string' ? route.query.redirect : ''
  return target.startsWith('/') && !target.startsWith('//') ? target : '/dashboard'
}

async function submit() {
  if (auth.loading) return
  try {
    await formRef.value?.validate()
  } catch {
    return
  }

  try {
    if (isRegister.value) {
      if (form.password !== form.confirm_password) {
        ElMessage.warning('两次输入的密码不一致')
        return
      }
      await auth.register({
        username: form.username.trim(),
        password: form.password,
        display_name: form.display_name.trim(),
        email: form.email.trim() || null,
      })
      ElMessage.success('账户已创建，欢迎使用合同慧眼')
    } else {
      await auth.login({
        username: form.username.trim(),
        password: form.password,
      })
      ElMessage.success('登录成功')
    }
    await router.replace(safeRedirect())
  } catch (error) {
    ElMessage.error(getErrorMessage(error, isRegister.value ? '注册失败' : '登录失败'))
  }
}

onMounted(async () => {
  try {
    const { data } = await systemApi.health()
    demoEnabled.value = Boolean(
      data.demo_login_enabled && data.demo_default_credentials,
    )
  } catch {
    demoEnabled.value = false
  }
})

async function demoLogin() {
  if (auth.loading) return
  form.username = 'demo'
  form.password = 'Demo@123456'
  isRegister.value = false
  try {
    await auth.login({ username: 'demo', password: 'Demo@123456' })
    ElMessage.success('已进入演示空间')
    await router.replace(safeRedirect())
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '演示账号登录失败，请检查后端是否已初始化演示账号。'))
  }
}
</script>

<style scoped>
.auth-page {
  display: grid;
  min-height: 100vh;
  grid-template-columns: minmax(520px, 1.2fr) minmax(460px, 0.8fr);
  background: var(--paper);
}

.auth-stage {
  position: relative;
  display: flex;
  min-height: 100vh;
  flex-direction: column;
  padding: 34px 54px 28px;
  overflow: hidden;
  background:
    radial-gradient(circle at 78% 22%, rgba(202, 162, 99, 0.15), transparent 22rem),
    radial-gradient(circle at 10% 92%, rgba(80, 138, 118, 0.13), transparent 25rem),
    linear-gradient(148deg, #173f35 0%, #0e2e27 48%, #08241e 100%);
  color: #f4efe3;
}

.stage-grid {
  position: absolute;
  inset: 0;
  opacity: 0.19;
  background-image:
    linear-gradient(rgba(236, 226, 207, 0.12) 1px, transparent 1px),
    linear-gradient(90deg, rgba(236, 226, 207, 0.12) 1px, transparent 1px);
  background-size: 62px 62px;
  mask-image: linear-gradient(to bottom, black, transparent 82%);
}

.stage-glow {
  position: absolute;
  top: -210px;
  right: -140px;
  width: 520px;
  height: 520px;
  border: 1px solid rgba(208, 169, 106, 0.17);
  border-radius: 50%;
}

.stage-glow::before,
.stage-glow::after {
  position: absolute;
  border: 1px solid rgba(208, 169, 106, 0.1);
  border-radius: 50%;
  content: "";
}

.stage-glow::before {
  inset: 62px;
}

.stage-glow::after {
  inset: 142px;
}

.stage-brand {
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.stage-brand__tag {
  color: rgba(236, 226, 207, 0.34);
  font-family: var(--font-mono);
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 0.13em;
  text-transform: uppercase;
}

.stage-copy {
  position: relative;
  z-index: 2;
  max-width: 590px;
  margin-top: clamp(48px, 8vh, 94px);
}

.stage-kicker {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  min-height: 27px;
  padding: 3px 11px;
  border: 1px solid rgba(220, 190, 139, 0.2);
  border-radius: 99px;
  background: rgba(255, 255, 255, 0.035);
  color: rgba(244, 239, 227, 0.6);
  font-size: 10px;
  letter-spacing: 0.08em;
}

.stage-kicker__dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: #d0ab6d;
  box-shadow: 0 0 0 4px rgba(208, 171, 109, 0.08);
}

.stage-copy h1 {
  margin-top: 25px;
  font-family: var(--font-serif);
  font-size: clamp(38px, 4.3vw, 61px);
  font-weight: 500;
  letter-spacing: -0.045em;
  line-height: 1.28;
}

.stage-copy h1 em {
  color: #d9b77e;
  font-style: normal;
}

.stage-copy p {
  margin-top: 22px;
  color: rgba(240, 234, 220, 0.48);
  font-size: 12.5px;
  letter-spacing: 0.015em;
  line-height: 1.95;
}

.stage-visual {
  position: relative;
  z-index: 2;
  flex: 1;
  min-height: 260px;
  margin-top: 10px;
}

.document-stack {
  position: absolute;
  top: 4%;
  left: 50%;
  width: 394px;
  height: 272px;
  transform: translateX(-48%);
}

.doc-sheet {
  position: absolute;
  inset: 0;
  border-radius: 9px;
}

.doc-sheet--back {
  inset: 8px -10px -12px 18px;
  background: rgba(238, 230, 211, 0.08);
  transform: rotate(5.5deg);
  border: 1px solid rgba(235, 225, 205, 0.12);
}

.doc-sheet--mid {
  inset: 3px 2px -7px 10px;
  background: #d8cfbb;
  transform: rotate(2.3deg);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.2);
}

.doc-sheet--front {
  padding: 26px 28px;
  overflow: hidden;
  background:
    linear-gradient(135deg, rgba(255, 255, 255, 0.74), transparent 45%),
    #f8f3e8;
  color: #25342f;
  box-shadow: 0 32px 70px rgba(0, 0, 0, 0.27);
}

.doc-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
}

.doc-title {
  font-family: var(--font-serif);
  font-size: 17px;
  font-weight: 600;
  letter-spacing: 0.08em;
}

.doc-no {
  color: #8f8879;
  font-family: var(--font-mono);
  font-size: 6.5px;
  letter-spacing: 0.1em;
}

.doc-rule {
  height: 1px;
  margin: 13px 0 18px;
  background: #ded4c2;
}

.doc-line {
  height: 5px;
  margin-bottom: 9px;
  border-radius: 99px;
  background: #dfd7c7;
}

.doc-line--w88 {
  width: 88%;
}

.doc-line--w80 {
  width: 80%;
}

.doc-line--w72 {
  width: 72%;
}

.doc-line--w62 {
  width: 62%;
}

.doc-line--w48 {
  width: 48%;
}

.doc-clause {
  position: relative;
  margin: 15px 0 17px;
  padding: 13px 14px 13px 42px;
  border: 1px solid #ead3b3;
  border-radius: 5px;
  background: #fbf0de;
}

.doc-clause__num {
  position: absolute;
  top: 14px;
  left: 12px;
  color: #a47b3d;
  font-size: 8px;
  font-weight: 600;
  writing-mode: vertical-rl;
  letter-spacing: 0.16em;
}

.doc-clause p {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 10.5px;
  line-height: 1.8;
}

.doc-mark {
  margin: 0 1px;
  padding: 0 2px;
  background: linear-gradient(transparent 52%, rgba(217, 151, 107, 0.35) 52%);
  text-decoration: underline;
  text-decoration-color: #be6251;
  text-decoration-thickness: 1px;
  text-underline-offset: 3px;
}

.doc-risk-tag {
  position: absolute;
  right: -19px;
  bottom: -11px;
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 3px 7px;
  border: 1px solid #e6b5a9;
  border-radius: 99px;
  background: #fff8f3;
  color: #a84e3f;
  font-size: 7px;
  font-weight: 600;
  box-shadow: 0 4px 10px rgba(92, 50, 38, 0.08);
}

.doc-risk-tag i {
  display: grid;
  width: 10px;
  height: 10px;
  place-items: center;
  border-radius: 50%;
  background: #b95547;
  color: white;
  font-size: 6px;
  font-style: normal;
}

.doc-stamp {
  position: absolute;
  right: 25px;
  bottom: 19px;
  display: grid;
  width: 48px;
  height: 48px;
  place-items: center;
  border: 2px solid rgba(178, 59, 52, 0.35);
  border-radius: 50%;
  color: rgba(178, 59, 52, 0.46);
  font-family: var(--font-serif);
  font-size: 21px;
  transform: rotate(-12deg);
}

.scan-line {
  position: absolute;
  z-index: 4;
  left: 18px;
  width: calc(100% - 36px);
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(219, 174, 104, 0.85), transparent);
  box-shadow: 0 0 16px rgba(219, 174, 104, 0.48);
  animation: scan 5.5s ease-in-out infinite;
}

@keyframes scan {
  0%,
  100% {
    top: 9%;
    opacity: 0.18;
  }
  50% {
    top: 88%;
    opacity: 0.9;
  }
}

.floating-note {
  position: absolute;
  z-index: 5;
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 152px;
  padding: 9px 12px;
  border: 1px solid rgba(251, 247, 236, 0.23);
  border-radius: 9px;
  background: rgba(18, 46, 39, 0.86);
  color: #f5efe2;
  box-shadow: 0 16px 35px rgba(0, 0, 0, 0.22);
  backdrop-filter: blur(12px);
}

.floating-note--top {
  top: -15px;
  right: -54px;
  animation: float 6s ease-in-out infinite;
}

.floating-note--bottom {
  bottom: -20px;
  left: -52px;
  animation: float 7s ease-in-out 0.8s infinite;
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-7px);
  }
}

.floating-note__icon {
  display: grid;
  width: 27px;
  height: 27px;
  place-items: center;
  border: 1px solid rgba(210, 171, 109, 0.25);
  border-radius: 6px;
  background: rgba(210, 171, 109, 0.12);
  color: #d2ab6d;
  font-size: 13px;
}

.floating-note div {
  display: flex;
  flex-direction: column;
}

.floating-note strong {
  font-size: 9.5px;
  font-weight: 550;
}

.floating-note span:not(.floating-note__icon) {
  color: rgba(245, 239, 226, 0.44);
  font-size: 7.5px;
}

.floating-note__score {
  display: grid !important;
  width: 29px;
  height: 29px;
  place-items: center;
  border: 1px solid rgba(208, 154, 109, 0.44);
  border-radius: 50%;
  color: #e2b78f !important;
  font-family: var(--font-mono);
  font-size: 9px !important;
}

.stage-footer {
  position: relative;
  z-index: 2;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  padding-top: 21px;
  border-top: 1px solid rgba(236, 226, 207, 0.1);
}

.stage-feature {
  display: grid;
  grid-template-columns: 25px 1fr;
  grid-template-rows: auto auto;
  column-gap: 8px;
}

.stage-feature > span {
  grid-row: span 2;
  color: rgba(208, 171, 109, 0.48);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.stage-feature strong {
  color: rgba(244, 239, 227, 0.72);
  font-size: 10px;
  font-weight: 500;
}

.stage-feature small {
  color: rgba(244, 239, 227, 0.28);
  font-size: 8px;
}

.auth-panel {
  display: flex;
  min-height: 100vh;
  flex-direction: column;
  justify-content: center;
  padding: 32px 7vw;
  background:
    radial-gradient(circle at 100% 0, rgba(196, 149, 85, 0.08), transparent 22rem),
    var(--paper);
}

.mobile-brand {
  display: none;
}

.auth-card {
  width: 100%;
  max-width: 404px;
  margin: auto;
}

.auth-card__head .eyebrow {
  margin-bottom: 15px;
}

.auth-card__head h2 {
  font-family: var(--font-serif);
  font-size: 31px;
  font-weight: 600;
  letter-spacing: -0.035em;
  line-height: 1.3;
}

.auth-card__head p {
  margin-top: 8px;
  color: var(--ink-muted);
  font-size: 12.5px;
}

.mode-switch {
  position: relative;
  display: grid;
  height: 43px;
  grid-template-columns: 1fr 1fr;
  margin-top: 29px;
  padding: 4px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: rgba(255, 253, 248, 0.54);
}

.mode-switch button {
  position: relative;
  z-index: 2;
  border: 0;
  border-radius: 7px;
  background: transparent;
  color: var(--ink-muted);
  cursor: pointer;
  font-size: 12px;
  font-weight: 550;
  transition: color 0.2s ease;
}

.mode-switch button.active {
  color: var(--ink);
}

.mode-switch__thumb {
  position: absolute;
  z-index: 1;
  top: 4px;
  left: 4px;
  width: calc(50% - 4px);
  height: calc(100% - 8px);
  border: 1px solid var(--line);
  border-radius: 7px;
  background: var(--surface);
  box-shadow: 0 2px 7px rgba(39, 53, 46, 0.06);
  transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1);
}

.mode-switch__thumb.is-register {
  transform: translateX(100%);
}

.auth-form {
  margin-top: 22px;
}

.auth-form :deep(.el-form-item) {
  margin-bottom: 16px;
}

.auth-form :deep(.el-form-item__label) {
  padding-bottom: 5px;
  font-size: 11px;
}

.auth-form :deep(.el-input__wrapper) {
  min-height: 43px;
  padding: 0 13px;
  background: rgba(255, 253, 248, 0.78);
}

.auth-form :deep(.el-input__prefix) {
  color: #9a9486;
}

.auth-submit {
  display: flex;
  width: 100%;
  min-height: 46px;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 6px;
  border: 1px solid var(--forest);
  border-radius: 9px;
  background: var(--forest);
  color: #fbf7ed;
  cursor: pointer;
  font-size: 12.5px;
  font-weight: 550;
  letter-spacing: 0.04em;
  box-shadow: 0 9px 22px rgba(18, 59, 50, 0.16);
  transition: background 0.18s ease, transform 0.18s ease;
}

.auth-submit:hover:not(:disabled) {
  background: var(--teal-dark);
  transform: translateY(-1px);
}

.auth-submit:disabled {
  cursor: wait;
  opacity: 0.76;
}

.auth-submit__spinner {
  width: 14px;
  height: 14px;
  border: 1.5px solid rgba(255, 255, 255, 0.35);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.demo-separator {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 20px 0 13px;
  color: #a5a093;
  font-size: 9px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.demo-separator::before,
.demo-separator::after {
  height: 1px;
  flex: 1;
  background: var(--line);
  content: "";
}

.demo-login {
  display: flex;
  width: 100%;
  align-items: center;
  gap: 10px;
  padding: 10px 13px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: rgba(255, 253, 248, 0.55);
  cursor: pointer;
  text-align: left;
  transition: border-color 0.18s ease, background 0.18s ease;
}

.demo-login:hover:not(:disabled) {
  border-color: #d8c8ae;
  background: var(--surface);
}

.demo-login:disabled {
  cursor: wait;
  opacity: 0.7;
}

.demo-login__icon {
  display: grid;
  width: 29px;
  height: 29px;
  flex: 0 0 29px;
  place-items: center;
  border-radius: 7px;
  background: var(--gold-soft);
  color: var(--gold-deep);
}

.demo-login > span:nth-child(2) {
  display: flex;
  flex: 1;
  flex-direction: column;
}

.demo-login strong {
  color: var(--ink);
  font-size: 11px;
  font-weight: 550;
}

.demo-login small {
  color: var(--ink-muted);
  font-family: var(--font-mono);
  font-size: 8.5px;
}

.demo-login__arrow {
  color: var(--ink-muted);
}

.auth-terms {
  margin-top: 20px;
  color: #a29c8f;
  font-size: 9px;
  line-height: 1.75;
  text-align: center;
}

.auth-copyright {
  display: flex;
  width: 100%;
  max-width: 440px;
  align-items: center;
  justify-content: space-between;
  margin: 28px auto 0;
  color: #aaa396;
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.03em;
}

@media (max-width: 1180px) {
  .auth-page {
    grid-template-columns: minmax(460px, 1.05fr) minmax(420px, 0.95fr);
  }

  .auth-stage {
    padding-right: 38px;
    padding-left: 38px;
  }

  .document-stack {
    transform: translateX(-50%) scale(0.9);
  }

  .floating-note--top {
    right: -18px;
  }
}

@media (max-width: 980px) {
  .auth-page {
    display: block;
    background: var(--paper);
  }

  .auth-stage {
    min-height: 280px;
    padding: 24px 26px 32px;
  }

  .stage-brand__tag,
  .stage-visual,
  .stage-footer {
    display: none;
  }

  .stage-copy {
    margin-top: 34px;
  }

  .stage-copy h1 {
    margin-top: 17px;
    font-size: 40px;
  }

  .stage-copy p {
    margin-top: 14px;
    font-size: 11px;
    line-height: 1.7;
  }

  .auth-panel {
    min-height: auto;
    padding: 20px 24px 34px;
  }

  .mobile-brand {
    display: none;
  }

  .auth-card {
    margin-top: 6px;
  }
}

@media (max-width: 520px) {
  .auth-stage {
    min-height: 248px;
    padding: 21px 18px 28px;
  }

  .stage-copy h1 {
    font-size: 33px;
    line-height: 1.32;
  }

  .stage-copy p br {
    display: none;
  }

  .auth-panel {
    padding: 20px 18px 30px;
  }

  .auth-card__head h2 {
    font-size: 27px;
  }

  .auth-copyright {
    flex-direction: column;
    gap: 4px;
  }
}

@media (max-height: 820px) and (min-width: 981px) {
  .stage-copy {
    margin-top: 45px;
  }

  .stage-copy h1 {
    font-size: 45px;
  }

  .stage-copy p {
    margin-top: 16px;
  }

  .stage-visual {
    min-height: 220px;
  }

  .document-stack {
    transform: translateX(-50%) scale(0.78);
    transform-origin: top center;
  }

  .auth-card__head h2 {
    font-size: 28px;
  }

  .mode-switch {
    margin-top: 20px;
  }

  .auth-form {
    margin-top: 18px;
  }

  .auth-form :deep(.el-form-item) {
    margin-bottom: 12px;
  }

  .demo-separator {
    margin: 13px 0 10px;
  }

  .auth-terms {
    margin-top: 12px;
  }
}
</style>
