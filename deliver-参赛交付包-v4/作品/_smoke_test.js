const fs = require('fs');
const path = require('path');

const html = fs.readFileSync(path.join(__dirname, 'index.html'), 'utf8');
const m = html.match(/<script id="core">([\s\S]*?)<\/script>/);
if (!m) { console.error('未找到 core 脚本'); process.exit(1); }
const tmp = path.join(__dirname, '_core_extracted.js');
fs.writeFileSync(tmp, m[1], 'utf8');

const core = require(tmp);
const { setSeed, makeDataset, initNet, trainStep, predict } = core;

function run(kind, act, arch, lr, steps) {
  setSeed(20261009);
  const data = makeDataset(kind, kind === 'spiral' ? 160 : 200);
  const net = initNet([2, ...arch, 1], act);
  // 标签分布检查
  const pos = data.Y.filter(y => y === 1).length;
  let first = null, best = 1e9, r;
  for (let i = 0; i < steps; i++) {
    r = trainStep(net, data, lr);
    if (i === 0) first = r.loss;
    if (!isFinite(r.loss)) return { kind, act, ok: false, err: 'loss 非有限值 @step' + i };
    best = Math.min(best, r.loss);
  }
  // 前 10 个样本的预测分布，确认没有全部塌缩成同一类
  const preds = data.X.slice(0, 10).map(x => predict(net, x).toFixed(2));
  return { kind, act, arch: arch.join('-'), lr, 正样本: pos, 初始损失: +first.toFixed(4),
           最终损失: +r.loss.toFixed(4), 最低损失: +best.toFixed(4), 准确率: +(r.acc * 100).toFixed(1),
           收敛: r.loss < first * 0.5, 预测样例: preds.join(' '), ok: isFinite(r.loss) };
}

const cases = [
  ['xor', 'tanh', [8, 8], 0.5, 3000],
  ['xor', 'relu', [8, 8], 0.5, 3000],
  ['xor', 'sigmoid', [8, 8], 1.5, 3000],
  ['circle', 'tanh', [8, 8], 0.5, 2000],
  ['spiral', 'tanh', [12, 12], 0.5, 3000],
  ['xor', 'tanh', [4, 4], 0.5, 3000],
  ['xor', 'tanh', [6, 6, 6], 0.5, 3000],
];

let fail = 0;
for (const c of cases) {
  const t0 = Date.now();
  const r = run(...c);
  if (!r.ok || !r.收敛) fail++;
  console.log(JSON.stringify({ ...r, 耗时ms: Date.now() - t0 }, null, 0));
}
console.log(fail === 0 ? '\n全部用例通过：损失均下降且数值稳定' : `\n有 ${fail} 个用例未通过`);
fs.unlinkSync(tmp);
