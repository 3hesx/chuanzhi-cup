/* delta-fix 专项验收：第五步第三段 δ≈0 修复（真实 Edge + puppeteer-core）
   覆盖用户列出的 10 项测试要求。运行：node _delta_fix_test.js */
const path = require('path');
const fs = require('fs');
const PP = 'C:/Users/' + (process.env.USERNAME || '') + '/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';
const EDGES = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe'
];
const puppeteer = require(PP);
const HTML = path.join(__dirname, 'index.html');
const EDGE = EDGES.find(e => { try { return fs.existsSync(e); } catch (_) { return false; } });
const wait = ms => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const ok = (c, n, extra) => {
  if (c) { pass++; console.log('  OK   ' + n); }
  else { fail++; console.log('  FAIL ' + n + (extra ? '  -> ' + extra : '')); }
};

(async () => {
  if (!EDGE) { console.log('SKIP: 未找到 Edge'); process.exit(2); }
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--allow-file-access-from-files', '--disable-gpu']
  });
  const page = await browser.newPage();
  const errs = [];
  page.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  page.on('pageerror', e => errs.push('pageerror: ' + e.message));
  await page.setViewport({ width: 1440, height: 1000 });
  await page.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
  await wait(400);

  // 进入引导并定位到第五步第三段（三段式 A->B->C）
  async function gotoStep5C() {
    await page.evaluate(() => {
      if (!window.__BP.GD.on) window.__BP.guideEnter();  // 必须先进入引导（GD.on=true）
      window.__BP.guideGo(4, 'jump');   // 第 5 步（index 4）
      window.__BP.GD.bp1 = 'A';
      window.__BP.guideRender();
    });
    await wait(120);
    // A 段的「亲手量一量」按钮 -> B，B 段的「传回前面」按钮 -> C
    await page.evaluate(() => {
      const b = document.querySelector('[data-bp1stage="B"]');
      if (b) b.click();
    });
    await wait(120);
    await page.evaluate(() => {
      const b = document.querySelector('[data-bp1stage="C"]');
      if (b) b.click();
    });
    await wait(120);
  }
  const bodyText = () => page.$eval('#gBody', el => el.textContent);

  // ===== 测试 1：真实 δ 接近 0 时提示正常（无单步记录，dOut=null）=====
  await gotoStep5C();
  let body = await bodyText();
  ok(body.indexOf('当前这条样本的误差接近 0') >= 0, '测试1: δ≈0 提示文案出现', body.slice(0, 80));
  ok(body.indexOf('这不代表反向传播没有发生') >= 0, '测试1: 提示含「不代表反向传播没有发生」');

  // ===== 测试 6：示意数据与真实训练明确区分 =====
  ok(body.indexOf('以下为独立教学示意数据，不是当前真实训练快照') >= 0, '测试6: 示意数据明确标注非真实快照');
  ok(body.indexOf('真实快照') >= 0, '测试6: 保留真实快照一栏，二者区分');
  ok(body.indexOf('独立示意实验') >= 0, '测试6: 示意实验独立命名');

  // ===== 测试 3：非零示意实验独立运行（δ 固定 0.60）=====
  ok(body.indexOf('示意误差 δ = 0.60') >= 0 || body.indexOf('δ = 0.60') >= 0, '测试3: 示意实验固定非零 δ=0.60');
  const hasDemoSlider = await page.$('#demoW') !== null;
  ok(hasDemoSlider, '测试3: 示意权重滑块存在');

  // ===== 测试 4：拖动权重时结果实时变化 =====
  const before = await page.$eval('#gDemoCalc', el => el.textContent);
  await page.evaluate(() => {
    const el = document.getElementById('demoW');
    el.value = '2.5';
    el.dispatchEvent(new Event('input', { bubbles: true }));
  });
  await wait(120);
  const after = await page.$eval('#gDemoCalc', el => el.textContent);
  ok(before !== after, '测试4: 拖动权重后结果实时变化');
  ok(after.indexOf('1.5000') >= 0, '测试4: 2.5 × 0.60 = 1.5000 计算正确', after.slice(0, 100));
  // 拖到 0
  await page.evaluate(() => {
    const el = document.getElementById('demoW');
    el.value = '0'; el.dispatchEvent(new Event('input', { bubbles: true }));
  });
  await wait(120);
  const atZero = await page.$eval('#gDemoCalc', el => el.textContent);
  ok(atZero.indexOf('0.0000') >= 0, '测试4: 权重=0 时传回量为 0');
  // 负值
  await page.evaluate(() => {
    const el = document.getElementById('demoW');
    el.value = '-2'; el.dispatchEvent(new Event('input', { bubbles: true }));
  });
  await wait(120);
  const atNeg = await page.$eval('#gDemoCalc', el => el.textContent);
  ok(atNeg.indexOf('-1.2000') >= 0, '测试4: 负权重传回量为负（方向反转）', atNeg.slice(0, 100));

  // ===== 测试 5：示意实验不修改真实网络参数 =====
  const snap = () => page.evaluate(() => JSON.stringify({
    W: window.__BP.S.net.W[1][0][0], b: window.__BP.S.net.b[1][0], step: window.__BP.S.step
  }));
  const sBefore = await snap();
  await page.evaluate(() => {
    const el = document.getElementById('demoW');
    el.value = '3'; el.dispatchEvent(new Event('input', { bubbles: true }));
  });
  await wait(120);
  const sAfter = await snap();
  ok(sBefore === sAfter, '测试5: 示意实验不改真实网络权重/偏置/步数', sBefore + ' vs ' + sAfter);

  // ===== 测试 7：不操作示意实验也能进入下一步 =====
  const nextEnabled = await page.$eval('#gNext', el => !el.disabled);
  ok(nextEnabled, '测试7: 「下一步」按钮可用（无强制完成）');
  await page.evaluate(() => { const b = document.getElementById('gNext'); if (b) b.click(); }); await wait(150);
  const stepAfter = await page.evaluate(() => window.__BP.GD.step);
  ok(stepAfter === 5, '测试7: 点击下一步进入第 6 步', 'GD.step=' + stepAfter);

  // ===== 测试 8：上一步 / 回看正常 =====
  await page.evaluate(() => window.__BP.guideGo(4, 'jump')); await wait(120);
  ok(await page.evaluate(() => window.__BP.GD.step === 4), '测试8a: 跳回第 5 步成功');
  const prevEnabled = await page.$eval('#gPrev', el => !el.disabled);
  ok(prevEnabled, '测试8b: 「上一步」按钮可用');
  // 分段回看按钮（在第四段 D：回到第 1 段重看）
  await gotoStep5C();
  await page.evaluate(() => {
    const b = document.querySelector('[data-bp1stage="D"]');
    if (b) b.click();
  });
  await wait(120);
  const backBtn = await page.$('.gback [data-bp1stage="A"]');
  ok(!!backBtn, '测试8c: 第四段「回到第1段重看」回看按钮存在');

  // ===== 测试 2：真实 δ≠0 时原有真实实验保留 =====
  // 制造真实 δ≠0：调用一次 doStep 产生真实快照
  await page.evaluate(() => { window.__BP.doStep(); });
  await wait(600);
  await gotoStep5C();
  body = await bodyText();
  const realCalc = await page.$eval('#gBp1CCalc', el => el.textContent);
  ok(body.indexOf('真实快照') >= 0, '测试2: δ≠0 时真实快照实验仍显示');
  ok(realCalc.indexOf('×') >= 0, '测试2: 真实实验公式 w×δ 保留', realCalc.slice(0, 100));

  // ===== 测试 9：PC 与手机布局无横向溢出 =====
  let ov = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  ok(ov <= 1, '测试9a: PC 1440px 无横向溢出 (' + ov + ')');
  await page.setViewport({ width: 390, height: 844 }); await wait(250);
  await gotoStep5C();  // 切视口后重新进入 C 段以确保示意块已渲染
  ov = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  ok(ov <= 1, '测试9b: 手机 390px 无横向溢出 (' + ov + ')');
  const demoVisibleMobile = await page.evaluate(() => {
    const el = document.querySelector('.gdemo');
    if (!el) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.width <= window.innerWidth + 1;
  });
  ok(demoVisibleMobile, '测试9c: 手机视口示意实验块可见且不超宽');

  // ===== 测试 10：file:// 运行 + 控制台无新增错误 =====
  await page.setViewport({ width: 1440, height: 1000 });
  ok(errs.length === 0, '测试10: 控制台无新增错误 (' + errs.length + ')', errs.join(' | ').slice(0, 200));

  console.log('\n===== 汇总 =====');
  console.log('通过 ' + pass + ' 项，失败 ' + fail + ' 项');
  await browser.close();
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
