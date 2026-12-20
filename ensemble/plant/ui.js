const panels=$('#panels'),wall=$('#wall');
const rects=Array.from({length:6},(_,i)=>[288+i%3*448,Math.floor(i/3)*378,448,378,26+i]).concat(tracks.map((r,i)=>[1632*(i%2),216*Math.floor(i/2),288,216,r.node]));
let chosen=-1;
function focusNode(n){
 chosen=n;
 panels.classList.toggle('close',n>=0);
 wall.classList.toggle('zoomed',n>=0);
 [...panels.children].forEach((button,i)=>{
  button.classList.toggle('chosen',i===n);
  button.setAttribute('aria-label',i===n?'Return to wall':'Enlarge node '+rects[i][4]);
 });
 if(n>=0){
  const [x,y,w,h,id]=rects[n],s=1080/h;
  video.style.clipPath='inset('+[y/10.8,(1920-x-w)/19.2,(1080-y-h)/10.8,x/19.2].join('% ')+'%)';
  video.style.transform='translate('+((960-(x+w/2)*s)/19.2)+'%,'+(-y*s/10.8)+'%) scale('+s+')';
  $('#node').textContent='NODE '+id;
 }else{
  video.style.transform='none';video.style.clipPath='none';$('#node').textContent='16 DISPLAYS';
 }
}
rects.forEach(([x,y,w,h,id],i)=>{
 const b=document.createElement('button');
 b.style.cssText='left:'+x/19.2+'%;top:'+y/10.8+'%;width:'+w/19.2+'%;height:'+h/10.8+'%';
 b.onclick=()=>focusNode(chosen===i?-1:i);
 panels.append(b);
});
focusNode(-1);
$('#wide').onclick=()=>focusNode(-1);
$('#lines').onclick=()=>{focusNode(-1);$('#lines').setAttribute('aria-pressed',!panels.classList.toggle('plain'))};
$('#screen').onclick=()=>wall.requestFullscreen?wall.requestFullscreen():video.webkitEnterFullscreen?.();
units.forEach((name,i)=>{
 const b=document.createElement('button');
 b.setAttribute('aria-label','Isolate '+name);
 b.title='Solo '+tracks[2*i].name+' and '+tracks[2*i+1].name+' • click again for full mix';
 b.onclick=()=>{
  const clear=b.getAttribute('aria-pressed')==='true';
  tracks.forEach((r,j)=>{r.solo=!clear && Math.floor(j/2)===i;r.mute=false});
  mix();
 };
 $('#zones').append(b);
});
let lastDraw='';
function refreshTrain(){
 const t=position(),idx=Math.min(1689,Math.max(0,Math.floor(t*10)));
 const gains=tracks.map(r=>r.el.classList.contains('off')?0:+r.f.value/100);
 const key=Math.floor(t*30)+'/'+gains.join();
 if(key!==lastDraw){
  lastDraw=key;
  const energy=drawTrain(t,levels[idx].map((v,i)=>v*gains[i]));
  [...$('#zones').children].forEach((b,i)=>{
   b.setAttribute('aria-pressed',tracks.every((r,j)=>r.solo===(i===Math.floor(j/2))));
   b.dataset.level=energy[i].toFixed(3);
  });
 }
 requestAnimationFrame(refreshTrain);
}
requestAnimationFrame(refreshTrain);
