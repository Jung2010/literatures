import { cvToHex, principalCV, stringAsciiCV, cvToJSON, hexToCV } from '@stacks/transactions';
const A='SP2C2YFP12AJZB4MABJBAJ55XECVS7E4PMMZ89YZR';
async function raw(c,fn,args=[]){
  const r=await fetch(`https://api.hiro.so/v2/contracts/call-read/${A}/${c}/${fn}`,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({sender:A,arguments:args.map(cvToHex)})});
  const j=await r.json(); return j.okay?cvToJSON(hexToCV(j.result)):{okay:false,cause:j.cause};
}
for (const n of ['STX','stSTX','BTC','xBTC','sBTC','USDA','DIKO']) {
  console.log(n, JSON.stringify(await raw('arkadiko-oracle-v2-3','get-price',[stringAsciiCV(n)])).slice(0,260));
}
const toks=['SP2C2YFP12AJZB4MABJBAJ55XECVS7E4PMMZ89YZR.wstx-token','SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG.ststx-token','SP3DX3H4FEYZJZ586MFBS25ZW3HZDMEW92260R2PR.Wrapped-Bitcoin','SM3VDXK3WZZSA84XXFKAFAF15NNZX32CTSG82JFQ4.sbtc-token'];
for (const t of toks) console.log('cfg',t.split('.')[1], JSON.stringify(await raw('arkadiko-vaults-tokens-v1-1','get-token',[principalCV(t)])).slice(0,300));
