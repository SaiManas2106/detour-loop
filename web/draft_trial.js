'use strict';

// Independent scratch copy. Only a query and its station's draft text enter the scorer.
function enableDraftTrial(root, question){
  const original=question.docs.slice().sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);
  const initialDrafts=original.map(doc=>doc.text).join('\n');
  root.innerHTML=`<details id="draftTrial">
    <summary class="more">Try your own wording offline</summary>
    <div class="trialBody">
      <div class="trialHeader">
        <span class="upper" id="trialStation"></span>
        <button type="button" class="link" id="trialReset">Reset wording</button>
      </div>
      <p class="mini">Offline word matching (BM25). No generated answers or travel advice. Edits stay in this tab, never affect holds and disappear when you change questions.</p>
      <label class="trialField">Your question
        <textarea id="trialQuery" rows="2" maxlength="512" spellcheck="false" autocomplete="off"></textarea>
      </label>
      <div class="trialGrid">
        <label class="trialField">Drafts · one per line
          <textarea id="trialDrafts" rows="10" maxlength="16000" spellcheck="false" autocomplete="off" aria-describedby="trialLimits"></textarea>
          <span id="trialLimits">Up to 32 lines and 16,000 characters. Blank lines are skipped.</span>
        </label>
        <div class="trialRanking">
          <div class="trialHeading">Ranked lines</div>
          <div id="trialStatus" role="status" aria-atomic="true"></div>
          <div id="trialWarning" hidden>Possible closure or warning. A high score can match a direction to avoid a lift. Scores measure shared words only.</div>
          <ol id="trialResults" tabindex="0" aria-label="Draft lines in word-match order"></ol>
          <span class="trialHint">Higher scores mean a closer word match within this set. Zero means no shared words.</span>
        </div>
      </div>
    </div>
  </details>`;
  const find=id=>root.querySelector('#'+id);
  const query=find('trialQuery'),drafts=find('trialDrafts'),reset=find('trialReset');
  const status=find('trialStatus'),results=find('trialResults'),warning=find('trialWarning');
  find('trialStation').textContent='Fictional station · '+question.station;
  const node=(type,cls,text)=>{
    const el=root.ownerDocument.createElement(type);
    el.className=cls;
    el.textContent=text;
    return el;
  };

  // Match Python's casefold and Unicode word boundaries in tools/wide_eval.py.
  // Fold per code point to avoid final-sigma rules, preserving dotless i and
  // Cherokee uppercase forms. Capital sharp s expands to "ss".
  function tokens(text){
    const folded=Array.from(text,c=>{
      if(c==='ı')return c;
      if(c==='ẞ')return 'ss';
      if(/\p{Script=Cherokee}/u.test(c))return c.toUpperCase();
      return c.toUpperCase().toLowerCase();
    }).join('');
    return folded.match(/[\p{L}\p{N}_]+/gu)||[];
  }
  function rank(words,lines){
    const frequency=new Map();
    const vectors=lines.map(line=>{
      const terms=tokens(line.text),counts=new Map();
      for(const token of terms)counts.set(token,(counts.get(token)||0)+1);
      for(const token of counts.keys())frequency.set(token,(frequency.get(token)||0)+1);
      return {...line,length:terms.length,counts};
    });
    const average=vectors.reduce((sum,v)=>sum+v.length,0)/vectors.length||1;
    for(const v of vectors){
      const scale=1.2*(0.25+0.75*v.length/average);
      v.score=0;
      v.shared=words.filter(term=>v.counts.has(term));
      for(const term of v.shared){
        const df=frequency.get(term),tf=v.counts.get(term);
        v.score+=Math.log(1+(vectors.length-df+0.5)/(df+0.5))*tf*2.2/(tf+scale);
      }
    }
    // Stable sort preserves original ID order, or line order on an edited copy.
    return vectors.sort((a,b)=>b.score-a.score);
  }
  const caution=/\b(?:clos(?:ed|ing|ures?)|outages?|out of (?:service|order|operation)|unavailable|unusable|inoperable|inoperative|offline|shut(?: down)?|broken|suspended|blocked|repairs?|maintenance|no service|not (?:working|in service|available|operating)|do(?:es)? not (?:work|use|take)|don['’]t (?:use|take)|avoid|never use)\b/i;
  function refresh(){
    const text=drafts.value,changed=text!==initialDrafts;
    reset.disabled=!changed&&query.value===question.query;
    results.replaceChildren();
    results.hidden=true;
    warning.hidden=true;
    const raw=text.split('\n');
    if(raw.length>32||text.length>16000||query.value.length>512){
      status.textContent='Use at most 32 draft lines, 16,000 draft characters and 512 question characters.';
      return;
    }
    const lines=raw.map((value,i)=>({
      id:changed?'Line '+(i+1):original[i].id,text:value.trim()
    })).filter(line=>line.text);
    warning.hidden=!caution.test(query.value)&&!lines.some(line=>caution.test(line.text));
    const words=[...new Set(tokens(query.value))];
    if(!words.length||!lines.length){
      status.textContent=words.length?'Add a draft line to start matching.':'Type a word or number to start matching.';
      return;
    }
    const ranked=rank(words,lines);
    const matches=ranked.filter(v=>v.score>0).length;
    status.textContent=matches+' of '+ranked.length+' lines with shared words';
    const list=root.ownerDocument.createDocumentFragment();
    for(const [index,line] of ranked.entries()){
      const item=node('li',line.score?'':'trialZero','');
      item.dataset.id=line.id;
      item.dataset.score=String(line.score);
      const head=node('div','trialRowHead','');
      head.append(node('span','','#'+(index+1)+' · '+line.id),
        node('span','trialScore','BM25 '+(line.score>0&&line.score<0.005?'<0.01':line.score.toFixed(2))));
      item.append(head,node('div','trialText',line.text));
      if(caution.test(line.text))item.append(node('span','trialCaution','Possible warning'));
      const overlap=line.shared.slice(0,8).join(', ')+(line.shared.length>8?' …':'');
      item.append(node('div','trialOverlap',overlap?'Shared words · '+overlap:'No shared words'));
      list.append(item);
    }
    results.append(list);
    results.hidden=false;
    results.scrollTop=0;
  }
  function restore(){
    query.value=question.query;
    drafts.value=initialDrafts;
    refresh();
  }
  query.oninput=drafts.oninput=refresh;
  reset.onclick=()=>{restore();query.focus()};
  restore();
}
