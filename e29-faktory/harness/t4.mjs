import { initSimnet } from '@stacks/clarinet-sdk';
import { Cl, cvToString } from '@stacks/transactions';
import fs from 'fs';
const ROOT='/workspace/e29-faktory'; const src=n=>fs.readFileSync(`${ROOT}/audit/clar/${n}.clar`,'utf8');
const sim = await initSimnet(`${ROOT}/Clarinet.toml`, true, { trackCoverage:false, trackCosts:false });
const A=sim.getAccounts(), D=A.get('deployer');
const USERS=[1,2,3,4,5,6].map(i=>A.get(`wallet_${i}`));
sim.deployContract('mock-sbtc',src('mock-sbtc'),{clarityVersion:7},D);
sim.deployContract('mock-token',src('mock-token'),{clarityVersion:7},D);
sim.deployContract('pool-sim',src('pool-sim'),{clarityVersion:7},D);
const POOL=`${D}.pool-sim`, TOK=`${D}.mock-token`, SB=`${D}.mock-sbtc`;
const call=(w,c,f,a=[])=>{try{return cvToString(sim.callPublicFn(c,f,a,w).result)}catch(e){return 'ERR:'+String(e.message).slice(0,80)}};
const read=(c,f,a=[])=>cvToString(sim.callReadOnlyFn(c,f,a,D).result);
const num=s=>{const m=String(s).match(/u(\d+)/); return m?BigInt(m[1]):null};
const MINT=50_000_000n;
for (const w of [D,...USERS]) { call(D,'mock-sbtc','mint',[Cl.uint(MINT),Cl.principal(w)]); call(D,'mock-token','mint',[Cl.uint(MINT),Cl.principal(w)]); }
const r=get=>num(read('pool-sim',get));
const reserves=()=>{const s=read('pool-sim','get-reserves-quote'); const g=k=>{const m=s.match(new RegExp('\\('+k+' u(\\d+)\\)'));return BigInt(m[1])}; return {s:g('sbtc'),t:g('token'),lp:g('lp-supply')}};
const bal=(c,w)=>num(read(c,'get-balance',[Cl.principal(w)]));
console.log('init', call(D,POOL,'initialize-pool',[Cl.contractPrincipal(D,'mock-token'),Cl.stringAscii('faktory-token'),Cl.uint(1_000_000n),Cl.uint(1n),Cl.stringAscii('FAK-LP'),Cl.stringAscii('FAKLP')]));
let seed=12345n; const rnd=n=>{seed=(seed*6364136223846793005n+1442695040888963407n)%(1n<<64n); return Number(seed>>33n)%n};
let ok=0, fails=[];
function inv(tag){
  const r=reserves(), bs=bal(SB,POOL), bt=bal(TOK,POOL);
  if (r.s!==bs) fails.push(`${tag} reserve-sbtc ${r.s} != balance ${bs}`);
  if (r.t!==bt) fails.push(`${tag} reserve-token ${r.t} != balance ${bt}`);
  let ss=0n, st=0n;
  for (const w of [D,...USERS]) { ss+=bal(SB,w); st+=bal(TOK,w); }
  ss+=bs; st+=bt;
  const minted=BigInt(1+USERS.length)*MINT;
  if (ss!==minted) fails.push(`${tag} sbtc total ${ss} != minted ${minted}`);
  return r;
}
inv('init');
let kPrev=null; { const r=reserves(); kPrev=r.s*r.t; }
for (let i=0;i<400;i++){
  const w=USERS[rnd(USERS.length)], op=rnd(4);
  const before=reserves(); const k0=before.s*before.t;
  let res='';
  if (op===0) res=call(w,POOL,'buy',[Cl.contractPrincipal(D,'mock-token'),Cl.uint(BigInt(1+rnd(60000))),Cl.uint(0n)]);
  else if (op===1) { const tb=bal(TOK,w); if (tb>2n) res=call(w,POOL,'sell',[Cl.contractPrincipal(D,'mock-token'),Cl.uint(1n+BigInt(rnd(Number(tb>60000n?60000n:tb)))),Cl.uint(0n)]); }
  else if (op===2) res=call(w,POOL,'add-liquidity',[Cl.contractPrincipal(D,'mock-token'),Cl.uint(BigInt(1+rnd(20000))),Cl.uint(10n**12n),Cl.uint(10n**12n)]);
  else { const lb=bal(POOL,w); if (lb>1n) res=call(w,POOL,'remove-liquidity',[Cl.contractPrincipal(D,'mock-token'),Cl.uint(1n+BigInt(rnd(Number(lb>20000n?20000n:lb)))),Cl.uint(0n),Cl.uint(0n)]); }
  if (res.startsWith('(ok')) { ok++; const after=reserves();
    if (op===0||op===1) { const k1=after.s*after.t; if (k1<k0) fails.push(`k fell on ${op?'sell':'buy'} ${k0}->${k1} at ${i}`); }
    const r2=inv(`op${i}`);
  }
}
console.log(`random ops OK ${ok}/400 · invariant failures ${fails.length}`);
console.log(fails.slice(0,5).join('\n')||'no invariant failure');
// targeted round trip
const U=USERS[0]; const s0=bal(SB,U), t0=bal(TOK,U);
const b=call(U,POOL,'buy',[Cl.contractPrincipal(D,'mock-token'),Cl.uint(1_000_000n),Cl.uint(0n)]);
const tAfter=bal(TOK,U);
const s=call(U,POOL,'sell',[Cl.contractPrincipal(D,'mock-token'),Cl.uint(tAfter-t0),Cl.uint(0n)]);
console.log('roundtrip 1M sats ->', bal(SB,U)-s0, 'sats net (mint LP fees stay in pool)');
