import fs from 'node:fs';
import path from 'node:path';

/**
 * 浏览器兼容性与内部易用性走查脚本。
 *
 * 用法：
 *   1. 以 --remote-debugging-port=<PORT> 启动 Chrome 或 Edge；
 *   2. 设置 CDP_PORT，并运行本脚本。
 *
 * 脚本不创建新的审查任务，只读取现有已完成的样例，因此不会调用外部大模型。
 */

const CDP_PORT = process.env.CDP_PORT || '9230';
const CDP = `http://127.0.0.1:${CDP_PORT}`;
const APP = process.env.APP_URL || 'http://127.0.0.1:8000';
const BROWSER_NAME = process.env.BROWSER_NAME || 'chromium';
const OUT_JSON = path.resolve(process.env.OUT_JSON || `.local/compat-${BROWSER_NAME}.json`);
const SCREEN_DIR = path.resolve(process.env.SCREEN_DIR || `.local/compat-${BROWSER_NAME}`);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
fs.mkdirSync(path.dirname(OUT_JSON), { recursive: true });
fs.mkdirSync(SCREEN_DIR, { recursive: true });

async function waitForCdp() {
  const started = Date.now();
  while (Date.now() - started < 20000) {
    try {
      const response = await fetch(`${CDP}/json/version`);
      if (response.ok) return;
    } catch {
      // browser still starting
    }
    await sleep(250);
  }
  throw new Error(`CDP ${CDP} 未在 20 秒内就绪`);
}

