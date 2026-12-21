/* 生成 V2 优化证据截图：第3步激活函数衔接 + 第9步闭环反馈 */
const path=require('path'),fs=require('fs');
const PP='C:/Users/'+(process.env.USERNAME||'')+'/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';
const E=['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(x=>{try{return fs.existsSync(x)}catch(_){return false}});
const p=require(PP),H=path.join(__dirname,'index.html'),wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
  const b=await p.launch({executablePath:E,headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--allow-file-access-from-files','--disable-gpu']});
  const pg=await b.newPage();
  await pg.setViewport({width:1440,height:1000});
  await pg.goto('file:///'+H.replace(/\\/g,'/'),{waitUntil:'load'});await wait(300);
  await pg.evaluate(()=>{ window.__BP.guideEnter(); });
  // 第4步：走到 all 段展示激活函数衔接（第3步）；先做单步
  await pg.evaluate(()=>{ window.__BP.doStep(true); window.__BP.guideGo(8,'jump'); });
  await wait(150);
  // 第9步：再做一步产生前后对比
  await pg.evaluate(()=>{ var b=document.getElementById('gAct'); if(b&&b.onclick) b.onclick(); });
  await wait(150);
  const card=await pg.$('#guideCard');
  await card.screenshot({path:path.join(__dirname,'_v2_acceptance','v2-step9-闭环反馈.png')});
  console.log('saved v2-step9-闭环反馈.png');
  // 第3步 all 段：激活函数衔接
  await pg.evaluate(()=>{ window.__BP.guideGo(2,'jump'); window.__BP.GD.cmp='all'; window.__BP.guideRender(); });
  await wait(150);
  await card.screenshot({path:path.join(__dirname,'_v2_acceptance','v2-step3-激活函数衔接.png')});
  console.log('saved v2-step3-激活函数衔接.png');
  await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
