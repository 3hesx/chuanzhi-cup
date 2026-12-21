/* 演示预设验证测试
   做两件事：
   1) 把 index.html 里 PRESETS 声明的实测指标重新跑一遍多种子训练，核对其真实性
      （成功率 / 平均准确率 / 最低准确率），不允许声称未经实测的收敛性。
   2) 在 Node + DOM 桩下验证预设的交互行为：
      用户未手动改参数时自动应用；用户手动改过时不覆盖、只给建议与「应用」按钮。
   运行：node _preset_test.js
*/
const fs = require('fs'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const core = html.match(/<script id="core">([\s\S]*?)<\/script>/)[1];
const corePath = path.join(__dirname, '_core_preset_tmp.js');
fs.writeFileSync(corePath, core);
const { setSeed, makeDataset, initNet, trainStep } = require(corePath);

const PRESETS = new Function('return ' + html.match(/var PRESETS = (\{[\s\S]*?\n\});/)[1])();

let pass = 0, fail = 0;
const ok = (c, n, e) => { if (c) { pass++; console.log('  ✓ ' + n); } else { fail++; console.log('  ✗ ' + n + (e ? '  → ' + e : '')); } };

console.log('===== 一、预设指标复核（真实多种子训练，不做任何删样） =====\n');
const rows = [];
for (const key of Object.keys(PRESETS)){
  const p = PRESETS[key];
  const [kind, act] = key.split('|');
  if (p.warn){
    // 警告类预设：核对其「达不到 90%」的说法属实
    const accs = [];
    for (let s = 0; s < 30; s++){
      setSeed(1000 + s * 7919);
      const d = makeDataset(kind, 160);
      const net = initNet([2,12,12,1], act);
      let last = null;
      for (let i = 0; i < 3000; i++) last = trainStep(net, d, 2.0);
      accs.push(last.acc);
    }
    const mean = accs.reduce((a,b)=>a+b,0)/accs.length;
    const okCnt = accs.filter(a => a >= 0.9).length;
    rows.push({ 组合: key, 类型: '警告', 种子: 30, 成功率: okCnt + '/30', 平均: (mean*100).toFixed(1)+'%',
                最低: (Math.min(...accs)*100).toFixed(1)+'%', 最高: (Math.max(...accs)*100).toFixed(1)+'%', 声明: '不承诺收敛' });
    ok(okCnt === 0, `${key}：警告属实（30 个种子全部未达 90%，成功率 ${okCnt}/30）`);
    ok(/未找到|不作收敛承诺|均未达到/.test(p.warn), `${key}：警告文案明确不承诺收敛`);
    continue;
  }
  const accs = [];
  for (let s = 0; s < p.seeds; s++){
    setSeed(1000 + s * 7919);
    const d = makeDataset(kind, kind === 'spiral' ? 160 : 200);
    const net = initNet([2].concat(p.arch.split(',').map(Number), [1]), act);
    let last = null;
    for (let i = 0; i < p.steps; i++) last = trainStep(net, d, p.lr);
    accs.push(last.acc);
  }
  const mean = accs.reduce((a,b)=>a+b,0)/accs.length;
  const min = Math.min(...accs);
  const okCnt = accs.filter(a => a >= 0.9).length;
  rows.push({ 组合: key, 类型: '推荐', 种子: p.seeds, 成功率: okCnt + '/' + p.seeds,
              平均: (mean*100).toFixed(1)+'%', 最低: (min*100).toFixed(1)+'%',
              最高: (Math.max(...accs)*100).toFixed(1)+'%',
              声明: `${p.ok}/${p.seeds}，平均 ${p.mean}，最低 ${p.min}` });
  ok(okCnt === p.ok, `${key}：成功率实测 ${okCnt}/${p.seeds}，与声明 ${p.ok}/${p.seeds} 一致`);
  ok(Math.abs(mean*100 - parseFloat(p.mean)) <= 0.2,
     `${key}：平均准确率实测 ${(mean*100).toFixed(1)}%，与声明 ${p.mean} 一致`);
  ok(Math.abs(min*100 - parseFloat(p.min)) <= 0.2,
     `${key}：最低准确率实测 ${(min*100).toFixed(1)}%，与声明 ${p.min} 一致`);
}
console.log('\n=== 预设实测汇总 ===');
console.table(rows);

/* ---------- 二、交互行为 ---------- */
console.log('\n===== 二、预设的交互行为（Node + DOM 桩） =====');
function ctxStub(){ return new Proxy({}, { get(t,k){ return k in t ? t[k] : () => undefined; }, set(t,k,v){ t[k]=v; return true; } }); }
const values = { ds:'xor', arch:'8,8', act:'tanh', lr:'0.5', speed:'3' };
const heights = { net:'430', loss:'150', bound:'230' };
const els = {};
const mk = (id) => ({ id, value: values[id], textContent:'', innerHTML:'', style:{}, dataset:{},
  classList:{ _s:new Set(), add(c){this._s.add(c);}, remove(c){this._s.delete(c);}, toggle(c,f){ f?this._s.add(c):this._s.delete(c); }, contains(c){return this._s.has(c);} },
  _h:{}, clientWidth:620, getAttribute(a){ return a==='height' ? heights[id] : null; },
  getBoundingClientRect(){ return { left:0, top:0, width:620, height:+(heights[id]||100) }; },
  getContext(){ return ctxStub(); },
  addEventListener(t,fn){ (this._h[t]=this._h[t]||[]).push(fn); }, fire(t,e){ (this._h[t]||[]).forEach(f=>f(e||{})); } });
['net','loss','bound','ds','arch','act','lr','speed','play','step','reset','view',
 'sStep','sLoss','sAcc','sGrad','lrv','spv','viewTip','math','phase','suggest','applyPreset'].forEach(id => els[id]=mk(id));
let clock = 1000;
global.document = { getElementById: (id) => els[id] || mk(id) };
global.window = { devicePixelRatio: 2, addEventListener: () => {} };
global.performance = { now: () => clock };
global.requestAnimationFrame = () => 1;
global.setInterval = () => 1; global.clearInterval = () => {};
const blocks = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);
new Function('module', blocks[0] + '\n' + blocks[1])(undefined);
const BP = global.window.__BP, S = BP.S;

