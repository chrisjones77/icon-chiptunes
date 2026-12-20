// Audio-driven illustration. Each row of instruments feeds one unit.
const units=['Intake','Aeration','Pumping','Clarifier','UV outfall'];
const hues=['#80caff','#63f0af','#ffda68','#ff87b4','#b79aff'];
const labels=['VOX  +  BACKING','SYNTH  +  KEYS','BRASS  +  BASS','DRUMS  +  PERC','GUITAR  +  FX'];
const train=document.getElementById('train'),g=train.getContext('2d');
function drawTrain(t,levels){
 const tau=2*Math.PI;
 function box(x,y,w,h,c,r=0){g.fillStyle=c;g.beginPath();g.roundRect(x,y,w,h,r);g.fill()}
 function dot(x,y,r,c){g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,tau);g.fill()}
 function line(x,y,X,Y,c,w=2){g.strokeStyle=c;g.lineWidth=w;g.beginPath();g.moveTo(x,y);g.lineTo(X,Y);g.stroke()}
 function txt(x,y,s,c,size,bold=600){g.font=bold+' '+size+'px system-ui';g.fillStyle=c;g.fillText(s,x,y)}
 const white='#e5f5ff',steel='#7294a9',ink='#091727';
 const split=train.width===1600;
 if(split){box(0,0,1600,240,'#071828');g.save();g.translate(0,-55)}
 const bg=g.createLinearGradient(0,0,0,324);bg.addColorStop(0,'#10283c');bg.addColorStop(1,'#04111d');
 box(0,0,1344,324,bg);
 for(let i=0;i<1344;i+=24) line(i,50,i,263,'#ffffff09',1);
 for(let i=50;i<265;i+=24) line(0,i,1344,i,'#ffffff09',1);
 if(!split)txt(28,34,'WASI RIVER    /    TREATMENT TRAIN',white,22,750);
 if(!split)txt(1060,33,'SIMULATION    •    AUDIO LEVELS','#94b1c8',16);
 if(!split)line(25,49,1319,49,'#355064');
 if(split)g.restore();
 const energy=units.map((_,i)=>Math.min(1,Math.hypot(levels[i*2],levels[i*2+1])*.84));
 for(let i=0;i<5;i++){
  const x=144+i*264,v=energy[i],h=hues[i],a=t*2;
  if(split){
   g.save();g.beginPath();g.rect(i*320,0,320,240);g.clip();
   box(i*320,0,320,240,bg);
   g.translate(160+i*320-x,-57);
   for(let j=-160;j<=160;j+=20)line(x+j,98,x+j,245,'#ffffff10',1);
   for(let j=105;j<248;j+=20)line(x-160,j,x+160,j,'#ffffff10',1);
   for(const sign of [-1,1]){
    line(x+sign*65,175,x+sign*160,175,steel,14);line(x+sign*65,175,x+sign*160,175,ink,9);
    if(v>.01)for(let j=0;j<3;j++){
     const q=x+(sign<0?-160:76)+(t*48+j*28)%84;
     line(q,175,q+6,175,h,4);
    }
   }
  }
  const left=x-76,right=x+76;
  if(!split && i<4){
   const y=175;
   line(right,y,right+112,y,'#45667c',14);
   line(right,y,right+112,y,'#0b1f30',9);
   if(v>.01)for(let j=0;j<4;j++){
    const q=right+((t*55+j*28)%112);
    line(q,y,q+4+v*7,y,h,4);
   }
   line(x+128,y-9,x+139,y,white,3);line(x+128,y+9,x+139,y,white,3);
  }
  txt(x-100,86,'0'+(i+1),h,19);
  txt(x-69,86,units[i],white,23);
  if(i===2){
   box(x-57,233,114,8,steel,2);
   box(x-78,159,156,32,steel,3);
   dot(x,173,64,steel);dot(x,173,60,ink);
   dot(x,173,54,h+'30');
   for(let j=0;j<8;j++){
    const b=j*tau/8+(v>.01?t*3:0);
    g.save();g.translate(x,173);g.rotate(b);
    g.fillStyle=h;g.beginPath();g.moveTo(6,0);g.quadraticCurveTo(19,-14,49,-10);g.lineTo(42,3);g.quadraticCurveTo(25,-3,11,8);g.fill();g.restore();
   }
   dot(x,173,15,ink);dot(x,173,9,h);
   for(let j=0;j<28;j++){
    const b=3.45+j*.093;
    line(x+68*Math.cos(b),173+68*Math.sin(b),x+74*Math.cos(b),173+74*Math.sin(b),j<28*v?h:'#435367',4);
   }
  }else{
   g.save();
   g.beginPath();g.moveTo(left,116);g.lineTo(right,116);g.lineTo(right,i===3?190:230);
   if(i===3)g.lineTo(x,242);
   g.lineTo(left,i===3?190:230);g.closePath();g.fillStyle=ink;g.fill();g.strokeStyle=steel;g.lineWidth=5;g.stroke();g.clip();
   const y=185-50*v;
   const liquid=g.createLinearGradient(0,y,0,240);liquid.addColorStop(0,h+'83');liquid.addColorStop(1,h+'11');
   for(let j=-76;j<76;j+=2){
    const w=y+Math.sin(j*.08+a*2)*(1+4*v);
    box(x+j,w,2,245-w,liquid);box(x+j,w,2,3,h);
   }
   if(i===0){
    for(let j=-2;j<=2;j++)line(x+10*j-21,230,x+10*j+23,110,steel,5);
    for(let j=0;j<18*v;j++)dot(left+5+((j*11+t*26)%48),y+7+(j*37)%36,3,h);
   }else if(i===1){
    line(left+8,219,right-8,219,steel,6);
    for(let j=0;j<55*v;j++){
     const p=(t*.9+j*.317)%1;
     dot(left+11+(j*51)%128+Math.sin(j+a)*4,213-p*(206-y),1+(j%4)*.7,j%2?white:h);
    }
   }else if(i===3){
    line(x,112,x,219,white,4);
    const d=57*Math.cos(v>.01?a:0);
    line(x-d,214,x,228,h,5);line(x,228,x+d,214,h,5);
    for(let j=0;j<55;j++)dot(x-60+(j*43)%120,189+((j*17+t*9)%46),2,h+'9a');
   }else{
    for(let j=-2;j<=2;j++){
     g.shadowBlur=20*v;g.shadowColor=h;
     box(x+26*j-5,127,10,86,h,5);box(x+26*j-2,131,4,78,v>.1?white:steel,2);
    }
   }
   g.restore();
   box(left-5,109,162,8,steel,3);
   if(i===3)box(x-17,103,34,12,h,3);
  }
  if(split){line(x-145,96,x+145,96,steel,1);g.translate(0,-10)}
  txt(x-100,272,labels[i],'#adc4d6',16);
  txt(x+52,273,Math.round(v*100)+'%',h,19,700);
  for(let j=0;j<24;j++)box(x-100+j*8.5,289,6,10,j<24*v?h:'#284153',2);
  if(split)g.restore();
 }
 return energy;
}
