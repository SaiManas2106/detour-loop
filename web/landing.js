'use strict';
// A single local MP4, requested only after choosing the film. The replay has no API dependency.
function setupArrival(){
  const root=$('#arrival'), desk=$('#brief'), modal=$('#dlTheater'), film=$('#dlFilm');
  const chapters=$('#dlChapters'), scroll=modal.querySelector('.dlPlayerScroll');
  const link=$('#dlWatch'), end=$('#dlEnd'), error=$('#dlFail');
  const idleTitle=document.title;
  let previous=link, first=true;

  function pause(){film.pause()}
  function hide(){
    pause();
    if(modal.open)modal.close();
  }
  function finish(){
    hide();
    if(location.hash==='#watch'){
      try{history.replaceState(null,'',location.pathname+location.search)}catch{}
    }
    previous.focus({preventScroll:true});
  }
  function loadFilm(start=null,play=true){
    film.hidden=false;
    error.hidden=true;
    end.textContent='';
    film.poster=link.querySelector('img').src;
    if(!film.hasAttribute('src')||film.error)film.src=link.href;
    if(start!==null)film.currentTime=start;
    else if(film.ended)film.currentTime=0;
    if(play)film.play().catch(e=>{
      if(e.name==='NotAllowedError')end.textContent='Press play to start.';
    });
  }
  function show(button,read=false,play=true){
    previous=button;
    chapters.open=read;
    film.hidden=read;
    error.hidden=true;
    end.textContent='';
    if(!modal.open)modal.showModal();
    scroll.scrollTop=0;
    if(!read)loadFilm(null,play);
    else chapters.querySelector('summary').focus({preventScroll:true});
  }
  link.addEventListener('click',e=>{
    if(e.button||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
    e.preventDefault();
    show(link);
  });
  $('#dlText').onclick=e=>show(e.currentTarget,true);
  $('#dlClose').onclick=finish;
  modal.oncancel=e=>{e.preventDefault();finish()};
  // A queued close from the transcript may arrive after the player has reopened.
  modal.addEventListener('close',()=>{if(!modal.open)pause()});
  modal.addEventListener('click',e=>{
    if(e.target!==modal)return;
    const r=modal.getBoundingClientRect();
    if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)finish();
  });
  chapters.onclick=e=>{
    const button=e.target.closest('button[data-second]');
    if(!button)return;
    loadFilm(+button.dataset.second);
    scroll.scrollTop=0;
    film.focus({preventScroll:true});
  };
  film.addEventListener('error',()=>{
    film.hidden=true;
    error.hidden=false;
    chapters.open=true;
    scroll.scrollTop=0;
  });
  film.onended=()=>{end.textContent='Your turn. Which lines would you pause?'};
  film.onplay=()=>{end.textContent=''};
  window.addEventListener('pagehide',pause);

  return key=>{
    const welcome=['','home','watch'].includes(key);
    hide();
    root.hidden=!welcome;
    desk.hidden=welcome;
    $('#fullDesk').hidden=$('#deskReturn').hidden=true;
    document.title=welcome?'Detour Loop · Two outages. One loop.':idleTitle;
    if(!first)window.scrollTo(0,0);
    if(welcome){
      if(key==='watch')show(link,false,false);
      else if(!first)$('#dlTitle').focus({preventScroll:true});
    }
    first=false;
    return welcome;
  };
}
