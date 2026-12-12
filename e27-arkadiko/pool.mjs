import { cvToHex, principalCV, cvToJSON, hexToCV } from '@stacks/transactions';
const A='SP2C2YFP12AJZB4MABJBAJ55XECVS7E4PMMZ89YZR';
async function raw(c,fn,args=[]){
  const r=await fetch(`https://api.hiro.so/v2/contracts/call-read/${A}/${c}/${fn}`,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({sender:A,arguments:args.map(cvToHex)})});
  const j=await r.json(); return j.okay?cvToJSON(hexToCV(j.result)):{okay:false,cause:j.cause,raw:j};
}
const show=(l,j)=>console.log(l, JSON.stringify(j).slice(0,400));
show('fragments-info', await raw('arkadiko-vaults-pool-liq-v1-2','get-fragments-info'));
const toks={wstx:'SP2C2YFP12AJZB4MABJBAJ55XECVS7E4PMMZ89YZR.wstx-token',stSTX:'SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG.ststx-token',xbtc:'SP3DX3H4FEYZJZ586MFBS25ZW3HZDMEW92260R2PR.Wrapped-Bitcoin',sbtc:'SM3VDXK3WZZSA84XXFKAFAF15NNZX32CTSG82JFQ4.sbtc-token',usda:'SP2C2YFP12AJZB4MABJBAJ55XECVS7E4PMMZ89YZR.usda-token'};
for (const [k,t] of Object.entries(toks)) {
  const bal=await raw(k==='usda'?'usda-token':'arkadiko-vaults-pool-liq-v1-2', k==='usda'?'get-balance':'get-staker-balance', k==='usda'?[principalCV(`${A}.arkadiko-vaults-pool-liq-v1-2`)]:[principalCV(t)]);
  console.log(k,'->',JSON.stringify(bal).slice(0,250));
}
