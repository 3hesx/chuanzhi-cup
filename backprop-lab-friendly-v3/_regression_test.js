/* A1 / A2 回归测试
   目标：校验「面板展示值」与「实际模型参数」的一致性，而不只是检查页面文本是否存在。
   运行：node _regression_test.js
   方式：读取 index.html，在 Node 中用最小 DOM 桩执行（非真实浏览器），
        通过 window.__BP.S 读取真实训练状态，与 math 面板的渲染结果逐项比对。
*/
const fs = require('fs'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const blocks = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);

/* ---------- 最小 DOM 桩 ---------- */
function ctxStub(){ return new Proxy({}, { get(t,k){ if(k in t) return t[k]; return () => undefined; }, set(t,k,v){ t[k]=v; return true; } }); }
const values = { ds:'xor', arch:'8,8', act:'tanh', lr:'0.5', speed:'3' };
const heights = { net:'430', loss:'150', bound:'230' };
const els = {};
function makeEl(id){
  return { id, value: values[id], textContent:'', innerHTML:'', style:{}, dataset:{},
    classList:{ _s:new Set(), add(c){this._s.add(c);}, remove(c){this._s.delete(c);},
                 toggle(c,f){ f?this._s.add(c):this._s.delete(c); }, contains(c){return this._s.has(c);} },
    _h:{}, clientWidth:620,
    getAttribute(a){ return a==='height' ? heights[id] : null; },
    getBoundingClientRect(){ return { left:0, top:0, width:620, height:+(heights[id]||100) }; },
    getContext(){ return ctxStub(); },
    addEventListener(t,fn){ (this._h[t]=this._h[t]||[]).push(fn); },
    fire(t,ev){ (this._h[t]||[]).forEach(fn=>fn(ev||{})); } };
}
['net','loss','bound','ds','arch','act','lr','speed','play','step','reset','view',
 'sStep','sLoss','sAcc','sGrad','lrv','spv','viewTip','math','phase','suggest'].forEach(id => els[id]=makeEl(id));
let clock = 1000;
const timers = [];
global.document = { getElementById: (id) => els[id] || makeEl(id) };
global.window = { devicePixelRatio: 2, addEventListener: (t,fn) => { (global.window._h=global.window._h||{})[t]=fn; } };
global.performance = { now: () => clock };
global.requestAnimationFrame = (fn) => { global.__raf = fn; return 1; };
global.setInterval = (fn,ms) => { timers.push({fn,ms}); return timers.length; };
global.clearInterval = (id) => { if(id) timers[id-1]=null; };

new Function('module', blocks[0] + '\n' + blocks[1])(undefined);
const BP = global.window.__BP;
const S = BP.S;

/* ---------- 断言 ---------- */
let pass = 0, fail = 0;
function ok(cond, name, extra){ if(cond){ pass++; console.log('  ✓ ' + name); } else { fail++; console.log('  ✗ ' + name + (extra ? '  → ' + extra : '')); } }
const strip = (s) => s.replace(/<[^>]+>/g, '');
function num(text, re, label){
  const m = strip(text).match(re);
  if(!m){ fail++; console.log('  ✗ 解析失败：' + label); return null; }
  return parseFloat(m[1]);
}

