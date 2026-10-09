/* 教学模式（V1.1）回归测试
   目标：校验五幕教学流程、检查点、模式切换、实验卡，以及教学面板里的公式与模型真实数值的一致性。
   运行：node _teach_test.js
   方式：读取 index.html，在 Node + 最小 DOM 桩中执行（非真实浏览器）。
        桩比 _regression_test.js 更完整：支持 querySelectorAll / 由 innerHTML 生成的子元素，
        否则教学模式里的动态按钮与单选框无法被命中。
   注意：本测试不覆盖真实浏览器的像素渲染、样式与动画观感。
*/
const fs = require('fs'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const blocks = [...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);

/* ---------- DOM 桩 ---------- */
function ctxStub(){ return new Proxy({}, { get(t,k){ if(k in t) return t[k]; return () => undefined; }, set(t,k,v){ t[k]=v; return true; } }); }
const values = { ds:'xor', arch:'8,8', act:'tanh', lr:'0.5', speed:'3' };
const heights = { net:'430', loss:'150', bound:'230' };
const els = {};

function classListStub(){
  const s = new Set();
  return { _s:s, add(c){s.add(c);}, remove(c){s.delete(c);}, toggle(c,f){ f?s.add(c):s.delete(c); }, contains(c){return s.has(c);} };
}
function tagsOf(h){ const out=[]; const re=/<[^>]*>/g; let m; while((m=re.exec(h))) out.push(m[0]); return out; }
function attrOf(tag, n){ const m = tag.match(new RegExp(n + '="([^"]*)"')); return m ? m[1] : null; }
function stubFromTag(tag){
  return {
    tag,
    get value(){ return attrOf(tag, 'value'); },
    checked: /\schecked/.test(tag),
    style: {},
    classList: classListStub(),
    getAttribute(n){ return attrOf(tag, n); },
    setAttribute(){}, textContent: '', innerHTML: '',
    onclick: null, onchange: null,
    click(){ if(this.onclick) this.onclick.call(this); },
    fire(t){ if(this['on'+t]) this['on'+t].call(this); }
  };
}
function makeEl(id){
  const el = {
    id, value: values[id], textContent: '', style: {}, dataset: {},
    classList: classListStub(),
    _h: {}, _cache: {},
    clientWidth: 620,
    getAttribute(a){ return a === 'height' ? heights[id] : null; },
    getBoundingClientRect(){ return { left:0, top:0, width:620, height:+(heights[id]||100) }; },
    getContext(){ return ctxStub(); },
    addEventListener(t,fn){ (this._h[t]=this._h[t]||[]).push(fn); },
    fire(t,ev){ (this._h[t]||[]).forEach(fn=>fn(ev||{})); },
    querySelectorAll(sel){
      if(!this._cache[sel]){
        let tags;
        if(sel === 'input[name=qz]')            tags = tagsOf(this.innerHTML).filter(t => /^<input/.test(t) && /name="qz"/.test(t));
        else if(sel === 'input[data-card]')     tags = tagsOf(this.innerHTML).filter(t => /^<input/.test(t) && /data-card=/.test(t));
        else { const a = sel.replace(/[\[\]]/g,''); tags = tagsOf(this.innerHTML).filter(t => t.indexOf(a + '=') >= 0); }
        this._cache[sel] = tags.map(stubFromTag);
      }
      return this._cache[sel];
    }
  };
  let _html = '';
  Object.defineProperty(el, 'innerHTML', {
    get(){ return _html; },
    set(v){ _html = v; el._cache = {}; },   /* innerHTML 变化后重建查询缓存（模拟真实 DOM） */
    configurable: true
  });
  return el;
}
function getEl(id){ if(!els[id]) els[id] = makeEl(id); return els[id]; }

['net','loss','bound','ds','arch','act','lr','speed','play','step','reset','view',
 'sStep','sLoss','sAcc','sGrad','lrv','spv','viewTip','math','phase','suggest',
 'teachCard','cardWrap','cards','mTeach','mFree','applyPreset'].forEach(id => getEl(id));

let clock = 1000;
const timers = [];
global.document = { getElementById: getEl };
global.window = { devicePixelRatio: 2, addEventListener: () => {} };
global.performance = { now: () => clock };
global.requestAnimationFrame = (fn) => { global.__raf = fn; return 1; };
global.setInterval = (fn,ms) => { timers.push({fn,ms}); return timers.length; };
global.clearInterval = (id) => { if(id) timers[id-1] = null; };
global.setTimeout = (fn,ms) => { return 1; };
global.clearTimeout = () => {};

new Function('module', blocks[0] + '\n' + blocks[1])(undefined);
const BP = global.window.__BP, S = BP.S, TM = BP.TM, TEACH = BP.TEACH, CARDS = BP.CARDS;

/* ---------- 断言 ---------- */
let pass = 0, fail = 0;
function ok(cond, name, extra){
  if(cond){ pass++; console.log('  ✓ ' + name); }
  else { fail++; console.log('  ✗ ' + name + (extra ? '  → ' + extra : '')); }
}
const strip = (s) => String(s).replace(/<[^>]+>/g, '');
function num(text, re){
  const m = strip(text).match(re);
  return m ? parseFloat(m[1]) : null;
}
function actBtns(){ return els.teachCard.querySelectorAll('[data-act]'); }
function clickAct(k){ const b = actBtns(); if(b[k]) b[k].click(); }
function submit(choice){
  const rs = els.teachCard.querySelectorAll('input[name=qz]');
  if(choice != null && rs[choice]) rs[choice].checked = true;
  getEl('tSubmit').onclick();
}

console.log('===== T1：教学模式入口与五幕结构 =====');
{
  ok(TM.on === false, '初始处于自由实验模式');
  ok(els.mFree.classList.contains('on'), '自由实验模式按钮初始高亮');
  ok(!els.teachCard.classList.contains('on'), '教学卡片初始隐藏');
  BP.teachEnter();
  ok(TM.on === true, '进入教学模式');
  ok(els.teachCard.classList.contains('on') && els.cardWrap.classList.contains('on'), '教学卡片与实验卡区域显示');
  ok(TEACH.length === 5, '共 5 幕');
  let complete = true, why = '';
  TEACH.forEach((a, i) => {
    if(!a.title || !a.goal || !a.desc || !a.todo || !a.observe) { complete = false; why = '第' + (i+1) + '幕缺文案'; }
    if(!a.quiz || !a.quiz.q || !a.quiz.opts || a.quiz.opts.length < 2 || a.quiz.ans == null) { complete = false; why = '第' + (i+1) + '幕检查点不完整'; }
    if(a.quiz.ans < 0 || a.quiz.ans >= a.quiz.opts.length) { complete = false; why = '第' + (i+1) + '幕答案索引越界'; }
    if(!a.actions || !a.actions.length) { complete = false; why = '第' + (i+1) + '幕无可执行操作'; }
    if(typeof a.live !== 'function') { complete = false; why = '第' + (i+1) + '幕无实时数据'; }
    if(typeof a.setup !== 'function') { complete = false; why = '第' + (i+1) + '幕无 setup'; }
  });
  ok(complete, '每一幕都有：目标 / 说明 / 操作 / 现象 / 检查点 / 实时数据', why);
  ok(/第 1 幕/.test(els.teachCard.innerHTML), '进入后显示第 1 幕');
}

console.log('\n===== T2：幕导航（上一幕 / 下一幕 / 重新开始 / 完成） =====');
{
  BP.teachGo(0);
  getEl('tNext').onclick();
  ok(TM.act === 0, '未答检查点时「下一幕」不生效（需用户确认）');
  submit(TEACH[0].quiz.ans);
  ok(TM.answered === true, '提交答案后标记为已确认');
  getEl('tNext').onclick();
  ok(TM.act === 1, '答对后可进入第 2 幕');
  ok(TM.answered === false && TM.chosen === -1, '进入新一幕后检查点状态被重置');
  getEl('tPrev').onclick();
  ok(TM.act === 0, '「上一幕」可回退');
  BP.teachGo(4);
  ok(/第 5 幕/.test(els.teachCard.innerHTML), '可直接跳到第 5 幕');
  submit(TEACH[4].quiz.ans);
  getEl('tNext').onclick();
  ok(TM.done === true && /五幕教学完成/.test(els.teachCard.innerHTML), '最后一幕完成后显示完成页');
  getEl('tRestart').onclick();
  ok(TM.act === 0 && TM.done === false, '「重新开始」回到第 1 幕');
}

console.log('\n===== T3：五幕检查点的正确答案与解释 =====');
{
  for(let i = 0; i < TEACH.length; i++){
    BP.teachGo(i);
    submit(TEACH[i].quiz.ans);
    const t = strip(els.teachCard.innerHTML);
    ok(/✓ 答对了/.test(t), `第 ${i+1} 幕：选正确答案给出「答对了」`);
    ok(t.indexOf(TEACH[i].quiz.opts[TEACH[i].quiz.ans]) >= 0, `第 ${i+1} 幕：反馈中给出正确答案文本`);
    BP.teachGo(i);
    const wrong = (TEACH[i].quiz.ans + 1) % TEACH[i].quiz.opts.length;
    submit(wrong);
    const t2 = strip(els.teachCard.innerHTML);
    ok(/✗ 再想想/.test(t2), `第 ${i+1} 幕：选错给出「再想想」`);
    ok(t2.indexOf(TEACH[i].quiz.opts[TEACH[i].quiz.ans]) >= 0, `第 ${i+1} 幕：选错时仍公布正确答案`);
  }
}

console.log('\n===== T4：教学第 3 幕的公式必须与模型真实数值一致 =====');
{
  BP.teachGo(2);                                   /* 反向传播幕 */
  ok(S.view === 'grad', '进入第 3 幕自动切到梯度视图');
  ok(S.pick && S.pick.l === 1 && S.pick.j === 0 && S.pick.i === 0, '进入第 3 幕自动选中 W₁[0][0]');
  ok(S.step === 0, 'setup 后步数归零（build 触发）');
  let maxDev = 0, deltaOK = true;
  for(let k = 0; k < 12; k++){
    clickAct(0);                                   /* 「单步」按钮 */
    const txt = els.math.innerHTML;
    const wB = num(txt, /w前 = (-?\d+\.\d+)/), wA = num(txt, /实际参数 = (-?\d+\.\d+)/), g = num(txt, /全批量梯度 g = (-?\d+\.\d+)/);
    const lr = parseFloat(els.lr.value);
    const rb = S.last.prev.W[1][0][0], ra = S.net.W[1][0][0], rg = S.last.gW[1][0][0];
    /* 实时数据块里的 δ输出 必须等于 p − y（实时块是独立子元素，要读 tLive 自己的 innerHTML） */
    const dl = num(getEl('tLive').innerHTML, /δ输出 = p − y = (-?\d+\.\d+)/);
    const real = S.last.sample.p - S.last.sample.y;
    if(dl === null || Math.abs(dl - real) > 5e-5) deltaOK = false;
    if(Math.abs(ra - (rb - lr * rg)) > 1e-12) deltaOK = false;                      /* 状态层严格一致 */
    if(wA !== null) maxDev = Math.max(maxDev, Math.abs(wA - ra));                   /* 面板 vs 真实参数 */
  }
  ok(deltaOK, '12 步内：w后 === w前 − η·g（状态层），且实时块 δ输出 === p − y');
  ok(maxDev <= 5e-5, `面板「实际参数」与真实权重一致（最大偏差 ${maxDev.toExponential(2)}，仅 4 位小数舍入）`);
  ok(S.step === 12, '单步按钮累计 12 步');
  const gradTip = strip(els.viewTip.textContent);
  ok(/更新前/.test(gradTip) && new RegExp('第 ' + S.step + ' 步').test(gradTip), '梯度视图标注了步数与「更新前」语义');
}

console.log('\n===== T5：教学第 4 幕（学习率实验）产生真实且可复现的结果 =====');
{
  BP.teachGo(3);
  BP.runLrDemo(0.5, 200);
  const good = TM.live.lr;
  ok(good && good.steps === 200, 'η=0.5 跑满 200 步');
  ok(good.loss1 < good.loss0, `η=0.5：损失下降 ${good.loss0.toFixed(4)} → ${good.loss1.toFixed(4)}`);
  ok(S.step === 200 && els.lr.value === 0.5, '界面同步到该实验的参数与步数');
  BP.runLrDemo(20.0, 200);
  const bad = TM.live.lr;
  ok(bad.loss1 > bad.loss0 * 1.02 || !isFinite(bad.loss1),
     `η=20.0：损失未下降（${bad.loss0.toFixed(4)} → ${bad.loss1.toFixed(4)}，准确率 ${(bad.acc1*100).toFixed(1)}%）`);
  ok(bad.loss1 > good.loss1, 'η=20.0 的最终损失高于 η=0.5（过大学习率的真实后果）');
  BP.runLrDemo(0.05, 200);
  const slow = TM.live.lr;
  ok(slow.loss1 < slow.loss0 && slow.loss1 > good.loss1,
     `η=0.05：有下降但明显慢于 η=0.5（${slow.loss1.toFixed(4)} vs ${good.loss1.toFixed(4)}）`);
  ok(/损失上升|发散/.test(strip(getEl('tLive').innerHTML)) || /损失上升|发散/.test(strip(els.teachCard.innerHTML)),
     '界面给出「损失上升 / 发散」判定');
  /* 可复现性：同样参数再跑一次必须得到同样的数 */
  const again = BP.runQuiet({ ds:'xor', arch:'8,8', act:'tanh', lr:0.5 }, 200);
  ok(Math.abs(again.loss1 - good.loss1) < 1e-12, `同一配置重复运行结果一致（差 ${Math.abs(again.loss1-good.loss1).toExponential(1)}）`);
}

console.log('\n===== T6：教学第 5 幕（决策边界生长）与用户设置保护 =====');
{
  BP.teachGo(4);
  ok(document.getElementById('ds').value === 'xor', '第 5 幕默认 XOR');
  BP.setDsTeach('spiral');
  ok(document.getElementById('ds').value === 'spiral', '可切换到双螺旋');
  ok(document.getElementById('arch').value === '12,12', '切到双螺旋时自动套用实测预设（用户未手动改结构）');
  /* 用户手动改过学习率后，切换数据集不得覆盖 */
  S.userLr = true; els.lr.value = 1.23;
  BP.setDsTeach('circle');
  ok(parseFloat(els.lr.value) === 1.23, '用户手动设过学习率时，切换数据集不覆盖该设置');
  S.userLr = false;
  BP.trainFresh(300);
  ok(S.step === 300 && S.lossHist.length === 300, '「从零训练 300 步」真实跑了 300 步');
  ok(TM.live.before != null && TM.live.after != null, '记录了本轮训练前 / 后的准确率');
  ok(isFinite(TM.live.after) && TM.live.after >= 0 && TM.live.after <= 1, '训练后准确率是合法数值');
}

console.log('\n===== T7：教学模式 ↔ 自由实验模式切换不破坏原有功能 =====');
{
  BP.teachGo(2);                       /* 梯度视图 + 选中边 */
  BP.teachExit();
  ok(TM.on === false && !els.teachCard.classList.contains('on'), '退出后教学卡片隐藏');
  ok(els.mFree.classList.contains('on') && !els.mTeach.classList.contains('on'), '模式按钮回到自由实验模式');
  ok(S.playing === false, '退出教学模式时停止训练');
  /* R9：退出后不应把教学模式临时改过的显示状态留给自由模式 */
  ok(S.view === 'weight', '退出后回到权重视图（自由模式的默认视图，不再是第 3 幕的梯度视图）');
  ok(String(els.speed.value) === '3', `退出后速度回到「中」（实测 ${els.speed.value}，不再是第 3 幕的很慢）`);
  ok(S.net && S.data, '退出后保留刚才的网络与数据，方便继续研究');
  /* 原有自由实验功能仍可用 */
  const before = S.step;
  BP.doStep(false);
  ok(S.step === before + 1, '退出后单步仍可用');
  S.pick = { l:1, j:0, i:0 };
  BP.doStep(false);
  const txt = els.math.innerHTML;
  ok(num(txt, /实际参数 = (-?\d+\.\d+)/) !== null, '退出后教学面板仍正常渲染');
  BP.setView('grad');
  ok(S.view === 'grad', '退出后仍可切换梯度视图');
  BP.setView('weight');
  BP.build();
  ok(S.step === 0 && S.last === null, '退出后重置仍可用');
  BP.teachEnter();
  ok(TM.on === true && TM.act === 0, '可以再次进入教学模式');
  BP.teachExit();
}

console.log('\n===== T8：实验卡真实运行并给出两组对比 =====');
{
  ok(CARDS.length === 6, '共 6 张实验卡');
  const expect = [
    { name:'学习率过大',   check:(b,e)=> e.loss1 > b.loss1 },
    { name:'隐藏层变窄',   check:(b,e)=> e.acc1 <= b.acc1 + 1e-9 },
    { name:'换成 Sigmoid', check:(b,e)=> e.loss1 > b.loss1 },
    { name:'训练步数减少', check:(b,e)=> e.loss1 > b.loss1 },
    { name:'数据集更复杂', check:(b,e)=> e.acc1 < b.acc1 },
    { name:'去掉偏置',     check:(b,e)=> e.acc1 <= b.acc1 + 1e-9 }
  ];
  BP.teachEnter();
  for(let i = 0; i < CARDS.length; i++){
    const c = CARDS[i];
    BP.cardRun(i);
    const st = TM.cardState[i];
    ok(!!(st && st.res && st.res.base && st.res.exp), `卡片 ${i+1}（${expect[i].name}）真实跑出两组结果`);
    if(!st || !st.res) continue;
    const b = st.res.base, e = st.res.exp;
    ok(b.steps === (c.base._steps || c.steps || 600) && e.steps === (c.exp._steps || c.steps || 600),
       `卡片 ${i+1}：两组步数分别为 ${b.steps} / ${e.steps}`);
    ok(expect[i].check(b, e),
       `卡片 ${i+1}（${expect[i].name}）：实测方向与预设答案一致 —— 基线 acc ${(b.acc1*100).toFixed(1)}% / loss ${b.loss1.toFixed(4)}，` +
       `实验组 acc ${(e.acc1*100).toFixed(1)}% / loss ${e.loss1.toFixed(4)}`);
    ok(c.ans >= 0 && c.ans < c.opts.length, `卡片 ${i+1}：预设答案索引合法`);
  }
  const cardsHtml = strip(els.cards.innerHTML);
  ok(/实测差异/.test(cardsHtml), '实验卡结果区给出「实测差异」');
  ok(/原理解释/.test(cardsHtml), '实验卡结果区给出原理解释');
  ok(/载入基线结果/.test(cardsHtml) && /载入实验组结果/.test(cardsHtml), '实验卡可把两组结果分别载入界面');
  /* 载入基线结果后，界面参数应与基线配置一致 */
  const base0 = TM.cardState[0].res.base;
  BP.applyRes(base0);
  ok(S.step === base0.steps && els.lr.value === base0.cfg.lr, '载入基线结果后界面同步到基线配置');
  BP.teachExit();
}

console.log('\n===== T9：学习率滑块 / 标签 / 实际训练参数必须一致（R3） =====');
{
  BP.teachEnter();
  BP.cardRun(0);                                  /* 第 1 张卡：实验组 η=20 */
  /* 载入 η=20 的实验结果：滑块不能被静默钳制，标签也不能与滑块脱节 */
  BP.applyRes(TM.cardState[0].res.exp);
  ok(BP.lrValue() === 20, `载入 η=20 后滑块真实值为 ${BP.lrValue()}（不得被 max=3 钳成 3）`);
  ok(parseFloat(els.lr.value) === BP.lrValue(), '滑块 DOM 值 = 读数函数取到的值');
  ok(els.lrv.textContent === '20.00', `标签与滑块一致（${els.lrv.textContent}）`);
  ok(parseFloat(els.lr.max) >= 20, `滑块上限已扩展到 ${els.lr.max}，20 不会掉出范围`);
  ok(/上限已临时扩展/.test(els.lrTip.textContent || ''), '界面如实提示「上限已临时扩展」');
  /* 下一步训练必须真的用 20 —— 显示的、滑块的、用到的三者一致 */
  BP.doStep(false);
  ok(S.last.lr === 20, `单步训练实际使用 η=${S.last.lr}，与界面显示一致`);
  /* 常用值与边界值逐一核对：标签 = 滑块真实值 = 这一步真正用到的 η */
  for(const v of [0.01, 0.05, 0.5, 2, 20]){
    BP.setLr(v);
    ok(BP.lrValue() === v, `setLr(${v})：滑块真实值 ${BP.lrValue()}`);
    ok(els.lrv.textContent === v.toFixed(2), `setLr(${v})：标签 ${els.lrv.textContent}`);
    BP.build();
    BP.doStep(true);
    ok(S.last.lr === v, `η=${v}：这一步真的用了 η=${S.last.lr}（不是别的数）`);
  }
  /* 套用常用 η 后，上限收回 3，保证常用区间仍是 0.01 的拖动精度 */
  BP.setLr(0.5);
  ok(parseFloat(els.lr.max) === BP.LR_FINE_MAX, `常用 η 下上限回到 ${BP.LR_FINE_MAX}（实测 ${els.lr.max}）`);
  ok((els.lrTip.textContent || '') === '', '上限回到常规值后不再显示扩展提示');
  /* η=20 的实验卡必须真实运行（不是写死的展示） */
  const st = TM.cardState[0];
  ok(st.res.exp.cfg.lr === 20 && st.res.exp.steps === 200, 'η=20 的实验组真实跑了 200 步');
  ok(st.res.exp.loss1 > st.res.base.loss1,
     `η=20 结果确实比 η=0.5 差（基线 ${st.res.base.loss1.toFixed(4)} → 实验组 ${st.res.exp.loss1.toFixed(4)}）`);
  BP.teachExit();
}

console.log('\n===== T10：第 1 幕文案不得与实时数据矛盾（R4） =====');
{
  BP.teachEnter();
  BP.teachGo(0);
  ok(S.step === 0, '进入第 1 幕时处于未训练状态');
  const e = BP.evalAcc(S.net, S.data);
  const live = strip(getEl('tLive').innerHTML);
  const obs  = strip(getEl('tObs').innerHTML);
  ok(live.indexOf(e.loss.toFixed(4)) >= 0, `实时数据块的损失与真实计算一致（${e.loss.toFixed(4)}）`);
  ok(live.indexOf((e.acc * 100).toFixed(1) + '%') >= 0, `实时数据块的准确率与真实计算一致（${(e.acc * 100).toFixed(1)}%）`);
  /* 默认配置的真实初始值并不是 0.69 / 50% —— 这正是 R4 的来源 */
  ok(e.loss > 0.8, `默认配置（XOR+tanh，种子 20261009）初始损失实测 ${e.loss.toFixed(4)}，确实不是 0.69`);
  ok(!/训练前损失约 0\.69/.test(obs), '不再把「损失约 0.69」写成本配置的既定事实');
  ok(!/准确率约 50%/.test(obs), '不再把「准确率约 50%」写成本配置的既定事实');
  ok(/大致|取决于|20 个随机种子/.test(obs), '改用「大致 / 取决于随机初始化 / 给出实测区间」的表述');
  /* 未训练时，现象说明里给出的必须是本次的真实值 */
  ok(obs.indexOf(e.loss.toFixed(4)) >= 0, '未训练时现象说明给出本次真实损失');
  ok(obs.indexOf((e.acc * 100).toFixed(1) + '%') >= 0, '未训练时现象说明给出本次真实准确率');
  /* 检查点解释引用的也必须是当前界面的实测值 */
  submit(TEACH[0].quiz.ans);
  const fb = strip(els.teachCard.innerHTML);
  ok(fb.indexOf((BP.evalAcc(S.net, S.data).acc * 100).toFixed(1) + '%') >= 0, '检查点解释引用的是界面当前实测准确率');
  /* 训练开始后，现象说明要跟着切换，不能停留在「未训练」的说法上 */
  clickAct(0);
  const obs2 = strip(getEl('tObs').innerHTML);
  ok(S.step === 1, '已走了一步');
  ok(/已经训练过/.test(obs2) && obs2.indexOf(e.loss.toFixed(4)) < 0,
     '训练后现象说明切换为「以实时数据为准」，不再声称未训练时的数值');
  BP.teachExit();
}

console.log('\n===== T11：实验卡结论必须来自本次真实运行 + 定性描述（R5） =====');
{
  BP.teachEnter();
  for(let i = 0; i < CARDS.length; i++){
    BP.cardRun(i);
    const st = TM.cardState[i], b = st.res.base, e = st.res.exp;
    const w = typeof CARDS[i].why === 'function' ? CARDS[i].why(b, e) : CARDS[i].why;
    const html = strip(els.cards.innerHTML);
    ok(w.indexOf(b.loss1.toFixed(4)) >= 0 && w.indexOf(e.loss1.toFixed(4)) >= 0,
       `卡片 ${i+1}：解释里的数字取自本次运行（${b.loss1.toFixed(4)} / ${e.loss1.toFixed(4)}）`);
    ok(html.indexOf(w.slice(0, 30)) >= 0, `卡片 ${i+1}：解释确实被渲染到结果区`);
    ok(/定性/.test(w), `卡片 ${i+1}：结论写成定性描述`);
    ok(/口径说明/.test(html), `卡片 ${i+1}：结果区标注了实测口径与复现限制`);
  }
  /* 高学习率这张卡：不得承诺某个固定损失 */
  BP.cardRun(0);
  const h1 = strip(els.cards.innerHTML);
  ok(/混沌/.test(h1), '卡片 1 如实说明 η=20 已进入混沌区');
  ok(!/损失 3\.89 \/ 准确率 46\.5%/.test(h1), '卡片 1 不再写死「损失 3.89 / 准确率 46.5%」');
  ok(/不是写死的结论/.test(h1), '卡片 1 明确说明数字不是写死的结论');
  /* 其余五张卡是否也有跨环境敏感性：已实测的只有「双螺旋 1000 步」这一组 */
  BP.cardRun(4);
  {
    const st = TM.cardState[4];
    const w5 = typeof CARDS[4].why === 'function' ? CARDS[4].why(st.res.base, st.res.exp) : CARDS[4].why;
    ok(/敏感/.test(w5), '卡片 5（双螺旋 1000 步）如实说明该配置对浮点细节敏感（Node/Edge 末值不同）');
  }
  BP.teachGo(3);
  const t = strip(els.teachCard.innerHTML);
  ok(/30 个随机种子/.test(t), '第 4 幕引用的是 30 个随机种子的统计口径');
  ok(!/平均 99\.4%/.test(t), '第 4 幕不再使用站不住脚的「η=5 平均 99.4%」说法');
  ok(/混沌区/.test(t), '第 4 幕如实提示高学习率已进入混沌区');
  BP.teachExit();
}

console.log('\n===== 汇总 =====');
console.log(`通过 ${pass} 项，失败 ${fail} 项`);
console.log('说明：本测试在 Node + 最小 DOM 桩下执行，校验的是教学流程状态、公式与模型数值的一致性，');
console.log('      不覆盖真实浏览器的像素渲染、样式与动画观感。');
process.exit(fail ? 1 : 0);
