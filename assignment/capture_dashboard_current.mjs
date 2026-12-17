import fs from 'node:fs';
const CDP = 'http://127.0.0.1:9226';
const APP = 'http://127.0.0.1:8000';
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const login = await fetch(`${APP}/api/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username: 'demo', password: 'Demo@123456' }),
}).then((r) => r.json());
const target = await fetch(`${CDP}/json/new?${encodeURIComponent(`${APP}/login`)}`, { method: 'PUT' }).then((r) => r.json());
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
  if (message.method === 'Runtime.exceptionThrown') errors.push(message.params?.exceptionDetails?.exception?.description || message.params?.exceptionDetails?.text);
  if (message.method === 'Log.entryAdded' && message.params?.entry?.level === 'error') errors.push(message.params.entry.text);
});
function send(method, params = {}) {
  const id = ++seq;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve, reject) => {
    pending.set(id, { resolve, reject });
    setTimeout(() => {
      if (pending.has(id)) { pending.delete(id); reject(new Error(`CDP timeout: ${method}`)); }
    }, 30000);
  });
}
async function evaluate(expression) {
  const result = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  return result.result?.value;
}
await send('Page.enable');
await send('Runtime.enable');
await send('Log.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 950, deviceScaleFactor: 1, mobile: false });
await send('Page.navigate', { url: `${APP}/login` });
await sleep(1600);
await evaluate(`(() => {
  localStorage.setItem('ci_token', ${JSON.stringify(login.access_token)});
  localStorage.setItem('ci_user', ${JSON.stringify(JSON.stringify(login.user))});
})()`);
await send('Page.navigate', { url: `${APP}/dashboard` });
await sleep(2800);
const snap = await send('Page.captureScreenshot', { format: 'png', fromSurface: true });
fs.writeFileSync('assignment/assets/02_dashboard.png', Buffer.from(snap.data, 'base64'));
console.log('dashboard saved, jsErrors', JSON.stringify(errors));
ws.close();
const version = await fetch(`${CDP}/json/version`).then((r) => r.json());
const browserWs = new WebSocket(version.webSocketDebuggerUrl);
await new Promise((resolve) => browserWs.addEventListener('open', resolve, { once: true }));
browserWs.send(JSON.stringify({ id: 1, method: 'Browser.close' }));
await sleep(500);