console.log('===== A1：面板 w_after 必须等于实际模型参数（不得重复减 lr·g） =====');
{
  const edges = [];
  for (let l = 1; l < S.net.sizes.length; l++)
    for (let j = 0; j < S.net.sizes[l]; j++)
      for (let i = 0; i < S.net.sizes[l-1]; i++) edges.push({l,j,i});

  let maxPanelDev = 0, maxStateDev = 0, checked = 0;
  for (let step = 0; step < 25; step++){
    const e = edges[(step * 7) % edges.length];
    S.pick = { l:e.l, j:e.j, i:e.i };
    BP.doStep();                                  // 触发一次真实训练 + 面板渲染
    const txt = els.math.innerHTML;
    const wBeforeD = num(txt, /w前 = (-?\d+\.\d+)/, 'w前');
    const wAfterD  = num(txt, /实际参数 = (-?\d+\.\d+)/, '实际参数');
    const formulaD = num(txt, /w后 = (-?\d+\.\d+)/, 'w后(公式)');

    const wBefore = S.last.prev.W[e.l][e.j][e.i];  // 全精度：本次更新前快照
    const g       = S.last.gW[e.l][e.j][e.i];      // 全精度：本次更新用的梯度
    const wActual = S.net.W[e.l][e.j][e.i];        // 全精度：模型里的真实参数
    const lr      = parseFloat(els.lr.value);

    const stateDev = Math.abs(wActual - (wBefore - lr * g));   // 状态层：应严格为 0
    maxStateDev = Math.max(maxStateDev, stateDev);
    if (wAfterD !== null) maxPanelDev = Math.max(maxPanelDev, Math.abs(wAfterD - wActual));
    checked++;
  }
  ok(maxStateDev < 1e-12, `25 步 × 选中边：w_实际 === w_前 − η·g（最大偏差 ${maxStateDev.toExponential(2)}）`);
  ok(maxPanelDev <= 5e-5, `面板展示的「实际参数」与真实参数一致（最大偏差 ${maxPanelDev.toExponential(2)}，仅来自 4 位小数舍入）`);
  console.log('  已检查步数: ' + checked);

  // 反向对照：确认修复前那种「重复减一次」的错误不会出现
  const e = edges[3]; S.pick = { l:e.l, j:e.j, i:e.i }; BP.doStep();
  const g = S.last.gW[e.l][e.j][e.i], lr = parseFloat(els.lr.value);
  const wrong = S.net.W[e.l][e.j][e.i] - lr * g;   // 旧实现的错误值
  const txt = strip(els.math.innerHTML);
  const shown = parseFloat(txt.match(/实际参数 = (-?\d+\.\d+)/)[1]);
  ok(Math.abs(shown - wrong) > 1e-4 || Math.abs(g) < 1e-4,
     '面板未落入「重复减一次 lr·g」的旧错误（错误值 ' + wrong.toFixed(4) + ' vs 展示 ' + shown.toFixed(4) + '）');
  ok(/✓ 与实际参数一致/.test(txt), '面板显示一致性校验标记');
}

console.log('\n===== A2：单样本梯度 与 全批量平均梯度 必须分开命名且数值各自正确 =====');
{
  const edges = [];
  for (let l = 1; l < S.net.sizes.length; l++)
    for (let j = 0; j < S.net.sizes[l]; j++)
      for (let i = 0; i < S.net.sizes[l-1]; i++) edges.push({l,j,i});

  let maxSingleDev = 0, maxAvgDev = 0, distinct = 0, same = 0;
  for (let step = 0; step < 25; step++){
    const e = edges[(step * 11) % edges.length];
    S.pick = { l:e.l, j:e.j, i:e.i };
    BP.doStep();
    const txt = strip(els.math.innerHTML);
    const gSingleD = num(txt, /∂L\/∂w\|样本0 = δ · a输入 = (-?\d+\.\d+)/, '单样本梯度');
    const gAvgD    = num(txt, /g = \(1\/N\)·Σk δk·ak = (-?\d+\.\d+)/, '全批量平均梯度');

    const s = S.last.sample;
    const gSingle = s.delta[e.l][e.j] * s.a[e.l-1][e.i];   // 独立重算：单样本
    const gAvg    = S.last.gW[e.l][e.j][e.i];              // 独立重算：全批量平均

    if (gSingleD !== null) maxSingleDev = Math.max(maxSingleDev, Math.abs(gSingleD - gSingle));
    if (gAvgD !== null)    maxAvgDev = Math.max(maxAvgDev, Math.abs(gAvgD - gAvg));
    (Math.abs(gSingle - gAvg) > 1e-6) ? distinct++ : same++;
  }
  ok(maxSingleDev <= 5e-6, `面板「单样本梯度」= δ·a输入（最大偏差 ${maxSingleDev.toExponential(2)}）`);
  ok(maxAvgDev <= 5e-6, `面板「全批量平均梯度」= (1/N)Σ δ·a（最大偏差 ${maxAvgDev.toExponential(2)}）`);
  ok(distinct > 0, `两个口径在样本数 N=${S.last.N} 下确实不同（不同 ${distinct} 次 / 相同 ${same} 次），已分开命名`);
  ok(/② 与 ③ 是两个不同口径，不可混用/.test(strip(els.math.innerHTML)), '面板明示两个口径不可混用');
  ok(!/∂L\/∂w = δ · a输入 = /g.test(strip(els.math.innerHTML).replace(/∂L\/∂w\|样本0 = δ · a输入 = /g,'')),
     '面板不再出现把平均梯度标注为 δ·a输入 的旧写法');
}

