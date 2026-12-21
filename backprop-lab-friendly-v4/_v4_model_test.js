/* V4（P1-1）模型贯穿式可视化 · 真浏览器验收（Edge + puppeteer-core + file://）
   覆盖：
   A. 无训练快照时：.gmstrip 显示等待提示，不含伪造数字
   B. 单步后（有真实 S.last）：第 5/6/8/11 步 .gmstrip 存在且数字来自真实快照
   C. 第 11 步揭晓后：出现「训练前后变化」（真实 runLrExp 结果）
   D. 画布叠加层：4 相位左上相位条有墨迹；叠加层动画不改动真实网络权重/步数
   E. 手机 390 宽：无横向溢出、状态条存在、窄画布不画 δ 文字分支生效、无控制台错误
   F. 全程无控制台错误
   退出码 0 全过 / 1 有失败 / 2 环境不足
*/
const path = require('path'), fs = require('fs');
const HTML = path.join(__dirname, 'index.html');
const OUT = path.join(__dirname, '_v4_acceptance');
const PP = 'C:/Users/' + (process.env.USERNAME || '') + '/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';
const E = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(x => { try { return fs.existsSync(x); } catch (_) { return false; } });
const wait = ms => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const ok = (c, name, extra) => { if (c) { pass++; console.log('  ✓ ' + name); } else { fail++; console.log('  ✗ ' + name + (extra ? '  → ' + extra : '')); } };

