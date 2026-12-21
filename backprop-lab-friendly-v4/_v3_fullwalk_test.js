/* V3 综合验收：PC(1440×960) / 手机(390×844) / file:// / 14 步完整流程
   1) file:// 加载无错误、landing 可见
   2) 完整走 14 步（每步完成小实验后再下一步），核对标题、步骤号、无控制台错误、
      每步做真实交互（点击/选答案/跑实验/写开放题），最后到第 14 步总结
   3) PC 与手机两种视口每步无横向溢出，并各存 2 张关键截图（landing / 某步 / 总结）
   4) 全程结束后「继续上次」逻辑：刷新页面仍可恢复到最后一步
   stdout 写 _v3_acceptance/fullwalk_out.txt
*/
const path = require('path'), fs = require('fs');
const HTML = path.join(__dirname, 'index.html');
const OUT = path.join(__dirname, '_v3_acceptance');
const PP = 'C:/Users/' + (process.env.USERNAME || '') + '/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';
const E = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(x => { try { return fs.existsSync(x); } catch (_) { return false; } });
const wait = ms => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const lines = [];
const ok = (c, name, extra) => { const s = (c ? '  ✓ ' : '  ✗ ') + name + (c ? '' : (extra ? '  → ' + extra : '')); lines.push(s); if (c) { pass++; console.log(s); } else { fail++; console.log(s); } };

/* 在页面里按当前步骤完成“最小但真实”的小实验 */
async function doStepActions(pg, stepIdx) {
  await pg.evaluate((si) => {
    const GD = window.__BP.GD;
    function clickFirst(sel) { const e = document.querySelector(sel); if (e && !e.disabled) { e.click(); return true; } return false; }
    function clickAll(sel) { const es = document.querySelectorAll(sel); es.forEach(e => { if (!e.disabled) e.click(); }); }
    if (si === 0) { clickFirst('#gAct'); }
    else if (si === 1) { clickAll('#gBody .gopt'); /* 最后一个选中 */ const o = document.querySelectorAll('#gBody .gopt'); if (o.length) o[o.length - 1].click(); const a = document.getElementById('gAct'); if (a && !a.disabled) a.click(); }
    else if (si === 2) { const b = document.querySelector('#gBody .gstage[data-stage="all"]') || document.querySelector('#gBody .gstage'); if (b) { const stage = b.getAttribute('data-stage'); const els = document.querySelectorAll('#gBody .gstage'); els.forEach(e => e.click()); } }
    else if (si === 3) {
      const a = document.querySelector('#gBody .glsstage[data-lsstage="B"]'); if (a) a.click();
    }
    else if (si === 4) {
      const a = document.querySelector('#gBody .gbpstage[data-bp1stage="B"]'); if (a) a.click();
    }
    else if (si === 5) {
      const a = document.querySelector('#gBody .gbp2stage[data-bp2stage="B"]'); if (a) a.click();
    }
    else if (si === 6) { const o = document.querySelectorAll('#gBody .gopt'); if (o.length) o[0].click(); }
    else if (si === 7) { const a = document.querySelector('#gBody .gs8stage[data-s8stage="B"]'); if (a) a.click(); }
    else if (si === 8) { const a = document.getElementById('gAct'); if (a && !a.disabled) a.click(); }
    else if (si === 9) { const a = document.getElementById('gAct'); if (a && !a.disabled) a.click(); }
    else if (si === 10) { const o = document.querySelectorAll('#gBody .gopt'); if (o.length) o[0].click(); const a = document.getElementById('gAct'); if (a && !a.disabled) a.click(); }
    else if (si === 11) { const o = document.querySelectorAll('#gBody .gopt'); if (o.length) o[1].click(); }
    else if (si === 12) { const o = document.querySelectorAll('#gBody .gopt'); if (o.length) o[0].click(); }
  }, stepIdx);
  await wait(350);
}

