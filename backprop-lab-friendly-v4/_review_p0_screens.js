/* 只读产品审查：真实浏览器打开 V2 的 file://，逐步截图 + 收集首屏信息
   只写审查产物到 _product_review_20261218/，不改 index.html */
const path = require('path'), fs = require('fs');
const PP = '{{TOOLS}}/binaries/node/workspace/node_modules/puppeteer-core';
const EDGES = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe'];
const E = EDGES.find(x=>{ try{return fs.existsSync(x)}catch(_){return false} });
const puppeteer = require(PP);
const H = path.join(__dirname,'index.html');
const OUT = path.join(__dirname,'_product_review_20261218');
if(!fs.existsSync(OUT)) fs.mkdirSync(OUT, {recursive:true});
const wait = ms => new Promise(r=>setTimeout(r,ms));
(async () => {
  const browser = await puppeteer.launch({executablePath:E, headless:true,
    args:['--no-sandbox','--disable-dev-shm-usage','--allow-file-access-from-files','--disable-gpu']});
  const page = await browser.newPage();
  const errs=[]; page.on('console',m=>{ if(m.type()==='error') errs.push(m.text()); }); page.on('pageerror',e=>errs.push('pageerror: '+e.message));
  await page.setViewport({width:1440, height:960});
  await page.goto('file:///'+H.replace(/\\/g,'/'), {waitUntil:'load'}); await wait(500);
  await page.screenshot({path:path.join(OUT,'pc-00-landing.png')});

  const audit = {};
  // 页面结构概览
  audit.structure = await page.evaluate(() => {
    const vis = el => { if(!el) return false; const r=el.getBoundingClientRect(); const cs=getComputedStyle(el); return r.width>0&&r.height>0&&cs.display!=='none'&&cs.visibility!=='hidden'; };
    const cnt = sel => [...document.querySelectorAll(sel)].filter(vis).length;
    return {
      title: document.title,
      buttons: [...document.querySelectorAll('button')].filter(vis).map(b=>b.textContent.trim().replace(/\s+/g,' ')).slice(0,60),
      visibleButtons: cnt('button'),
      canvasCount: document.querySelectorAll('canvas').length,
      inputs: [...document.querySelectorAll('input,select,textarea')].filter(vis).length,
      bodyTextLen: document.body.innerText.length,
      hasLanding: document.body.innerText.indexOf('新手引导')>=0,
    };
  });

  // 进入 14 步引导，逐屏截图（每步首屏）
  await page.evaluate(() => { window.__BP.guideEnter(); }); await wait(300);
  const steps=[];
  for(let i=0;i<14;i++){
    await page.evaluate(n => { window.__BP.guideGo(n,'jump'); }, i); await wait(160);
    const meta = await page.evaluate(() => {
      const s=window.__BP.GUIDE_STEPS[window.__BP.GD.step];
      const card=document.getElementById('guideCard');
      const r=card?card.getBoundingClientRect():null;
      return {title:document.getElementById('gTitle').textContent, badge:document.getElementById('gBadge').textContent,
              cardH: r?Math.round(r.height):0, winH: window.innerHeight,
              bodyLen: (document.getElementById('gBody')?.innerText||'').length,
              cardScrollH: card?card.scrollHeight:0};
    });
    steps.push({step:i+1, ...meta});
    await page.screenshot({path:path.join(OUT,`pc-step-${String(i+1).padStart(2,'0')}.png`)});
    // 第 3、4、5、6、8 步还有分段，点开各段收集总高度
    const stages = await page.evaluate(() => {
      const pairs=[['3',[['weigh','.gstage[data-stage]']]],['4',[['B','.glsstage'],['C','.glsstage'],['D','.glsstage']]],['5',[['B','.gbpstage'],['C','.gbpstage'],['D','.gbpstage']]],['6',[['B','.gbp2stage'],['C','.gbp2stage'],['D','.gbp2stage']]],['8',[['B','.gs8stage'],['C','.gs8stage'],['D','.gs8stage']]]];
      return pairs.map(p=>({step:p[0], sel:p[1].map(x=>x[0])}));
    });
    // 第 4/5/6/8 步截图第二段（手工触发按钮）
    if([4,5,6,8].includes(i+1)){
      const cls = i+1===4?'glsstage':(i+1===5?'gbpstage':(i+1===6?'gbp2stage':'gs8stage'));
      await page.evaluate((c)=>{ const b=document.querySelector('.'+c); if(b) b.click(); }, cls); await wait(160);
      await page.screenshot({path:path.join(OUT,`pc-step-${String(i+1).padStart(2,'0')}-seg2.png`)});
    }
  }
  audit.steps = steps;

  // 手机视口截图（首屏 + 第4步 + 第5步第三段）
  await page.setViewport({width:390, height:844});
  await page.evaluate(()=>window.__BP.guideGo(0,'jump')); await wait(200);
  await page.screenshot({path:path.join(OUT,'mobile-step-01.png')});
  await page.evaluate(()=>window.__BP.guideGo(3,'jump')); await wait(200);
  await page.screenshot({path:path.join(OUT,'mobile-step-04.png')});
  await page.evaluate(()=>{ window.__BP.guideGo(4,'jump'); window.__BP.GD.bp1='C'; window.__BP.guideRender(); }); await wait(200);
  await page.screenshot({path:path.join(OUT,'mobile-step-05C.png'), fullPage:false});
  audit.mobileOverflow5C = await page.evaluate(()=>document.documentElement.scrollWidth - document.documentElement.clientWidth);

  audit.errors = errs;
  fs.writeFileSync(path.join(OUT,'audit.json'), JSON.stringify(audit,null,2));
  console.log(JSON.stringify({stepCount:steps.length, steps:steps.map(s=>({step:s.step,title:s.title,cardH:s.cardH,bodyLen:s.bodyLen,cardScrollH:s.cardScrollH})), errors:errs.length, mobileOverflow5C:audit.mobileOverflow5C, buttonsTop:audit.structure.buttons.slice(0,20)},null,1));
  await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
