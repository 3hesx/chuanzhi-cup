/* 真实浏览器验收（Edge + puppeteer-core，零安装）
   覆盖：R2 / R3 / R4 / R5 / R6 的真实浏览器行为，以及原有教学验收项。
   运行：node _browser_test.js
   可选环境变量：PUPPETEER_CORE_PATH / EDGE_PATH / HTML_PATH
   退出码：0 全部通过；1 有失败；2 环境不具备（找不到 puppeteer-core 或 Edge），视为跳过
*/
const fs = require('fs'), path = require('path'), os = require('os');

const HTML = process.env.HTML_PATH || path.join(__dirname, 'index.html');
const DEFAULT_EDGES = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe'
];
const DEFAULT_PP = 'C:/Users/' + (process.env.USERNAME || '') + '/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';

function resolvePuppeteer(){
  const tries = [process.env.PUPPETEER_CORE_PATH, 'puppeteer-core', DEFAULT_PP].filter(Boolean);
  for(const t of tries){ try { return require(t); } catch(e){} }
  return null;
}
function resolveEdge(){
  const tries = [process.env.EDGE_PATH].concat(DEFAULT_EDGES).filter(Boolean);
  for(const t of tries){ try { if(fs.existsSync(t)) return t; } catch(e){} }
  return null;
}

let pass = 0, fail = 0;
const ok = (c, name, extra) => { if(c){ pass++; console.log('  ✓ ' + name); } else { fail++; console.log('  ✗ ' + name + (extra ? '  → ' + extra : '')); } };
const strip = s => String(s).replace(/<[^>]+>/g, '');
const num = (s, re) => { const m = String(s).match(re); return m ? parseFloat(m[1]) : null; };
const wait = (ms) => new Promise(r => setTimeout(r, ms));

