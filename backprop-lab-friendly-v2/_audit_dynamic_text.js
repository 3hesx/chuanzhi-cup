/* 验证第4/5步动态文案：构造"答对"样本，确认不再出现"对不上/错题"矛盾 */
const path=require('path'),fs=require('fs');
const PP='C:/Users/'+(process.env.USERNAME||'')+'/.workbuddy/binaries/node/workspace/node_modules/puppeteer-core';
const E=['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(x=>{try{return fs.existsSync(x)}catch(_){return false}});
const p=require(PP),H=path.join(__dirname,'index.html'),wait=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
  const b=await p.launch({executablePath:E,headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--allow-file-access-from-files','--disable-gpu']});
  const pg=await b.newPage();
  await pg.goto('file:///'+H.replace(/\\/g,'/'),{waitUntil:'load'});await wait(300);
  const info=await pg.evaluate(()=>{
    window.__BP.guideEnter();
    var guard=0,sm=null;
    while(guard++<30){ window.__BP.doStep(true); sm=window.__BP.S.last&&window.__BP.S.last.sample; if(sm&&(sm.p>=0.5)===(sm.y===1)) break; }
    window.__BP.guideGo(3,'jump');var s4=document.getElementById('gBody').textContent;
    window.__BP.guideGo(4,'jump');var s5=document.getElementById('gBody').textContent;
    return {p:sm?sm.p:null,y:sm?sm.y:null,correct:sm?(sm.p>=0.5)===(sm.y===1):null,
      s4_contradiction:s4.indexOf('这次对不上')>=0,
      s4_pickedRight:s4.indexOf('碰巧对上了')>=0,
      s5_wrongLabel:s5.indexOf('这道题 AI 答错了')>=0,
      s5_neutral:s5.indexOf('那道题')>=0 || s5.indexOf('那道题')>=0};
  });
  console.log('样本:',JSON.stringify({p:info.p,y:info.y,correct:info.correct}));
  console.log('第4步仍错误显示"对不上"(期望false):',info.s4_contradiction);
  console.log('第4步正确显示"碰巧对上了"(期望true):',info.s4_pickedRight);
  console.log('第5步误标"答错了"(期望false):',info.s5_wrongLabel);
  await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
