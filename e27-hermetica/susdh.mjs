import { cvToHex, cvToJSON, hexToCV, principalCV } from '@stacks/transactions';
const P='SP1S1HSFH0SQQGWKB69EYFNY0B1MHRMGXR3J1FH4D';
const S='SPN5AKG35QZSK2M8GAMR4AFX45659RJHDW353HSG';
async function ro(c,fn,args=[]){
  const [a,n]=c.includes('.')?c.split('.'):[P,c];
  const r=await fetch(`https://api.hiro.so/v2/contracts/call-read/${a}/${n}/${fn}`,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({sender:P,arguments:args.map(cvToHex)})});
  const j=await r.json(); if(!j.okay) return `ERR_${j.cause}`;
  const v=cvToJSON(hexToCV(j.result)); return v?.value?.value ?? v?.value ?? v;
}
console.log('susdh decimals', await ro(`${S}.susdh-token-v1`,'get-decimals'));
console.log('usdh decimals ', await ro(`${S}.usdh-token-v1`,'get-decimals'));
console.log('susdh supply   ', await ro(`${S}.susdh-token-v1`,'get-total-supply'));
console.log('usdh supply    ', await ro(`${S}.usdh-token-v1`,'get-total-supply'));
console.log('reserve susdh  ', await ro(`${S}.susdh-token-v1`,'get-balance',[principalCV(`${P}.reserve-hbtc-v1`)]));
