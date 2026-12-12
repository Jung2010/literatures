import { cvToHex, stringAsciiCV, cvToJSON, hexToCV } from '@stacks/transactions';
const A='SP2C2YFP12AJZB4MABJBAJ55XECVS7E4PMMZ89YZR';
async function raw(c,fn,args=[]){
  const r=await fetch(`https://api.hiro.so/v2/contracts/call-read/${A}/${c}/${fn}`,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({sender:A,arguments:args.map(cvToHex)})});
  const j=await r.json(); return j.okay?cvToJSON(hexToCV(j.result)):{okay:false,cause:j.cause};
}
for(const n of ['governance','vaults-operations','vaults-manager','vaults-sorted','vaults-data','vaults-tokens','vaults-pool-liq','vaults-pool-active','vaults-pool-fees','vaults-helpers','oracle','vaults-migration','freddie','auction-engine','sip10-reserve','diko-token','usda-token','arkadiko-token']){
  const q=await raw('arkadiko-dao','get-qualified-name-by-name',[stringAsciiCV(n)]);
  const m=await raw('arkadiko-dao','get-contract-can-mint-by-qualified-name',[]).catch(()=>null);
  console.log(n,'->',JSON.stringify(q?.value?.value ?? q).slice(0,120));
}
