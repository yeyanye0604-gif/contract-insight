import fs from 'node:fs';
import path from 'node:path';

const CDP = 'http://127.0.0.1:9225';
const APP = 'http://127.0.0.1:8000';
const OUT = path.resolve('assignment/assets');
fs.mkdirSync(OUT, { recursive: true });
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const login = await fetch(`${APP}/api/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username: 'demo', password: 'Demo@123456' }),
}).then((r) => r.json());

const target = await fetch(`${CDP}/json/new?${encodeURIComponent(`${APP}/login`)}`, {
  method: 'PUT',
}).then((r) => r.json());
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((resolve, reject) => {
  ws.addEventListener('open', resolve, { once: true });
  ws.addEventListener('error', reject, { once: true });
});

let seq = 0;
const pending = new Map();
const errors = [];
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
    errors.push(message.params?.exceptionDetails?.exception?.description || message.params?.exceptionDetails?.text);
  }
  if (message.method === 'Log.entryAdded' && message.params?.entry?.level === 'error') {
    errors.push(message.params.entry.text);
  }
  if (message.method === 'Runtime.consoleAPICalled' && message.params?.type === 'error') {
    errors.push(message.params.args?.map((arg) => arg.value || arg.description).join(' '));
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
        reject(new Error(`CDP timeout: ${method}`));
      }
    }, 30000);
  });
}

async function evaluate(expression) {
  const result = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  return result.result?.value;
}

async function goto(route, wait = 2400) {
  await send('Page.navigate', { url: `${APP}${route}` });
  await sleep(wait);
}

async function screenshot(name) {
  const snap = await send('Page.captureScreenshot', { format: 'png', fromSurface: true });
  fs.writeFileSync(path.join(OUT, name), Buffer.from(snap.data, 'base64'));
  console.log('saved', name);
}

async function clickText(selector, text) {
  const clicked = await evaluate(`(() => {
    const nodes = [...document.querySelectorAll(${JSON.stringify(selector)})];
    const target = nodes.find((node) => node.innerText.includes(${JSON.stringify(text)}));
    if (!target) return false;
    target.click();
    return true;
  })()`);
  if (!clicked) throw new Error(`Cannot find ${selector} containing ${text}`);
}

await send('Page.enable');
await send('Runtime.enable');
await send('Log.enable');

await send('Emulation.setDeviceMetricsOverride', {
  width: 1440,
  height: 950,
  deviceScaleFactor: 1,
  mobile: false,
});

await goto('/login', 1600);
await evaluate(`(() => {
  localStorage.setItem('ci_token', ${JSON.stringify(login.access_token)});
  localStorage.setItem('ci_user', ${JSON.stringify(JSON.stringify(login.user))});
})()`);

const reviews = await fetch(`${APP}/api/reviews`, {
  headers: { Authorization: `Bearer ${login.access_token}` },
}).then((r) => r.json());
let laborId = null;
for (const item of reviews.items) {
  const detail = await fetch(`${APP}/api/reviews/${item.id}`, {
    headers: { Authorization: `Bearer ${login.access_token}` },
  }).then((r) => r.json());
  if (detail.analysis_meta?.contract_type?.code === 'labor') {
    laborId = item.id;
    break;
  }
}
console.log('labor review id', laborId);
if (!laborId) throw new Error('Labor review not found');

await goto(`/reviews/${laborId}`, 2600);
await clickText('button', '劳动专项');
await sleep(900);
await screenshot('07_review_labor.png');
const laborInfo = await evaluate(`(() => ({
  tabs: [...document.querySelectorAll('.content-tabs button')].map((b) => b.innerText.trim()),
  laborCards: document.querySelectorAll('.tab-pane .risk-item').length,
  hasViolation: document.body.innerText.includes('试用期'),
}))()`);
console.log('laborInfo', JSON.stringify(laborInfo));

await send('Emulation.setDeviceMetricsOverride', {
  width: 390,
  height: 844,
  deviceScaleFactor: 2,
  mobile: true,
});
await goto('/dashboard', 2400);
const mobileMetrics = await evaluate(`(() => ({
  innerWidth: window.innerWidth,
  scrollWidth: document.documentElement.scrollWidth,
  title: document.title,
  hasSidebarOverflow: document.querySelector('.app-shell')?.scrollWidth > window.innerWidth,
}))()`);
console.log('mobileMetrics', JSON.stringify(mobileMetrics));
await screenshot('08_mobile_dashboard.png');

await goto(`/reviews/${laborId}`, 2600);
await clickText('button', '劳动专项').catch(() => {});
await sleep(700);
await screenshot('09_mobile_labor.png');
const mobileReview = await evaluate(`(() => ({
  innerWidth: window.innerWidth,
  scrollWidth: document.documentElement.scrollWidth,
  bodyWidth: document.body.scrollWidth,
  title: document.title,
}))()`);
console.log('mobileReview', JSON.stringify(mobileReview));
console.log('jsErrors', JSON.stringify(errors));
ws.close();

const version = await fetch(`${CDP}/json/version`).then((r) => r.json());
const browserWs = new WebSocket(version.webSocketDebuggerUrl);
await new Promise((resolve) => browserWs.addEventListener('open', resolve, { once: true }));
browserWs.send(JSON.stringify({ id: 1, method: 'Browser.close' }));
await sleep(600);
