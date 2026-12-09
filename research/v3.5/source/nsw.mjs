// Exploratory offline policy evaluation, not a prospective trial of MORE.
// node source/nsw.mjs /path/to/nsw_mixtape.csv ; no raw data redistributed.
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
const source='https://github.com/vincentarelbundock/Rdatasets/blob/master/csv/causaldata/nsw_mixtape.csv';
const url='https://raw.githubusercontent.com/vincentarelbundock/Rdatasets/master/csv/causaldata/nsw_mixtape.csv';
const expected='1ea4da5f9f6106f984a5766376546fef662f7ae0';
function evaluate(csv){
 let state=35003;const rand=()=>((state=(Math.imul(1664525,state)+1013904223)>>>0)/4294967296);
 const mean=x=>x.reduce((a,b)=>a+b,0)/x.length;
 const tail=x=>{const s=[...x].sort((a,b)=>a-b),n=Math.floor(.1*s.length);return mean(s.slice(0,n))};
 const quant=(x,q)=>[...x].sort((a,b)=>a-b)[Math.floor(q*(x.length-1))];
 const raw=csv.trim().split(/\r?\n/);const names=raw.shift().split(','); const data=raw.map(l=>{const a=l.split(',');const v=Object.fromEntries(names.map((n,i)=>[n,Number(a[i])]));return {id:v.rownames,t:v.treat,y:v.re78,g:2*Number(v.re75>0)+Number(v.educ>=12),tie:rand()}});
 if(data.length!==445||data.filter(x=>x.t===1).length!==185||data.some(x=>!Number.isFinite(x.y)))throw Error('Unexpected trial input');
 for(let i=data.length-1;i>0;i--){const j=Math.floor(rand()*(i+1));[data[i],data[j]]=[data[j],data[i]]}
 const train=data.slice(0,222),val=data.slice(222,333),test=data.slice(333),p=185/445;
 const boot=(d,B)=>Array.from({length:B},()=>Array.from({length:d.length},()=>d[Math.floor(rand()*d.length)]));
 function fit(d){const glob=[0,1].map(t=>mean(d.filter(x=>x.t===t).map(x=>x.y)));return Array.from({length:4},(_,g)=>[0,1].map(t=>{const z=d.filter(x=>x.g===g&&x.t===t);return (z.reduce((s,x)=>s+x.y,0)+10*glob[t])/(z.length+10)}))}
 function scenarios(d){return boot(d,500).map(fit)}
 function policy(d,sc,e){const scores=Array.from({length:4},(_,g)=>{const s=sc.map(m=>m[g][1]-m[g][0]);return (1-e)*mean(s)+e*tail(s)});const k=Math.floor(d.length/2);const ids=new Set([...d].sort((a,b)=>scores[b.g]-scores[a.g]||a.tie-b.tie).slice(0,k).map(x=>x.id));return d.map(x=>Number(ids.has(x.id)))}
 const gain=(d,a)=>d.map((x,i)=>a[i]*(x.t*x.y/p-(1-x.t)*x.y/(1-p)));
 const drawIndices=(n,B)=>Array.from({length:B},()=>Array.from({length:n},()=>Math.floor(rand()*n)));
 const bm=(z,inds)=>inds.map(ii=>mean(ii.map(i=>z[i])));
 const sc=scenarios(train), vi=drawIndices(val.length,1000), etas=Array.from({length:11},(_,i)=>i/10);
 const candidates=etas.map(e=>{const z=gain(val,policy(val,sc,e));return {eta:e,score:.5*mean(z)+.5*tail(bm(z,vi))}});
 const selected=[...candidates].sort((a,b)=>b.score-a.score||a.eta-b.eta)[0].eta;
 const combined=train.concat(val), sc2=scenarios(combined), model=fit(combined),k=Math.floor(test.length/2), q=k/test.length,ti=drawIndices(test.length,5000);
 const policies={adaptive:policy(test,sc2,selected),mean:policy(test,sc2,0),fixed50:policy(test,sc2,.5),robust:policy(test,sc2,1),random_expected:test.map(()=>q),none:test.map(()=>0)};
 const results={},zs={};
 for(const [name,a] of Object.entries(policies)){const z=gain(test,a),b=bm(z,ti);zs[name]=z;const dr=test.map((x,i)=>a[i]*(model[x.g][1]-model[x.g][0]+x.t*(x.y-model[x.g][1])/p-(1-x.t)*(x.y-model[x.g][0])/(1-p)));results[name]={quota:mean(a),gain:mean(z),lo:quant(b,.025),hi:quant(b,.975),tail_bootstrap:tail(b),aipw_gain:mean(dr),treated_matches:test.filter((x,i)=>x.t===1&&a[i]===1).length,control_matches:test.filter((x,i)=>x.t===0&&a[i]===0).length}}
 const contrasts={};for(const n of ['mean','fixed50','robust','random_expected']){const z=zs.adaptive.map((v,i)=>v-zs[n][i]),b=bm(z,ti);contrasts[n]={diff:mean(z),lo:quant(b,.025),hi:quant(b,.975)}}
 return {counts:[train,val,test].map(d=>({n:d.length,treated:d.filter(x=>x.t).length,groups:[0,1,2,3].map(g=>d.filter(x=>x.g===g).length)})),observed_ATE:mean(data.filter(x=>x.t).map(x=>x.y))-mean(data.filter(x=>!x.t).map(x=>x.y)),selected,candidates,results,contrasts};
}
const bytes=process.argv[2]?readFileSync(process.argv[2]):Buffer.from(await (await fetch(url)).arrayBuffer());
const sha=createHash('sha1').update(`blob ${bytes.length}\0`).update(bytes).digest('hex');if(sha!==expected)throw Error(`Unexpected Git blob: ${sha}`);
const result={source,git_blob_sha:sha,...evaluate(bytes.toString('utf8'))};
writeFileSync(fileURLToPath(new URL('../results/nsw_replay.json',import.meta.url)),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result,null,2));
