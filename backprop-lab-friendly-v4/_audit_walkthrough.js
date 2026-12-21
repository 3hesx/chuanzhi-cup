/* 第三阶段专家启发式审查走查（只读，不改产品）
   以初学者视角走查 14 步，收集：每步标题/阶段、check 条件、操作按钮、正文摘要。
   并验证：第11步硬编码数值与真实实验是否一致、REFLECTS 语病、导航完整性。
   运行：node _audit_walkthrough.js */
const path = require('path');
const fs = require('fs');
const PP = 'C:/Users/' + (process.env.USERNAME || '') + '/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';
const EDGES = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe'
];
const puppeteer = require(PP);
const HTML = path.join(__dirname, 'index.html');
const EDGE = EDGES.find(e => { try { return fs.existsSync(e); } catch (_) { return false; } });
const wait = ms => new Promise(r => setTimeout(r, ms));

function stripTags(s){ return (s||'').replace(/<[^>]*>/g,'').replace(/\s+/g,' ').trim(); }

(async () => {
  if (!EDGE) { console.log('SKIP: no Edge'); process.exit(2); }
  const browser = await puppeteer.launch({
    executablePath: EDGE, headless: true,
    args: ['--no-sandbox','--disable-dev-shm-usage','--allow-file-access-from-files','--disable-gpu']
  });
  const page = await browser.newPage();
  const errs = [];
  page.on('console', m => { if (m.type()==='error') errs.push(m.text()); });
  page.on('pageerror', e => errs.push('pageerror: '+e.message));
  await page.setViewport({ width: 1440, height: 1000 });
  await page.goto('file:///' + HTML.replace(/\\/g,'/'), { waitUntil: 'load' });
  await wait(400);

  // 进入引导
  await page.evaluate(() => window.__BP.guideEnter());
  await wait(200);

  // 逐跳 14 步，收集标题、阶段、按钮、正文纯文本、check 结果
  const steps = [];
  for (let i = 0; i < 14; i++) {
    await page.evaluate(n => { window.__BP.guideGo(n, 'jump'); }, i);
    await wait(120);
    const rec = await page.evaluate(() => {
      var s = window.__BP.GUIDE_STEPS[window.__BP.GD.step];
      var gBody = document.getElementById('gBody');
      var title = document.getElementById('gTitle').textContent;
      var badge = document.getElementById('gBadge').textContent;
      var bodyText = (gBody ? gBody.innerText : '').replace(/\s+/g,' ').trim();
      var buttons = [...gBody.querySelectorAll('button')].map(b=>b.textContent.trim()).filter(Boolean);
      var chk = false; try{ chk = s.check(); }catch(e){}
      return { step: window.__BP.GD.step, title, badge, phase: s.phase,
               act: s.act, check: chk, buttons, bodyLen: bodyText.length,
               bodyHead: bodyText.slice(0, 160) };
    });
    steps.push(rec);
    console.log('STEP ' + (i+1) + ' | ' + rec.phase + ' | check=' + rec.check + ' | act=' + rec.act);
    console.log('   title: ' + rec.title);
    console.log('   buttons: ' + JSON.stringify(rec.buttons.slice(0,8)));
  }

  // 验证第11步硬编码数值：先做一次真实 lr 实验
  await page.evaluate(() => {
    window.__BP.guideGo(10, 'jump');
    window.__BP.GD.chosen = 1;
    // 触发 actFn：跑三次实验
    var btn = document.getElementById('gAct'); if (btn && btn.onclick) btn.onclick();
  });
  await wait(300);
  const lrData = await page.evaluate(() => {
    var r = window.__BP.GD.lrResults || [];
    return r.map(x => ({ lr:x.lr, loss0:x.loss0, loss1:x.loss1, acc1:x.acc1, flips:x.flips, diverged:x.diverged }));
  });
  console.log('\n=== 第11步真实实验数值 ===');
  console.log(JSON.stringify(lrData, null, 1));

  // 收集所有含"实验里那组损失从"的硬编码文案
  const hardcode = await page.evaluate(() => {
    var out=[];
    var S=window.__BP.GUIDE_STEPS;
    function scan(obj, path){
      if(typeof obj==='string'){ if(/损失从\s*[\d.]+\s*涨到\s*[\d.]+/.test(obj)) out.push({path,text:obj}); }
      else if(obj && typeof obj==='object'){ for(var k in obj){ if(k==='body'||k==='data'||k==='observe'||typeof obj[k]==='function') continue; scan(obj[k], path+'.'+k); } }
    }
    return out;
  });
  console.log('\n=== 硬编码数值文案扫描 ===');
  console.log(JSON.stringify(hardcode, null, 1).slice(0,1200));

  // 语病扫描：depends on
  const mixed = await page.evaluate(() => {
    var html = document.documentElement.innerHTML;
    return { hasDependsOn: html.indexOf('depends on')>=0 };
  });
  console.log('\n=== 中英混杂扫描 ===');
  console.log(JSON.stringify(mixed));

  console.log('\n=== console errors ===');
  console.log(errs.length ? errs.join('\n') : '(none)');

  await browser.close();
  // 输出结构化数据供报告引用
  fs.writeFileSync(path.join(__dirname,'_audit_walkthrough_data.json'), JSON.stringify({steps, lrData, hardcode, mixed, errs}, null, 2));
  console.log('\nWROTE _audit_walkthrough_data.json');
})().catch(e => { console.error(e); process.exit(1); });
