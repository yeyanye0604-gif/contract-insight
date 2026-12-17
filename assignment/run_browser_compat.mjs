import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

/**
 * 启动本机 Chrome / Edge 无头实例并执行兼容性检查，结束后回收浏览器进程。
 *
 * 示例（PowerShell）：
 *   $env:BROWSER_NAME='chrome'
 *   $env:BROWSER_PATH='C:\Program Files\Google\Chrome\Application\chrome.exe'
 *   $env:CDP_PORT='9230'
 *   node assignment\run_browser_compat.mjs
 */

const browserName = process.env.BROWSER_NAME || 'chrome';
const browserPath = process.env.BROWSER_PATH;
const port = process.env.CDP_PORT || '9230';
const root = process.cwd();
const profileDir = path.resolve(process.env.PROFILE_DIR || `.local/${browserName}-compat`);
const tempDir = path.resolve('.local/vite-tmp');
const outJson = path.resolve(process.env.OUT_JSON || `.local/compat-${browserName}.json`);
const screenDir = path.resolve(process.env.SCREEN_DIR || `.local/compat-${browserName}`);

if (!browserPath) {
  console.error('缺少 BROWSER_PATH。');
  process.exit(2);
}
fs.mkdirSync(profileDir, { recursive: true });
fs.mkdirSync(tempDir, { recursive: true });
fs.mkdirSync(path.dirname(outJson), { recursive: true });
fs.mkdirSync(screenDir, { recursive: true });

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const browser = spawn(
  browserPath,
  [
    '--headless=new',
    `--remote-debugging-port=${port}`,
    '--remote-allow-origins=*',
    `--user-data-dir=${profileDir}`,
    '--no-first-run',
    '--no-default-browser-check',
    '--disable-gpu',
    '--disable-breakpad',
    '--disable-crash-reporter',
    '--window-size=1440,950',
    'about:blank',
  ],
  {
    cwd: root,
    env: { ...process.env, TEMP: tempDir, TMP: tempDir },
    stdio: 'ignore',
    windowsHide: true,
  },
);

let exitCode = 1;
try {
  let ready = false;
  for (let i = 0; i < 80; i += 1) {
    try {
      const response = await fetch(`http://127.0.0.1:${port}/json/version`);
      if (response.ok) {
        ready = true;
        break;
      }
    } catch {
      // 浏览器尚未就绪
    }
    await sleep(250);
  }
  if (!ready) throw new Error('浏览器 CDP 端口未就绪');

  exitCode = spawnSync(process.execPath, [path.resolve('assignment/compatibility_check.mjs')], {
    cwd: root,
    env: {
      ...process.env,
      CDP_PORT: String(port),
      BROWSER_NAME: browserName,
      OUT_JSON: outJson,
      SCREEN_DIR: screenDir,
      APP_URL: process.env.APP_URL || 'http://127.0.0.1:8000',
      TEMP: tempDir,
      TMP: tempDir,
    },
    stdio: 'inherit',
  }).status ?? 1;
} catch (error) {
  console.error(error);
} finally {
  if (process.platform === 'win32' && browser.pid) {
    spawnSync('taskkill', ['/PID', String(browser.pid), '/T', '/F'], { stdio: 'ignore' });
  } else {
    browser.kill('SIGTERM');
  }
  // 防止用户数据目录被浏览器僵尸进程占用。
  await sleep(300);
}
process.exit(exitCode);
