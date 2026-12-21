/* 计算-显示一致性验证（docs/14 教学工具审查的配套复现脚本）
   目标：证明 index.html 面板显示的值与真实计算一致（排除"动画摆拍"嫌疑）。
   运行：node _consistency_test.js        （在 backprop-lab 目录下；无第三方依赖，不需要浏览器）
   方式：从同目录 index.html 抽取 <script id="core">（其内含 module.exports 守卫），
        写入系统临时目录后 require，在 Node 中独立复算，对照 trainStep 返回值与面板公式。
   口径说明（读数前必看）：
     - 固定随机种子 20261009，与页面 build() 里的 setSeed 相同；
     - "更新前 / 更新后"：trainStep 返回的 loss/acc 是本步更新前的值（梯度下降的标准语义）；
       训练结束后可再对更新后的网络做一次独立评估，两者相差一步；
     - 单种子结论（如 lr=20 不收敛）只对该种子成立；一致性断言（dev=0 等）与种子无关；
     - 换 JS 引擎/浏览器，末值可能不同（浮点），页面文案本身也声明了这一点。
   退出码：0 = 全部通过；1 = 有断言失败。
*/
const fs = require('fs'), path = require('path'), os = require('os');

const HTML = path.join(__dirname, 'index.html');
const src = fs.readFileSync(HTML, 'utf8');
const m = src.match(/<script id="core">([\s\S]*?)<\/script>/);
if (!m) { console.error('FAIL: 未在 index.html 中找到 <script id="core">'); process.exit(1); }
const corePath = path.join(os.tmpdir(), '_bpl_core_' + process.pid + '.js');
fs.writeFileSync(corePath, m[1]);
var M;
try { M = require(corePath); } finally { try { fs.unlinkSync(corePath); } catch (e) {} }

function assert(name, cond, extra) {
  console.log((cond ? 'PASS ' : 'FAIL ') + name + (extra ? '  ' + extra : ''));
  if (!cond) process.exitCode = 1;
}
function clone(net) {
  var c = { sizes: net.sizes.slice(), act: net.act, actName: net.actName, W: [], b: [] };
  for (var l = 0; l < net.W.length; l++) {
    c.W[l] = net.W[l] ? net.W[l].map(function (r) { return r.slice(); }) : null;
    c.b[l] = net.b[l] ? net.b[l].slice() : null;
  }
  return c;
}
/* 在不修改 net 的前提下，复算"更新前"状态的 loss / acc / 逐样本梯度 */
function refPre(net, data) {
  var N = data.X.length, L = net.sizes.length;
  var loss = 0, correct = 0; var accGW = [];
  for (var l = 1; l < L; l++) { accGW[l] = []; for (var j = 0; j < net.sizes[l]; j++) accGW[l][j] = new Array(net.sizes[l - 1]).fill(0); }
  for (var k = 0; k < N; k++) {
    var f = M.forward(net, data.X[k]);
    var p = Math.min(1 - 1e-9, Math.max(1e-9, f.a[L - 1][0])), y = data.Y[k];
    loss += -(y * Math.log(p) + (1 - y) * Math.log(1 - p));
    if (((p >= 0.5) ? 1 : 0) === y) correct++;
    var delta = new Array(L); delta[L - 1] = [p - y];
    for (var l2 = L - 2; l2 >= 1; l2--) {
      var d = new Array(net.sizes[l2]);
      for (var j2 = 0; j2 < net.sizes[l2]; j2++) {
        var s = 0;
        for (var i = 0; i < net.sizes[l2 + 1]; i++) s += net.W[l2 + 1][i][j2] * delta[l2 + 1][i];
        d[j2] = s * net.act.d(f.z[l2][j2], f.a[l2][j2]);
      }
      delta[l2] = d;
    }
    for (var l3 = 1; l3 < L; l3++) for (var j3 = 0; j3 < net.sizes[l3]; j3++) for (var i3 = 0; i3 < net.sizes[l3 - 1]; i3++)
      accGW[l3][j3][i3] += delta[l3][j3] * f.a[l3 - 1][i3];
  }
  return { loss: loss / N, acc: correct / N, accGW: accGW, N: N };
}
/* 训练结束后对"更新后"网络做独立评估（与面板曲线末点同口径） */
function evalNet(net, data) {
  var loss = 0, correct = 0, N = data.X.length;
  for (var k = 0; k < N; k++) {
    var p = Math.min(1 - 1e-9, Math.max(1e-9, M.predict(net, data.X[k])));
    loss += -(data.Y[k] * Math.log(p) + (1 - data.Y[k]) * Math.log(1 - p));
    if (((p >= 0.5) ? 1 : 0) === data.Y[k]) correct++;
  }
  return { loss: loss / N, acc: correct / N };
}
function freshXor() { M.setSeed(20261009); return { data: M.makeDataset('xor', 200), net: M.initNet([2, 8, 8, 1], 'tanh') }; }

