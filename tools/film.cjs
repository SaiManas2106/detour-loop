// From the repo root run node tools/film.cjs. Requires Playwright for Node,
// Chromium and ffmpeg on PATH, or Python imageio-ffmpeg. Set CHROME_PATH
// and FFMPEG to override the executables. No cloud requests or real reviews.
'use strict';
const {chromium}=require('playwright');
const {execFileSync,spawn}=require('node:child_process');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const assert=require('node:assert/strict');
const python=process.env.PYTHON||'python';
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'detour-film-'));
const output=path.resolve('artifacts','Detour-Loop.mp4');
const trace=require('../data/sprite-trace.json'), study=require('../data/live.json');
const mark=fs.readFileSync('web/mark.svg').toString('base64');
const modes=['connected','cached','idle'];
const counts=modes.map(mode=>trace.filter(d=>d.connector===mode).length);
const scores=['id_only','id_alias','pinecone_top2_union'].map(k=>study.methods[k].tp);
assert.deepEqual(counts,[11,3,6]);
assert.deepEqual([trace.length,study.total,study.expected,...scores],[20,22,12,6,10,10]);
console.log('Private film captures',temp);
let ffmpeg=process.env.FFMPEG;
if(!ffmpeg){
  try {ffmpeg=execFileSync(python,['-c','import imageio_ffmpeg as ff;print(ff.get_ffmpeg_exe())'],{encoding:'utf8',stdio:['ignore','pipe','ignore'],windowsHide:true}).trim()}
  catch {ffmpeg='ffmpeg'}
}
const server=spawn(python,['-B','app.py','--port','0','--state',path.join(temp,'film.sqlite')],
    {windowsHide:true,env:{...process.env,DETOUR_PINECONE:''}});
