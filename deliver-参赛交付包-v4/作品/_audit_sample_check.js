/* 审查：验证第4/5步"那道错题"文案是否与真实样本一致 */
const path = require('path'), fs = require('fs');
const PP = 'C:/Users/' + (process.env.USERNAME||'') + '/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';
const EDGES = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe'];
const E = EDGES.find(x=>{ try{return fs.existsSync(x)}catch(_){return false} });
const p = require(PP);
const H = path.join(__dirname,'index.html');
const wait = ms => new Promise(r=>setTimeout(r,ms));
(async()=>{
  const b = await p.launch({executablePath:E,headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--allow-file-access-from-files','--disable-gpu']});
  const pg = await b.newPage();
  await pg.goto('file:///'+H.replace(/\\/g,'/'),{waitUntil:'load'}); await wait(300);
  await pg.evaluate(()=>{ window.__BP.guideEnter(); window.__BP.guideGo(2,'jump'); }); await wait(100);
  await pg.evaluate(()=>{ var b=document.getElementById('gAct'); if(b&&b.onclick) b.onclick(); }); await wait(300);
  const r1 = await pg.evaluate(()=>{
    var sm = window.__BP.S.last && window.__BP.S.last.sample;
    return sm ? {p:sm.p, y:sm.y, pred:sm.p>=0.5?1:0, correct:(sm.p>=0.5)===(sm.y===1), step:window.__BP.S.step} : null;
  });
  console.log('=== 第3步单步后真实样本（默认种子 20261009）===');
  console.log(JSON.stringify(r1));
  const seq = await pg.evaluate(()=>{
    var out=[];
    for(var i=0;i<5;i++){
      window.__BP.doStep(true);
      var sm=window.__BP.S.last&&window.__BP.S.last.sample;
      if(sm) out.push({p:+sm.p.toFixed(4), y:sm.y, pred:sm.p>=0.5?1:0, correct:(sm.p>=0.5)===(sm.y===1)});
    }
    return out;
  });
  console.log('=== 连续单步5次 ===');
  console.log(JSON.stringify(seq,null,1));
  await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
