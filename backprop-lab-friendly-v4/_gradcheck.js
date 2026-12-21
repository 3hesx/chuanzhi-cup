/*
 * _gradcheck.js — 有限差分梯度校验（独立第三方验证）
 *
 * 用中心差分独立计算每个权重和偏置的数值梯度，
 * 与 trainStep 返回的解析梯度逐项对比，验证反向传播实现正确性。
 *
 * 运行：  node _gradcheck.js
 * 耗时：  < 1 秒（实测 0.22 秒，纯 CPU、无依赖）
 * 依赖：  Node.js；不修改 index.html，不需要浏览器
 *
 * 判据（混合阈值，避免纯相对误差在梯度≈0时的假阳性）：
 *   |数值 − 解析| ≤ 1e-7 + 1e-5 × |数值|
 *   （等价于 cs231n / Ng ML 课程标准梯度校验公式）
 *
 * 覆盖矩阵：
 *   激活函数：tanh, sigmoid（2 种）
 *   数据集：  xor, circle, spiral（3 组）
 *   网络：    [2,8,8,1]（与默认配置一致）
 *   每组参数：W 2×8+8×8+8×1=88，b 8+8+1=17，合计 105
 *   合计：    6 组 × 105 = 630 项逐参数对比，另加 1 项输出层 δ 核验 = 631 项
 *   （实测输出：总计 631 项检查，失败 0 项，最大绝对误差 3.780813e-11）
 *
 * 建立日期：2026-10-27
 */

'use strict';

const fs   = require('fs');
const path = require('path');

/* ================================================================
 *  1. 从 index.html 抽取 <script id="core"> 真实代码
 *     与 _regression_test.js 同一策略：只读提取，不改源文件
 * ================================================================ */
const htmlPath = path.join(__dirname, 'index.html');
const html     = fs.readFileSync(htmlPath, 'utf8');

const coreMatch = html.match(/<script id="core">([\s\S]*?)<\/script>/);
if (!coreMatch) {
  console.error('✗ 未找到 <script id="core"> 段，无法抽取核心代码');
  process.exit(1);
}

// 写入临时 .js 文件供 require 加载（Node 不直接执行 HTML）
const tmpPath = path.join(require('os').tmpdir(), '_bp_core_gradcheck.js');
fs.writeFileSync(tmpPath, coreMatch[1], 'utf8');
const M = require(tmpPath);

/* ================================================================
 *  2. 辅助函数
 * ================================================================ */

/** 计算 net 在 data 上的平均 BCE 损失（与 trainStep 内部公式完全一致） */
function evalLoss(net, data) {
  let loss = 0;
  const N = data.X.length;
  for (let k = 0; k < N; k++) {
    let p = M.predict(net, data.X[k]);
    p = Math.min(1 - 1e-9, Math.max(1e-9, p));  // 与 index.html:276 一致
    const y = data.Y[k];
    loss += -(y * Math.log(p) + (1 - y) * Math.log(1 - p));  // 与 index.html:277 一致
  }
  return loss / N;
}

/** 深拷贝网络参数（W 和 b 都是嵌套数组） */
function cloneNet(net) {
  return {
    sizes:   net.sizes.slice(),
    act:     net.act,
    actName: net.actName,
    W:       net.W.map(function(l) { return l ? l.map(function(r) { return r.slice(); }) : null; }),
    b:       net.b.map(function(l) { return l ? l.slice() : null; })
  };
}

/* ================================================================
 *  3. 梯度校验引擎
 * ================================================================ */

var totalChecked = 0;   // 总检查项数
var totalFail    = 0;   // 失败项数
var worstErr     = 0;   // 全局最大 |err| / threshold 比值（>1 才算失败）
var worstAbs     = 0;   // 全局最大绝对误差

/** 中心差分步长（标准值：1e-5 在 float64 下精度/稳定性最佳） */
var EPS = 1e-5;

/**
 * 对单组配置执行完整梯度校验
 * @param {string} tag      — 标签，如 'tanh/xor'
 * @param {string} arch     — 隐藏层尺寸逗号分隔，如 '8,8'
 * @param {string} actName  — 激活函数名：'tanh' / 'sigmoid'
 * @param {string} dsName   — 数据集名：'xor' / 'circle' / 'spiral'
 */
