/* 生成第五步第三段修复后截图（C 段：δ≈0 提示 + 独立示意实验） */
const path = require('path'), fs = require('fs');
const PP = 'C:/Users/' + (process.env.USERNAME || '') + '/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';
const EDGES = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'];
const puppeteer = require(PP);
const HTML = path.join(__dirname, 'index.html');
const EDGE = EDGES.find(e => { try { return fs.existsSync(e); } catch (_) { return false; } });
const wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const browser = await puppeteer.launch({ executablePath: EDGE, headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--allow-file-access-from-files', '--disable-gpu'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 1000 });
  await page.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
  await wait(400);
  await page.evaluate(() => {
    window.__BP.guideEnter();
    window.__BP.guideGo(4, 'jump');
    window.__BP.GD.bp1 = 'A';
    window.__BP.guideRender();
  });
  await wait(150);
  await page.evaluate(() => { const b = document.querySelector('[data-bp1stage="B"]'); if (b) b.click(); });
  await wait(150);
  await page.evaluate(() => { const b = document.querySelector('[data-bp1stage="C"]'); if (b) b.click(); });
  await wait(150);
  // 拖到 2.5 展示明显变化
  await page.evaluate(() => { const el = document.getElementById('demoW'); el.value = '2.5'; el.dispatchEvent(new Event('input', { bubbles: true })); });
  await wait(150);
  // 滚动到引导卡片并截图
  await page.evaluate(() => document.getElementById('guideCard').scrollIntoView({ block: 'start' }));
  await wait(200);
  const shot = path.join(__dirname, 'delta-fix-proof.png');
  await page.screenshot({ path: shot, fullPage: false });
  console.log('SHOT=' + shot);
  console.log('BYTES=' + fs.statSync(shot).size);
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