await waitForCdp();
const versionData = await fetch(`${CDP}/json/version`).then((response) => response.json());
const loginResponse = await fetch(`${APP}/api/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username: 'demo', password: 'Demo@123456' }),
});
const loginData = await loginResponse.json();
if (!loginData.access_token) throw new Error('演示账号登录失败');

const reviewsResponse = await fetch(`${APP}/api/reviews`, {
  headers: { Authorization: `Bearer ${loginData.access_token}` },
});
const reviews = await reviewsResponse.json();
const targetReview =
  reviews.items?.find((item) => item.status === 'completed' && (item.risk_count || 0) > 0) ||
  reviews.items?.[0];
if (!targetReview?.id) throw new Error('没有可用于检查的审查记录');

const target = await fetch(`${CDP}/json/new?${encodeURIComponent(`${APP}/login`)}`, {
  method: 'PUT',
}).then((response) => response.json());
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  ws.addEventListener('open', resolve, { once: true });
  ws.addEventListener('error', reject, { once: true });
});

let seq = 0;
const pending = new Map();
const browserErrors = [];
ws.addEventListener('message', (event) => {
  const message = JSON.parse(event.data);
  if (message.id && pending.has(message.id)) {
    const { resolve, reject } = pending.get(message.id);
    pending.delete(message.id);
    if (message.error) reject(new Error(JSON.stringify(message.error)));
    else resolve(message.result);
    return;
  }
  if (message.method === 'Runtime.exceptionThrown') {
    browserErrors.push(
      message.params?.exceptionDetails?.exception?.description || message.params?.exceptionDetails?.text,
    );
  }
  if (message.method === 'Log.entryAdded' && message.params?.entry?.level === 'error') {
    browserErrors.push(message.params.entry.text);
  }
  if (message.method === 'Runtime.consoleAPICalled' && message.params?.type === 'error') {
    browserErrors.push(
      message.params.args?.map((arg) => arg.value || arg.description).join(' '),
    );
  }
});

function send(method, params = {}) {
  const id = ++seq;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    setTimeout(() => {
      if (pending.has(id)) {
        pending.delete(id);
        reject(new Error(`CDP 超时：${method}`));
      }
    }, 30000);
  });
}

async function evaluate(expression) {
  const result = await send('Runtime.evaluate', {
    expression,
    awaitPromise: true,
    returnByValue: true,
  });
  if (result.exceptionDetails) {
    throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  }
  return result.result?.value;
}

async function waitFor(expression, label, timeoutMs = 20000) {
  const started = Date.now();
  while (Date.now() - started < timeoutMs) {
    try {
      if (await evaluate(expression)) return;
    } catch {
      // 页面可能正在切换
    }
    await sleep(250);
  }
  throw new Error(`等待条件超时：${label}`);
}

async function goto(route, wait = 2000) {
  await send('Page.navigate', { url: `${APP}${route}` });
  await sleep(wait);
}

async function screenshot(name) {
  const snap = await send('Page.captureScreenshot', { format: 'png', fromSurface: true });
  fs.writeFileSync(path.join(SCREEN_DIR, name), Buffer.from(snap.data, 'base64'));
}

async function clickText(selector, text) {
  const clicked = await evaluate(`(() => {
    const nodes = [...document.querySelectorAll(${JSON.stringify(selector)})];
    const target = nodes.find((node) => node.innerText.includes(${JSON.stringify(text)}));
    if (!target) return false;
    target.click();
    return true;
  })()`);
  if (!clicked) throw new Error(`找不到包含“${text}”的 ${selector}`);
}

const result = {
  browser: BROWSER_NAME,
  browserVersion: versionData.Browser,
  userAgent: versionData['User-Agent'],
  testedAt: new Date().toISOString(),
  app: APP,
  reviewId: targetReview.id,
  checks: [],
  tasks: [],
  mobile: {},
  browserErrors: [],
};

function check(name, passed, detail) {
  result.checks.push({ name, passed: Boolean(passed), detail });
}
function task(name, passed, detail) {
  result.tasks.push({ name, passed: Boolean(passed), detail });
}

let loginSucceeded = false;
try {
  await send('Page.enable');
  await send('Runtime.enable');
  await send('Log.enable');
  await send('Emulation.setDeviceMetricsOverride', {
    width: 1440,
    height: 950,
    deviceScaleFactor: 1,
    mobile: false,
  });

  // 先清掉上一次运行可能留下的登录态，保证每次都是首次进入登录页。
  await goto('/login', 1200);
  await evaluate('localStorage.clear(); sessionStorage.clear();');
  await goto('/login', 1800);
  const loginState = await evaluate(`(() => ({
    title: document.title,
    hasUsername: Boolean(document.querySelector('input[autocomplete="username"]')),
    demoButton: Boolean(document.querySelector('.demo-login')),
    demoText: document.querySelector('.demo-login')?.innerText || '',
    hasRegisterTab: document.body.innerText.includes('注册'),
    bodyText: document.body.innerText.slice(0, 500),
  }))()`);
  check('登录页渲染', loginState.hasUsername, `title=${loginState.title}; usernameInput=${loginState.hasUsername}`);
  check('演示账号入口可见', loginState.demoButton, loginState.demoText.replace(/\s+/g, ' ').trim());

  // Task 1：从登录页使用演示账号进入工作台（真实页面交互，而非直接注入 token）。
  let loginDetail = '';
  if (loginState.demoButton) {
    await clickText('button', '使用演示账号');
    await waitFor("window.location.pathname === '/dashboard'", '登录后进入工作台');
    await waitFor("Boolean(document.querySelector('h1'))", '工作台标题渲染');
    loginSucceeded = true;
    loginDetail = '点击“使用演示账号”后进入 /dashboard';
  } else {
    const token = loginData.access_token;
    const user = JSON.stringify(loginData.user);
    await evaluate(`(() => {
      localStorage.setItem('ci_token', ${JSON.stringify(token)});
      localStorage.setItem('ci_user', ${JSON.stringify(user)});
    })()`);
    await goto('/dashboard', 2500);
    loginDetail = '演示账号入口不可用，已通过注入登录态继续界面检查';
  }
  task('T1 登录并进入工作台', loginSucceeded, loginDetail);

  await waitFor(
    "document.body.innerText.includes('开始一次合同审查') || document.body.innerText.includes('上传合同')",
    '工作台主操作可见',
  );
  const dashboard = await evaluate(`(() => ({
    title: document.querySelector('h1')?.innerText?.trim() || '',
    nav: [...document.querySelectorAll('a')].map((a) => a.innerText.trim()).filter(Boolean),
    quickCreate: Boolean(document.querySelector('a.quick-create') || document.querySelector('a[href="/reviews/new"]')),
    engineText: document.querySelector('.engine-panel')?.innerText.replace(/\s+/g, ' ') || '',
    bodyHasNewReview: document.body.innerText.includes('新建审查'),
  }))()`);
  check('工作台渲染', Boolean(dashboard.title), `h1=${dashboard.title}`);
  check('新建审查入口存在', dashboard.quickCreate || dashboard.bodyHasNewReview, `newReview=${dashboard.quickCreate || dashboard.bodyHasNewReview}`);
  await screenshot('dashboard.png');

  // Task 2：从工作台点击“新建审查”，查看上传入口。
  const beforePath = await evaluate('window.location.pathname');
  await clickText('a', '新建审查');
  await sleep(700);
  await waitFor("window.location.pathname === '/reviews/new'", '新建审查路由');
  const newReview = await evaluate(`(() => ({
    path: window.location.pathname,
    hasFileInput: Boolean(document.querySelector('input[type="file"]')),
    hasUploadTitle: document.body.innerText.includes('选择合同文件'),
    hasTypePicker: document.body.innerText.includes('合同类型'),
    hasStartText: document.body.innerText.includes('上传合同'),
  }))()`);
  check('新建审查页渲染', newReview.path === '/reviews/new' && newReview.hasFileInput && newReview.hasUploadTitle,
    JSON.stringify({ ...newReview, from: beforePath }));
  task('T2 从工作台找到新建审查并进入上传页', newReview.path === '/reviews/new' && newReview.hasUploadTitle,
    `从 ${beforePath} 点击“新建审查”进入 ${newReview.path}; 文件选择=${newReview.hasFileInput}; 合同类型=${newReview.hasTypePicker}`);

  // Task 3：从工作台最近审查进入已完成审查，打开风险卡片查看依据与建议。
  await goto('/dashboard', 2000);
  await waitFor("Boolean(document.querySelector('h1'))", '返回工作台');
  let openedFromRecent = false;
  const reviewTargetClicked = await evaluate(`(() => {
    const links = [...document.querySelectorAll('a')].filter((a) => a.getAttribute('href') === '/reviews/${targetReview.id}');
    if (!links.length) return false;
    links[0].click();
    return true;
  })()`);
  if (reviewTargetClicked) {
    await waitFor(`window.location.pathname === '/reviews/${targetReview.id}'`, '最近审查进入详情');
    openedFromRecent = true;
  } else {
    await goto(`/reviews/${targetReview.id}`, 2500);
  }
  await waitFor("document.querySelectorAll('.risk-item').length > 0", '风险列表渲染');
  const reviewPage = await evaluate(`(() => ({
    path: window.location.pathname,
    title: document.querySelector('h1')?.innerText?.trim() || document.body.innerText.split('\\n').find((line) => line.trim()) || '',
    tabs: [...document.querySelectorAll('.content-tabs button')].map((b) => b.innerText.replace(/\\s+/g, ' ').trim()),
    riskCount: document.querySelectorAll('.risk-item').length,
    downloadButtons: [...document.querySelectorAll('button')].filter((b) => b.innerText.includes('下载 Word 报告')).length,
    downloadDisabled: [...document.querySelectorAll('button')].find((b) => b.innerText.includes('下载 Word 报告'))?.disabled,
    demoNotice: document.body.innerText.includes('本次使用离线演示引擎'),
  }))()`);
  check('审查详情渲染', reviewPage.riskCount > 0 && reviewPage.tabs.length >= 2, JSON.stringify({
    path: reviewPage.path,
    tabs: reviewPage.tabs,
    riskCount: reviewPage.riskCount,
    downloadButtons: reviewPage.downloadButtons,
    downloadDisabled: reviewPage.downloadDisabled,
  }));
  task('T3 从工作台最近审查进入详情页', openedFromRecent, openedFromRecent ? '已点击最近审查链接进入' : '未在最近审查中找到目标链接，直接跳转检查');

  // 页面加载后可能已经默认展开第一条风险；只有未展开时才点击。
  const initiallyExpanded = await evaluate("Boolean(document.querySelector('.risk-item__body'))");
  if (!initiallyExpanded) {
    await evaluate("document.querySelector('.risk-item__head')?.click()");
    await sleep(400);
  }
  const riskText = await evaluate(`(() => {
    const body = document.querySelector('.risk-item__body');
    const text = body?.innerText || '';
    return {
      opened: Boolean(body),
      hasEvidence: text.includes('原文依据'),
      hasSuggestion: text.includes('修改建议'),
      hasExplanation: text.includes('风险说明'),
      snippet: text.replace(/\\s+/g, ' ').slice(0, 240),
    };
  })()`);
  check('风险卡片展开', riskText.opened && riskText.hasEvidence && riskText.hasSuggestion,
    JSON.stringify(riskText));
  task('T4 打开风险卡片查看原文依据和修改建议', riskText.opened && riskText.hasEvidence && riskText.hasSuggestion,
    `原文依据=${riskText.hasEvidence}; 修改建议=${riskText.hasSuggestion}; 风险说明=${riskText.hasExplanation}`);
  await screenshot('review-risk-open.png');

  // T5：切换术语解释与审查方法页签，检查页签名称和内容。
  await clickText('.content-tabs button', '术语解释');
  await sleep(800);
  const glossary = await evaluate(`(() => ({
    active: document.querySelector('.content-tabs button.active')?.innerText.replace(/\\s+/g, ' ').trim() || '',
    cards: document.querySelectorAll('.glossary-card').length,
    hasEmpty: document.body.innerText.includes('暂无术语'),
  }))()`);
  check('术语解释页签', glossary.active.includes('术语解释') && glossary.cards > 0, JSON.stringify(glossary));

  await clickText('.content-tabs button', '审查方法');
  await sleep(800);
  const method = await evaluate(`(() => ({
    active: document.querySelector('.content-tabs button.active')?.innerText.replace(/\\s+/g, ' ').trim() || '',
    text: (document.querySelector('.tab-pane')?.innerText || '').replace(/\\s+/g, ' ').slice(0, 900),
    hasRule: (document.querySelector('.tab-pane')?.innerText || '').includes('规则引擎'),
    hasModel: (document.querySelector('.tab-pane')?.innerText || '').includes('大模型'),
  }))()`);
  check('审查方法页签', method.active.includes('审查方法') && method.hasRule && method.hasModel, method.text.slice(0, 500));
  task('T5 找到并切换“术语解释”和“审查方法”', method.active.includes('审查方法') && glossary.cards > 0,
    `术语卡片 ${glossary.cards} 张；方法页标题=${method.active}`);
  await screenshot('review-method.png');

  // Task 6：下载入口可见且可用。
  const download = await evaluate(`(() => {
    const button = [...document.querySelectorAll('button')].find((b) => b.innerText.includes('下载 Word 报告'));
    return { exists: Boolean(button), disabled: button?.disabled, text: button?.innerText.trim() || '' };
  })()`);
  check('下载 Word 报告入口', download.exists && !download.disabled, JSON.stringify(download));
  task('T6 找到下载 Word 报告入口', download.exists && !download.disabled, JSON.stringify(download));

  // 兼容性：移动视口下工作台和审查详情均无横向溢出。
  await send('Emulation.setDeviceMetricsOverride', {
    width: 390,
    height: 844,
    deviceScaleFactor: 2,
    mobile: true,
  });
  await goto('/dashboard', 2200);
  await waitFor("Boolean(document.querySelector('h1'))", '移动视口工作台渲染');
  const mobileDashboard = await evaluate(`(() => ({
    innerWidth: window.innerWidth,
    scrollWidth: document.documentElement.scrollWidth,
    bodyWidth: document.body.scrollWidth,
    hasNewReview: document.body.innerText.includes('新建审查'),
    hasUpload: document.body.innerText.includes('上传合同'),
  }))()`);
  result.mobile.dashboard = mobileDashboard;
  check('移动视口工作台无横向溢出',
    mobileDashboard.scrollWidth <= mobileDashboard.innerWidth && mobileDashboard.bodyWidth <= mobileDashboard.innerWidth + 2,
    JSON.stringify(mobileDashboard));

  const menuOpened = await evaluate(`(() => {
    const button = document.querySelector('.mobile-menu');
    if (!button) return false;
    button.click();
    return true;
  })()`);
  await sleep(650);
  const mobileDrawer = await evaluate(`(() => ({
    opened: Boolean(document.querySelector('.mobile-drawer')),
    items: [...document.querySelectorAll('.mobile-drawer .side-nav__item')].map((item) => item.innerText.trim()),
  }))()`);
  result.mobile.drawer = mobileDrawer;
  check('移动端抽屉导航',
    Boolean(menuOpened) && mobileDrawer.opened && mobileDrawer.items.includes('新建审查'),
    JSON.stringify({ menuOpened, ...mobileDrawer }));
  await screenshot('dashboard-mobile-drawer.png');
  await evaluate("document.querySelector('.drawer-close')?.click()");
  await sleep(450);

  await goto(`/reviews/${targetReview.id}`, 2600);
  await waitFor("document.querySelectorAll('.risk-item').length > 0", '移动视口审查详情渲染');
  const mobileReview = await evaluate(`(() => ({
    innerWidth: window.innerWidth,
    scrollWidth: document.documentElement.scrollWidth,
    bodyWidth: document.body.scrollWidth,
    riskCount: document.querySelectorAll('.risk-item').length,
    hasTabs: Boolean(document.querySelector('.content-tabs')),
  }))()`);
  result.mobile.review = mobileReview;
  check('移动视口审查详情无横向溢出',
    mobileReview.scrollWidth <= mobileReview.innerWidth && mobileReview.bodyWidth <= mobileReview.innerWidth + 2,
    JSON.stringify(mobileReview));
  await screenshot('review-mobile.png');

  await send('Emulation.setDeviceMetricsOverride', {
    width: 1440,
    height: 950,
    deviceScaleFactor: 1,
    mobile: false,
  });
} catch (error) {
  result.failure = String(error?.stack || error);
} finally {
  // 关闭标签页并截断错误收集，避免页面卸载事件污染结果。
  try {
    await send('Target.closeTarget', { targetId: target.id });
  } catch {
    // ignore
  }
  result.browserErrors = [...new Set(browserErrors.filter(Boolean))];
  fs.writeFileSync(OUT_JSON, JSON.stringify(result, null, 2), 'utf8');
  console.log(JSON.stringify(result, null, 2));
  ws.close();
  await sleep(200);
  process.exit(result.failure ? 1 : 0);
}
