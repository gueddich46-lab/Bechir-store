(()=>{'use strict';
const button=document.getElementById('storeAvatar');if(!button)return;
const frame=button.querySelector('.store-avatar-frame'),shadow=button.querySelector('.store-avatar-shadow');
const art=button.closest('.hero-art'),reduce=matchMedia('(prefers-reduced-motion: reduce)');
const sprite=new Image();let busy=false,greeted=false,playing=false,ready=false;
const welcome=new Audio(new URL('audio/store-welcome.wav',document.baseURI).href);welcome.preload='auto';welcome.setAttribute('playsinline','');
const durations=[125,160,165,140,155,195,155,185,230];
function draw(i){frame.style.backgroundPosition=(i%3)*50+'% '+Math.floor(i/3)*50+'%';const y=[0,2,3,0,-3,-7,-2,2,0][i];const scale=[1.08,1.08,1.08,1.03,1,1,1,1.03,1.08][i];frame.style.transform='translateY('+y+'px) scale('+scale+')';const high=i===5;shadow.style.transform=high?'scale(.7)':'scale(1)';shadow.style.opacity=high?'.4':'.85'}
function jump(){if(!ready||busy||reduce.matches||document.hidden)return;busy=true;let i=0;function next(){draw(i);if(i===8){setTimeout(()=>{draw(0);busy=false},durations[8]);return}setTimeout(()=>{i++;next()},durations[i]);}next()}
function greet(){if(!ready||greeted||playing||document.hidden)return;playing=true;welcome.volume=.8;try{const promise=welcome.play();if(promise&&typeof promise.then==='function')promise.then(()=>{greeted=true;playing=false;removeFallback()},()=>{playing=false});else{greeted=true;playing=false;removeFallback()}}catch{playing=false}}
function onGesture(){greet()}
function removeFallback(){document.removeEventListener('click',onGesture,true);document.removeEventListener('pointerup',onGesture,true);document.removeEventListener('keydown',onGesture,true)}
sprite.onload=()=>{if(sprite.naturalWidth!==1080||sprite.naturalHeight!==1320){sprite.onerror();return;}ready=true;button.hidden=false;art.classList.add('avatar-ready');draw(0);requestAnimationFrame(()=>{jump();greet()});document.addEventListener('click',onGesture,true);document.addEventListener('pointerup',onGesture,true);document.addEventListener('keydown',onGesture,true)};
sprite.onerror=()=>{button.hidden=true;art.classList.remove('avatar-ready');art.querySelector('.hero-brand-logo').hidden=false};
button.addEventListener('click',()=>{jump();greet()});sprite.src=new URL('icons/bechir-store-avatar.webp',document.baseURI).href;
})();