(async () => {
  if (!fs.existsSync(OUT)) fs.mkdirSync(OUT);
  if (!E) { console.log('SKIPPED：未找到 Edge'); process.exit(2); }
  let p; try { p = require(PP); } catch (e) { console.log('SKIPPED：未找到 puppeteer-core'); process.exit(2); }
  const b = await p.launch({ executablePath: E, headless: true, args: ['--no-sandbox', '--disable-dev-shm-usage', '--allow-file-access-from-files', '--disable-gpu'] });
  const errs = [];
  const pg = await b.newPage();
  await pg.setViewport({ width: 1440, height: 960 });
  pg.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror: ' + e.message));
  await pg.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
  await wait(500);
  await pg.evaluate(() => { window.__BP.persistClear(); window.__BP.setLanding_off(); });
  await pg.click('#mGuide'); await wait(450);

  console.log('===== A：无训练快照时 =====');
  {
    await pg.evaluate(() => { window.__BP.guideGo(4, 'jump'); }); await wait(300);
    const r = await pg.evaluate(() => {
      const el = document.querySelector('#gBody .gmstrip');
      return { has: !!el, txt: el ? el.textContent.replace(/\s+/g, ' ').trim() : '', hasLast: !!window.__BP.S.last };
    });
    ok(r.has === true, '.gmstrip 在第 5 步存在（无快照时也占位提示）');
    ok(r.hasLast === false, '此时确无 S.last 快照');
    ok(!/\d\.\d/.test(r.txt), '无快照时显示等待提示，不伪造数字', r.txt.slice(0, 60));
  }

  console.log('===== B：单步后（有真实 S.last）第 5/6/8/11 步状态条 =====');
  await pg.evaluate(() => { window.__BP.doStep(true); }); await wait(400);
  const snap = await pg.evaluate(() => {
    const S = window.__BP.S, s = S.last && S.last.sample, L = S.net.sizes.length;
    return { hasLast: !!S.last, step: S.step, p: s && s.p, y: s && s.y,
      prevOut: S.last.prev.W[L - 1][0][0], nowOut: S.net.W[L - 1][0][0] };
  });
  ok(snap.hasLast === true, '单步后产生真实 S.last');
  const expectP = snap.p.toFixed(3);
  const stepIdx = [4, 5, 7, 10];
  for (let k = 0; k < stepIdx.length; k++) {
    const idx = stepIdx[k];
    await pg.evaluate((si) => { window.__BP.guideGo(si, 'jump'); }, idx);
    await wait(350);
    const r = await pg.evaluate(() => {
      const el = document.querySelector('#gBody .gmstrip');
      return { has: !!el, txt: el ? el.textContent.replace(/\s+/g, ' ').trim() : '' };
    });
    ok(r.has === true, '第 ' + (idx + 1) + ' 步有 .gmstrip');
    ok(r.txt.indexOf(expectP) >= 0, '第 ' + (idx + 1) + ' 步状态条显示真实预测 p=' + expectP, r.txt.slice(0, 80));
    ok(r.txt.indexOf('真实答案') >= 0 && r.txt.indexOf('输出层权重') >= 0, '第 ' + (idx + 1) + ' 步状态条含 预测→误差→梯度→权重 链');
    ok(r.txt.indexOf('真实快照') >= 0, '第 ' + (idx + 1) + ' 步标明「真实快照」口径');
  }

  console.log('===== C：第 11 步揭晓后「训练前后变化」 =====');
  {
    await pg.evaluate(() => { window.__BP.guideGo(10, 'jump'); }); await wait(300);
    await pg.evaluate(() => { document.querySelectorAll('#gBody .gopt')[1].click(); }); await wait(300);
    await pg.evaluate(() => { const a = document.getElementById('gAct'); if (a && !a.disabled) a.click(); }); await wait(600);
    const d = await pg.evaluate(() => document.getElementById('gBody').textContent.replace(/\s+/g, ' '));
    ok(d.indexOf('训练前后变化') >= 0, '第 11 步数据区显示「训练前后变化」');
    ok(d.indexOf('损失') >= 0 && d.indexOf('准确率') >= 0, '训练前后变化含损失与准确率数字');
  }

  console.log('===== D：画布叠加层像素（相位胶囊存在 + 只读不改数据） =====');
  {
    const el = await pg.$('#net');
    await el.scrollIntoView(); await wait(200);
    const sample = async (tv) => pg.evaluate((t) => {
      const S = window.__BP.S; S.animFree = false; S.animStart = performance.now() - t * 1000; S.animDur = 1000;
      return new Promise(res => requestAnimationFrame(() => requestAnimationFrame(() => {
        const c = document.getElementById('net'), g = c.getContext('2d');
        const dpr = window.devicePixelRatio || 1;
        const im = g.getImageData(0, 0, Math.min(400, c.width), Math.round(40 * dpr)).data;
        let bright = 0;
        for (let i = 0; i < im.length; i += 4) {
          if (im[i] + im[i + 1] + im[i + 2] > 260) bright++;
        }
        res({ bright: bright, w: c.width, h: c.height });
      })));
    }, tv);
    const f = await sample(0.15), l = await sample(0.46), bw = await sample(0.72), u = await sample(0.95);
    ok(f.bright > 200, '前向相位左上相位条有可见墨迹（亮像素 ' + f.bright + '）');
    ok(l.bright > 200, '损失相位左上相位条有可见墨迹（亮像素 ' + l.bright + '）');
    ok(bw.bright > 200, '反向相位左上相位条有可见墨迹（亮像素 ' + bw.bright + '）');
    ok(u.bright > 200, '更新相位左上相位条有可见墨迹（亮像素 ' + u.bright + '）');
    const before = await pg.evaluate(() => JSON.stringify({ step: window.__BP.S.step, w: window.__BP.S.net.W[1][0][0], lr: window.__BP.S.last && window.__BP.S.last.lr }));
    await wait(150);
    const after = await pg.evaluate(() => JSON.stringify({ step: window.__BP.S.step, w: window.__BP.S.net.W[1][0][0], lr: window.__BP.S.last && window.__BP.S.last.lr }));
    ok(before === after, '叠加层动画不改动真实网络权重/训练步数（只读渲染）');
    await pg.screenshot({ path: path.join(OUT, 'v4-model-pc-upd.png') });
  }

  console.log('===== E：手机 390 宽 =====');
  {
    const pg2 = await b.newPage();
    await pg2.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
    const e2 = [];
    pg2.on('console', m => { if (m.type() === 'error') e2.push(m.text()); });
    pg2.on('pageerror', e => e2.push('pageerror: ' + e.message));
    await pg2.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
    await wait(500);
    await pg2.evaluate(() => { window.__BP.persistClear(); window.__BP.setLanding_off(); });
    await pg2.click('#mGuide'); await wait(450);
    await pg2.evaluate(() => { window.__BP.doStep(true); window.__BP.guideGo(4, 'jump'); }); await wait(400);
    const r = await pg2.evaluate(() => ({
      ov: document.documentElement.scrollWidth > document.documentElement.clientWidth,
      strip: !!document.querySelector('#gBody .gmstrip'),
      cw: document.getElementById('net').getBoundingClientRect().width
    }));
    ok(r.ov === false, '手机端无横向溢出');
    ok(r.strip === true, '手机端第 5 步状态条存在');
    ok(r.cw < 520, '手机端画布宽度 ' + Math.round(r.cw) + ' < 520（窄屏不画 δ 文字分支生效）');
    await pg2.evaluate(() => { window.__BP.guideGo(10, 'jump'); }); await wait(300);
    ok(await pg2.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth), '手机端第 11 步无横向溢出');
    ok(e2.length === 0, '手机端无控制台错误（' + e2.length + '）', e2.slice(0, 3).join(' | '));
    await pg2.close();
  }

  console.log('===== F：控制台错误 =====');
  ok(errs.length === 0, '全程无控制台错误（' + errs.length + ' 条）', errs.slice(0, 3).join(' | '));

  await b.close();
  console.log('\n===== 汇总 =====');
  console.log('V4（P1-1）真浏览器验收：通过 ' + pass + ' 项，失败 ' + fail + ' 项');
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('运行异常：', e); process.exit(1); });
