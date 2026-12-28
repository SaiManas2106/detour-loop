// From the repo root run node tools/film.cjs. Add --search for the 21-second
// supplement. Requires Playwright for Node, Chromium and ffmpeg on PATH, or
// Python imageio-ffmpeg. Set CHROME_PATH and FFMPEG to override executables.
// No cloud requests or real reviews.
'use strict';
const {chromium}=require('playwright');
const {execFileSync,spawn}=require('node:child_process');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const assert=require('node:assert/strict');
const python=process.env.PYTHON||'python';
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'detour-film-'));
const searchFilm=process.argv.includes('--search');
const output=path.resolve('artifacts',searchFilm?'Detour-Loop-search.mp4':'Detour-Loop.mp4');
const trace=require('../data/sprite-trace.json'), study=require('../data/confirmation-results.json');
const mark=fs.readFileSync('web/mark.svg').toString('base64');
const modes=['connected','cached','idle'];
const counts=modes.map(mode=>trace.filter(d=>d.connector===mode).length);
const scores=['number','number_as_of','review'].map(k=>study.metrics[k]);
assert.deepEqual(counts,[11,3,6]);
assert.deepEqual([trace.length,study.cases,study.links],[20,32,25]);
assert.deepEqual(scores.map(({tp,fp,fn})=>[tp,fp,fn]),[[24,15,1],[24,0,1],[24,0,1]]);
assert.deepEqual(study.metrics.review.disagreements,[{id:'Y23-24',extra:[],missed:[['756','757']]}]);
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
.stack{display:grid;place-items:center;gap:22px}
.stack img:first-child{width:948px;max-height:350px}
.stack img:last-child{width:720px;max-height:320px}
.references{display:grid;gap:20px}
.references img{width:930px}
.references img:last-child{border-radius:8px}
.tag{font-size:22px;color:#526977;letter-spacing:1.7px}
.tag code{text-transform:none;letter-spacing:0;font:inherit}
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
.measure{display:grid;grid-template-columns:1fr 190px 190px;gap:10px;font-size:32px;align-items:center}
.measure b{text-align:right;font-variant-numeric:tabular-nums}
.proof .small{color:#b4cad8;letter-spacing:1px;font-size:23px}
.highlight{font-weight:680;color:#86e2d0}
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
  const rows=['Lift number','Number + time checks','Detour Loop'].map((method,i)=>
    `<div class="measure ${i===2?'highlight':''}"><span>${method}</span><b>${scores[i].tp} / ${study.links}</b><b>${scores[i].fp}</b></div>`).join('');
  return `<div class="proof"><h2>First run on unseen notice pairs</h2>
    <div class="measure small"><span>Method</span><b>Links found</b><b>Extra flags</b></div>${rows}
    <div class="dash">32 selected pairs from 2023 · Separate AI labeling pass</div></div>`;
}
async function film(){
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH,headless:true});
  const records=[];
  try{
    const desk=await browser.newPage({viewport:{width:1250,height:1820},deviceScaleFactor:2,reducedMotion:'reduce'});
    desk.setDefaultTimeout(7500);
    const card=await browser.newPage({viewport:{width:1920,height:1080}});
    const errors=[];
    for(const page of [desk,card])page.on('pageerror',error=>errors.push(String(error)));
    const origin=await base;
    await desk.route('**/*',route=>route.request().url().startsWith(origin+'/')?route.continue():route.abort());
    await desk.goto(origin+'/');
    const ready=async()=>{
      await desk.waitForSelector('#workspace[aria-busy=false]',{timeout:10000});
      assert.match(await desk.innerText('#mode'),/local/i);
      await desk.mouse.move(0,0);
    };
    await ready();
    const clip=async(first,last=first,white=false)=>{
      const top=desk.locator(first),bottom=desk.locator(last);
      await top.scrollIntoViewIfNeeded();
      const a=await top.boundingBox(),b=await bottom.boundingBox();
      const x=Math.min(a.x,b.x),y=Math.min(a.y,b.y),width=Math.max(a.x+a.width,b.x+b.width)-x,
          height=Math.max(a.y+a.height,b.y+b.height)-y;
      const viewport=desk.viewportSize();
      assert.ok(x>=0&&y>=0&&height>0&&width>0&&x+width<=viewport.width&&y+height<=viewport.height,
        'Invalid screen region for '+first);
      const data=await desk.screenshot({clip:{x,y,width,height},caret:'hide',animations:'disabled'});
      return `<img class="${white?'white':''}" src="data:image/png;base64,${data.toString('base64')}">`;
    };
    let scene=0;
    const shot=async(duration,label,title,text,visual,tag,repeat=false)=>{
      if(!repeat)scene++;
      const n=scene, num=String(n).padStart(2,'0');
      const kind=searchFilm?(n===4?'Offline word search':'Pinecone replay'):n<8?'Local desk replay':n<10?'Local simulation':n===10?'Private Sprite run':n===11?'Retrospective study':n===12?'Local replay after fix':n===13?'Draft comparison':'Laptop benchmark';
      await card.setContent(`<!doctype html><meta charset="utf-8"><style>${style}</style>
        <header><div class="logo"><img src="data:image/svg+xml;base64,${mark}">Detour Loop</div>
        <div class="meta">${kind}<b>${num} / ${searchFilm?"04":"14"}</b></div></header>
        <div class="row"><div class="story"><div class="label">${label}</div><h1>${n===1?title.replace('. ','.<br>'):title}</h1><p>${text}</p></div>
        <div class="stage">${visual}<div class="tag">${tag.replace(/data\/[-\w]+\.json/,'<code>$&</code>')}</div></div></div>
        <footer><span><strong>${searchFilm||n===8||n===9||n===13?'Invented example':'Historical review only'}</strong> &nbsp;·&nbsp; No live travel guidance</span><span>${searchFilm?'Search study · <strong>117 questions</strong> · AI labels':'Archive data provided by <strong>MassDOT</strong> via MBTA LAMP'}</span></footer>`);
      await card.evaluate(()=>Promise.all(Array.from(document.images,img=>img.decode())));
      assert.ok(await card.evaluate(()=>['.story','.stage','.stage img','footer'].every(s=>
        [...document.querySelectorAll(s)].every(el=>{
          const r=el.getBoundingClientRect();
          return r.left>=0 && r.right<=1920 && r.height<815 && r.top>=0 && r.bottom<=1080;
        }))),'Content overflow in '+num);
      const file='shot-'+num+(repeat?'-after':'')+'.png';
      await card.screenshot({path:path.join(temp,file)});
      records.push({duration,file,label,title,text,tag});
    };
    if(searchFilm){
      await desk.locator('#reportTab').click();
      await desk.locator('#searchStudy>summary').click();
      await desk.locator('#wideCaseJump').click();
      const visual=async selector=>{
        const element=desk.locator(selector);
        const data=await element.screenshot({caret:'hide',animations:'disabled'});
        return '<img class="white" src="data:image/png;base64,'+data.toString('base64')+'">';
      };
      assert.equal(await desk.locator('#wideQuery').inputValue(),'summitQ06');
      assert.match(await desk.innerText('#widePrompt li:first-child'),/out of service/);
      await shot(5,'Summit · Fictional example','Which line would you print?',
        'The first match names the right platform. It also says the lift is closed.',
        await visual('#widePrompt'),'Recorded search · first two results');
      assert.match(await desk.innerText('.wideRerun'),/covered ramp/);
      await shot(5,'After a correction','Read the closure first.',
        'Our first filter chose the closed lift. On a rerun, the revised filter keeps the ramp.',
        await visual('#wideComparison'),'Known example · corrected after testing');
      await desk.selectOption('#wideSplit','follow');
      assert.match(await desk.innerText('#wideScores'),/34 \/ 36 found/);
      assert.match(await desk.innerText('#wideScores'),/19 \/ 36 found/);
      await shot(6,'45 new questions','Keep the full list.',
        'The first two results contained 34 of 36 relevant lines. Filtering kept only 19.',
        await visual('#wideScores'),'Familiar drafts · all 12 results stay visible');
      await desk.locator('#wideCaseJump').click();
      await desk.locator('#trialJump').click();
      await desk.fill('#trialQuery','Covered ramp beside the bakery');
      assert.match(await desk.innerText('#trialResults li:first-child'),/covered ramp/);
      await shot(5,'Try your own wording','Change the question.',
        'Type “covered ramp beside the bakery”. The local search shows why the line moved up.',
        await visual('#trialResults'),'Offline word matching · no publishing action');
      assert.equal(scene,4);
    }else{
    assert.match(await desk.innerText('#action'),/Hold/);
    await shot(5,'Maverick · Boston · Feb 6, 2026','Two notices. One circular detour.',
      'Would you publish this step-free detour? Each notice points to the other unavailable lift.',
      await clip('#map'),'05:05 · local time');
    assert.deepEqual((await desk.locator('#proof mark').allTextContents()).sort(),['965','966']);
    await shot(4,'Maverick · 05:05','Read the two exit instructions.',
      'The first points to lift 966. The second sends you back to 965.',
      await clip('#proof .excerpts'),'Original notices · highlighted references');
    const draftShot=async expanded=>shot(expanded?3:2,'Maverick · draft review','Hold the two affected lines.',
      'Catch “Lewis Courtyard” as well as lift 965. Leave the Blue Line sentence alone.',
      expanded?await clip('#drafts details:first-child','#drafts details:nth-child(3)',true):await clip('#drafts','#drafts',true),
      expanded?'Example bulletin · first three lines':'Example bulletin · place and number matches',expanded);
    assert.equal(await desk.locator('#drafts details.hold:visible').count(),2);
    await draftShot(false);
    await desk.locator('#showOther').click();
    assert.match(await desk.locator('#drafts .unchanged:nth-child(2)').innerText(),/Blue Line/);
    await draftShot(true);
    const reviewShot=async saved=>shot(saved?2:1,'Maverick · editor action','Mark it reviewed.',
      'The decision applies only to this version.',
      await clip('.actions','#ack',true),saved?'05:05 · saved locally':'05:05 · editor review',saved);
    await desk.locator('#check').hover();
    await reviewShot(false);
    await desk.locator('#check').click();await ready();
    assert.match(await desk.innerText('#check'),/Undo/);
    await reviewShot(true);
    await desk.locator('#next').click();await ready();
    assert.match(await desk.innerText('#check'),/Mark/);
    assert.doesNotMatch(await desk.innerText('#workspace'),/Wood Island/);
    await shot(4,'Maverick · 08:00','The estimates expire.',
      'Has service resumed? The notices can’t tell us. Review reopens.',
      await clip('#map'),'08:00 · no confirmed replacement');
    await desk.locator('#next').click();await ready();
    assert.match(await desk.innerText('#action'),/Wood Island/);
    await shot(5,'Maverick · 10:15','The notices add a shuttle.',
      'Both revised notices mention Wood Island. The agent quotes the update for a human to check.',
      await clip('#action','#action',true),'10:15 · wording from the archived notice');
    await desk.selectOption('#cases','wonderland');await ready();
    assert.match(await desk.innerText('#map'),/702/);
    await shot(4,'Wonderland · separate incident','What about lift 702?',
      'This third option stays visible. Its availability remains unverified.',
      await clip('#map'),'Wonderland · another option to check');
    await desk.locator('#labTab').click();
    await desk.waitForSelector('#labForms .labRow');
    await desk.selectOption('#labCases','demo0');
    const edit='#labForms .labRow:nth-child(3) textarea';
    const labFrame=async()=>`<div class="stack">${await clip('#labForms .labRow:nth-child(3)')}${await clip('#verdict .diagnosis')}</div>`;
    assert.equal(await desk.inputValue(edit),'To exit, use elevator 401.');
    assert.match(await desk.innerText('#verdict'),/401 → 402 → 403 → 401/);
    await shot(4,'Test notices · before','Try a three-lift loop.',
      'Lift 403 points back to 401. Try editing that instruction.',
      await labFrame(),'Invented notices · local browser check');
    await desk.locator('#breakCycle').click();
    assert.equal(await desk.inputValue(edit),'Do not use elevator 401.');
    await desk.locator(edit).blur();
    assert.match(await desk.innerText('#changes'),/Removed · 403 → 401/);
    assert.equal(await desk.locator('#verdict .route').count(),2);
    assert.match(await desk.innerText('#verdict'),/Conflicting instruction/);
    await shot(5,'Test notices · after','A warning breaks the loop.',
      '“Do not use” removes one link. Two other instructions still need review.',
      await labFrame(),'Removed · 403 → 401');
    await shot(6,'Fly.io Sprite · recorded run','11 searches on a private Sprite.',
      'The Pinecone connector ranks draft lines for review. Only the notices can establish a conflict.',
      traces(),'Recorded trace · data/sprite-trace.json');
    await shot(7,'2023 archive · first run','24 of 25 links. No extra flags.',
      'A simple number search with time checks tied the agent. Both missed the same instruction.',
      scorecard(),'First results · data/confirmation-results.json');
    await desk.selectOption('#labCases','Y23-24');
    const quote=desk.locator('#quotes article').filter({hasText:/heading/i});
    assert.equal(await quote.count(),1);
    assert.equal(await quote.locator('mark').innerText(),'757');
    const heading=await quote.screenshot();
    const closing=async(visual,tag,repeat=false)=>shot(repeat?3:4,'Kendall/MIT · same case retested',
      'The clue was in the heading.',
      'The fix finds lift 757. In Test notices, you can inspect and correct each detected reference.',
      visual,tag,repeat);
    await closing(
      `<div class="references">${await clip('#verdict .diagnosis')}<img src="data:image/png;base64,${heading.toString('base64')}"></div>`,
      'Y23-24 · retest after the first score');
    await desk.locator('#suppressed summary').click();
    assert.match(await desk.innerText('#suppressed'),/756 → 757/);
    await closing(await clip('#suppressed','#suppressed',true),'Test notices · Review detected IDs',true);
    await desk.locator('#impactTab').click();
    await desk.waitForSelector('#queueMethod');
    await desk.selectOption('#queueStation','maverick');
    await desk.selectOption('#queueMethod','previous');
    assert.match(await desk.innerText('#queueLines .miss'),/courtyard lift/);
    await shot(5,'Pinecone · recorded ranks','The courtyard lift slipped to third.',
      'The first two search results were already flagged. Two unnumbered descriptions dropped out of the review list.',
      await clip('.iChart'),'Five sample drafts · original policy');
    await desk.selectOption('#queueMethod','revised');
    assert.match(await desk.innerText('#queueSummary'),/12 of 12/);
    await shot(6,'Revised shortlist','Keep the question visible.',
      'One extra check per affected draft recovered both lines. A simple local rule tied this result.',
      await clip('.iChart'),'Known sample · no human time estimate',true);
    const efficiency='.iCards article:nth-child(2)';
    assert.match(await desk.innerText(efficiency),/8,664/);
    await shot(6,'Hourly archive replay','Same decisions. Less work.',
      'Reuse readings. Recheck timing. Try Impact and decide which uncertain lines you would keep.',
      await clip(efficiency),'Engine time only · median of six runs');
    assert.equal(scene,14);
    }
    assert.deepEqual(errors,[]);
  }finally{await browser.close()}
  const duration=records.reduce((a,r)=>a+r.duration,0);
  assert.equal(duration,searchFilm?21:76);
  fs.writeFileSync(path.join(temp,'captions.json'),JSON.stringify(records,null,2));
  const sequence=records.map(r=>"file '"+r.file+"'\nduration "+r.duration).join('\n')+"\nfile '"+records.at(-1).file+"'\n";
  fs.writeFileSync(path.join(temp,'timing.txt'),sequence);
  fs.mkdirSync(path.dirname(output),{recursive:true});
  const pending=path.join(temp,'verified-demo.mp4');
  const render=['-hide_banner','-loglevel','error','-y','-f','concat','-safe','1','-i','timing.txt','-f','lavfi','-i','color=c=0xeb6237:s=1920x10:r=25',
    '-filter_complex',`[0:v]fps=25,format=yuv420p[v];[v][1:v]overlay=x='-W+t*W/${duration}':y=H-h:shortest=1`,
    '-t',String(duration),'-an','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',pending];
  execFileSync(ffmpeg,render,{cwd:temp,windowsHide:true});
  execFileSync(ffmpeg,['-hide_banner','-loglevel','error','-xerror','-i',pending,'-f','null','-'],{cwd:temp,windowsHide:true});
  fs.copyFileSync(pending,output);
  console.log('Created',output,fs.statSync(output).size,'bytes');
}
film().finally(()=>server.kill()).catch(e=>{console.error(e);process.exitCode=1});
