// Read-only recon of Arkadiko live state: per-token first vault, ratios, redemption fee.
// usage: node recon.mjs
import { cvToHex, principalCV, cvToJSON, hexToCV, stringAsciiCV } from '@stacks/transactions';
const A = 'SP2C2YFP12AJZB4MABJBAJ55XECVS7E4PMMZ89YZR';
const HIRO = 'https://api.hiro.so';

async function raw(c, fn, args = []) {
  const body = { sender: A, arguments: args.map(a => cvToHex(a)) };
  for (let i = 0; i < 3; i++) {
    try {
      const r = await fetch(`${HIRO}/v2/contracts/call-read/${A}/${c}/${fn}`, {
        method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
      const j = await r.json();
      return j.okay ? cvToJSON(hexToCV(j.result)) : { okay: false, cause: j.cause };
    } catch (e) { await new Promise(s => setTimeout(s, 800)); }
  }
  return { okay: false, cause: 'fetch-failed' };
}
const val = j => {
  const v = j?.value?.value;
  return v;
};
const num = x => Number(x?.value ?? 0);

const list = await raw('arkadiko-vaults-tokens-v1-1', 'get-token-list');
const tokens = (list.value.value || []).map(t => t.value);
console.log('collateral tokens:', tokens.length);
const out = [];
for (const tok of tokens) {
  const cfg = val(await raw('arkadiko-vaults-tokens-v1-1', 'get-token', [principalCV(tok)]));
  const name = cfg?.['token-name']?.value;
  const sortedTok = val(await raw('arkadiko-vaults-sorted-v1-1', 'get-token', [principalCV(tok)]));
  const first = sortedTok?.['first-owner']?.value?.value || null;
  const total = num(sortedTok?.['total-vaults']);
  let vault = null, ratio = null;
  if (first) {
    vault = val(await raw('arkadiko-vaults-data-v1-1', 'get-vault', [principalCV(first), principalCV(tok)]));
    const gt = val(await raw('arkadiko-vaults-helpers-v1-1', 'get-collateral-to-debt', [
      principalCV(`${A}.arkadiko-vaults-tokens-v1-1`), principalCV(`${A}.arkadiko-vaults-data-v1-1`),
      principalCV(`${A}.arkadiko-oracle-v2-3`), principalCV(first), principalCV(tok),
      vault?.collateral, vault?.debt]));
    if (gt?.ratio) ratio = num(gt.ratio) / 100; // percent
    const price = val(await raw('arkadiko-oracle-v2-3', 'get-price', [stringAsciiCV(cfg['token-name'].value)]));
  }
  const fee = val(await raw('arkadiko-vaults-manager-v1-2', 'get-redemption-fee', [
    principalCV(`${A}.arkadiko-vaults-tokens-v1-1`), principalCV(tok)]));
  out.push({
    token: name, tokenId: tok, vaults: total, firstOwner: first,
    collateral: vault ? num(vault.collateral) : null, debt: vault ? num(vault.debt) : null,
    ratioPct: ratio ? Number(ratio.toFixed(2)) : null,
    redemptionFeeBps: fee ? num(fee['current-fee']) : null,
    liqRatio: num(cfg?.['liquidation-ratio']), feeMin: num(cfg?.['redemption-fee-min']),
    feeMax: num(cfg?.['redemption-fee-max']),
    blockInterval: num(cfg?.['redemption-fee-block-interval']), blockRate: num(cfg?.['redemption-fee-block-rate']),
  });
}
console.log(JSON.stringify(out, null, 1));