const base=new Promise((resolve,reject)=>{
  server.once('error',reject);server.once('exit',()=>reject(Error('Local server stopped')));
  server.stdout.once('data',v=>resolve(String(v).trim().split(' ').pop()));
});
const style=`
*{box-sizing:border-box}
body{margin:0;width:1920px;height:1080px;overflow:hidden;background:#f5f6f4;color:#10283a;font:32px 'Segoe UI',sans-serif}
header,footer,.row,.logo,.meta,.dash,.entry{display:flex;align-items:center}
header,footer{margin:0 82px;justify-content:space-between}
header{height:142px;border-bottom:2px solid #c6d1d2}
.logo{font-size:54px;font-weight:720;letter-spacing:-2.3px;gap:21px}
.logo img{width:63px;height:63px}
.meta,.label,.tag,.small{font:700 25px Consolas,monospace;text-transform:uppercase;letter-spacing:2.1px}
.meta{gap:26px;color:#516675}
.meta b{background:#10283a;padding:15px 20px;color:white;border-radius:12px}
.row{margin:0 82px;height:820px;justify-content:space-between;gap:44px}
.story{width:635px;flex-shrink:0}
.label{color:#ac3617;margin:0 0 33px}
h1{font-size:73px;line-height:1.04;font-weight:740;letter-spacing:-3.3px;margin:0 0 32px;text-wrap:balance}
p{font-size:37px;line-height:1.32;margin:0;color:#415969;text-wrap:pretty;max-width:605px}
.stage{width:1077px;display:grid;place-items:center;gap:21px}
.stage img{max-width:1077px;max-height:688px;object-fit:contain;display:block;border-radius:14px;box-shadow:0 18px 33px #142b3b0d}
.stage img.white{padding:42px;background:#fff;border:2px solid #d5dfdf}
.tag{font-size:22px;color:#526977;letter-spacing:1.7px}
footer{height:110px;border-top:2px solid #c6d1d2;font-size:26px;color:#4b6170}
footer strong{color:#10283a}
.proof{display:grid;gap:30px;width:100%;padding:48px 52px;background:#10283a;color:white;border-radius:26px}
.proof h2{font-size:42px;letter-spacing:-1.6px;margin:0 0 7px}
.dash{gap:43px;border-top:2px solid #315164;padding-top:29px;font-size:28px;color:#d5e0e9}
.entry{font-size:30px;justify-content:space-between}
.entry b{font-variant-numeric:tabular-nums}
.cells{display:flex;gap:14px;align-items:center}
.cells i{display:block;width:132px;height:31px;border-radius:6px;box-shadow:inset 0 0 0 2px #628092}
.dash i{display:inline-block;width:21px;height:21px;margin-right:10px;border-radius:5px}
.cells .connected,.dash .connected{background:#86e2d0;box-shadow:none}
.cells .cached,.dash .cached{background:#ff9972;box-shadow:none}
.cells .idle,.dash .idle{background:#607888;box-shadow:none}
.bar{display:grid;gap:14px}
.bar .cells i{width:68px;height:42px}
.proof .small{color:#b4cad8;letter-spacing:1px;font-size:23px}
`;
function traces(){
  const stations={'maverick':'Maverick',assembly:'Assembly','quincy-adams':'Quincy Adams',wonderland:'Wonderland',chinatown:'Chinatown'};
  const rows=Object.entries(stations).map(([id,name])=>{
    const records=trace.filter(r=>r.station===id);
    assert.equal(records.length,4);
    return `<div class="entry">${name}<span class="cells">${records.map(r=>`<i class="${r.connector}"></i>`).join('')}</span></div>`;
  }).join('');
  return `<div class="proof"><h2>20 observations across five watches</h2>${rows}
     <div class="dash"><span><i class="connected"></i>11 live searches</span><span><i class="cached"></i>3 cached</span><span><i class="idle"></i>6 idle</span></div></div>`;
}
function scorecard(){
  const bars=['Lift number','Number + place names','Same rules + Pinecone top two'].map((method,i)=>
    `<div class="bar"><div class="entry">${method}<b>${scores[i]} / 12</b></div><div class="cells">${Array.from({length:12},(_,k)=>`<i class="${k<scores[i]?'connected':''}"></i>`).join('')}</div></div>`).join('');
  return `<div class="proof"><h2>Relevant draft lines found</h2>${bars}<div class="dash">22 synthetic lines · 12 relevant · 10 controls</div></div>`;
}
async function film(){
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  const records=[];
  try{
    const desk=await browser.newPage({viewport:{width:1160,height:1550},deviceScaleFactor:2,reducedMotion:'reduce'});
    const card=await browser.newPage({viewport:{width:1920,height:1080}});
    const errors=[];
    for(const page of [desk,card])page.on('pageerror',error=>errors.push(String(error)));
    const origin=await base;
    await desk.route('**/*',route=>route.request().url().startsWith(origin+'/')?route.continue():route.abort());
    await desk.goto(origin+'/');
    const ready=async()=>{
      await desk.waitForSelector('#workspace[aria-busy=false]',{timeout:10000});
      assert.equal(await desk.innerText('#mode'),'Local review');
      await desk.mouse.move(0,0);
    };
    await ready();
    const clip=async(first,last=first,white=false)=>{
      const a=await desk.locator(first).boundingBox(),b=await desk.locator(last).boundingBox();
      const data=await desk.screenshot({clip:{x:a.x,y:a.y,width:a.width,height:b.y+b.height-a.y}});
      return `<img class="${white?'white':''}" src="data:image/png;base64,${data.toString('base64')}">`;
    };
    let scene=0;
    const shot=async(duration,label,title,text,visual,tag,repeat=false)=>{
      if(!repeat)scene++;
      const n=scene, num=String(n).padStart(2,'0');
      const kind=n<9?'Local desk replay':'Private test results';
      await card.setContent(`<!doctype html><meta charset="utf-8"><style>${style}</style>
        <header><div class="logo"><img src="data:image/svg+xml;base64,${mark}">Detour Loop</div>
        <div class="meta">${kind}<b>${num} / 10</b></div></header>
        <div class="row"><div class="story"><div class="label">${label}</div><h1>${title}</h1><p>${text}</p></div>
        <div class="stage">${visual}<div class="tag">${tag}</div></div></div>
        <footer><span><strong>Historical review only</strong> &nbsp;·&nbsp; No live travel guidance</span><span>Data provided by <strong>MassDOT</strong> via MBTA LAMP</span></footer>`);
      await card.evaluate(()=>Promise.all(Array.from(document.images,img=>img.decode())));
      assert.ok(await card.evaluate(()=>['.story','.stage'].every(s=>document.querySelector(s).offsetHeight<815)),'Content overflow in '+num);
      const file='shot-'+num+(repeat?'-after':'')+'.png';
      await card.screenshot({path:path.join(temp,file)});
      records.push({duration,file});
    };
    assert.match(await desk.innerText('#action'),/Hold/);
    await shot(5,'Maverick · Boston · Feb 6, 2026','Two notices. One circular detour.',
      'Each outage notice sends riders to the other lift. Detour Loop checks your draft before you publish.',
      await clip('#map'),'05:05 · local time');
    for(const i of [0,1]){
      const key='#evidence details:nth-child('+(i+1)+')';
      await desk.locator(key+' summary').click();
      assert.equal(await desk.locator(key+' mark').first().innerText(),i?'965':'966');
      await shot(4,i?'Maverick · notice 695484':'Maverick · notice 695483',
        i?'The second points back to 965.':'The first points to lift 966.',
        i?'Both notices apply at 05:05. The agent links the exact references.':'Lift 965 is listed as unavailable. Both exit and boarding instructions name lift 966.',
        await clip(key),'Original notice · highlighted references');
    }
    const draftShot=async expanded=>shot(expanded?4:2,'Maverick · draft review','Hold the two affected lines.',
      'One names a lift. The other only says “Lewis Courtyard.” The Blue Line sentence stays untouched.',
      await clip('#drafts details:first-child','#drafts details:nth-child(3)'),'Example bulletin · place and number matches',expanded);
    await draftShot(false);
    await desk.locator('#drafts summary').first().click();
    await draftShot(true);
    const reviewShot=async saved=>shot(saved?2.5:1.5,'Maverick · editor action','Review this version.',
      'The agent saves the editor’s decision. A new source version reopens review.',
      await clip('.actions','#ack',true),saved?'05:05 · saved locally':'05:05 · editor review',saved);
    await desk.locator('#check').hover();
    await reviewShot(false);
    await desk.locator('#check').click();await ready();
    assert.match(await desk.innerText('#check'),/Undo/);
    await reviewShot(true);
    await desk.locator('#next').click();await ready();
    assert.match(await desk.innerText('#check'),/Mark/);
    assert.doesNotMatch(await desk.innerText('#workspace'),/Wood Island/);
    await shot(5,'Maverick · 08:00','The estimates expire.',
      'Has service resumed? The notices can’t tell us. Detour Loop waits for fresh evidence.',
      await clip('#map'),'08:00 · no confirmed replacement');
    await desk.locator('#next').click();await ready();
    assert.match(await desk.innerText('#action'),/Wood Island/);
    await shot(6,'Maverick · 10:15','The notices add a shuttle.',
      'Both revised notices mention Wood Island. The agent quotes the update for a human to check.',
      await clip('#action','#action',true),'10:15 · wording from the archived notice');
    await desk.selectOption('#cases','wonderland');await ready();
    assert.match(await desk.innerText('#map'),/702/);
    await shot(6,'Wonderland · separate incident','What if there’s a third lift?',
      'These notices also mention lift 702. The agent keeps that option visible and marks it unverified.',
      await clip('#map'),'Wonderland · another option to check');
    await shot(7,'Fly.io Sprite · recorded run','11 live searches on a Sprite.',
      'The Pinecone connector ranks draft lines for review. Only the notices can establish a conflict.',
      traces(),'Recorded trace · data/sprite-trace.json');
    await shot(7,'Pinecone · draft retrieval','10 of 12, with or without search.',
      'The place rules and the combined check missed the same two lines. The editor makes the final call.',
      scorecard(),'Recorded comparison · data/live.json');
    assert.deepEqual(errors,[]);
  }finally{await browser.close()}
  const duration=records.reduce((a,r)=>a+r.duration,0);
  assert.equal(duration,54);
  const sequence=records.map(r=>"file '"+r.file+"'\nduration "+r.duration).join('\n')+"\nfile '"+records.at(-1).file+"'\n";
  fs.writeFileSync(path.join(temp,'timing.txt'),sequence);
  fs.mkdirSync(path.dirname(output),{recursive:true});
  const render=['-hide_banner','-loglevel','error','-y','-f','concat','-safe','1','-i','timing.txt','-f','lavfi','-i','color=c=0xeb6237:s=1920x10:r=25',
    '-filter_complex',`[0:v]fps=25,format=yuv420p[v];[v][1:v]overlay=x='-W+t*W/${duration}':y=H-h:shortest=1`,
    '-t',String(duration),'-an','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',output];
  execFileSync(ffmpeg,render,{cwd:temp,windowsHide:true});
  console.log('Created',output,fs.statSync(output).size,'bytes');
}
film().finally(()=>server.kill()).catch(e=>{console.error(e);process.exitCode=1});
