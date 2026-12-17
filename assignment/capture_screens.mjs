import fs from 'node:fs';
import path from 'node:path';

const CDP = 'http://127.0.0.1:9224';
const APP = 'http://127.0.0.1:8000';
const OUT = path.resolve('assignment/assets');
fs.mkdirSync(OUT, { recursive: true });
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const loginResponse = await fetch(`${APP}/api/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username: 'demo', password: 'Demo@123456' }),
});
const loginData = await loginResponse.json();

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

await goto('/login', 2000);
await screenshot('01_login.png');

await evaluate(`(() => {
  localStorage.setItem('ci_token', ${JSON.stringify(loginData.access_token)});
  localStorage.setItem('ci_user', ${JSON.stringify(JSON.stringify(loginData.user))});
})()`);
await goto('/dashboard', 3000);
await screenshot('02_dashboard.png');

const reviews = await fetch(`${APP}/api/reviews`, {
  headers: { Authorization: `Bearer ${loginData.access_token}` },
}).then((response) => response.json());
const reviewId = reviews.items?.[0]?.id || 1;

await goto(`/reviews/${reviewId}`, 3000);
await screenshot('03_review_risks.png');

await clickText('button', '术语解释');
await sleep(900);
await screenshot('04_review_glossary.png');

await clickText('button', '审查方法');
await sleep(900);
const conflictVisible = await evaluate(`(() => {
  const node = document.querySelector('.conflict-panel');
  if (!node) return false;
  node.scrollIntoView({ block: 'center' });
  return true;
})()`);
await sleep(500);
console.log('conflict panel visible:', conflictVisible);
await screenshot('05_review_method_conflict.png');

await goto('/reviews/new', 2400);
await screenshot('06_new_review.png');

const tabInfo = await evaluate(`(() => ({
  title: document.title,
  tabs: [...document.querySelectorAll('.content-tabs button')].map((b) => b.innerText.trim()),
  glossaryCards: document.querySelectorAll('.glossary-card').length,
  typeOptions: document.querySelectorAll('.type-option').length,
}))()`);
console.log('tabInfo', JSON.stringify(tabInfo));
console.log('jsErrors', JSON.stringify(errors));
ws.close();

const version = await fetch(`${CDP}/json/version`).then((response) => response.json());
const browserWs = new WebSocket(version.webSocketDebuggerUrl);
await new Promise((resolve) => browserWs.addEventListener('open', resolve, { once: true }));
browserWs.send(JSON.stringify({ id: 1, method: 'Browser.close' }));
await sleep(600);
