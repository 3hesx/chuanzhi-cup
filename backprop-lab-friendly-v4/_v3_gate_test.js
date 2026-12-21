/* V3 阶段2（P0-3）下一步软门验证：真实 Edge + file:///
   1) 第 1 步：默认未完成 → gNext 文案为「还是想跳过 →」，gSkipHint 可见
   2) 完成小实验（点 gAct）后 → gNext 恢复「下一步」，gSkipHint 消失
   3) 点「还是想跳过 →」可继续前进（不阻塞），且跳过被记录 GD.skipped
   4) 第 11 步：未选猜想时 gAct 为 disabled；选猜想后可点；跑完三次后 disabled 且文案变成「已完成 ✓」
   5) 第 14 步总结：显示出被跳过的步骤列表，且可点回补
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
  const pg = await b.newPage();
  await pg.setViewport({ width: 1440, height: 1000 });
  const errs = [];
  pg.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror: ' + e.message));
  await pg.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
  await wait(400);

  console.log('===== S1：第 1 步 未完成状态 =====');
  await pg.evaluate(() => { window.__BP.guideEnter(); });
  await wait(250);
  let s = await pg.evaluate(() => ({
    next: document.getElementById('gNext').textContent,
    hintOn: document.getElementById('gSkipHint').classList.contains('on'),
    hintHtml: document.getElementById('gSkipHint').innerHTML
  }));
  ok(s.next.indexOf('跳过') >= 0, `未完成时 gNext 文案变为「${s.next}」`);
  ok(s.hintOn === true, 'gSkipHint 显示');
  ok(s.hintHtml.length > 0, `提示文案非空：${s.hintHtml.slice(0, 40)}`);
  await pg.screenshot({ path: path.join(OUT, 'v3-step01-skip-hint.png') });

  console.log('===== S2：完成小实验后状态恢复（点一下 gAct、再选一次 gAct 需要的前置） =====');
  /* 第 1 步的 check 依赖 flags.know && !flags.measured；第 2 步选了猜想+点了揭晓后 measured=true，
     这里直接走“真正的完成路径”：第 1 步点 gAct → 满足 check（此时 measured 仍为 false） */
  await pg.click('#gAct');           /* 点「我明白了，开始探究」→ GD.flags.know=true */
  await wait(400);
  s = await pg.evaluate(() => ({
    next: document.getElementById('gNext').textContent,
    hintOn: document.getElementById('gSkipHint').classList.contains('on'),
    flags: JSON.stringify(window.__BP.GD.flags)
  }));
  ok(s.next === '下一步', `完成后 gNext 恢复「${s.next}」`);
  ok(s.hintOn === false, '完成后 gSkipHint 消失');
  /* 额外：第 2 步未选猜想时 gNext 应为“跳过”，选完并揭晓后恢复「下一步」 */
  await pg.evaluate(() => { window.__BP.guideGo(1, 'jump'); });
  await wait(250);
  let g2 = await pg.evaluate(() => ({ next: document.getElementById('gNext').textContent, hint: document.getElementById('gSkipHint').innerText.trim() }));
  ok(g2.next.indexOf('跳过') >= 0, `第 2 步未选猜想时按钮「${g2.next}」，提示「${g2.hint.slice(0, 24)}…」`);
  await pg.evaluate(() => { document.querySelectorAll('#gBody .gopt')[1].click(); });
  await wait(250);
  await pg.evaluate(() => { document.getElementById('gAct').click(); });
  await wait(300);
  g2 = await pg.evaluate(() => ({ next: document.getElementById('gNext').textContent, hintOn: document.getElementById('gSkipHint').classList.contains('on') }));
  ok(g2.next === '下一步' && g2.hintOn === false, `第 2 步选猜想+揭晓后 gNext「${g2.next}」、提示消失`);

  console.log('===== S3：软门不阻塞——直接点下一步可继续且记录跳过 =====');
  await pg.evaluate(() => { window.__BP.guideGo(2, 'jump'); });   /* 第 3 步（未完成） */
  await wait(250);
  const before = await pg.evaluate(() => document.getElementById('gNext').textContent);
  ok(before.indexOf('跳过') >= 0, `第 3 步未完成时按钮为「${before}」`);
  await pg.click('#gNext');
  await wait(300);
  const after = await pg.evaluate(() => ({ step: window.__BP.GD.step, skipped: JSON.stringify(window.__BP.GD.skipped), next: document.getElementById('gNext').textContent }));
  ok(after.step === 3, `点「还是想跳过」后仍前进到第 4 步（实际 step=${after.step}）`);
  ok(/"2":true/.test(after.skipped), `跳过被记录（skipped=${after.skipped}）`);

  console.log('===== S4：第 11 步按钮状态机 =====');
  await pg.evaluate(() => { window.__BP.guideGo(10, 'jump'); });
  await wait(300);
  let lr = await pg.evaluate(() => ({ act: document.getElementById('gAct').textContent, dis: document.getElementById('gAct').disabled }));
  ok(lr.dis === true && lr.act.indexOf('先选') >= 0, `未选猜想：gAct disabled 且文案「${lr.act}」`);
  await pg.evaluate(() => { var o = document.querySelectorAll('#gBody .gopt'); o[1].click(); });
  await wait(400);
  lr = await pg.evaluate(() => ({ act: document.getElementById('gAct').textContent, dis: document.getElementById('gAct').disabled }));
  ok(lr.dis === false && lr.act.indexOf('跑三次') >= 0, `选完猜想：gAct 启用「${lr.act}」`);
  await pg.evaluate(() => { document.getElementById('gAct').click(); });
  await wait(800);
  lr = await pg.evaluate(() => ({ act: document.getElementById('gAct').textContent, dis: document.getElementById('gAct').disabled, ran: window.__BP.GD.lrRan || (window.__BP.GD.lrResults && window.__BP.GD.lrResults.length) }));
  ok(lr.dis === true && lr.act.indexOf('完成') >= 0, `跑完三次：gAct disabled 且文案「${lr.act}」`);
  await pg.screenshot({ path: path.join(OUT, 'v3-step11-cta-states.png') });

  console.log('===== S5：第 14 步总结汇总 =====');
  await pg.evaluate(() => { window.__BP.guideGo(13, 'jump'); window.__BP.GD.openDone = true; window.__BP.guideRender(); });
  await wait(300);
  const sm = await pg.evaluate(() => {
    const e = document.getElementById('gBody');
    const nodes = [...e.querySelectorAll('.skippedlist button.gjump')].map(x => x.getAttribute('data-step'));
    return { text: e.textContent.slice(0, 400), skippedNodes: nodes, hasSkipBox: !!e.querySelector('.skippedlist') };
  });
  ok(sm.hasSkipBox === true, '第 14 步总结出现跳过汇总框');
  ok(sm.skippedNodes.indexOf('2') >= 0, `跳过汇总里列出了第 3 步（实际 ${JSON.stringify(sm.skippedNodes)}）`);
  await pg.screenshot({ path: path.join(OUT, 'v3-step14-skip-summary.png') });

  console.log('===== S6：14 步逐项「软门状态」核对 =====');
  await pg.evaluate(() => { window.__BP.guideEnter(); });
  await wait(300);
  const per = [];
  for (let i = 0; i < 14; i++) {
    await pg.evaluate((ii) => { window.__BP.guideGo(ii, 'jump'); }, i);
    await wait(180);
    per.push(await pg.evaluate((ii) => {
      const nx = document.getElementById('gNext').textContent;
      const hint = document.getElementById('gSkipHint').classList.contains('on');
      const s = window.__BP.GUIDE_STEPS[ii];
      const done = (function () { try { return s.check(); } catch (e) { return 'ERR'; } })();
      const nd = (typeof s.nextDone === 'function') ? (function () { try { return s.nextDone(); } catch (e) { return 'ERR'; } })() : true;
      return { step: ii + 1, next: nx, hint, done, nd, expectDone: done !== false && done !== 'ERR' && nd !== false && nd !== 'ERR' };
    }, i));
  }
  for (const r of per) {
    /* 第 14 步主按钮固定为「完成探究 →」，不走“跳过”文案，单独断言 */
    if (r.step === 14) { ok(r.next.indexOf('完成探究') >= 0, `第 14 步主按钮为「${r.next}」`); continue; }
    const expectSkip = !r.expectDone;
    const isSkip = r.next.indexOf('跳过') >= 0;
    ok(expectSkip === isSkip, `第 ${r.step} 步：check=${r.done} nextDone=${r.nd} → 文案「${r.next}」${isSkip ? '（跳过态）' : ''}`, `提示=${r.hint}`);
  }

  console.log('===== S7：控制台错误 =====');
  ok(errs.length === 0, `无控制台错误（${errs.length} 条）`, errs.join(' | '));

  await b.close();
  console.log('\n===== 汇总 =====');
  console.log(`P0-3 下一步软门验收：通过 ${pass} 项，失败 ${fail} 项`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