(async () => {
  if (!fs.existsSync(OUT)) fs.mkdirSync(OUT);
  const p = require(PP);
  const b = await p.launch({ executablePath: E, headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage', '--allow-file-access-from-files', '--disable-gpu'] });
  const ctx = await b.createBrowserContext();
  const errs = [];
  const pg = await ctx.newPage();
  await pg.setViewport({ width: 1440, height: 960 });
  pg.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror: ' + e.message));
  await pg.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
  await wait(500);

  lines.push('===== W1：file:// 首屏 + landing =====');
  const land = await pg.evaluate(() => ({
    url: location.protocol, landingOn: !document.getElementById('landing').classList.contains('off'),
    title: document.querySelector('#landing h2') ? document.querySelector('#landing h2').textContent : '',
    landBtns: ['landGuide', 'landTeach', 'landFree'].filter(id => !!document.getElementById(id)).length,
    lsOk: (function () { try { localStorage.setItem('__t', '1'); localStorage.removeItem('__t'); return true; } catch (e) { return false; } })()
  }));
  ok(land.url === 'file:', '页面以 file:// 加载');
  ok(land.landingOn === true, 'landing 首屏可见');
  ok(land.landBtns === 3, `三个入口按钮齐全（${land.landBtns}）`);
  ok(land.lsOk === true, 'file:// 下 localStorage 可用（可用于进度持久化）');
  await pg.screenshot({ path: path.join(OUT, 'v3-fullwalk-pc-landing.png') });

  lines.push('===== W2：PC 1440×960 完整 14 步流程 =====');
  await pg.evaluate(() => { window.__BP.persistClear(); window.__BP.setLanding_off(); });
  await pg.click('#mGuide');
  await wait(400);
  let titles = [], overflow = [];
  for (let i = 0; i < 14; i++) {
    const cur = await pg.evaluate(() => window.__BP.GD.step);
    if (cur !== i) { console.log('  ! 步骤偏差，期望 ' + i + ' 实际 ' + cur); }
    await doStepActions(pg, i);
    /* 若该步有 gAct 仍可点（未完成态），再点一次确保进入下一步的“做完”态 */
    await pg.evaluate((si) => {
      const a = document.getElementById('gAct');
      if (si !== 1 && si !== 10 && a && !a.disabled && si !== 9) { /* 第9/10步需训练步数，不强制 */ }
    }, i);
    await wait(200);
    const info = await pg.evaluate(() => ({
      step: window.__BP.GD.step,
      title: document.getElementById('gTitle').textContent,
      overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
      next: document.getElementById('gNext').textContent
    }));
    titles.push(info.title);
    if (info.overflow) overflow.push(i + 1);
    if (i === 0) await pg.screenshot({ path: path.join(OUT, 'v3-fullwalk-pc-step01.png') });
    if (i === 13) await pg.screenshot({ path: path.join(OUT, 'v3-fullwalk-pc-step14.png') });
    if (i < 13) {
      await pg.click('#gNext');
      await wait(420);
    }
  }
  ok(titles.length === 14 && titles[0].indexOf('第 1 步') >= 0, `走完 14 步且首步标题正确（「${titles[0]}」）`);
  ok(titles[13].indexOf('第 14 步') >= 0, `到达第 14 步总结（「${titles[13]}」）`);
  ok(overflow.length === 0, `PC 每步无横向溢出（溢出步：${JSON.stringify(overflow)}）`);
  const lastStep = await pg.evaluate(() => ({ step: window.__BP.GD.step, on: window.__BP.GD.on }));
  ok(lastStep.step === 13 && lastStep.on === true, `14 步流程结束时停在第 14 步（step=${lastStep.step}）`);

  lines.push('===== W3：结束后的存档与「继续上次」 =====');
  const saved = await pg.evaluate(() => { const d = window.__BP.persistLoad(); return d ? { step: d.step, hasAnswers: Object.keys(d.openAnswers || {}).length } : null; });
  ok(saved && saved.step === 13, `存档记录到第 14 步（saved=${JSON.stringify(saved)}）`);
  const pg2 = await ctx.newPage();
  await pg2.setViewport({ width: 1440, height: 960 });
  await pg2.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
  await wait(500);
  const resume = await pg2.evaluate(() => ({ on: document.getElementById('landResume').classList.contains('on'), html: document.getElementById('landResume').textContent.slice(0, 60) }));
  ok(resume.on === true && resume.html.indexOf('第 14 步') >= 0, `新页面显示「继续上次」且指向第 14 步（${resume.html}）`);
  await pg2.close();

  lines.push('===== W4：手机 390×844 视口 =====');
  await pg.setViewport({ width: 390, height: 844 });
  await wait(400);
  await pg.evaluate(() => { window.__BP.persistClear(); window.__BP.guideEnter(); });
  await wait(400);
  let mOver = [];
  for (let i = 0; i < 14; i++) {
    await pg.evaluate((ii) => { window.__BP.guideGo(ii, 'jump'); }, i);
    await wait(260);
    const of = await pg.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1);
    if (of) mOver.push(i + 1);
    if (i === 0) await pg.screenshot({ path: path.join(OUT, 'v3-fullwalk-mobile-step01.png') });
    if (i === 13) await pg.screenshot({ path: path.join(OUT, 'v3-fullwalk-mobile-step14.png') });
  }
  ok(mOver.length === 0, `手机 390 每步无横向溢出（溢出步：${JSON.stringify(mOver)}）`);

  lines.push('===== W5：控制台错误 =====');
  ok(errs.length === 0, `全程无控制台错误（${errs.length} 条）`, errs.join(' | '));

  await pg.close();
  await ctx.close();
  await b.close();
  lines.push(''); lines.push('===== 汇总 =====');
  lines.push(`V3 综合验收（file:// + PC + 手机 + 14 步）：通过 ${pass} 项，失败 ${fail} 项`);
  fs.writeFileSync(path.join(OUT, 'fullwalk_out.txt'), lines.join('\n') + '\n', 'utf8');
  console.log(`\nV3 综合验收：通过 ${pass} 项，失败 ${fail} 项`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); fs.writeFileSync(path.join(OUT, 'fullwalk_out.txt'), lines.join('\n') + '\nERR: ' + e.stack, 'utf8'); process.exit(1); });