console.log('=== A. loss / acc 与"更新前"独立复算一致 ===');
(function () {
  var s = freshXor(), snap = clone(s.net);
  var r = M.trainStep(s.net, s.data, 0.5);
  var ref = refPre(snap, s.data);
  assert('loss 与"更新前"独立 BCE 复算一致', Math.abs(r.loss - ref.loss) < 1e-9,
    'r.loss=' + r.loss.toFixed(6) + ' ref=' + ref.loss.toFixed(6));
  assert('acc 与"更新前"独立统计一致', Math.abs(r.acc - ref.acc) < 1e-12,
    'r.acc=' + r.acc.toFixed(4) + ' ref=' + ref.acc.toFixed(4));
  console.log('     首步: loss=' + r.loss.toFixed(4) + ' acc=' + (r.acc * 100).toFixed(1) + '% gnorm=' + r.gnorm.toFixed(4) + ' N=' + r.N);
})();

console.log('=== B. 面板公式 w后 = w前 - η·g 与实际参数一致 ===');
(function () {
  var s = freshXor(), lr = 0.5;
  var r = M.trainStep(s.net, s.data, lr), maxDev = 0;
  for (var l = 1; l < s.net.sizes.length; l++) for (var j = 0; j < s.net.sizes[l]; j++) for (var i = 0; i < s.net.sizes[l - 1]; i++)
    maxDev = Math.max(maxDev, Math.abs(s.net.W[l][j][i] - (r.prev.W[l][j][i] - lr * r.gW[l][j][i])));
  assert('面板公式 w后=w前-η·g 与实际参数一致(dev<1e-9)', maxDev < 1e-9, 'maxDev=' + maxDev.toExponential(2));
})();

console.log('=== C. gW == 逐样本梯度(更新前)平均（全批量口径）===');
(function () {
  var s = freshXor(), snap = clone(s.net);
  var r = M.trainStep(s.net, s.data, 0.5), ref = refPre(snap, s.data), dev = 0, L = s.net.sizes.length;
  for (var l = 1; l < L; l++) for (var j = 0; j < s.net.sizes[l]; j++) for (var i = 0; i < s.net.sizes[l - 1]; i++)
    dev = Math.max(dev, Math.abs(r.gW[l][j][i] - ref.accGW[l][j][i] / ref.N));
  assert('gW == 逐样本梯度(更新前)平均(全批量口径)', dev < 1e-9, 'dev=' + dev.toExponential(2));
})();

console.log('=== D. 重置可复现 ===');
(function () {
  function f() { return M.trainStep(freshXor().net, freshXor().data, 0.5).loss; }
  assert('重置可复现(首步 loss 两次一致)', Math.abs(f() - f()) < 1e-12);
})();

console.log('=== E. 输出层恒为 sigmoid（与激活函数选择无关）===');
(function () {
  for (var act of ['tanh', 'relu', 'sigmoid']) {
    M.setSeed(20261009);
    var net = M.initNet([2, 8, 8, 1], act);
    var p1 = M.predict(net, [1, 1]), p2 = M.predict(net, [-1, -1]);
    assert('输出层 sigmoid 限制 p∈(0,1) [' + act + ']',
      p1 > 0 && p1 < 1 && p2 > 0 && p2 < 1 && isFinite(p1) && isFinite(p2),
      'p1=' + p1.toFixed(4) + ' p2=' + p2.toFixed(4));
  }
})();