console.log('\n===== A1/A2：默认链路（未选中连线）同样满足口径与一致性 =====');
{
  S.pick = null;
  BP.doStep();
  const txt = strip(els.math.innerHTML);
  ok(/单样本梯度/.test(txt) && /全批量平均梯度/.test(txt), '默认链路同时给出两种口径');
  ok(/全批量 N = \d+ 的平均损失/.test(txt), '默认链路标注了全批量损失口径');
  const dev = parseFloat((txt.match(/\|w后 − \(w前 − η·g\)\| = ([\d.e+-]+)/) || [0,'1'])[1]);
  ok(dev < 1e-9, '默认链路的更新校验值 < 1e-9（实际 ' + dev + '）');
}

console.log('\n===== R2：学习率语义 —— 历史那一步必须用「本步实际使用的 η」来校验 =====');
{
  BP.build();
  const e = { l:1, j:0, i:0 };
  S.pick = e;
  BP.doStep();
  ok(S.last.lr === 0.5, `trainStep 把本步实际使用的 η 记录进 S.last（${S.last.lr}）`);
  ok(BP.stepLr() === 0.5, `stepLr() 取到本步 η = ${BP.stepLr()}`);

  /* 核心回归：走完一步后再改滑块，历史那一步的校验不得误报不一致 */
  els.lr.value = '2.5'; els.lr.oninput();
  ok(BP.lrValue() === 2.5, '滑块已改为 2.5（这是下一步才会生效的值）');
  ok(BP.stepLr() === 0.5, '「本步实际使用」的 η 仍是 0.5，不随滑块变化');
  BP.renderMath();
  const t1 = strip(els.math.innerHTML);
  ok(/✓ 与实际参数一致/.test(t1), '改滑块后面板仍判定一致（修复前会误报「不一致」）');
  const dev1 = parseFloat((t1.match(/偏差 = ([\d.e+-]+)/) || [0, '1'])[1]);
  ok(dev1 < 1e-9, `改滑块后校验偏差仍 < 1e-9（实际 ${dev1}）`);
  ok(/η × g = 0\.50 ×/.test(t1), '更新公式里用的仍是本步 η = 0.50，而不是滑块上的 2.50');
  ok(/本步实际使用/.test(t1) && /将从你下一次/.test(t1), '面板区分了「本步 η」与「下一步 η」');
  /* 证据：如果还用旧逻辑（拿滑块 2.5 去校验本步），偏差会大到足以触发误报 */
  const naive = Math.abs(S.net.W[e.l][e.j][e.i] - (S.last.prev.W[e.l][e.j][e.i] - 2.5 * S.last.gW[e.l][e.j][e.i]));
  ok(naive > 1e-3, `旧逻辑（用滑块 2.5 校验本步）的偏差会是 ${naive.toExponential(2)} —— 证明这条断言确实能抓到 R2`);

  /* 下一步必须真的改用新滑块值 */
  BP.doStep();
  ok(S.last.lr === 2.5, `下一步实际使用滑块上的新 η（S.last.lr = ${S.last.lr}）`);

  /* 反向对照：故意破坏时，真实的不一致仍必须被检出（不得靠放宽阈值 / 关闭警告掩盖） */
  BP.doStep();
  const real = S.net.W[e.l][e.j][e.i];
  S.net.W[e.l][e.j][e.i] = real + 0.05;
  BP.renderMath();
  const t2 = strip(els.math.innerHTML);
  ok(/⚠ 与实际参数不一致/.test(t2), '人为把参数改坏后，面板仍能检出不一致');
  const dev2 = parseFloat((t2.match(/偏差 = ([\d.e+-]+)/) || [0, '0'])[1]);
  ok(dev2 > 1e-3, `破坏后的偏差被如实显示（${dev2.toExponential(2)}）`);
  S.net.W[e.l][e.j][e.i] = real;
  BP.renderMath();
  ok(/✓ 与实际参数一致/.test(strip(els.math.innerHTML)), '恢复参数后重新判定为一致（校验是活的，不是恒真）');

  /* 默认链路（未选中连线）同样使用本步 η */
  S.pick = null;
  BP.doStep();
  els.lr.value = '0.8'; els.lr.oninput();
  BP.renderMath();
  const t3 = strip(els.math.innerHTML);
  const dev3 = parseFloat((t3.match(/\|w后 − \(w前 − η·g\)\| = ([\d.e+-]+)/) || [0, '1'])[1]);
  ok(dev3 < 1e-9, `默认链路在改滑块后校验仍 < 1e-9（实际 ${dev3}）`);

  /* 复原：后续小节依赖 lr = 0.5 与一个可用的 S.last */
  els.lr.value = '0.5'; els.lr.oninput();
  BP.build(); BP.doStep();
}

