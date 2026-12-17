const CHUNK_RELOAD_KEY = 'ci-chunk-reload-at'
const CHUNK_RELOAD_COOLDOWN = 10_000

function recentlyReloadedForChunkError() {
  try {
    const lastReload = Number(window.sessionStorage.getItem(CHUNK_RELOAD_KEY) || 0)
    return Date.now() - lastReload < CHUNK_RELOAD_COOLDOWN
  } catch {
    return false
  }
}

function reloadForFreshAssets() {
  if (recentlyReloadedForChunkError()) {
    console.error('页面资源已更新，但资源加载仍未成功，请按 Ctrl+F5 手动刷新后重试。')
    return false
  }

  try {
    window.sessionStorage.setItem(CHUNK_RELOAD_KEY, String(Date.now()))
  } catch {
    // 隐私模式下无法写入 sessionStorage 时，仍允许刷新一次。
  }
  window.location.reload()
  return true
}

export function isChunkLoadError(error) {
  const message = String(error?.message || error || '')
  return [
    /Failed to fetch dynamically imported module/i,
    /error loading dynamically imported module/i,
    /Importing a module script failed/i,
    /Unable to preload CSS/i,
    /Loading chunk [\w-]+ failed/i,
  ].some((pattern) => pattern.test(message))
}

export function installChunkRecovery(router) {
  window.addEventListener('vite:preloadError', (event) => {
    // Vite 检测到懒加载分块失败时会派发该事件；刷新后浏览器会拿到新版本入口。
    event.preventDefault()
    reloadForFreshAssets()
  })

  router.onError((error) => {
    if (isChunkLoadError(error)) {
      reloadForFreshAssets()
    }
  })
}
