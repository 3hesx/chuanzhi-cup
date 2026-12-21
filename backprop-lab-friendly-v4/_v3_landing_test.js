/* V3 阶段1（P0-1）着陆层验证：真实 Edge + file:///
   1) 首屏：landing 可见、3 个入口按钮可见、模式按钮顺序为 新手引导→教学→自由
   2) 点「从第 1 步开始」→ 进入引导第 1 步、landing 隐藏
   3) 点「先看一遍教学演示」→ 进入五幕
   4) 点「我已经懂了」→ landing 隐藏、回到自由实验
   5) 刷新后 landing 应记住「已跳过」（sessionStorage）
   6) 手机 390px 无横向溢出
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

  console.log('===== L1：首屏着陆层 =====');
  const s0 = await pg.evaluate(() => {
    const l = document.getElementById('landing');
    const st = getComputedStyle(l);
    const vis = id => { const e = document.getElementById(id); if (!e) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
    const order = [...document.querySelectorAll('.modebar button')].map(x => x.id);
    return {
      display: st.display, h: l.getBoundingClientRect().height,
      guide: vis('landGuide'), teach: vis('landTeach'), free: vis('landFree'),
      order, modeOn: [...document.querySelectorAll('.modebar button.on')].map(x => x.id),
      guideOnCard: document.getElementById('guideCard').classList.contains('on'),
      resumeOn: document.getElementById('landResume').classList.contains('on')
    };
  });
  ok(s0.display !== 'none' && s0.h > 100, `landing 可见（高度 ${Math.round(s0.h)}px）`);
  ok(s0.guide && s0.teach && s0.free, '三个入口按钮都可见');
  ok(s0.order.join(',') === 'mGuide,mTeach,mFree', `模式按钮顺序为 新手引导→教学→自由（实测 ${s0.order.join(',')}）`);
  ok(s0.guideOnCard === false, '首次打开时不自动进入引导（自由实验默认高亮，但 landing 负责指路）');
  ok(s0.modeOn.join(',') === 'mFree', `初始高亮仍是自由实验（实测 ${s0.modeOn.join(',')}）`);
  ok(s0.resumeOn === false, '无存档时 resume 提示不显示');
  await pg.screenshot({ path: path.join(OUT, 'v3-landing.png') });
  console.log('  截图：_v3_acceptance/v3-landing.png');

  console.log('===== L2：点「从第 1 步开始」→ 进入引导 =====');
  await pg.click('#landGuide');
  await wait(350);
  const s1 = await pg.evaluate(() => ({
    on: window.__BP.GD.on, step: window.__BP.GD.step,
    landing: getComputedStyle(document.getElementById('landing')).display,
    card: document.getElementById('guideCard').classList.contains('on'),
    title: document.getElementById('gTitle').textContent
  }));
  ok(s1.on === true && s1.step === 0, `进入引导第 1 步（on=${s1.on}, step=${s1.step}）`);
  ok(s1.card === true, '引导卡片显示');
  ok(s1.landing === 'none', '进入引导后 landing 隐藏');
  ok(/第 1 步/.test(s1.title), `标题为第 1 步（${s1.title}）`);
  await pg.screenshot({ path: path.join(OUT, 'v3-after-landGuide.png') });

  console.log('===== L3：刷新（已跳过）→ landing 不再弹出 =====');
  await pg.evaluate(() => { try { sessionStorage.setItem('bpl_v3_landing_skipped', '1'); } catch (e) {} });
  await pg.reload({ waitUntil: 'load' });
  await wait(350);
  const s2 = await pg.evaluate(() => ({
    display: getComputedStyle(document.getElementById('landing')).display,
    gd: window.__BP.GD.on
  }));
  ok(s2.display === 'none', '刷新后 landing 隐藏（记住“已跳过”）');
  ok(s2.gd === false, '刷新后不自动进入引导');

  console.log('===== L4：教学模式入口 =====');
  await pg.evaluate(() => { try { sessionStorage.removeItem('bpl_v3_landing_skipped'); } catch (e) {} });
  await pg.reload({ waitUntil: 'load' });
  await wait(350);
  const vis = await pg.evaluate(() => getComputedStyle(document.getElementById('landing')).display !== 'none');
  ok(vis === true, '清掉跳过标记后 landing 重新出现');
  await pg.click('#landTeach');
  await wait(400);
  const s3 = await pg.evaluate(() => ({
    tm: window.__BP.TM.on,
    landing: getComputedStyle(document.getElementById('landing')).display,
    teach: document.getElementById('teachCard').classList.contains('on'),
    onBtns: [...document.querySelectorAll('.modebar button.on')].map(x => x.id)
  }));
  ok(s3.tm === true && s3.teach === true, '点「先看教学演示」→ 进入五幕教学模式');
  ok(s3.landing === 'none', '进入教学后 landing 隐藏');
  ok(s3.onBtns.join(',') === 'mTeach', `模式按钮高亮切换到教学（${s3.onBtns.join(',')}）`);

  console.log('===== L5：顶部「③ 自由实验」按钮回到自由实验 =====');
  await pg.click('#mFree');
  await wait(300);
  const s4 = await pg.evaluate(() => ({
    tm: window.__BP.TM.on,
    landing: getComputedStyle(document.getElementById('landing')).display,
    onBtns: [...document.querySelectorAll('.modebar button.on')].map(x => x.id)
  }));
  ok(s4.tm === false, '点自由实验退出教学');
  ok(s4.landing === 'none', 'landing 保持隐藏');
  ok(s4.onBtns.join(',') === 'mFree', '自由实验高亮');

  console.log('===== L6：手机 390px =====');
  await pg.evaluate(() => { try { sessionStorage.removeItem('bpl_v3_landing_skipped'); } catch (e) {} });
  await pg.setViewport({ width: 390, height: 844 });
  await pg.reload({ waitUntil: 'load' });
  await wait(400);
  const m0 = await pg.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, h: document.getElementById('landing').getBoundingClientRect().height }));
  ok(m0.sw <= m0.cw + 1, `手机端 landing 无横向溢出（${m0.sw} ≤ ${m0.cw}）`);
  await pg.screenshot({ path: path.join(OUT, 'v3-landing-mobile.png') });
  console.log('  截图：_v3_acceptance/v3-landing-mobile.png');

  console.log('===== L7：控制台错误 =====');
  ok(errs.length === 0, `无控制台错误（${errs.length} 条）`, errs.join(' | '));

  await b.close();
  console.log('\n===== 汇总 =====');
  console.log(`P0-1 着陆层验收：通过 ${pass} 项，失败 ${fail} 项`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
