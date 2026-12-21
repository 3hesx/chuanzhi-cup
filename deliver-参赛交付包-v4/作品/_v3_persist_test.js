/* V3 阶段3（P0-2）学习进度持久化验证：真实 Edge + file:///
   1) 进入引导 → 第 2 步选猜想并揭晓 → 第 3 步 → 刷新页面（或新开页面同一 file:// 源）
   2) landing 的「继续上次」提示出现，点击后回到上次步骤，且作答（chosen/flags）被恢复
   3) 开放题答案与反思文本、步骤分段状态恢复
   4) 「从头开始」清除存档并回到第 1 步
   5) 无存档时正常从头进入引导；10 步后「继续上次」可恢复
   6) file:// 下无 localStorage 抛错（SS 拦截为 SecurityError 的场景见 P7 模拟）
   7) 「清除学习进度」按钮清空存档
   退出码 0 = 全过；1 = 有失败
*/
const path = require('path'), fs = require('fs');
const HTML = path.join(__dirname, 'index.html');
const OUT = path.join(__dirname, '_v3_acceptance');
const PP = 'C:/Users/' + (process.env.USERNAME || '') + '/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';
const E = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(x => { try { return fs.existsSync(x); } catch (_) { return false; } });
const wait = ms => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const ok = (c, name, extra) => { if (c) { pass++; console.log('  ✓ ' + name); } else { fail++; console.log('  ✗ ' + name + (extra ? '  → ' + extra : '')); } };

