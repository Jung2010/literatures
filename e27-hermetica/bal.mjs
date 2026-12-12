import { cvToHex, cvToJSON, hexToCV, principalCV } from '@stacks/transactions';
const P='SP1S1HSFH0SQQGWKB69EYFNY0B1MHRMGXR3J1FH4D';
const SBTC='SM3VDXK3WZZSA84XXFKAFAF15NNZX32CTSG82JFQ4.sbtc-token';
async function ro(c,fn,args=[]){
  const r=await fetch(`https://api.hiro.so/v2/contracts/call-read/${c.split('.')[0]}/${c.split('.')[1]}/${fn}`,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({sender:P,arguments:args.map(cvToHex)})});
  const j=await r.json(); if(!j.okay) return `ERR_${j.cause}`;
  const v=cvToJSON(hexToCV(j.result)); return v?.value?.value ?? v?.value ?? v;
}
const who=['reserve-hbtc-v1','reserve-fund-hbtc-v1','fee-collector-hbtc-v1','vault-hbtc-v1-2','vault-hbtc-v1-1','controller-hbtc-v1','hermetica-interface-hbtc-v1','trading-hbtc-v2','hq-v1','zest-interface-hbtc-v2'];
for (const c of who){
  const sb=await ro(SBTC,'get-balance',[principalCV(`${P}.${c}`)]);
  const hb=await ro(`${P}.token-hbtc`,'get-balance',[principalCV(`${P}.${c}`)]);
  console.log(`${c.padEnd(30)} sBTC ${String(sb).padStart(14)}  hBTC ${String(hb).padStart(14)}`);
}
