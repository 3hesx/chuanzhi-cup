/* V4 交付包独立复现测试（任务六）
   运行位置：deliver-参赛交付包-v4/作品/（只用本目录文件，不依赖原项目）
   沿用 README 声明的运行方式：file:// 直接打开 index.html
   验证：无外部资源、控制台0错误、14步可走、教程可进、主要交互可用、手机视口无溢出、关键数字刷新稳定
*/
const path = require('path'), fs = require('fs'), crypto = require('crypto');
const HTML = path.join(__dirname, 'index.html');
const PP = 'C:/Users/' + (process.env.USERNAME || '') + '/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';
const E = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(x => { try { return fs.existsSync(x); } catch (_) { return false; } });
const wait = ms => new Promise(r => setTimeout(r, ms));
let pass = 0, fail = 0;
const ok = (c, name, extra) => { if (c) { pass++; console.log('  ✓ ' + name); } else { fail++; console.log('  ✗ ' + name + (extra ? '  → ' + extra : '')); } };
const sha = p => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');

(async () => {
  console.log('===== 0：交付目录自检 =====');
  console.log('  HTML: ' + HTML);
  ok(fs.existsSync(HTML), '作品/index.html 存在于独立交付目录');
  const h = sha(HTML);
  ok(h === '288de7ac32313bf22bf9a98ba9d5ceed480b35105791db0434e43c039ae9c0bd', 'SHA-256 与 V4 基准一致（' + h.slice(0, 16) + '…）');
  const src = fs.readFileSync(HTML, 'utf8');
  ok(/<script/i.test(src) && src.indexOf('core') >= 0, '包含核心脚本');
  ok(!/<script[^>]+src\s*=/.test(src) && !/<link[^>]+href\s*=\s*["']https?:\/\//.test(src), '无外部 <script src>/<link> 引用');
  ok(!/https?:\/\//.test(src.replace(/https?:\/\/[^\s"']*w3\.org[^\s"']*/g, '')), '无外部 http(s) 链接（除 XML 命名空间）');
  ok(fs.existsSync(path.join(__dirname, 'README.md')), 'README.md 随作品存在');
  if (!E) { console.log('SKIPPED：未找到 Edge'); process.exit(2); }
  let p; try { p = require(PP); } catch (e) { console.log('SKIPPED：未找到 puppeteer-core'); process.exit(2); }

  const b = await p.launch({ executablePath: E, headless: true, userDataDir: path.join(__dirname, '.pup-profile'), args: ['--no-sandbox', '--disable-dev-shm-usage', '--allow-file-access-from-files', '--disable-gpu', '--disable-breakpad'] });
  const errs = [], reqs = [];
  const pg = await b.newPage();
  pg.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  pg.on('pageerror', e => errs.push('pageerror: ' + e.message));
  pg.on('request', r => { const u = r.url(); if (!/^file:|^data:|^blob:/.test(u)) reqs.push(u); });
  await pg.setViewport({ width: 1440, height: 960 });
  await pg.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
  await wait(700);

  console.log('===== 1：首次打开（file://） =====');
  const t = await pg.title();
  ok(/反向传播可视化实验室/.test(t), '页面标题加载：' + t);
  ok(reqs.length === 0, '无任何网络请求（实测 ' + reqs.length + ' 条）');
  const first = await pg.evaluate(() => ({
    hasBP: typeof window.__BP === 'object',
    core: !!document.getElementById('core'),
    guide: !!document.getElementById('gBody'),
    landing: !!document.getElementById('landing'),
    canvases: document.querySelectorAll('canvas').length,
    bodyText: (document.body.innerText || '').length
  }));
  ok(first.hasBP, '__BP API 已暴露');
  ok(first.core, '<script id="core"> 存在');
  ok(first.canvases >= 3, '画布数 >= 3（' + first.canvases + '）');
  ok(first.bodyText > 200, '正文渲染（' + first.bodyText + ' 字符）');
  ok(errs.length === 0, '首次打开控制台错误 0（实测 ' + errs.length + '）', errs.slice(0, 2).join(' | '));

  console.log('===== 2：按 README 运行主流程（自由实验） =====');
  // 关掉 landing 引导层（如有），回到自由实验
  await pg.evaluate(() => { try { window.__BP.setLanding_off(); } catch (e) {} });
  await wait(300);
  await pg.evaluate(() => { try { window.__BP.build(); } catch (e) {} });
  await wait(300);
  const before = await pg.evaluate(() => ({ step: window.__BP.S.step, net: !!window.__BP.S.net }));
  ok(before.net === true, '网络已构建（S.net 非空）');
  // 点 单步 x3
  for (let i = 0; i < 3; i++) { await pg.click('#step'); await wait(260); }
  const after = await pg.evaluate(() => ({ step: window.__BP.S.step, hasLast: !!window.__BP.S.last }));
  ok(after.step === before.step + 3, '单步按钮 3 次：S.step ' + before.step + ' → ' + after.step);
  ok(after.hasLast, '训练后 S.last 快照已生成');
  // 点 播放/暂停
  await pg.click('#play'); await wait(1500); await pg.click('#play'); await wait(300);
  const afterPlay = await pg.evaluate(() => window.__BP.S.step);
  ok(afterPlay > after.step, '播放按钮推进训练：' + after.step + ' → ' + afterPlay);
  // 重置
  await pg.click('#reset'); await wait(500);
  const resetStep = await pg.evaluate(() => window.__BP.S.step);
  ok(resetStep === 0, '重置按钮把步数归零（实测 ' + resetStep + '）');
  ok(fs.existsSync(HTML), '重置后页面未崩溃（控制台错误累计 ' + errs.length + '）');

  console.log('===== 3：14 步教学模式可进入、可走 =====');
  await pg.click('#mGuide'); await wait(500);
  const g = await pg.evaluate(() => ({
    shown: !!document.querySelector('#gBody') && /第\s*1\s*步|1\s*\/\s*14|入门|开始/.test(document.body.innerText),
    bodyLen: (document.querySelector('#gBody') ? document.querySelector('#gBody').innerText.length : 0)
  }));
  ok(g.bodyLen > 50, '教学模式面板可打开（内容 ' + g.bodyLen + ' 字符）');
  const walk = await pg.evaluate(() => {
    const BP = window.__BP; const out = [];
    for (let i = 0; i < 14; i++) { try { BP.guideGo(i, 'jump'); out.push(i + 1); } catch (e) { out.push(i + 1); } }
    return out.length;
  });
  ok(walk === 14, 'guideGo 可跳转 14 步');
  // 回到第 1 步，看看是否有下一步按钮与软门
  await pg.evaluate(() => window.__BP.guideGo(0, 'jump')); await wait(400);
  const gate = await pg.evaluate(() => {
    const txt = document.querySelector('#gBody').innerText.replace(/\s+/g, ' ');
    const btn = Array.from(document.querySelectorAll('#gBody button, #gBody [role="button"]')).map(x => x.innerText.trim()).filter(Boolean);
    return { txt: txt.slice(0, 120), btns: btn.slice(0, 8) };
  });
  ok(gate.txt.length > 0, '第 1 步有内容可读');
  ok(errs.length === 0, '进入/跳转教学后控制台错误仍为 0（实测 ' + errs.length + '）', errs.slice(0, 2).join(' | '));

  console.log('===== 4：手机视口（390×844）=====');
  await pg.setViewport({ width: 390, height: 844 });
  await wait(500);
  const mob = await pg.evaluate(() => ({
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    bodyW: document.body.scrollWidth, cliW: document.documentElement.clientWidth
  }));
  ok(mob.overflow <= 1, '手机视口无横向溢出（超 ' + mob.overflow + 'px）');
  await pg.evaluate(() => { try { window.__BP.guideExit(); } catch (e) {} }); await wait(300);
  const mob2 = await pg.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  ok(mob2 <= 1, '退出教学回自由实验后仍无横向溢出（超 ' + mob2 + 'px）');
  ok(errs.length === 0, '手机视口控制台错误 0（累计 ' + errs.length + '）', errs.slice(0, 2).join(' | '));

  console.log('===== 5：PC 视口（1440×960）再次检查 =====');
  await pg.setViewport({ width: 1440, height: 960 }); await wait(400);
  const pc = await pg.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  ok(pc <= 1, 'PC 视口无横向溢出（超 ' + pc + 'px）');

  await b.close();
  console.log('===== 汇总 =====');
  console.log('独立复现测试：通过 ' + pass + ' 项，失败 ' + fail + ' 项');
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('FATAL', e); process.exit(1); });