(async () => {
  const puppeteer = resolvePuppeteer(), EDGE = resolveEdge();
  if(!puppeteer || !EDGE){
    console.log('SKIPPED：未找到 puppeteer-core 或 Edge，跳过真实浏览器验收。');
    console.log('  可用环境变量指定：PUPPETEER_CORE_PATH=<path>  EDGE_PATH=<msedge.exe 路径>');
    process.exit(2);
  }
  console.log('页面：' + HTML);
  console.log('浏览器：' + EDGE);
  console.log('puppeteer-core：' + (process.env.PUPPETEER_CORE_PATH || DEFAULT_PP));

  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--allow-file-access-from-files', '--disable-gpu']
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 1000 });
  const consoleErrors = [];
  page.on('console', m => { if(m.type() === 'error') consoleErrors.push(m.text()); });
  page.on('pageerror', e => consoleErrors.push('pageerror: ' + e.message));
  await page.goto('file:///' + HTML.replace(/\\/g, '/'), { waitUntil: 'load' });
  await wait(500);

  const txt  = (sel) => page.$eval(sel, el => el.innerHTML).then(strip);
  const val  = (sel) => page.$eval(sel, el => el.value);
  const math = () => txt('#math');
  /* 选中连线分支的校验偏差 */
  const pickDev = async () => num(await math(), /偏差 = ([\d.e+-]+)/);
  /* 默认链路（未选中连线）分支的校验偏差 */
  const linkDev = async () => num(await math(), /\|w后 − \(w前 − η·g\)\| = ([\d.e+-]+)/);
  /* 真实鼠标：滚到画布 → 按布局坐标算出 W₁[0][0] 连线中点 → 移动 + 点击 */
  async function selectEdge(){
    await page.evaluate(() => { window.scrollTo(0, 0); document.getElementById('net').scrollIntoView({ block: 'center' }); });
    await wait(150);
    const pt = await page.evaluate(() => {
      const np = window.__BP.nodePos(), r = document.getElementById('net').getBoundingClientRect();
      return { x: r.left + (np[0][0].x + np[1][0].x) / 2, y: r.top + (np[0][0].y + np[1][0].y) / 2 };
    });
    await page.mouse.move(pt.x, pt.y);
    await wait(80);
    const hover = await page.evaluate(() => window.__BP.S.hover);
    await page.mouse.click(pt.x, pt.y);
    await wait(150);
    return hover;
  }

  console.log('\n===== B1：加载 + 默认配置单步训练 =====');
  {
    ok(await page.$('#net') !== null, '页面加载完成，画布存在');
    ok((await txt('#lrv')) === '0.50', `默认学习率标签为 0.50（实测 ${await txt('#lrv')}）`);
    await page.click('#step');
    await wait(250);
    /* 未选中连线时走默认链路分支 */
    const d1 = await linkDev();
    ok(d1 !== null && d1 < 1e-9, `默认链路：|w后 − (w前 − η·g)| < 1e-9（实测 ${d1}）`);
    ok(/η（本步实际使用）= 0\.50/.test(await math()), '默认链路标注了「本步实际使用」的 η = 0.50');
    /* 真实鼠标点中一条连线，切到选中连线分支 */
    const hover = await selectEdge();
    ok(hover && hover.l === 1, `鼠标移到连线上命中该边（${JSON.stringify(hover)}）`);
    ok(/选中连线/.test(await math()), '面板切换到「选中连线」视图');
    await page.click('#step');
    await wait(250);
    const d2 = await pickDev();
    ok(/✓ 与实际参数一致/.test(await math()), '选中连线：面板判定一致');
    ok(d2 !== null && d2 < 1e-9, `选中连线：偏差 < 1e-9（实测 ${d2}）`);
    ok(/η = 0\.50 为本步实际使用值/.test(await math()), '选中连线：η = 0.50 为本步实际使用值');
  }

  console.log('\n===== B2（R2）：改学习率后，历史那一步的校验仍正确 =====');
  {
    await page.evaluate(() => {
      const el = document.getElementById('lr');
      el.value = '2.5';
      el.dispatchEvent(new Event('input', { bubbles: true }));   /* 原生 input 事件 */
    });
    await wait(200);
    ok((await txt('#lrv')) === '2.50', `滑块标签更新为 2.50（实测 ${await txt('#lrv')}）`);
    const m = await math();
    ok(/✓ 与实际参数一致/.test(m), '改滑块后，历史那一步仍判定一致（R2 误报已消除）');
    const d = await pickDev();
    ok(d !== null && d < 1e-9, `改滑块后校验偏差仍 < 1e-9（实测 ${d}）`);
    ok(/η × g = 0\.50 ×/.test(m), '更新公式里用的仍是本步 η = 0.50，不是滑块上的 2.50');
    ok(/这一步实际使用的是 η = 0\.50/.test(m) && /当前滑块 η = 2\.50/.test(m),
       '面板同时给出「本步 η」与「下一步 η」');
    await page.click('#step');
    await wait(250);
    const used = await page.evaluate(() => window.__BP.S.last.lr);
    ok(used === 2.5, `下一步实际使用 η = ${used}（与滑块一致）`);
  }

  console.log('\n===== B3（R3）：原生 input[type=range] 的钳制与 η=20 实验卡 =====');
  {
    /* 先复现：原生浏览器确实会把超出 max 的值钳制掉（这就是 R3 的根因） */
    const clamp = await page.evaluate(() => {
      const el = document.getElementById('lr');
      const oldMax = el.max, oldVal = el.value;
      el.max = '3'; el.value = '20';
      const read = el.value;
      el.max = oldMax; el.value = oldVal;
      return read;
    });
    ok(clamp === '3', `原生 range 会把 20 钳成 ${clamp}（证明旧实现必然出错）`);

    /* 修复后：载入 η=20 的实验卡结果，滑块 / 标签 / 实际参数必须一致 */
    await page.click('#mTeach');
    await page.waitForFunction(() => window.__BP.TM.on === true, { timeout: 15000 });
    await page.click('#cards button[data-run="0"]');
    await page.waitForFunction(() => window.__BP.TM.cardState[0] && window.__BP.TM.cardState[0].res, { timeout: 60000 });
    await page.click('#cards button[data-card="0"][data-load="exp"]');
    await wait(300);
    const lrVal = await val('#lr'), lrMax = await page.$eval('#lr', el => el.max), label = await txt('#lrv');
    ok(parseFloat(lrVal) === 20, `载入 η=20 后滑块真实值为 20（实测 ${lrVal}）`);
    ok(label === '20.00', `标签与滑块一致（${label}）`);
    ok(parseFloat(lrMax) >= 20, `滑块上限已扩展到 ${lrMax}，20 不会被钳掉`);
    ok(/上限已临时扩展/.test(await txt('#lrTip')), '界面提示上限已临时扩展');
    /* 单步：真正用到的必须是 20（此时面板走默认链路分支） */
    await page.click('#step');
    await wait(300);
    const used = await page.evaluate(() => window.__BP.S.last.lr);
    ok(used === 20, `单步实际使用 η = ${used}，与界面显示一致`);
    ok(/η（本步实际使用）= 20\.00/.test(await math()), '面板显示本步 η = 20.00');
    const d = await linkDev();
    ok(d !== null && d < 1e-9, `η=20 这一步的更新校验也一致（偏差 ${d}）`);
    /* 常用值与边界值逐一核对 */
    for(const v of ['0.05', '0.5', '20']){
      await page.evaluate((vv) => {
        const el = document.getElementById('lr');
        el.value = vv;
        el.dispatchEvent(new Event('input', { bubbles: true }));
      }, v);
      const lb = await txt('#lrv'), rv = parseFloat(await val('#lr'));
      ok(Math.abs(rv - parseFloat(v)) < 1e-9 && lb === parseFloat(v).toFixed(2),
         `η=${v}：滑块 ${rv} / 标签 ${lb} 一致`);
    }
    /* 上限收回：套用常用 η 后回到 3 */
    await page.evaluate(() => window.__BP.setLr(0.5));
    ok(parseFloat(await page.$eval('#lr', el => el.max)) === 3, '套用常用 η 后上限回到 3');
    ok((await txt('#lrTip')) === '', '上限回到 3 后不再显示扩展提示');
  }

  console.log('\n===== B4（R4）：第 1 幕文案与实时数据一致 =====');
  {
    await page.evaluate(() => window.__BP.teachGo(0));
    await wait(300);
    const live = await txt('#tLive'), obs = await txt('#tObs');
    const real = await page.evaluate(() => window.__BP.evalAcc(window.__BP.S.net, window.__BP.S.data));
    ok(live.indexOf(real.loss.toFixed(4)) >= 0, `实时数据块给出真实损失 ${real.loss.toFixed(4)}`);
    ok(live.indexOf((real.acc * 100).toFixed(1) + '%') >= 0, `实时数据块给出真实准确率 ${(real.acc * 100).toFixed(1)}%`);
    ok(obs.indexOf(real.loss.toFixed(4)) >= 0, '「本幕要抓住的现象」给出同一个真实损失（不再与实时数据打架）');
    ok(!/训练前损失约 0\.69/.test(obs), '不再写死「训练前损失约 0.69」');
    ok(!/准确率约 50%/.test(obs), '不再写死「准确率约 50%」');
    ok(real.loss > 0.8, `本配置初始损失实测 ${real.loss.toFixed(4)}，确实不是 0.69（矛盾来源真实存在）`);
  }

  console.log('\n===== B5（R5）：高学习率实验不再依赖固定损失数字 + 六卡跨环境方向 =====');
  {
    await page.click('#cards button[data-run="0"]');
    await page.waitForFunction(() => window.__BP.TM.cardState[0] && window.__BP.TM.cardState[0].res, { timeout: 60000 });
    const h = await txt('#cards');
    ok(/混沌/.test(h), '结果区如实说明 η=20 已进入混沌区');
    ok(!/损失 3\.89 \/ 准确率 46\.5%/.test(h), '不再写死「损失 3.89 / 准确率 46.5%」');
    ok(/口径说明/.test(h), '结果区标注了实测口径与复现限制');
    /* 六张卡在 Edge 里真实跑一遍，检查定性结论的方向仍然成立 */
    const rows = await page.evaluate(() => {
      const out = [];
      for(let i = 0; i < window.__BP.CARDS.length; i++){
        window.__BP.cardRun(i);
        const st = window.__BP.TM.cardState[i];
        out.push({ i: i + 1,
          bl: +st.res.base.loss1.toFixed(4), ba: +(st.res.base.acc1 * 100).toFixed(1),
          el: +st.res.exp.loss1.toFixed(4),  ea: +(st.res.exp.acc1 * 100).toFixed(1) });
      }
      return out;
    });
    console.log('  Edge 实测（六张卡，基线 → 实验组）：');
    rows.forEach(r => console.log(`    卡 ${r.i}：基线 ${r.bl} / ${r.ba}%　→　实验组 ${r.el} / ${r.ea}%`));
    const dir = [
      (r) => r.el > r.bl,                  /* 学习率过大：损失上升 */
      (r) => r.ea <= r.ba + 1e-9,          /* 隐藏层变窄：准确率不升 */
      (r) => r.el > r.bl,                  /* 换 Sigmoid：损失更高 */
      (r) => r.el > r.bl,                  /* 步数不足：损失更高 */
      (r) => r.ea < r.ba,                  /* 数据集更难：准确率更低 */
      (r) => r.ea <= r.ba + 1e-9           /* 去掉偏置：准确率不升 */
    ];
    const names = ['学习率过大', '隐藏层变窄', '换成 Sigmoid', '步数不足', '数据集更难', '去掉偏置'];
    rows.forEach((r, i) => ok(dir[i](r), `卡 ${r.i}（${names[i]}）在 Edge 下的定性方向仍然成立`));
  }

  console.log('\n===== B6：五幕导航 / 检查点门控 / 退出流程 =====');
  {
    await page.evaluate(() => window.__BP.teachGo(0));
    await wait(250);
    ok(await page.$eval('#tNext', el => el.disabled) === true, '未答检查点时「下一幕」不可点');
    await page.evaluate(() => { document.querySelectorAll('#teachCard input[name=qz]')[1].click(); });
    await page.click('#tSubmit');
    await wait(250);
    ok(await page.$eval('#tNext', el => !el.disabled) === true, '答完检查点后「下一幕」可点');
    await page.click('#tNext');
    await wait(300);
    ok((await txt('#teachCard')).indexOf('第 2 幕') >= 0, '进入第 2 幕');
    await page.click('#tPrev');
    await wait(300);
    ok((await txt('#teachCard')).indexOf('第 1 幕') >= 0, '「上一幕」可回退');
    for(let a = 0; a < 5; a++){
      await page.evaluate(() => { const rs = document.querySelectorAll('#teachCard input[name=qz]'); if(rs[1]) rs[1].click(); });
      await page.click('#tSubmit');
      await wait(150);
      await page.click('#tNext');
      await wait(250);
    }
    ok(/五幕教学完成/.test(await txt('#teachCard')), '五幕走完显示完成页');
    await page.click('#tExit');
    await wait(300);
    const st = await page.evaluate(() => ({
      on: window.__BP.TM.on, view: window.__BP.S.view,
      speed: document.getElementById('speed').value,
      shown: document.getElementById('teachCard').classList.contains('on')
    }));
    ok(st.on === false && !st.shown, '退出后教学模式关闭');
    ok(st.view === 'weight', `退出后回到权重视图（实测 ${st.view}）`);
    ok(String(st.speed) === '3', `退出后速度回到「中」（实测 ${st.speed}）`);
  }

  console.log('\n===== B7：退出后自由模式仍可用 =====');
  {
    await page.click('#step');
    await wait(250);
    const hover = await selectEdge();
    ok(hover && hover.l === 1, `退出后仍能命中连线（${JSON.stringify(hover)}）`);
    const pick = await page.evaluate(() => window.__BP.S.pick);
    ok(pick && pick.l === 1, `退出后仍能点击选中连线（${JSON.stringify(pick)}）`);
    await page.click('#play');
    await wait(700);
    ok(await page.evaluate(() => window.__BP.S.playing) === true, '播放可用');
    await page.click('#play');
    await wait(200);
    ok(await page.evaluate(() => window.__BP.S.playing) === false, '暂停可用');
    /* 步数必须在「暂停之后」取样：暂停前读取会包含点击生效前刚触发的那一步 */
    const s1 = await page.evaluate(() => window.__BP.S.step);
    await wait(700);
    const s2 = await page.evaluate(() => window.__BP.S.step);
    ok(s1 === s2, `暂停后步数不再增长（${s1} → ${s2}）`);
    await page.click('#reset');
    await wait(250);
    ok(await page.evaluate(() => window.__BP.S.step) === 0, '重置可用');
    await page.click('#view');
    await wait(150);
    ok(await page.evaluate(() => window.__BP.S.view) === 'grad', '梯度 / 权重视图切换可用');
    await page.click('#view');
  }

  console.log('\n===== B9：重置网络的可复现性（过程可复现性的真实浏览器验证） =====');
  {
    /* 当前状态应为初始（B7 末尾已重置），先记录初始评估值 */
    const init = await page.evaluate(() => window.__BP.evalAcc(window.__BP.S.net, window.__BP.S.data));
    ok(typeof init.loss === 'number' && typeof init.acc === 'number',
       `初始评估值可读（损失 ${init.loss.toFixed(4)} / 准确率 ${(init.acc * 100).toFixed(1)}%）`);
    /* 先训练若干步，让状态真正偏离初始 */
    for(let i = 0; i < 6; i++){ await page.click('#step'); await wait(120); }
    const mid = await page.evaluate(() => window.__BP.evalAcc(window.__BP.S.net, window.__BP.S.data));
    ok(await page.evaluate(() => window.__BP.S.step) >= 6, '训练已推进，状态偏离初始');
    ok(mid.loss < init.loss, `训练后损失下降（${init.loss.toFixed(4)} → ${mid.loss.toFixed(4)}），说明参数真的变化了`);
    /* 点「重置网络」：build() 内部 setSeed(20261009)，应回到与初始完全相同的确定性状态 */
    await page.click('#reset');
    await wait(250);
    const after = await page.evaluate(() => window.__BP.evalAcc(window.__BP.S.net, window.__BP.S.data));
    ok(await page.evaluate(() => window.__BP.S.step) === 0, '重置后步数归零');
    ok(Math.abs(after.loss - init.loss) < 1e-12 && Math.abs(after.acc - init.acc) < 1e-12,
       `重置后评估值与初始完全一致（损失 ${after.loss.toFixed(6)} == ${init.loss.toFixed(6)}，` +
       `准确率 ${(after.acc * 100).toFixed(2)}% == ${(init.acc * 100).toFixed(2)}%）`);
    ok(Math.abs(after.loss - mid.loss) > 1e-6, '重置确实恢复了初始状态，而非停留在训练后的状态');
  }

  console.log('\n===== B8：控制台错误与横向溢出 =====');
  {
    const ov = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }));
    ok(ov.sw <= ov.cw + 1, `无横向溢出（scrollWidth ${ov.sw} ≤ clientWidth ${ov.cw}）`);
    ok(consoleErrors.length === 0, `无控制台错误（${consoleErrors.length} 条）`, consoleErrors.join(' | '));
  }

  try {
    const shot = path.join(os.tmpdir(), 'backprop_browser_shot.png');
    await page.screenshot({ path: shot });
    console.log('\n截图：' + shot);
  } catch(e){}

  await browser.close();
  console.log('\n===== 汇总 =====');
  console.log(`真实浏览器（Edge）验收：通过 ${pass} 项，失败 ${fail} 项`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error('运行异常：', e); process.exit(1); });
