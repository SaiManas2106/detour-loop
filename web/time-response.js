// Manual transfer only. The check digits detect copying errors, not identity.
function responseCode(){
 const fields=answers.map(a=>{
  const mask=a.picked.reduce((n,k)=>n|(1<<k),0);
  const choice=['lines','absent','unsure'].indexOf(a.choice);
  const bits=mask+(a.opened?4096:0)+choice*8192;
  if(a.ms<1||a.ms>86400000||choice<0)return null;
  return (a.ms*32768+bits).toString(36).toUpperCase().padStart(9,'0');
 });
 if(fields.includes(null))return null;
 const body=['TR1',form,...fields].join('-');
 let check=0;
 for(const c of body)check=(check*37+c.charCodeAt(0))%997;
 return body+'-'+String(check).padStart(3,'0');
}
function finish(){
 const code=responseCode();
 card.innerHTML='<span class="label">6 of 6 · Timer stopped</span><h1>Thank you for checking the drafts.</h1>'+
  '<p>Nothing has been sent.</p><div id="result"></div><button id="discard">Discard answers</button>';
 if(code){
  $('#result').innerHTML='<p>To contribute, send only this code by private chat to the invitation author. It contains choices, list openings and times. Your Reddit username will be visible. Please keep this code out of public comments.</p>'+
    '<label for="response">Private response code</label><textarea rows="4" id="response" readonly spellcheck="false"></textarea>'+
    '<button id="copy" class="cta">Copy my code</button><p class="hint" id="feedback" role="status"></p>';
  $('#response').value=code;
  $('#copy').onclick=async()=>{
   const box=$('#response'), feedback=$('#feedback');
   box.focus();box.select();
   try{
    await navigator.clipboard.writeText(box.value);
    feedback.textContent='Copied. You can paste it into a private reply.';
   }catch{
    feedback.textContent='Code selected. Use your device’s Copy command.';
   }
  };
 }else $('#result').textContent='The timer was outside the supported range, so no response code was made.';
 $('#discard').onclick=()=>{
  answers=[];current=null;form=null;elapsed=0;
  card.innerHTML='<h1>Answers cleared from this page</h1><p>If you copied the code, it may still be on your clipboard. You can close the tab.</p>';
  title();
 };
 title();
}
const consent=$('#consent'),begin=$('#begin');
consent.checked=false;
consent.onchange=()=>{begin.disabled=!consent.checked};
begin.onclick=()=>{
 if(!consent.checked||running)return;
 begin.disabled=true;
 form=Math.random()<0.5?'A':'B';
 render();
};
