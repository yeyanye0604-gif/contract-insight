<template>
  <div class="not-found">
    <header class="not-found__header">
      <BrandMark />
      <router-link to="/dashboard" class="back-link">返回工作台</router-link>
    </header>
    <main class="not-found__main">
      <div class="not-found__number" aria-hidden="true">404</div>
      <div class="not-found__copy">
        <span class="eyebrow">Page not found</span>
        <h1>这一页，似乎不在合同里。</h1>
        <p>你访问的页面不存在或已被移动。回到工作台，继续查看你的合同审查记录。</p>
        <router-link to="/dashboard">
          <el-button type="primary" size="large">返回工作台</el-button>
        </router-link>
      </div>
      <div class="not-found__seal" aria-hidden="true">合</div>
    </main>
    <footer>合同慧眼 · CONTRACT INSIGHT</footer>
  </div>
</template>

<script setup>
import BrandMark from '@/components/BrandMark.vue'
</script>

<style scoped>
.not-found {
  display: flex;
  min-height: 100vh;
  flex-direction: column;
  padding: 28px 48px 22px;
  background:
    radial-gradient(circle at 84% 20%, rgba(196, 149, 85, 0.12), transparent 28rem),
    var(--paper);
}

.not-found__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.back-link {
  color: var(--ink-muted);
  font-size: 11px;
}

.not-found__main {
  position: relative;
  display: flex;
  max-width: 1040px;
  flex: 1;
  align-items: center;
  justify-content: space-between;
  gap: 40px;
  margin: 0 auto;
  width: 100%;
}

.not-found__number {
  color: rgba(18, 59, 50, 0.07);
  font-family: var(--font-serif);
  font-size: clamp(150px, 24vw, 330px);
  font-weight: 600;
  letter-spacing: -0.1em;
  line-height: 1;
}

.not-found__copy {
  position: absolute;
  right: 0;
  bottom: 19%;
  max-width: 460px;
}

.not-found__copy h1 {
  margin-top: 13px;
  font-family: var(--font-serif);
  font-size: clamp(28px, 4vw, 43px);
  font-weight: 600;
  letter-spacing: -0.04em;
  line-height: 1.3;
}

.not-found__copy p {
  margin: 12px 0 24px;
  color: var(--ink-muted);
  font-size: 12px;
  line-height: 1.8;
}

.not-found__seal {
  position: absolute;
  right: 12%;
  bottom: 55%;
  display: grid;
  width: 82px;
  height: 82px;
  place-items: center;
  border: 2px solid rgba(178, 59, 52, 0.18);
  border-radius: 50%;
  color: rgba(178, 59, 52, 0.22);
  font-family: var(--font-serif);
  font-size: 35px;
  transform: rotate(12deg);
}

.not-found footer {
  color: #aaa396;
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
  text-align: center;
}

@media (max-width: 760px) {
  .not-found {
    padding: 20px 20px 18px;
  }

  .not-found__main {
    flex-direction: column;
    justify-content: center;
    gap: 5px;
  }

  .not-found__number {
    font-size: 160px;
  }

  .not-found__copy {
    position: static;
    text-align: center;
  }

  .not-found__copy .eyebrow {
    justify-content: center;
  }

  .not-found__seal {
    display: none;
  }
}
</style>