console.log('\n===== C1 前置：prev 快照语义（梯度与更新前参数严格配对） =====');
{
  const lr = parseFloat(els.lr.value);
  const prevW = S.last.prev.W.map(w => w ? w.map(r => r.slice()) : null);
  const curW  = S.net.W.map(w => w ? w.map(r => r.slice()) : null);
  let bad = 0, n = 0;
  for (let l = 1; l < S.net.sizes.length; l++)
    for (let j = 0; j < S.net.sizes[l]; j++)
      for (let i = 0; i < S.net.sizes[l-1]; i++){
        n++;
        if (Math.abs(curW[l][j][i] - (prevW[l][j][i] - lr * S.last.gW[l][j][i])) > 1e-12) bad++;
      }
  ok(bad === 0, `全部 ${n} 个权重满足 w_当前 = w_快照 − η·g（不一致 ${bad} 个）`);
  ok(S.last.prev.W.length === S.net.sizes.length && S.last.prev.b.length === S.net.sizes.length,
     'prev 快照覆盖全部层（含偏置）');
}

console.log('\n===== C1：梯度视图的时间语义（梯度必须对应明确的训练时刻与配套快照） =====');
{
  els.view.onclick.call(els.view);                 // 切到梯度视图
  ok(S.view === 'grad', '已切换到梯度视图');
  const tip1 = els.viewTip.textContent;
  ok(/第 \d+ 步/.test(tip1) && /更新前/.test(tip1), '梯度视图标注了步数与「更新前」语义 → ' + tip1);
  ok(/∂L\/∂w/.test(tip1), '梯度视图标注了所显示的量是 ∂L/∂w');

  const ev = BP.edgeValue(2, 0, 0);
  ok(ev.mode === 'grad', 'edgeValue 在梯度视图下返回 grad 模式');
  ok(Math.abs(ev.v - S.last.gW[2][0][0]) < 1e-15, '绘制值 v 取自本步梯度 gW');
  ok(Math.abs(ev.w - S.last.prev.W[2][0][0]) < 1e-15,
     '梯度视图配套的权重取自「更新前」快照（而非更新后的当前权重）');
  ok(Math.abs(ev.w - S.net.W[2][0][0]) > 1e-12 || Math.abs(S.last.gW[2][0][0]) < 1e-12,
     '配套的更新前权重与当前权重确实不同（证明未混用两个时刻）');

  els.view.onclick.call(els.view);                 // 切回权重视图
  const tip2 = els.viewTip.textContent;
  ok(/更新后/.test(tip2), '权重视图标注了「更新后」语义 → ' + tip2);
  const ev2 = BP.edgeValue(2, 0, 0);
  ok(ev2.mode === 'weight' && Math.abs(ev2.v - S.net.W[2][0][0]) < 1e-15, '权重视图取当前实际权重');

  // 未训练时不得静默声称梯度视图
  BP.build();
  els.view.onclick.call(els.view);
  const tip3 = els.viewTip.textContent;
  ok(S.last === null && /暂无梯度/.test(tip3), '未训练时明确说明暂无梯度，不静默回退 → ' + tip3);
  els.view.onclick.call(els.view);

  // prev 必须是深拷贝快照，而不是活引用
  BP.doStep();
  const snap = S.last.prev.W[1][0][0];
  S.net.W[1][0][0] = 123.456;                      // 人为改动模型参数
  ok(S.last.prev.W[1][0][0] === snap, 'prev 是深拷贝快照，不随模型参数变化（非活引用）');
  S.net.W[1][0][0] = snap === 123.456 ? snap : S.net.W[1][0][0];
  BP.build();                                      // 复原干净状态
}

/* ---------- C2：动画相位覆盖测试（虚拟时钟，逻辑层） ---------- */
/* 按相位中点做确定性采样：虚拟时钟可精确置位，避免固定采样网格跳过窄相位 */
const PH_MID = { '①': 0.20, '②': 0.46, '③': 0.70, '④': 0.94 };
function phaseAt(frac, base, span){
  clock = base + frac * span;
  global.__raf();                            // 触发 drawNet + renderPhase
  const m = strip(els.phase.innerHTML).match(/[①②③④]/);
  return m ? m[0] : '(无)';
}
function checkAllPhases(base, span, label){
  const got = [];
  for (const k of ['①','②','③','④']){
    const seen = phaseAt(PH_MID[k], base, span);
    got.push(seen);
    ok(seen === k, `${label}：相位 ${k} 出现在 t≈${PH_MID[k]}（实际 ${seen}）`);
  }
  return got;
}
/* 连续播放场景：细粒度采样，确认训练推进与阶段覆盖同时成立 */
function phasesSeen(ms, sliceMs, onStep){
  const seen = new Set();
  for (let el = 0; el < ms; el += sliceMs){
    clock += sliceMs;
    if (onStep) onStep(el);
    global.__raf();
    const m = strip(els.phase.innerHTML).match(/[①②③④]/);
    if (m) seen.add(m[0]);
  }
  return seen;
}
function hasAll(s){ return ['①','②','③','④'].every(k => s.has(k)); }

