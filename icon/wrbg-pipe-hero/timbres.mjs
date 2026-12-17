// Extract harmonic amplitudes from ChipTune Hero's rendered instrument at an
// in-register calibration note. Compact one-cycle tables fit Quantum C near data.
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {writeFileSync} from 'node:fs';
const {render}=await import(pathToFileURL(resolve(process.argv[2],"public/modules/synth.mjs")));
const tables=[];
for (const [name,n,instrument,gains,level] of [
  ["bass_wave",40,"banjo",[1,.35,.14],4600], ["bass_tail",40,"banjo",[1,.23,.1],3200],
  ["harmony_wave",55,"chip",[1,1,1,1,1],3500], ["guitar_tail",55,"chip",[1,1,.6,1,.4],1650],
  ["pick_wave",69,"banjo",[1,1,1,1,1],12500], ["lead_wave",69,"banjo",[1,.7,.55,.4,.35],9800]]) {
  const f={schema:"wrbg-word-fixture",version:1,id:"CH-SINGLE",word:"STRING",revision:1,bpm:150,notes:[{note:n,beats:1}],candidate:{id:"CH-SINGLE-B",word:"PICK",notes:[{note:n,beats:1}]}};
  const {samples,sampleRate}=render(f,instrument,0,true);
  const hz=440*2**((n-69)/12),period=sampleRate/hz,cycles=8;
  const amplitudes=gains.map((g,k)=>{
    let a=0,b=0;
    for(let i=0;i<Math.round(cycles*period);i++){
      const j=Math.round(.02*sampleRate)+i,angle=2*Math.PI*(k+1)*hz*j/sampleRate;
      a+=samples[j]*Math.cos(angle); b+=samples[j]*Math.sin(angle);
    }
    return Math.hypot(a,b)*g;
  });
  const raw=Array.from({length:256},(_,i)=>amplitudes.reduce((s,a,k)=>s+a*Math.sin(2*Math.PI*i*(k+1)/256),0));
  const max=Math.max(...raw.map(Math.abs));
  tables.push("static int "+name+"[] = {"+raw.map(x=>Math.round(level*x/max)).join(",")+"};");
}
writeFileSync(process.argv[3],tables.join("\n")+"\n");