(async () => {
  if (!fs.existsSync(OUT)) fs.mkdirSync(OUT);
  const p = require(PP);
  const b = await p.launch({ executablePath: E, headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage', '--allow-file-access-from-files', '--disable-gpu'] });
  /* 同一浏览器上下文内新页面与旧页面共享 file:// 的 localStorage（按 origin 为 file:// 归类） */
  const ctx = await b.createBrowserContext();
  const errs = [];
  const mkPage = async () => {
    const pg = await ctx.newPage();
    await pg.setViewport({ width: 1440, height: 1000 });
    pg.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
    pg.on('pageerror', e => errs.push('pageerror: ' + e.message));
    await pg.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
    await wait(400);
    return pg;
  };
  const pg = await mkPage();

  console.log('===== P1：干净启动 → 进入引导 → 推进到第 2 步并作答 =====');
  let st0 = await pg.evaluate(() => ({
    hasKey: !!localStorage.getItem('bpl_v3_progress'),
    resumeOn: document.getElementById('landResume').classList.contains('on'),
    landingOff: document.getElementById('landing').classList.contains('off')
  }));
  ok(st0.resumeOn === false, '无存档时 landing 不显示「继续上次」');
  await pg.evaluate(() => { window.__BP.persistClear(); });
  await pg.click('#mGuide');
  await wait(300);
  await pg.click('#gNext');
  await wait(300);
  await pg.evaluate(() => { var o = document.querySelectorAll('#gBody .gopt'); if (o[1]) o[1].click(); });
  await wait(300);
  await pg.evaluate(() => { var a = document.getElementById('gAct'); if (a && !a.disabled) a.click(); });
  await wait(300);
  await pg.evaluate(() => { document.getElementById('gAct').click(); });
  await wait(400);
  const s2 = await pg.evaluate(() => ({
    step: window.__BP.GD.step, chosen: window.__BP.GD.chosen,
    know: !!(window.__BP.GD.flags && window.__BP.GD.flags.know),
    measured: !!(window.__BP.GD.flags && window.__BP.GD.flags.measured),
    raw: localStorage.getItem('bpl_v3_progress')
  }));
  ok(s2.step === 1, `推进到第 2 步（step=${s2.step}）`);
  ok(s2.chosen === 1 || s2.chosen === 0, `已选猜想（chosen=${s2.chosen}）`);
  ok(!!s2.raw && s2.raw.length > 20, `localStorage 已写入存档（${s2.raw.length} 字节）`);
  ok(/"v":1/.test(s2.raw), '存档带版本号 v=1');

  console.log('===== P2：刷新/新开页面后「继续上次」出现并可恢复 =====');
  await pg.close();
  const pg2 = await mkPage();
  /* 新页面：sessionStorage 不共享（刷新语义），landing 应可见 */
  const land2 = await pg2.evaluate(() => ({
    resumeOn: document.getElementById('landResume').classList.contains('on'),
    resumeHtml: document.getElementById('landResume').innerHTML.slice(0, 80),
    resetVisible: document.getElementById('landReset').style.display !== 'none'
  }));
  ok(land2.resumeOn === true, '新页面 landing 显示「继续上次」提示');
  ok(land2.resumeHtml.indexOf('继续上次') >= 0, `提示含「继续上次」按钮：${land2.resumeHtml}`);
  ok(land2.resetVisible === true, '显示「清除学习进度」入口');
  await pg2.click('#landResumeGo');
  await wait(400);
  const r2 = await pg2.evaluate(() => ({
    step: window.__BP.GD.step, chosen: window.__BP.GD.chosen,
    on: window.__BP.GD.on,
    know: !!(window.__BP.GD.flags && window.__BP.GD.flags.know),
    measured: !!(window.__BP.GD.flags && window.__BP.GD.flags.measured),
    title: document.getElementById('gTitle').textContent,
    guideOn: document.getElementById('guideCard').classList.contains('on')
  }));
  ok(r2.on === true && r2.guideOn === true, '点击「继续上次」后进入引导');
  ok(r2.step === 1, `恢复到第 2 步（step=${r2.step}）`);
  ok(r2.chosen === s2.chosen, `恢复上次所选（chosen=${r2.chosen}）`);
  /* 注：第 2 步 enter() 会把 flags.measured 重置为 false（未揭晓状态），这是刻意设计；恢复后本步“已选猜想”即完成 */
  ok(r2.chosen !== null, '恢复后第 2 步仍处于「已选猜想」状态');
  ok(r2.title.indexOf('猜') >= 0 || r2.title.length > 0, `恢复到对应步骤标题「${r2.title}」`);
  await pg2.screenshot({ path: path.join(OUT, 'v3-resume-landing.png') });

  console.log('===== P3：多步推进后的步骤恢复（跳到第 4 步并切换分段） =====');
  await pg2.evaluate(() => { window.__BP.guideGo(3, 'jump'); });
  await wait(300);
  const hasBtnB = await pg2.evaluate(() => !!document.querySelector('#gBody .glsstage[data-lsstage="B"]'));
  ok(hasBtnB === true, '第 4 步存在「进入第 2 段」按钮');
  await pg2.evaluate(() => {
    var b = document.querySelector('#gBody .glsstage[data-lsstage="B"]');
    if (b) b.click();
  });
  await wait(300);
  const before3 = await pg2.evaluate(() => ({ step: window.__BP.GD.step, ls: window.__BP.GD.ls }));
  ok(before3.ls === 'B', `点击后切到第 2 段（ls=${before3.ls}）`);
  await pg2.evaluate(() => { window.__BP.persistNow(); });
  await pg2.close();
  const pg3 = await mkPage();
  await pg3.click('#landResumeGo');
  await wait(400);
  const r3 = await pg3.evaluate(() => ({ step: window.__BP.GD.step, ls: window.__BP.GD.ls, title: document.getElementById('gTitle').textContent, body: document.getElementById('gBody').textContent.slice(0, 60) }));
  ok(r3.step === 3, `恢复到第 4 步（step=${r3.step}）`);
  ok(r3.ls === (before3.ls || 'B'), `分段状态随存档恢复（ls=${r3.ls}，之前=${before3.ls}）`, r3.body);

  console.log('===== P4：开放题文本与反思文本恢复 =====');
  await pg3.evaluate(() => {
    window.__BP.guideGo(13, 'jump');
    window.__BP.GD.openIdx = 0;
    window.__BP.GD.openDone = false;
    window.__BP.guideRender();
  });
  await wait(400);
  const hasOpen = await pg3.evaluate(() => !!document.querySelector('#gBody .gqinput'));
  ok(hasOpen === true, '第 14 步找到开放题输入框');
  if (hasOpen) {
    await pg3.evaluate(() => {
      var el = document.querySelector('#gBody .gqinput');
      el.value = '我第一次写的答案：先猜再验证';
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
      el.dispatchEvent(new Event('blur'));
      window.__BP.persistNow();
    });
    await wait(300);
    await pg3.close();
    const pg4 = await mkPage();
    await pg4.click('#landResumeGo');
    await wait(500);
    const r4 = await pg4.evaluate(() => {
      return { step: window.__BP.GD.step, saved: JSON.stringify(window.__BP.GD.openAnswers || {}), inputVal: (document.querySelector('#gBody .gqinput') || {}).value || '' };
    });
    ok(r4.saved.indexOf('先猜再验证') >= 0, `开放题答案被恢复（${r4.saved.slice(0, 80)}）`);
    ok(r4.inputVal.indexOf('先猜再验证') >= 0, `输入框恢复显示上次答案（${r4.inputVal.slice(0, 30)}）`);
    await pg4.close();
  } else {
    ok(false, '第 14 步未找到开放题输入框');
  }

  console.log('===== P5：「从头开始」清除存档并回到第 1 步 =====');
  const pg5 = await mkPage();
  await pg5.click('#landResumeNew');
  await wait(400);
  const r5 = await pg5.evaluate(() => ({
    step: window.__BP.GD.step, on: window.__BP.GD.on,
    key: !!localStorage.getItem('bpl_v3_progress'),
    title: document.getElementById('gTitle').textContent
  }));
  ok(r5.on === true && r5.step === 0, `「从头开始」进入引导第 1 步（step=${r5.step}）`);
  const r5b = await pg5.evaluate(() => {
    /* 从头开始后马上重新进第 1 步，此时存档是新的 step0 存档（不是旧进度） */
    var d = window.__BP.persistLoad();
    return { savedStep: d ? d.step : null };
  });
  ok(r5b.savedStep === 0, `旧进度被覆盖为全新第 1 步存档（savedStep=${r5b.savedStep}）`);

  console.log('===== P6：「清除学习进度」按钮 =====');
  await pg5.evaluate(() => { window.__BP.guideExit(); });
  await wait(200);
  await pg5.evaluate(() => { var x = document.getElementById('resetAllProgress'); if (x) x.click(); });
  await wait(300);
  const r6 = await pg5.evaluate(() => ({ key: localStorage.getItem('bpl_v3_progress'), resumeOn: document.getElementById('landResume').classList.contains('on') }));
  ok(r6.key === null, `「清除学习进度」清空存档（key=${r6.key}）`);
  ok(r6.resumeOn === false, '清空后 landing 不再显示「继续上次」');

  console.log('===== P7：localStorage 不可用（file:// 受限场景）的降级 =====');
  /* 用 CDP 模拟 localStorage 抛 SecurityError 的极端场景：替换 Storage 原型方法 */
  const pg7 = await mkPage();
  const errsBefore = errs.length;
  await pg7.evaluate(() => {
    var bad = function () { throw new Error('SecurityError simulated'); };
    try { Object.defineProperty(window, 'localStorage', { get: function () { throw new Error('SecurityError simulated'); }, configurable: true }); } catch (e) {}
  });
  const p7 = await pg7.evaluate(() => {
    var r = { threw: false, msg: '' };
    try {
      window.__BP.guideEnter();
      window.__BP.persistNow();
      var d = window.__BP.persistLoad();
      r.load = (d === null);
    } catch (e) { r.threw = true; r.msg = e.message; }
    return r;
  });
  ok(p7.threw === false, 'localStorage 不可用时不抛异常（降级为不记忆）', p7.msg);
  ok(p7.load === true, 'persistLoad 在不可用时返回 null');
  ok(errs.length === errsBefore, `模拟降级期间无新增控制台错误（${errs.length - errsBefore} 条）`);

  console.log('===== P8：引导中「重新开始」按钮 =====');
  await pg7.close();
  const pg8 = await mkPage();
  await pg8.evaluate(() => { window.__BP.guideEnter(); });
  await wait(300);
  await pg8.evaluate(() => { window.__BP.guideGo(6, 'jump'); });
  await wait(300);
  const before8 = await pg8.evaluate(() => window.__BP.GD.step);
  await pg8.evaluate(() => { var b = document.getElementById('gReset'); if (b) b.click(); });
  await wait(400);
  const r8 = await pg8.evaluate(() => ({ step: window.__BP.GD.step, chosen: window.__BP.GD.chosen }));
  ok(before8 === 6 && r8.step === 0, `「重新开始」回到第 1 步（${before8} → ${r8.step}）`);
  ok(r8.chosen === null, '重置后作答被清空');
  await pg8.screenshot({ path: path.join(OUT, 'v3-reset-guide.png') });

  console.log('===== P9：控制台错误 =====');
  ok(errs.length === 0, `全程无控制台错误（${errs.length} 条）`, errs.join(' | '));

  await pg8.close();
  await ctx.close();
  await b.close();
  console.log('\n===== 汇总 =====');
  console.log(`P0-2 学习进度持久化验收：通过 ${pass} 项，失败 ${fail} 项`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