console.log('\n===== C2-1：单步（完整周期必须播完 ①②③④） =====');
{
  BP.build();
  els.speed.value = '3'; els.speed.oninput();
  els.step.onclick();                     // doStep(true)
  ok(S.animFree === false, '单步使用逐步同步模式');
  ok(S.animDur === 1400, '单步使用可读的完整周期时长 1400ms');
  checkAllPhases(S.animStart, S.animDur, '单步');
}

console.log('\n===== C2-2：慢档连续播放（700ms 步间隔，逐步同步） =====');
{
  BP.build();
  els.speed.value = '1'; els.speed.oninput();
  ok(BP.stepDelay() === 700, '很慢档步间隔 700ms');
  S.playing = true;
  BP.doStep(false);                       // 先走一步，建立同步基准
  ok(S.animFree === false && S.animDur === 700, '700ms 档使用逐步同步，周期与步间隔一致');
  checkAllPhases(S.animStart, S.animDur, '很慢档');
  S.playing = false;
}

console.log('\n===== C2-3：极快档（60ms 步间隔，自由节拍，不得静默跳过反向阶段） =====');
{
  BP.build();
  els.speed.value = '5'; els.speed.oninput();
  ok(BP.stepDelay() === 60, '极快档步间隔 60ms');
  S.playing = true;
  let acc = 0, steps = 0;
  const seen = phasesSeen(1200, 10, () => {
    acc += 10;
    if (acc >= 60){ acc = 0; BP.doStep(false); steps++; }
  });
  ok(S.animFree === true, '极快档自动切换为自由节拍模式（动画与训练步解耦）');
  ok(hasAll(seen), '连续训练 1200ms 内 ①②③④ 全部出现过 → ' + [...seen].join(''));
  ok(steps >= 18, `极快档训练速度未被动画拖慢（1200ms 内完成 ${steps} 步，期望 ≈20 步）`);
  checkAllPhases(S.animEpoch, BP.ANIM_FREE_MS, '极快档自由节拍');
  ok(/独立于训练速度/.test(strip(els.phase.innerHTML)), '字幕标注了动画节拍与训练速度解耦');
  S.playing = false;
}

console.log('\n===== C2-4：中/快档（240ms / 130ms）同样覆盖全部阶段 =====');
{
  for (const [sp, iv] of [['2', 420], ['3', 240], ['4', 130]]){
    BP.build();
    els.speed.value = sp; els.speed.oninput();
    ok(BP.stepDelay() === iv, `速度档 ${sp} 的步间隔为 ${iv}ms`);
    S.playing = true;
    BP.doStep(false);
    const mode = S.animFree ? '自由节拍' : '逐步同步';
    checkAllPhases(S.animFree ? S.animEpoch : S.animStart,
                   S.animFree ? BP.ANIM_FREE_MS : S.animDur,
                   `速度档 ${sp}（${mode}）`);
    S.playing = false;
  }
}

console.log('\n===== C2-5：相位常量自洽与自由节拍循环性 =====');
{
  ok(BP.PH.fwdEnd < BP.PH.lossEnd && BP.PH.lossEnd < BP.PH.bwdEnd && BP.PH.bwdEnd < 1,
     '相位常量单调递增且落在 [0,1)');
  ok(BP.ANIM_FREE_MS > 0, '自由节拍周期为正');
  BP.build(); els.speed.value = '5'; els.speed.oninput(); BP.doStep(false);
  ok(S.animFree === true, '快速连续训练时进入自由节拍');
  const t0 = BP.animT();
  clock += BP.ANIM_FREE_MS / 2;
  const t1 = BP.animT();
  ok(Math.abs(((t0 + 0.5) % 1) - t1) < 1e-9, '自由节拍按固定周期循环（半周期后相位 +0.5）');
}

console.log('\n===== 汇总 =====');
console.log('通过 ' + pass + ' 项，失败 ' + fail + ' 项');
console.log('说明：本测试在 Node + 最小 DOM 桩下执行，校验的是状态与面板数值的一致性，不覆盖真实浏览器的像素渲染。');
process.exit(fail === 0 ? 0 : 1);
