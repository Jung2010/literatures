import { cvToHex, cvToJSON, hexToCV, uintCV, principalCV } from '@stacks/transactions';
const P='SP1S1HSFH0SQQGWKB69EYFNY0B1MHRMGXR3J1FH4D';
async function ro(c,fn,args=[]){
  const r=await fetch(`https://api.hiro.so/v2/contracts/call-read/${P}/${c}/${fn}`,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({sender:P,arguments:args.map(cvToHex)})});
  const j=await r.json(); if(!j.okay) return `ERR ${j.cause}`;
  return cvToJSON(hexToCV(j.result));
}
const one=v=>typeof v==='object'&&v!==null?JSON.stringify(v).slice(0,300):v;
for (const [c,fn,args] of [
 ['state-hbtc-v1','get-total-assets',[]],['state-hbtc-v1','get-net-assets',[]],['state-hbtc-v1','get-share-price',[]],
 ['state-hbtc-v1','get-deposit-cap',[]],['state-hbtc-v1','get-min-deposit',[]],['state-hbtc-v1','get-min-redeem',[]],
 ['state-hbtc-v1','get-cooldown',[]],['state-hbtc-v1','get-express-cooldown',[]],['state-hbtc-v1','get-express-limit',[]],
 ['state-hbtc-v1','get-max-deviation',[]],['state-hbtc-v1','get-pending',[]],['state-hbtc-v1','get-fees',[]],
 ['state-hbtc-v1','get-claim-id',[]],['state-hbtc-v1','get-effective-express-limit',[]],['state-hbtc-v1','get-last-log-ts',[]],
 ['token-hbtc','get-total-supply',[]],
 ['reserve-hbtc-v1','get-balance',[principalCV('SM3VDXK3WZZSA84XXFKAFAF15NNZX32CTSG82JFQ4.sbtc-token')]],
 ['hq-v1','get-owner',[]],['hq-v1','get-timelock',[]],
]) {
  const v=await ro(c,fn,args);
  console.log(`${fn}: ${one(v)}`);
}