console.log('=== F. 大学习率不收敛 / 小容量学不动（实验卡论断，单种子）===');
(function () {
  function run(cfg, steps) {
    M.setSeed(20261009);
    var d = M.makeDataset(cfg.ds, cfg.ds === 'spiral' ? 160 : 200);
    var n = M.initNet([2].concat(cfg.arch.split(',').map(Number), [1]), cfg.act), r = null;
    for (var i = 0; i < steps; i++) { r = M.trainStep(n, d, cfg.lr); if (!isFinite(r.loss)) break; }
    var ev = evalNet(n, d);
    return { loss: ev.loss, acc: ev.acc, diverged: !isFinite(ev.loss), lastPre: r.loss };
  }
  var base = run({ ds: 'xor', arch: '8,8', act: 'tanh', lr: 0.5 }, 200);
  var big = run({ ds: 'xor', arch: '8,8', act: 'tanh', lr: 20 }, 200);
  var small = run({ ds: 'xor', arch: '2,2', act: 'tanh', lr: 0.5 }, 600);
  var big2 = run({ ds: 'xor', arch: '8,8', act: 'tanh', lr: 0.5 }, 600);
  console.log('     lr=0.5/200  -> 更新后评估 acc=' + (base.acc * 100).toFixed(1) + '% loss=' + base.loss.toFixed(4));
  console.log('     lr=20/200   -> 更新后评估 acc=' + (big.acc * 100).toFixed(1) + '% loss=' + big.loss.toFixed(4) +
              '（trainStep 末步返回的更新前 loss=' + big.lastPre.toFixed(4) + '，两个口径相差一步）');
  console.log('     arch=8,8/600 -> acc=' + (big2.acc * 100).toFixed(1) + '%   arch=2,2/600 -> acc=' + (small.acc * 100).toFixed(1) + '%');
  assert('lr=0.5/200 收敛', base.acc > 0.9);
  assert('lr=20/200 不收敛（更新后评估仍≈随机）', big.diverged || big.acc < 0.6, 'acc=' + (big.acc * 100).toFixed(1) + '%');
  assert('2-2-2-1 明显弱于 8,8,8,1', small.acc < big2.acc - 0.1);
})();

console.log('=== G. "XOR"数据集语义 ===');
(function () {
  M.setSeed(20261009); var d = M.makeDataset('xor', 50), mm = 0;
  for (var k = 0; k < d.X.length; k++) {
    var ex = ((d.X[k][0] * d.X[k][1]) >= 0) ? 1 : 0;
    if (ex !== d.Y[k]) mm++;
  }
  assert('"XOR"=连续 sign(x*y) 异或区域(非4点)', mm === 0, 'mismatch=' + mm);
})();

console.log('=== H. 演示配置抽检（单种子，阈值放宽到 95%）===');
(function () {
  function train(cfg, steps) {
    M.setSeed(20261009);
    var d = M.makeDataset(cfg.ds, cfg.ds === 'spiral' ? 160 : 200);
    var net = M.initNet([2].concat(cfg.arch.split(',').map(Number), [1]), cfg.act);
    for (var i = 0; i < steps; i++) M.trainStep(net, d, cfg.lr);
    return evalNet(net, d);
  }
  var s = train({ ds: 'spiral', arch: '12,12', act: 'tanh', lr: 0.5 }, 3000);
  console.log('     spiral 12,12 tanh lr0.5 3000步 -> acc=' + (s.acc * 100).toFixed(1) + '% loss=' + s.loss.toFixed(4));
  assert('双螺旋 12-12 tanh lr0.5 3000步收敛(>95%)', s.acc > 0.95);
  var x = train({ ds: 'xor', arch: '8,8', act: 'sigmoid', lr: 2.0 }, 1000);
  console.log('     xor 8,8 sigmoid lr2.0 1000步 -> acc=' + (x.acc * 100).toFixed(1) + '% loss=' + x.loss.toFixed(4));
  assert('XOR 8-8 sigmoid lr2.0 1000步收敛(>95%)', x.acc > 0.95);
})();

console.log('\n=== DONE (exit ' + (process.exitCode || 0) + ') ===');