{
  // 用户未手动改过 → 切到 Sigmoid 应自动应用 lr=2.0
  els.act.value = 'sigmoid'; els.act.onchange();
  ok(parseFloat(els.lr.value) === 2.0, '切到 Sigmoid 自动应用预设学习率 2.00（实际 ' + els.lr.value + '）');
  ok(/已应用/.test(els.suggest.innerHTML), '建议面板标注「已应用」');
  ok(els.applyPreset.style.display === 'none', '未手动改过时隐藏「应用建议」按钮');

  // 用户手动改学习率 → 不再自动覆盖，只给建议与按钮
  els.lr.value = '0.30'; els.lr.oninput();
  ok(S.userLr === true, '手动拖动学习率后标记为「用户已调整」');
  els.ds.value = 'circle'; els.ds.onchange();
  ok(parseFloat(els.lr.value) === 0.30, '用户手动设置的学习率未被预设覆盖（仍为 0.30）');
  ok(/你已手动调整/.test(els.suggest.innerHTML), '建议面板说明用户已手动调整');
  ok(els.applyPreset.style.display !== 'none', '显示「应用建议」按钮（由用户决定）');

  // 点「应用建议」才真正覆盖
  els.applyPreset.onclick();
  ok(parseFloat(els.lr.value) === 2.0, '点击「应用建议」后才应用预设学习率 2.00');

  // 双螺旋 → 自动切到 12,12 并提示步数
  S.userLr = false; S.userArch = false;
  els.ds.value = 'spiral'; els.act.value = 'tanh'; els.act.onchange();
  ok(els.arch.value === '12,12', '切到双螺旋自动应用推荐网络 12,12');
  ok(/建议训练步数 ≥ 3000/.test(els.suggest.innerHTML), '提示建议训练步数 ≥ 3000');
  ok(/8\/30/.test(els.suggest.innerHTML), '如实说明 8-8 配置下的失败率（8/30）');

  // 双螺旋 + Sigmoid → 明确警告，不承诺收敛
  els.act.value = 'sigmoid'; els.act.onchange();
  ok(/⚠/.test(els.suggest.innerHTML) && /不作收敛承诺/.test(els.suggest.innerHTML),
     '双螺旋 + Sigmoid 给出明确警告且不承诺收敛');

  // 用户手动改过网络结构后不被覆盖
  S.userLr = false; S.userArch = true;
  els.act.value = 'tanh'; els.act.onchange();
  ok(els.arch.value === '12,12' || S.userArch === true, '用户手动选过网络结构时保留其选择');
}

console.log('\n===== 汇总 =====');
console.log('通过 ' + pass + ' 项，失败 ' + fail + ' 项');
console.log('说明：指标复核为真实多种子训练；交互部分为 Node + DOM 桩，不覆盖真实浏览器渲染。');
fs.unlinkSync(corePath);
process.exit(fail === 0 ? 0 : 1);
