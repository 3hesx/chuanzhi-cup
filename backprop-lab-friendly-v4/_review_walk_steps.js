/* 只看不改：模拟第一次接触反向传播的人走完 14 步的关键交互，记录每步的手感问题 */
const path=require('path'),fs=require('fs');
const PP='{{TOOLS}}/binaries/node/workspace/node_modules/puppeteer-core';
const E=['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(x=>{try{return fs.existsSync(x)}catch(_){return false}});
const p=require(PP),H=path.join(__dirname,'index.html'),wait=ms=>new Promise(r=>setTimeout(r,ms));
const OUT=path.join(__dirname,'_product_review_20261218');
(async()=>{
  const b=await p.launch({executablePath:E,headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--allow-file-access-from-files','--disable-gpu']});
  const pg=await b.newPage(); await pg.setViewport({width:1440,height:960});
  await pg.goto('file:///'+H.replace(/\\/g,'/'),{waitUntil:'load'}); await wait(400);
  const notes=[];
  const ev = fn => pg.evaluate(fn);

  // ---- 隐藏层：第4步各段要点一次，看是否顺畅 ----
  await ev(()=>window.__BP.guideEnter()); await wait(200);
  // 点第1步的"我明白了"按钮 -> 第2步
  await ev(()=>{ const b=document.getElementById('gAct'); b&&b.onclick&&b.onclick(); }); await wait(100);
  const step1Act = await ev(()=>document.getElementById('gBtnWrap')?.textContent||'');
  // 第2步：选错再揭晓
  await ev(()=>{ const o=document.querySelectorAll('.gopt'); o[0]&&o[0].click(); }); await wait(80);
  await ev(()=>{ const a=document.getElementById('gAct'); a&&a.onclick&&a.onclick(); }); await wait(120);
  const step2 = await ev(()=>({text:document.getElementById('gBody').innerText.replace(/\s+/g,' ').slice(0,300)}));
  notes.push({step:2, ...step2});

  // 第3步：逐个点 4 个小实验，记下每次行为（是否自动推进?是否要手动点）
  await ev(()=>{ const n=document.getElementById('gNext'); n&&n.onclick&&n.onclick(); }); await wait(150);
  const s3flow=[];
  for(let k=0;k<4;k++){
    s3flow.push(await ev(()=>{
      const card=document.getElementById('guideCard');
      const b=card.querySelector('.gstage,.gbpstage')||card.querySelector('button[data-stage]');
      return {stage:document.querySelector('.gstagebar')?.textContent||'', btns:[...card.querySelectorAll('.gbody button')].map(b=>b.textContent.trim().slice(0,20)), h:card.getBoundingClientRect().height};
    }));
    // 点第一个分段按钮
    await ev(()=>{ const b=document.querySelector('.gbody button[data-stage], .gbody button[data-bpstage]'); if(b) b.click(); }); await wait(150);
  }
  notes.push({step3:s3flow});

  // 关键手感检查：第3步 小实验完成后是否自动进第4段？
  const afterStage = await ev(()=>({stagebar: document.querySelector('.gstagebar')?.textContent, title: document.getElementById('gTitle').textContent, hasBack: !!document.querySelector('.gback')}));
  notes.push({afterStage});

  // ---- 第8步：点单步后是否能看到"改之前/改之后" ----
  await ev(()=>window.__BP.guideGo(7,'jump')); await wait(150);
  const s8before = await ev(()=>({body:document.querySelector('#gBody').innerText.replace(/\s+/g,' ').slice(0,160)}));
  await ev(()=>{ const a=document.getElementById('gAct'); a&&a.onclick&&a.onclick(); }); await wait(400);
  const s8after = await ev(()=>({body:document.querySelector('#gBody').innerText.replace(/\s+/g,' ').slice(0,200), step:window.__BP.S.step}));
  notes.push({step8:{before:s8before, after:s8after}});

  // ---- 第11步：看"先猜再跑"，跑完是否立即正确高亮、是否有假失败 ----
  await ev(()=>window.__BP.guideGo(10,'jump')); await wait(150);
  await ev(()=>{ const o=document.querySelectorAll('.gopt'); o[1]&&o[1].click(); }); await wait(80);
  const preRun = await ev(()=>({opts:[...document.querySelectorAll('.gopt')].map(x=>x.className), hasRunBtn: !!document.getElementById('gAct')}));
  await ev(()=>{ const a=document.getElementById('gAct'); a&&a.onclick&&a.onclick(); }); await wait(400);
  const postRun = await ev(()=>({opts:[...document.querySelectorAll('.gopt')].map(x=>x.className), hasRevealBtn: !!document.querySelector('.lr-reveal'), correctShown: document.body.innerText.indexOf('答案揭晓')>=0}));
  notes.push({step11:{preRun, postRun}});
  // 点"揭晓结论"
  await ev(()=>{ const b=document.querySelector('.lr-reveal'); b&&b.click(); }); await wait(200);
  await pg.screenshot({path:path.join(OUT,'pc-step-11-after-reveal.png')});

  // ---- 第12步：选正确项后下一步是否解锁 ----
  await ev(()=>window.__BP.guideGo(11,'jump')); await wait(150);
  await ev(()=>{ const o=document.querySelectorAll('.gopt'); o[1]&&o[1].click(); }); await wait(120);
  const s12 = await ev(()=>({pick:document.querySelector('.gpick')?.innerText.replace(/\s+/g,' ').slice(0,200), act:document.getElementById('gAct')?.textContent}));
  notes.push({step12:s12});

  // ---- 第14步：跳过一题，看能否走完 ----
  await ev(()=>window.__BP.guideGo(13,'jump')); await wait(150);
  await ev(()=>{ const b=document.querySelector('.gopennext'); b&&b.click(); }); await wait(120);
  const s14a = await ev(()=>({qi: window.__BP.GD.openIdx, body:document.getElementById('gBody').innerText.replace(/\s+/g,' ').slice(0,120)}));
  notes.push({step14_skip:s14a});

  // ---- 自由实验：滑块/单步/重置/视图 是否直观 ----
  await ev(()=>window.__BP.guideExit()); await wait(150);
  await ev(()=>window.__BP.guideEnter()); await ev(()=>window.__BP.guideExit()); await wait(200);
  const free = await ev(()=>({view: document.getElementById('view')?.value, lr: document.getElementById('lr')?.value, step: window.__BP.S.step, visibleControls:[...document.querySelectorAll('#panel button, #panel input, #panel select')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0}).map(e=>e.id||e.textContent.trim().slice(0,12)).slice(0,20)}));
  notes.push({free});

  fs.writeFileSync(path.join(OUT,'walk_notes.json'), JSON.stringify(notes,null,2));
  console.log(JSON.stringify(notes,null,1).slice(0,4000));
  await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