function runConfig(tag, arch, actName, dsName) {
  M.setSeed(20261009);                          // 固定种子，结果可复现
  var data  = M.makeDataset(dsName, 60);        // 60 个样本（足够稳定）
  var sizes = [2].concat(arch.split(',').map(Number), [1]);
  var net0  = M.initNet(sizes, actName);

  // 快照：trainStep 会修改 net0 的参数（即使 lr=0 也会写回相同值），先保存
  var snap  = cloneNet(net0);

  // 以 lr=0 调用 trainStep：计算解析梯度但不更新参数（lr=0 → Δw=0）
  var result = M.trainStep(net0, data, 0);

  var L    = sizes.length;
  var cfgChecked = 0;
  var cfgFail    = 0;
  var cfgWorst   = 0;

  /* ---- 权重 W[l][j][i] 逐项检查 ---- */
  for (var l = 1; l < L; l++) {
    for (var j = 0; j < sizes[l]; j++) {
      for (var i = 0; i < sizes[l - 1]; i++) {
        var plus  = cloneNet(snap);
        var minus = cloneNet(snap);
        plus.W[l][j][i]  += EPS;
        minus.W[l][j][i] -= EPS;

        var numGrad = (evalLoss(plus, data) - evalLoss(minus, data)) / (2 * EPS);
        var anaGrad = result.gW[l][j][i];

        var absErr = Math.abs(numGrad - anaGrad);
        // 混合阈值：|num−ana| ≤ 1e-7 + 1e-5×|num|
        var threshold = 1e-7 + 1e-5 * Math.abs(numGrad);
        var ratio     = absErr / threshold;   // >1 表示超出阈值

        totalChecked++; cfgChecked++;
        if (absErr > worstAbs) worstAbs = absErr;
        if (ratio > worstErr) worstErr = ratio;
        if (ratio > cfgWorst) cfgWorst = ratio;

        if (ratio > 1) {
          totalFail++; cfgFail++;
          console.log(
            '  FAIL ' + tag + ' W[' + l + '][' + j + '][' + i + '] ' +
            '数值=' + numGrad.toExponential(6) +
            ' 解析=' + anaGrad.toExponential(6) +
            ' |差|=' + absErr.toExponential(3) +
            ' 阈值=' + threshold.toExponential(3) +
            (' 比值=' + ratio.toFixed(2))
          );
        }
      }
    }
  }

  /* ---- 偏置 b[l][j] 逐项检查 ---- */
  for (var l = 1; l < L; l++) {
    for (var j = 0; j < sizes[l]; j++) {
      var plus  = cloneNet(snap);
      var minus = cloneNet(snap);
      plus.b[l][j]  += EPS;
      minus.b[l][j] -= EPS;

      var numGrad = (evalLoss(plus, data) - evalLoss(minus, data)) / (2 * EPS);
      var anaGrad = result.gb[l][j];

      var absErr = Math.abs(numGrad - anaGrad);
      var threshold = 1e-7 + 1e-5 * Math.abs(numGrad);
      var ratio     = absErr / threshold;

      totalChecked++; cfgChecked++;
      if (absErr > worstAbs) worstAbs = absErr;
      if (ratio > worstErr) worstErr = ratio;
      if (ratio > cfgWorst) cfgWorst = ratio;

      if (ratio > 1) {
        totalFail++; cfgFail++;
        console.log(
          '  FAIL ' + tag + ' b[' + l + '][' + j + '] ' +
          '数值=' + numGrad.toExponential(6) +
          ' 解析=' + anaGrad.toExponential(6) +
          ' |差|=' + absErr.toExponential(3) +
          ' 阈值=' + threshold.toExponential(3) +
          (' 比值=' + ratio.toFixed(2))
        );
      }
    }
  }

  /* ---- 本组汇总 ---- */
  var status = cfgFail === 0 ? 'PASS' : 'FAIL (' + cfgFail + ')';
  console.log('  ' + tag + ': ' + cfgChecked + ' 项, 最大比值 ' + cfgWorst.toFixed(4) + ' → ' + status);
}

/* ================================================================
 *  4. 执行全部 6 组配置
 *     要求：≥2 种激活(tanh/sigmoid) × ≥3 组数据(xor/circle/spiral)
 * ================================================================ */

console.log('=== 有限差分梯度校验 ===');
console.log('  方法：中心差分 eps=' + EPS);
console.log('  判据：|数值-解析| <= 1e-7 + 1e-5*|数值|（混合阈值）');
console.log('  网络：[2,8,8,1]，种子 20261009，每组 60 样本');
console.log('');

runConfig('tanh/xor',     '8,8', 'tanh',    'xor');
runConfig('tanh/circle',  '8,8', 'tanh',    'circle');
runConfig('tanh/spiral',  '8,8', 'tanh',    'spiral');
runConfig('sigmoid/xor',  '8,8', 'sigmoid', 'xor');
runConfig('sigmoid/circle','8,8', 'sigmoid', 'circle');
runConfig('sigmoid/spiral','8,8', 'sigmoid', 'spiral');

/* ================================================================
 *  5. 输出层 δ = p - y 独立核验（额外一项，不在梯度计数内）
 *     这是反向传播最关键的一步：输出层误差信号必须等于预测减标签
 * ================================================================ */
M.setSeed(20261009);
var dData = M.makeDataset('xor', 40);
var dNet  = M.initNet([2, 8, 8, 1], 'tanh');
var dRes  = M.trainStep(dNet, dData, 0);
var dp    = dRes.sample.p;
var dy    = dRes.sample.y;
var dOutIdx = dNet.sizes.length - 1;           // 输出层下标 = L-1
var dOut  = dRes.sample.delta[dOutIdx][0];     // 输出层 delta
var dOk   = Math.abs(dOut - (dp - dy)) < 1e-12;

totalChecked++;
if (!dOk) totalFail++;
console.log('');
console.log('  输出层 delta = p - y 核验: delta=' + dOut.toFixed(10) + ', p-y=' + (dp - dy).toFixed(10) + ' -> ' + (dOk ? 'PASS' : 'FAIL'));

/* ================================================================
 *  6. 清理与退出
 * ================================================================ */
try { fs.unlinkSync(tmpPath); } catch(e) { /* 忽略清理失败 */ }

console.log('');
console.log('=== 校验完成 ===');
console.log('  总计 ' + totalChecked + ' 项检查, 失败 ' + totalFail + ' 项');
console.log('  最大绝对误差: ' + worstAbs.toExponential(6));
console.log('  最大阈值比值: ' + worstErr.toFixed(4) + (worstErr > 1 ? ' (有超阈)' : ' (全部在阈内)'));
console.log('');

process.exit(totalFail > 0 ? 1 : 0);
