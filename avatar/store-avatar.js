(()=>{'use strict';
const button=document.getElementById('storeAvatar');if(!button)return;
const frame=button.querySelector('.store-avatar-frame'),ghost=button.querySelector('.store-avatar-ghost'),shadow=button.querySelector('.store-avatar-shadow'),soundButton=document.getElementById('storeWelcome');
const art=button.closest('.hero-art'),reduce=matchMedia('(prefers-reduced-motion: reduce)');
const sprite=new Image();let busy=false,greeted=false,playing=false,ready=false;
const welcome=new Audio(new URL('audio/store-welcome.wav?v=20261211-am6-approved',document.baseURI).href);welcome.preload='auto';welcome.setAttribute('playsinline','');
const durations=[120,145,145,120,135,175,145,205,240];
let previous=-1,fade=null,ghostFade=null;
function draw(i){
 const position=(i%3)*50+'% '+Math.floor(i/3)*50+'%';
 const y=[0,1,3,-1,-4,-9,-3,2,0][i],scale=[1.22,1.22,1.22,1.16,1.13,1.13,1.13,1.16,1.22][i];
 if(previous>=0&&previous!==i&&!reduce.matches&&typeof frame.animate==='function'){
  fade?.cancel();ghostFade?.cancel();
  ghost.style.backgroundPosition=frame.style.backgroundPosition;ghost.style.transform=frame.style.transform;
  ghostFade=ghost.animate([{opacity:.65},{opacity:0}],{duration:65,easing:'ease-out'});
  fade=frame.animate([{opacity:.55},{opacity:1}],{duration:65,easing:'ease-out'});
 }
 frame.style.backgroundPosition=position;frame.style.transform='translateY('+y+'px) scale('+scale+')';previous=i;
 const high=i===5;shadow.style.transform=high?'scale(.72)':'scale(1)';shadow.style.opacity=high?'.45':'.9';
}
function jump(){if(!ready||busy||reduce.matches||document.hidden)return;busy=true;let i=0;function next(){draw(i);if(i===8){setTimeout(()=>{draw(0);busy=false},durations[8]);return}setTimeout(()=>{i++;next()},durations[i]);}next()}
function greet(){
 if(!ready||greeted||playing||document.hidden)return;
 playing=true;welcome.volume=.9;welcome.muted=false;
 function done(){greeted=true;playing=false;soundButton.hidden=true;removeFallback()}
 function blocked(){playing=false;soundButton.hidden=false}
 try{const promise=welcome.play();if(promise&&typeof promise.then==='function')promise.then(done,blocked);else done()}catch{blocked()}
}
function onGesture(){greet()}
function removeFallback(){document.removeEventListener('click',onGesture,true);document.removeEventListener('pointerup',onGesture,true);document.removeEventListener('keydown',onGesture,true)}
sprite.onload=()=>{if(sprite.naturalWidth!==1080||sprite.naturalHeight!==1320){sprite.onerror();return;}ready=true;button.hidden=false;art.classList.add('avatar-ready');draw(0);requestAnimationFrame(()=>{jump();greet()});document.addEventListener('click',onGesture,true);document.addEventListener('pointerup',onGesture,true);document.addEventListener('keydown',onGesture,true)};
sprite.onerror=()=>{button.hidden=true;art.classList.remove('avatar-ready');art.querySelector('.hero-brand-logo').hidden=false};
soundButton.addEventListener('click',e=>{e.stopPropagation();greet()});button.addEventListener('click',()=>{jump();greet()});sprite.src=new URL('icons/bechir-store-avatar(3).webp?v=20261214',document.baseURI).href;
})();